"""Application services for health reporting, conversation persistence, and turn lifecycle."""

from __future__ import annotations

import logging
import sqlite3
import threading
from typing import Any, Callable

from kuhp_assistant.chat_engine import (
    ChatEngine,
    ChatHistoryPair,
    ContextBudgetExceededError,
    GenerationExecutionError,
    RetrievalExecutionError,
    TurnCancelledError,
    TurnTimeoutError,
)
from kuhp_assistant.hybrid_retrieval import load_search_stack
from kuhp_assistant.rag_snapshot import load_snapshot, snapshot_dir

from .config import WebConfig
from .repository import (
    ConversationRecord,
    ConversationRepository,
    DatabaseBackupError,
    DatabaseVersionError,
    InferenceBusyError,
    RepositoryError,
    RequestConflictError,
    TurnRecord,
)
from .schemas import (
    ComponentStatus,
    ConversationDetailDTO,
    ConversationListDTO,
    ConversationSummaryDTO,
    HealthComponents,
    HealthDTO,
    MessageDTO,
    Mode,
    TurnDTO,
)
from .worker import TurnExecutionError, TurnProcessor, TurnTask, TurnWorker


logger = logging.getLogger("kuhp_assistant.web.service")


class DatabaseNotReadyError(RepositoryError):
    """Raised when the conversation database is unavailable or rejected."""


