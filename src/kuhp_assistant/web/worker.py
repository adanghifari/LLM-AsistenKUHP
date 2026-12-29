"""Single-slot non-blocking turn worker with timeout watchdog and late-result discard."""

from __future__ import annotations

import logging
import sqlite3
import threading
import time
from dataclasses import dataclass, field, replace
from typing import Any, Callable

from .repository import ConversationRepository


logger = logging.getLogger("kuhp_assistant.web.worker")
PROGRESS_PHASES = frozenset({"preparing", "understanding", "retrieving", "generating", "validating"})

VALID_WORKER_ERROR_CODES = frozenset(
    {
        "generation_failed",
        "retrieval_failed",
        "context_budget_exceeded",
        "timeout",
        "interrupted",
        "persistence_failed",
    }
)


class TurnExecutionError(Exception):
    """Typed worker failure mapped to a safe Turn.error code without exposing prompt/chat text."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code if code in VALID_WORKER_ERROR_CODES else "generation_failed"
        self.safe_message = message


@dataclass(frozen=True)
class TurnTask:
    turn_id: str
    conversation_id: str
    content: str
    mode: str
    on_progress: Callable[[str], None] | None = field(default=None, repr=False, compare=False)


TurnProcessor = Callable[[TurnTask, threading.Event, float], dict[str, Any]]


class TurnWorker:
    """Manages a single active inference worker slot without blocking the ASGI event loop."""

    def __init__(
        self,
        repository: ConversationRepository,
        processor: TurnProcessor | None,
        timeout_seconds: float = 180.0,
        on_storage_error: Callable[[str], None] | None = None,
    ):
        self.repository = repository
        self.processor = processor
        self.timeout_seconds = timeout_seconds
        self.on_storage_error = on_storage_error
        self._state_lock = threading.Lock()
        self._slot_occupied = False
        self._active_conversation_id: str | None = None
        self._active_turn_id: str | None = None
        self._active_phase: str | None = None
        self._active_thread: threading.Thread | None = None
        self._cancel_event: threading.Event | None = None
        self._timeout_event: threading.Event | None = None
        self._shutting_down = False
        self._storage_blocked = False

    @property
    def is_busy(self) -> bool:
        with self._state_lock:
            return self._slot_occupied

    @property
    def active_conversation_id(self) -> str | None:
        with self._state_lock:
            return self._active_conversation_id

    @property
    def is_shutting_down(self) -> bool:
        with self._state_lock:
            return self._shutting_down

    @property
    def is_storage_blocked(self) -> bool:
        with self._state_lock:
            return self._storage_blocked

    def try_acquire_slot(self, conversation_id: str, turn_id: str) -> bool:
        """Reserve the single worker slot atomically; returns False if busy/shutting down."""
        with self._state_lock:
            if self._slot_occupied or self._shutting_down or self._storage_blocked:
                return False
            self._slot_occupied = True
            self._active_conversation_id = conversation_id
            self._active_turn_id = turn_id
            self._active_phase = "preparing"
            return True

    def get_progress(self, turn_id: str) -> str | None:
        with self._state_lock:
            return self._active_phase if self._active_turn_id == turn_id else None

    def report_progress(self, turn_id: str, phase: str) -> None:
        """Keep only allowlisted operational labels in memory, never model text."""
        if phase not in PROGRESS_PHASES:
            return
        with self._state_lock:
            if self._active_turn_id == turn_id and not (
                self._cancel_event is not None and self._cancel_event.is_set()
            ):
                self._active_phase = phase

    def release_slot(self) -> None:
        with self._state_lock:
            self._slot_occupied = False
            self._active_conversation_id = None
            self._active_turn_id = None
            self._active_phase = None
            self._active_thread = None
            self._cancel_event = None
            self._timeout_event = None

    def launch(self, task: TurnTask) -> None:
        """Spawn the background worker thread and timeout watchdog for a reserved slot."""
        cancel_event = threading.Event()
        timeout_event = threading.Event()
        deadline = time.monotonic() + self.timeout_seconds

        timer = threading.Timer(
            self.timeout_seconds,
            self._on_timeout,
            args=(task.turn_id, task.conversation_id, cancel_event, timeout_event),
        )
        timer.daemon = True

        thread = threading.Thread(
            target=self._run_task,
            args=(task, cancel_event, timeout_event, deadline, timer),
            name=f"kuhp-turn-{task.turn_id[:8]}",
            daemon=True,
        )
        with self._state_lock:
            self._active_turn_id = task.turn_id
            self._active_thread = thread
            self._cancel_event = cancel_event
            self._timeout_event = timeout_event

        timer.start()
        try:
            thread.start()
        except Exception:
            timer.cancel()
            self._safe_fail(
                task.turn_id,
                task.conversation_id,
                "generation_failed",
                "Gagal menjadwalkan pemrosesan jawaban.",
            )
            self.release_slot()
            raise

    def shutdown(self, grace_seconds: float = 30.0) -> None:
        """Stop accepting new turns and wait up to grace_seconds for an active worker."""
        with self._state_lock:
            self._shutting_down = True
            thread = self._active_thread
            cancel_event = self._cancel_event
        if cancel_event is not None:
            cancel_event.set()
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(0.0, grace_seconds))

    def _on_timeout(
        self,
        turn_id: str,
        conversation_id: str,
        cancel_event: threading.Event,
        timeout_event: threading.Event,
    ) -> None:
        """Mark the turn failed/timeout at deadline while keeping the slot locked until worker exit."""
        timeout_event.set()
        cancel_event.set()
        logger.warning("turn_timeout turn_id=%s", turn_id)
        self._safe_fail(
            turn_id,
            conversation_id,
            "timeout",
            "Pemrosesan jawaban melebihi batas waktu.",
        )

    def _run_task(
        self,
        task: TurnTask,
        cancel_event: threading.Event,
        timeout_event: threading.Event,
        deadline: float,
        timer: threading.Timer,
    ) -> None:
        try:
            if timeout_event.is_set() or time.monotonic() >= deadline:
                self._safe_fail(
                    task.turn_id,
                    task.conversation_id,
                    "timeout",
                    "Pemrosesan jawaban melebihi batas waktu.",
                )
                return
            if cancel_event.is_set() or self.is_shutting_down:
                self._safe_fail(
                    task.turn_id,
                    task.conversation_id,
                    "interrupted",
                    "Pemrosesan terhenti karena server dimatikan.",
                )
                return

            self.repository.mark_turn_started(task.turn_id)

            if self.processor is None:
                raise TurnExecutionError(
                    "generation_failed",
                    "Layanan pemrosesan jawaban belum tersedia.",
                )

            task_with_progress = replace(
                task, on_progress=lambda phase: self.report_progress(task.turn_id, phase)
            )
            answer = self.processor(task_with_progress, cancel_event, deadline)

            if timeout_event.is_set() or time.monotonic() >= deadline:
                self._safe_fail(
                    task.turn_id,
                    task.conversation_id,
                    "timeout",
                    "Pemrosesan jawaban melebihi batas waktu.",
                )
                return
            if cancel_event.is_set() or self.is_shutting_down:
                self._safe_fail(
                    task.turn_id,
                    task.conversation_id,
                    "interrupted",
                    "Pemrosesan terhenti karena server dimatikan.",
                )
                return

            try:
                committed = self.repository.complete_turn(task.turn_id, task.conversation_id, answer)
                if not committed:
                    logger.info("discarded_late_result turn_id=%s", task.turn_id)
            except (sqlite3.Error, OSError) as exc:
                logger.error("turn_complete_persistence_failed turn_id=%s exc_type=%s", task.turn_id, type(exc).__name__)
                self._handle_persistence_failure(task.turn_id, task.conversation_id)
        except TurnExecutionError as exc:
            logger.warning("turn_failed turn_id=%s code=%s", task.turn_id, exc.code)
            self._safe_fail(task.turn_id, task.conversation_id, exc.code, exc.safe_message)
        except (sqlite3.Error, OSError) as exc:
            logger.error("turn_storage_error turn_id=%s exc_type=%s", task.turn_id, type(exc).__name__)
            self._handle_persistence_failure(task.turn_id, task.conversation_id)
        except Exception as exc:
            logger.error("turn_unexpected_error turn_id=%s exc_type=%s", task.turn_id, type(exc).__name__)
            self._safe_fail(
                task.turn_id,
                task.conversation_id,
                "generation_failed",
                "Pemrosesan jawaban mengalami gangguan internal.",
            )
        finally:
            timer.cancel()
            self.release_slot()

    def _safe_fail(
        self,
        turn_id: str,
        conversation_id: str,
        error_code: str,
        error_message: str,
    ) -> None:
        try:
            self.repository.fail_turn(turn_id, conversation_id, error_code, error_message)
        except (sqlite3.Error, OSError) as exc:
            logger.error(
                "turn_fail_status_update_failed turn_id=%s code=%s exc_type=%s",
                turn_id,
                error_code,
                type(exc).__name__,
            )
            self._mark_storage_error()

    def _handle_persistence_failure(self, turn_id: str, conversation_id: str) -> None:
        try:
            self.repository.fail_turn(
                turn_id,
                conversation_id,
                "persistence_failed",
                "Gagal menyimpan hasil jawaban ke database.",
            )
        except (sqlite3.Error, OSError) as exc:
            logger.error(
                "turn_persistence_recovery_failed turn_id=%s exc_type=%s",
                turn_id,
                type(exc).__name__,
            )
            self._mark_storage_error()

    def _mark_storage_error(self) -> None:
        with self._state_lock:
            self._storage_blocked = True
        if self.on_storage_error is not None:
            self.on_storage_error("Gagal menyimpan status pemrosesan ke database.")