class ModeUnavailableError(RepositoryError):
    """Raised when the requested mode or AI runtime is not ready."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def build_chat_processor(
    repository: ConversationRepository,
    chat_engine: ChatEngine,
) -> TurnProcessor:
    """Create a TurnProcessor that loads authoritative active-chat history per turn."""

    def process_turn(task: TurnTask, cancel_event: threading.Event, deadline: float) -> dict[str, Any]:
        completed = repository.get_completed_history(
            task.conversation_id,
            exclude_turn_id=task.turn_id,
        )
        history_pairs = [
            ChatHistoryPair(user_content=pair.user_content, assistant_answer=pair.assistant_answer)
            for pair in completed
        ]
        try:
            return chat_engine.answer_turn(
                question=task.content,
                mode=task.mode,
                history_pairs=history_pairs,
                cancel_event=cancel_event,
                deadline=deadline,
                on_progress=task.on_progress,
            )
        except ContextBudgetExceededError as exc:
            raise TurnExecutionError(
                "context_budget_exceeded",
                "Pertanyaan dan bukti minimum melebihi batas konteks model.",
            ) from exc
        except TurnTimeoutError as exc:
            raise TurnExecutionError(
                "timeout",
                "Pemrosesan jawaban melebihi batas waktu.",
            ) from exc
        except TurnCancelledError as exc:
            raise TurnExecutionError(
                "interrupted",
                "Pemrosesan jawaban dihentikan sebelum selesai.",
            ) from exc
        except GenerationExecutionError as exc:
            raise TurnExecutionError(
                "generation_failed",
                "Pemrosesan jawaban oleh model lokal gagal atau melebihi kapasitas memori.",
            ) from exc
        except (RetrievalExecutionError, FileNotFoundError, ValueError, LookupError, OSError, RuntimeError) as exc:
            raise TurnExecutionError(
                "retrieval_failed",
                "Pencarian sumber pada snapshot gagal diproses.",
            ) from exc

    return process_turn


class HealthService:
    """Reports honest component readiness without loading models or faking AI availability."""

    def __init__(
        self,
        config: WebConfig,
        retrieval_status: ComponentStatus = "disabled",
        model_status: ComponentStatus | None = None,
        available_modes: tuple[Mode, ...] = (),
        snapshot_date: str | None = None,
    ):
        self.config = config
        self._lock = threading.Lock()
        self.database_status: ComponentStatus = "disabled"
        self.database_error_message: str | None = None
        self.retrieval_status: ComponentStatus = retrieval_status
        self.retrieval_error_message: str | None = None
        self._model_status_override: ComponentStatus | None = model_status
        self.model_error_message: str | None = None
        self._available_modes: tuple[Mode, ...] = available_modes
        self.snapshot_date = snapshot_date
        self._busy_probe: Callable[[], bool] = lambda: False

    def attach_busy_probe(self, probe: Callable[[], bool]) -> None:
        self._busy_probe = probe

    def set_database_ready(self) -> None:
        with self._lock:
            self.database_status = "ready"
            self.database_error_message = None

    def set_database_error(self, message: str) -> None:
        with self._lock:
            self.database_status = "error"
            self.database_error_message = message

    def set_retrieval_loading(self) -> None:
        with self._lock:
            self.retrieval_status = "loading"
            self.retrieval_error_message = None

    def set_retrieval_ready(self, snapshot_date: str) -> None:
        with self._lock:
            self.retrieval_status = "ready"
            self.retrieval_error_message = None
            self.snapshot_date = snapshot_date
            if "source_only" not in self._available_modes:
                self._available_modes = (*self._available_modes, "source_only")

    def set_retrieval_error(self, message: str) -> None:
        with self._lock:
            self.retrieval_status = "error"
            self.retrieval_error_message = message
            self._available_modes = ()

    def set_model_loading(self) -> None:
        with self._lock:
            self._model_status_override = "loading"
            self.model_error_message = None

    def set_model_ready(self, has_adapter: bool = False) -> None:
        with self._lock:
            self._model_status_override = "ready"
            self.model_error_message = None
            modes: list[Mode] = []
            if self.retrieval_status == "ready":
                modes.append("base")
                if has_adapter:
                    modes.append("finetuned")
                modes.append("source_only")
            self._available_modes = tuple(modes)

    def set_model_error(self, message: str) -> None:
        with self._lock:
            self._model_status_override = "error"
            self.model_error_message = message

    def _current_model_status_locked(self) -> ComponentStatus:
        if self._model_status_override is not None:
            return self._model_status_override
        if self.config.source_only:
            return "disabled"
        if not self.config.model_path.is_dir():
            return "error"
        return "disabled"

    def get_available_modes(self) -> list[Mode]:
        with self._lock:
            if self.database_status != "ready" or self.retrieval_status != "ready":
                return []
            return list(self._available_modes)

    def get_health(self) -> HealthDTO:
        with self._lock:
            db_status = self.database_status
            db_err = self.database_error_message
            ret_status = self.retrieval_status
            ret_err = self.retrieval_error_message
            mod_status = self._current_model_status_locked()
            mod_err = self.model_error_message
            modes = list(self._available_modes) if (db_status == "ready" and ret_status == "ready") else []
            snap_date = self.snapshot_date

        ready = db_status == "ready" and ret_status == "ready" and len(modes) > 0

        if db_status == "error":
            message = db_err or "Database percakapan gagal disiapkan."
        elif ret_status == "loading" or mod_status == "loading":
            message = "Layanan sedang memuat korpus atau model lokal; riwayat tetap dapat dibuka."
        elif ret_status == "error":
            message = ret_err or "Mesin retrieval atau korpus snapshot belum siap."
        elif ready and mod_status == "ready":
            message = "Layanan siap memproses pertanyaan."
        elif ready and self.config.source_only:
            message = "Layanan siap pada mode source-only (hanya kandidat sumber, tanpa LLM)."
        elif ready and mod_status == "error":
            message = mod_err or "Model LLM lokal belum tersedia; hanya mode source-only yang aktif."
        elif self.config.source_only:
            message = (
                "Database percakapan siap. Mesin retrieval dan worker jawaban "
                "belum diaktifkan (--source-only)."
            )
        elif mod_status == "error":
            message = (
                "Database percakapan siap. Model LLM lokal belum tersedia dan "
                "mesin retrieval belum diaktifkan."
            )
        else:
            message = (
                "Database percakapan siap. Mesin retrieval, worker jawaban, dan "
                "model LLM belum diaktifkan."
            )

        return HealthDTO(
            api_version="v1",
            ready=ready,
            components=HealthComponents(
                database=db_status,
                retrieval=ret_status,
                model=mod_status,
            ),
            available_modes=modes,
            inference_busy=self._busy_probe(),
            snapshot_date=snap_date,
            message=message,
        )


class ConversationService:
    """Coordinates atomic conversation operations, turn submission, and single-slot worker safety."""

    def __init__(
        self,
        repository: ConversationRepository,
        health_service: HealthService,
        worker: TurnWorker,
        config: WebConfig | None = None,
    ):
        self.repository = repository
        self.health_service = health_service
        self.worker = worker
        self.config = config or health_service.config
        self._lock = threading.Lock()
        self._loader_thread: threading.Thread | None = None
        self.health_service.attach_busy_probe(self._is_inference_busy)

    def _is_inference_busy(self) -> bool:
        return self.worker.is_busy

    def startup(self) -> None:
        try:
            self.repository.initialize()
            recovered = self.repository.recover_interrupted_turns()
            if recovered:
                logger.info("startup_recovered_pending_turns count=%s", recovered)
            self.health_service.set_database_ready()
        except DatabaseVersionError:
            logger.error("database_startup_failed reason=unsupported_schema_version")
            self.health_service.set_database_error(
                "Versi skema database lebih baru dari aplikasi; data tidak diubah."
            )
            return
        except DatabaseBackupError:
            logger.error("database_startup_failed reason=backup_failed")
            self.health_service.set_database_error(
                "Gagal membuat backup sebelum migrasi database; proses dihentikan."
            )
            return
        except (sqlite3.Error, OSError) as exc:
            logger.error("database_startup_failed reason=storage_error exc_type=%s", type(exc).__name__)
            self.health_service.set_database_error("Database percakapan gagal dibuka.")
            return

        if self.config.auto_load_runtime and self.worker.processor is None:
            self._start_background_runtime_loader()

    def reload_runtime(self) -> None:
        """Retry loading snapshot/retrieval/model runtime when idle (recovery after fix)."""
        if self.worker.is_busy:
            raise InferenceBusyError("Tidak dapat memuat ulang resource saat worker sedang aktif.")
        if self._loader_thread is not None and self._loader_thread.is_alive():
            return
        self._start_background_runtime_loader()

    def shutdown_loader(self, timeout: float = 10.0) -> None:
        thread = self._loader_thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(0.0, timeout))

    def _start_background_runtime_loader(self) -> None:
        self.health_service.set_retrieval_loading()
        if not self.config.source_only:
            self.health_service.set_model_loading()
        thread = threading.Thread(
            target=self._load_runtime_resources,
            name="kuhp-runtime-loader",
            daemon=True,
        )
        self._loader_thread = thread
        thread.start()

    def _load_runtime_resources(self) -> None:
        try:
            corpus = load_snapshot(snapshot_dir())
            retriever = load_search_stack(corpus)
        except (FileNotFoundError, ValueError, OSError, RuntimeError) as exc:
            logger.error("runtime_retrieval_load_failed exc_type=%s", type(exc).__name__)
            self.health_service.set_retrieval_error(
                "Snapshot korpus atau model embedding lokal belum tersedia/valid."
            )
            if not self.config.source_only and not self.config.model_path.is_dir():
                self.health_service.set_model_error("Model LLM lokal belum tersedia.")
            return

        self.health_service.set_retrieval_ready(corpus.snapshot_date)

        generator = None
        if not self.config.source_only:
            if not self.config.model_path.is_dir():
                self.health_service.set_model_error(
                    "Model LLM lokal belum tersedia; hanya mode source-only yang dapat dipilih."
                )
            elif self.config.adapter_path is not None and not self.config.adapter_path.is_dir():
                self.health_service.set_model_error(
                    "Direktori adapter lokal tidak ditemukan; hanya mode source-only yang dapat dipilih."
                )
            else:
                try:
                    from kuhp_assistant.model import HFGenerator

                    generator = HFGenerator(
                        self.config.model_path,
                        self.config.adapter_path,
                        max_new_tokens=512,
                        local_files_only=True,
                        prefill_chunk_size=512,
                    )
                    mem = generator.memory_stats()
                    logger.info(
                        "runtime_model_loaded model=%s has_adapter=%s max_ctx=%s device=%s allocated_mb=%s",
                        generator.model_revision,
                        generator.has_adapter,
                        generator.max_context_tokens,
                        mem.get("device", "unknown"),
                        mem.get("allocated_mb", "n/a"),
                    )
                    self.health_service.set_model_ready(has_adapter=generator.has_adapter)
                except Exception as exc:
                    logger.error("runtime_model_load_failed exc_type=%s", type(exc).__name__)
                    self.health_service.set_model_error(
                        "Gagal memuat model LLM lokal; hanya mode source-only yang dapat dipilih."
                    )

        engine = ChatEngine(corpus=corpus, retriever=retriever, generator=generator)
        self.worker.processor = build_chat_processor(self.repository, engine)

    def _ensure_database_ready(self) -> None:
        if self.health_service.database_status != "ready" or self.worker.is_storage_blocked:
            raise DatabaseNotReadyError(
                self.health_service.database_error_message
                or "Database percakapan belum siap."
            )

    def create_conversation(self, creation_request_id: str) -> tuple[ConversationSummaryDTO, bool]:
        self._ensure_database_ready()
        with self._lock:
            record, created = self.repository.create_conversation(creation_request_id)
        return self._to_summary(record), created

    def list_conversations(self, limit: int = 30, cursor: str | None = None) -> ConversationListDTO:
        self._ensure_database_ready()
        records, next_cursor = self.repository.list_conversations(limit=limit, cursor=cursor)
        return ConversationListDTO(
            items=[self._to_summary(item) for item in records],
            next_cursor=next_cursor,
        )

    def get_conversation_detail(self, conversation_id: str) -> ConversationDetailDTO:
        self._ensure_database_ready()
        conv, messages, active_turn = self.repository.get_conversation_detail(conversation_id)
        return ConversationDetailDTO(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            messages=[
                MessageDTO(
                    id=msg.id,
                    conversation_id=msg.conversation_id,
                    turn_id=msg.turn_id,
                    sequence=msg.sequence,
                    role=msg.role,  # type: ignore[arg-type]
                    content=msg.content,
                    answer=msg.answer,
                    created_at=msg.created_at,
                    turn_state=msg.turn_state,  # type: ignore[arg-type]
                    turn_error_code=msg.turn_error_code,
                )
                for msg in messages
            ],
            active_turn=self._to_turn_dto(active_turn) if active_turn is not None else None,
        )

    def delete_conversation(self, conversation_id: str) -> None:
        self._ensure_database_ready()
        with self._lock:
            self.repository.delete_conversation(
                conversation_id,
                active_worker_conversation_id=self.worker.active_conversation_id,
            )

    def submit_turn(
        self,
        conversation_id: str,
        client_request_id: str,
        content: str,
        mode: Mode,
    ) -> tuple[TurnDTO, bool]:
        """Handle replay/conflict first, then atomically reserve slot, persist turn, and start worker."""
        self._ensure_database_ready()
        with self._lock:
            existing = self.repository.find_turn_by_client_request_id(client_request_id)
            if existing is not None:
                record, stored_content = existing
                if (
                    record.conversation_id != conversation_id
                    or stored_content != content
                    or record.mode != mode
                ):
                    raise RequestConflictError(
                        "Identitas permintaan sudah dipakai dengan isi atau mode berbeda."
                    )
                return self._to_turn_dto(record), False

            if self.worker.is_shutting_down:
                raise ModeUnavailableError(
                    "service_not_ready",
                    "Server sedang berhenti dan tidak menerima pertanyaan baru.",
                )

            if self.worker.is_busy or self.repository.has_pending_turn():
                raise InferenceBusyError("Masih ada jawaban yang sedang diproses.")

            available_modes = self.health_service.get_available_modes()
            if not available_modes:
                raise ModeUnavailableError(
                    "service_not_ready",
                    "Layanan retrieval dan model belum siap menerima pertanyaan.",
                )
            if mode not in available_modes:
                raise ModeUnavailableError(
                    "mode_unavailable",
                    f"Mode {mode} belum tersedia pada konfigurasi saat ini.",
                )

            if not self.worker.try_acquire_slot(conversation_id, client_request_id):
                raise InferenceBusyError("Masih ada jawaban yang sedang diproses.")

            try:
                turn_record, created = self.repository.accept_turn(
                    conversation_id=conversation_id,
                    client_request_id=client_request_id,
                    content=content,
                    mode=mode,
                )
            except Exception:
                self.worker.release_slot()
                raise

            if not created:
                self.worker.release_slot()
                return self._to_turn_dto(turn_record), False

            self.worker.launch(
                TurnTask(
                    turn_id=turn_record.id,
                    conversation_id=conversation_id,
                    content=content,
                    mode=mode,
                )
            )
            return self._to_turn_dto(turn_record), True

    def get_turn(self, turn_id: str) -> TurnDTO:
        self._ensure_database_ready()
        record = self.repository.get_turn(turn_id)
        return self._to_turn_dto(record)

    @staticmethod
    def _to_summary(record: ConversationRecord) -> ConversationSummaryDTO:
        return ConversationSummaryDTO(
            id=record.id,
            title=record.title,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def _to_turn_dto(self, record: TurnRecord) -> TurnDTO:
        return TurnDTO(
            id=record.id,
            conversation_id=record.conversation_id,
            client_request_id=record.client_request_id,
            state=record.state,  # type: ignore[arg-type]
            mode=record.mode,  # type: ignore[arg-type]
            user_message_id=record.user_message_id,
            assistant_message_id=record.assistant_message_id,
            answer=record.answer,
            error=record.error,
            created_at=record.created_at,
            started_at=record.started_at,
            finished_at=record.finished_at,
            progress_phase=self.worker.get_progress(record.id) if record.state == "pending" else None,
        )
