"""SQLite persistence, schema migration, and atomic transaction repository."""

from __future__ import annotations

import base64
import binascii
import json
import logging
import re
import sqlite3
import uuid
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


logger = logging.getLogger("kuhp_assistant.web.repository")

SCHEMA_VERSION = 1
ANSWER_SCHEMA_VERSION = 1
DEFAULT_CONVERSATION_TITLE = "Chat baru"
TITLE_MAX_CODE_POINTS = 60

SCHEMA_V1_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS conversations (
        id TEXT PRIMARY KEY,
        creation_request_id TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS turns (
        id TEXT PRIMARY KEY,
        conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
        client_request_id TEXT UNIQUE NOT NULL,
        input_content TEXT NOT NULL,
        mode TEXT NOT NULL CHECK (mode IN ('base', 'finetuned', 'source_only')),
        state TEXT NOT NULL CHECK (state IN ('pending', 'completed', 'failed')),
        error_code TEXT NULL,
        error_message TEXT NULL,
        created_at TEXT NOT NULL,
        started_at TEXT NULL,
        finished_at TEXT NULL,
        UNIQUE (id, conversation_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY,
        conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
        turn_id TEXT NOT NULL,
        sequence INTEGER NOT NULL CHECK (sequence > 0),
        role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
        content TEXT NULL,
        answer_json TEXT NULL,
        answer_schema_version INTEGER NULL,
        created_at TEXT NOT NULL,
        UNIQUE (conversation_id, sequence),
        UNIQUE (turn_id, role),
        FOREIGN KEY (turn_id, conversation_id) REFERENCES turns(id, conversation_id) ON DELETE CASCADE,
        CHECK (
            (role = 'user' AND content IS NOT NULL AND answer_json IS NULL AND answer_schema_version IS NULL)
            OR
            (role = 'assistant' AND content IS NULL AND answer_json IS NOT NULL AND answer_schema_version IS NOT NULL)
        )
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_conversations_updated_at_id ON conversations(updated_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS idx_messages_conversation_sequence ON messages(conversation_id, sequence)",
    "CREATE INDEX IF NOT EXISTS idx_turns_state ON turns(state)",
    "CREATE INDEX IF NOT EXISTS idx_turns_conversation_id ON turns(conversation_id)",
)


class RepositoryError(Exception):
    """Base error for persistence operations."""


class DatabaseVersionError(RepositoryError):
    """Raised when the database user_version is newer than this application supports."""


class DatabaseBackupError(RepositoryError):
    """Raised when pre-migration backup fails."""


class InvalidCursorError(RepositoryError):
    """Raised when a pagination cursor is malformed."""


class ConversationNotFoundError(RepositoryError):
    """Raised when a conversation ID does not exist."""


class ConversationBusyError(RepositoryError):
    """Raised when deleting a conversation with an active or pending turn."""


class TurnNotFoundError(RepositoryError):
    """Raised when a turn ID does not exist."""


class RequestConflictError(RepositoryError):
    """Raised when a client_request_id is replayed with a different payload."""


class InferenceBusyError(RepositoryError):
    """Raised when another turn or native worker currently holds the single slot."""


def utc_now_iso() -> str:
    """Return current UTC ISO 8601 timestamp with Z suffix and microsecond precision."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def build_conversation_title(first_message: str) -> str:
    """Normalize whitespace and truncate to at most 60 Unicode code points per DESIGN.md."""
    normalized = re.sub(r"\s+", " ", first_message).strip()
    if not normalized:
        return DEFAULT_CONVERSATION_TITLE
    if len(normalized) <= TITLE_MAX_CODE_POINTS:
        return normalized
    return normalized[: TITLE_MAX_CODE_POINTS - 1] + "…"


def encode_cursor(updated_at: str, conversation_id: str) -> str:
    raw = json.dumps({"updated_at": updated_at, "id": conversation_id}, separators=(",", ":"))
    return base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii")


def decode_cursor(cursor: str) -> tuple[str, str]:
    if not cursor or len(cursor) > 512:
        raise InvalidCursorError("Cursor tidak valid.")
    try:
        # Enforce canonical urlsafe base64 round-trip without extra junk.
        decoded_bytes = base64.urlsafe_b64decode(cursor.encode("ascii"))
        payload = json.loads(decoded_bytes.decode("utf-8"))
    except (UnicodeEncodeError, UnicodeDecodeError, binascii.Error, json.JSONDecodeError) as exc:
        raise InvalidCursorError("Cursor tidak dapat dibaca.") from exc

    if not isinstance(payload, dict) or set(payload.keys()) != {"updated_at", "id"}:
        raise InvalidCursorError("Format cursor tidak valid.")
    updated_at = payload["updated_at"]
    conversation_id = payload["id"]
    if not isinstance(updated_at, str) or not updated_at.endswith("Z"):
        raise InvalidCursorError("Timestamp cursor tidak valid.")
    try:
        datetime.fromisoformat(updated_at.removesuffix("Z"))
        parsed_uuid = uuid.UUID(str(conversation_id))
    except ValueError as exc:
        raise InvalidCursorError("Identitas cursor tidak valid.") from exc
    if str(parsed_uuid) != conversation_id:
        raise InvalidCursorError("Identitas cursor tidak kanonis.")
    if encode_cursor(updated_at, conversation_id) != cursor:
        raise InvalidCursorError("Format cursor tidak kanonis.")
    return updated_at, conversation_id


@dataclass(frozen=True)
class ConversationRecord:
    id: str
    creation_request_id: str
    title: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class MessageRecord:
    id: str
    conversation_id: str
    turn_id: str
    sequence: int
    role: str
    content: str | None
    answer: dict[str, Any] | None
    created_at: str
    turn_state: str | None = None
    turn_error_code: str | None = None


@dataclass(frozen=True)
class TurnRecord:
    id: str
    conversation_id: str
    client_request_id: str
    state: str
    mode: str
    user_message_id: str | None
    assistant_message_id: str | None
    answer: dict[str, Any] | None
    error: dict[str, str] | None
    created_at: str
    started_at: str | None
    finished_at: str | None


@dataclass(frozen=True)
class CompletedTurnPair:
    turn_id: str
    user_content: str
    assistant_answer: dict[str, Any] | None


def _safe_parse_answer(raw_json: str | None, schema_version: int | None, message_id: str) -> dict[str, Any] | None:
    if raw_json is None:
        return None
    if schema_version != ANSWER_SCHEMA_VERSION:
        logger.warning(
            "unreadable_answer reason=unsupported_schema_version message_id=%s schema_version=%s",
            message_id,
            schema_version,
        )
        return None
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError:
        logger.warning("unreadable_answer reason=invalid_json message_id=%s", message_id)
        return None
    if not isinstance(parsed, dict):
        logger.warning("unreadable_answer reason=non_object_json message_id=%s", message_id)
        return None
    return parsed


class ConversationRepository:
    """Thread-safe SQLite repository using short-lived per-operation connections."""

    def __init__(self, db_path: Path, backup_dir: Path | None = None):
        self.db_path = Path(db_path).resolve()
        self.backup_dir = Path(backup_dir).resolve() if backup_dir is not None else self.db_path.parent

    def _open_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.db_path,
            timeout=5.0,
            isolation_level=None,
            check_same_thread=True,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    @contextmanager
    def transaction(self, immediate: bool = False) -> Iterator[sqlite3.Connection]:
        """Open a dedicated per-operation connection and execute a short atomic transaction."""
        begin_sql = "BEGIN IMMEDIATE" if immediate else "BEGIN"
        with closing(self._open_connection()) as conn:
            conn.execute(begin_sql)
            try:
                yield conn
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
            else:
                if conn.in_transaction:
                    conn.execute("COMMIT")

    @contextmanager
    def read_connection(self) -> Iterator[sqlite3.Connection]:
        """Open a dedicated per-operation read connection."""
        with closing(self._open_connection()) as conn:
            yield conn

    def initialize(self) -> None:
        """Create parent directories, verify schema version, back up if migrating existing data, and enable WAL."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        existed_before = self.db_path.exists() and self.db_path.stat().st_size > 0

        with closing(self._open_connection()) as conn:
            version = int(conn.execute("PRAGMA user_version;").fetchone()[0])
            if version > SCHEMA_VERSION:
                raise DatabaseVersionError(
                    f"Versi skema database ({version}) lebih baru dari versi aplikasi ({SCHEMA_VERSION})."
                )

            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")

            if version < SCHEMA_VERSION:
                has_existing_tables = False
                if existed_before:
                    row = conn.execute(
                        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
                    ).fetchone()
                    has_existing_tables = row is not None
                if has_existing_tables:
                    self._create_pre_migration_backup(conn, version)

                conn.execute("BEGIN IMMEDIATE")
                try:
                    for statement in SCHEMA_V1_STATEMENTS:
                        conn.execute(statement)
                    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
                    conn.execute("COMMIT")
                except Exception:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    raise

    def _create_pre_migration_backup(self, source_conn: sqlite3.Connection, from_version: int) -> Path:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_path = self.backup_dir / f"{self.db_path.stem}.v{from_version}.{stamp}.backup.sqlite3"
        try:
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(backup_path)) as backup_conn:
                source_conn.backup(backup_conn)
        except Exception as exc:
            raise DatabaseBackupError("Gagal membuat backup konsisten sebelum migrasi skema.") from exc
        return backup_path

    def recover_interrupted_turns(self) -> int:
        """Mark any leftover pending turns from an earlier process as failed/interrupted."""
        now = utc_now_iso()
        with self.transaction(immediate=True) as conn:
            rows = conn.execute(
                "SELECT DISTINCT conversation_id FROM turns WHERE state = 'pending'"
            ).fetchall()
            if not rows:
                return 0
            cursor = conn.execute(
                """
                UPDATE turns
                SET state = 'failed',
                    error_code = 'interrupted',
                    error_message = 'Proses sebelumnya terhenti sebelum jawaban selesai.',
                    finished_at = ?
                WHERE state = 'pending'
                """,
                (now,),
            )
            for row in rows:
                conn.execute(
                    "UPDATE conversations SET updated_at = ? WHERE id = ?",
                    (now, row["conversation_id"]),
                )
            return int(cursor.rowcount)

    def create_conversation(self, creation_request_id: str) -> tuple[ConversationRecord, bool]:
        """Idempotently create a conversation; returns (record, created_new)."""
        now = utc_now_iso()
        conversation_id = str(uuid.uuid4())
        try:
            with self.transaction(immediate=True) as conn:
                existing = conn.execute(
                    """
                    SELECT id, creation_request_id, title, created_at, updated_at
                    FROM conversations
                    WHERE creation_request_id = ?
                    """,
                    (creation_request_id,),
                ).fetchone()
                if existing is not None:
                    return self._to_conversation(existing), False

                conn.execute(
                    """
                    INSERT INTO conversations (id, creation_request_id, title, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (conversation_id, creation_request_id, DEFAULT_CONVERSATION_TITLE, now, now),
                )
                return (
                    ConversationRecord(
                        id=conversation_id,
                        creation_request_id=creation_request_id,
                        title=DEFAULT_CONVERSATION_TITLE,
                        created_at=now,
                        updated_at=now,
                    ),
                    True,
                )
        except sqlite3.IntegrityError:
            with self.read_connection() as conn:
                existing = conn.execute(
                    """
                    SELECT id, creation_request_id, title, created_at, updated_at
                    FROM conversations
                    WHERE creation_request_id = ?
                    """,
                    (creation_request_id,),
                ).fetchone()
                if existing is not None:
                    return self._to_conversation(existing), False
            raise

    def list_conversations(
        self,
        limit: int = 30,
        cursor: str | None = None,
    ) -> tuple[list[ConversationRecord], str | None]:
        """List conversations ordered by updated_at DESC, id DESC with opaque cursor pagination."""
        cursor_pair = decode_cursor(cursor) if cursor is not None else None
        fetch_limit = limit + 1
        with self.read_connection() as conn:
            if cursor_pair is None:
                rows = conn.execute(
                    """
                    SELECT id, creation_request_id, title, created_at, updated_at
                    FROM conversations
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                    """,
                    (fetch_limit,),
                ).fetchall()
            else:
                cursor_updated_at, cursor_id = cursor_pair
                rows = conn.execute(
                    """
                    SELECT id, creation_request_id, title, created_at, updated_at
                    FROM conversations
                    WHERE (updated_at < ?) OR (updated_at = ? AND id < ?)
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                    """,
                    (cursor_updated_at, cursor_updated_at, cursor_id, fetch_limit),
                ).fetchall()

        has_more = len(rows) > limit
        page_rows = rows[:limit]
        items = [self._to_conversation(row) for row in page_rows]
        next_cursor = (
            encode_cursor(items[-1].updated_at, items[-1].id) if has_more and items else None
        )
        return items, next_cursor

    def get_conversation_detail(
        self,
        conversation_id: str,
    ) -> tuple[ConversationRecord, list[MessageRecord], TurnRecord | None]:
        """Load conversation metadata, ordered messages, and active pending turn if any."""
        with self.read_connection() as conn:
            conv_row = conn.execute(
                """
                SELECT id, creation_request_id, title, created_at, updated_at
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,),
            ).fetchone()
            if conv_row is None:
                raise ConversationNotFoundError("Percakapan tidak ditemukan.")

            message_rows = conn.execute(
                """
                SELECT
                    m.id,
                    m.conversation_id,
                    m.turn_id,
                    m.sequence,
                    m.role,
                    m.content,
                    m.answer_json,
                    m.answer_schema_version,
                    m.created_at,
                    t.state AS turn_state,
                    t.error_code AS turn_error_code
                FROM messages m
                JOIN turns t ON t.id = m.turn_id AND t.conversation_id = m.conversation_id
                WHERE m.conversation_id = ?
                ORDER BY m.sequence ASC
                """,
                (conversation_id,),
            ).fetchall()

            active_turn_row = conn.execute(
                """
                SELECT
                    t.id,
                    t.conversation_id,
                    t.client_request_id,
                    t.state,
                    t.mode,
                    t.error_code,
                    t.error_message,
                    t.created_at,
                    t.started_at,
                    t.finished_at,
                    (SELECT m.id FROM messages m WHERE m.turn_id = t.id AND m.role = 'user') AS user_message_id,
                    (SELECT m.id FROM messages m WHERE m.turn_id = t.id AND m.role = 'assistant') AS assistant_message_id,
                    (SELECT m.answer_json FROM messages m WHERE m.turn_id = t.id AND m.role = 'assistant') AS answer_json,
                    (SELECT m.answer_schema_version FROM messages m WHERE m.turn_id = t.id AND m.role = 'assistant') AS answer_schema_version
                FROM turns t
                WHERE t.conversation_id = ? AND t.state = 'pending'
                ORDER BY t.created_at DESC
                LIMIT 1
                """,
                (conversation_id,),
            ).fetchone()

        conversation = self._to_conversation(conv_row)
        messages = [
            MessageRecord(
                id=row["id"],
                conversation_id=row["conversation_id"],
                turn_id=row["turn_id"],
                sequence=int(row["sequence"]),
                role=row["role"],
                content=row["content"],
                answer=_safe_parse_answer(
                    row["answer_json"], row["answer_schema_version"], row["id"]
                )
                if row["role"] == "assistant"
                else None,
                created_at=row["created_at"],
                turn_state=row["turn_state"] if row["role"] == "user" else None,
                turn_error_code=row["turn_error_code"] if row["role"] == "user" else None,
            )
            for row in message_rows
        ]
        active_turn = self._to_turn(active_turn_row) if active_turn_row is not None else None
        return conversation, messages, active_turn

    def get_completed_history(
        self,
        conversation_id: str,
        exclude_turn_id: str | None = None,
    ) -> list[CompletedTurnPair]:
        """Load completed (user, assistant) pairs chronologically for one conversation."""
        with self.read_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    t.id AS turn_id,
                    t.input_content AS user_content,
                    m_asst.id AS assistant_message_id,
                    m_asst.answer_json AS answer_json,
                    m_asst.answer_schema_version AS answer_schema_version
                FROM turns t
                JOIN messages m_user
                    ON m_user.turn_id = t.id
                   AND m_user.conversation_id = t.conversation_id
                   AND m_user.role = 'user'
                LEFT JOIN messages m_asst
                    ON m_asst.turn_id = t.id
                   AND m_asst.conversation_id = t.conversation_id
                   AND m_asst.role = 'assistant'
                WHERE t.conversation_id = ?
                  AND t.state = 'completed'
                  AND (? IS NULL OR t.id != ?)
                ORDER BY m_user.sequence ASC
                """,
                (conversation_id, exclude_turn_id, exclude_turn_id),
            ).fetchall()

        pairs: list[CompletedTurnPair] = []
        for row in rows:
            answer = (
                _safe_parse_answer(
                    row["answer_json"],
                    row["answer_schema_version"],
                    row["assistant_message_id"] or row["turn_id"],
                )
                if row["assistant_message_id"] is not None
                else None
            )
            pairs.append(
                CompletedTurnPair(
                    turn_id=row["turn_id"],
                    user_content=str(row["user_content"]),
                    assistant_answer=answer,
                )
            )
        return pairs

    def delete_conversation(
        self,
        conversation_id: str,
        active_worker_conversation_id: str | None = None,
    ) -> None:
        """Atomically verify no pending/active turn and cascade-delete the conversation."""
        with self.transaction(immediate=True) as conn:
            conv_row = conn.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if conv_row is None:
                raise ConversationNotFoundError("Percakapan tidak ditemukan.")

            pending_row = conn.execute(
                "SELECT id FROM turns WHERE conversation_id = ? AND state = 'pending' LIMIT 1",
                (conversation_id,),
            ).fetchone()
            if pending_row is not None or active_worker_conversation_id == conversation_id:
                raise ConversationBusyError(
                    "Percakapan sedang diproses dan belum dapat dihapus."
                )

            conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))

    def has_pending_turn(self) -> bool:
        with self.read_connection() as conn:
            row = conn.execute("SELECT 1 FROM turns WHERE state = 'pending' LIMIT 1").fetchone()
            return row is not None

    def find_turn_by_client_request_id(
        self,
        client_request_id: str,
    ) -> tuple[TurnRecord, str] | None:
        """Return (TurnRecord, input_content) for replay/conflict inspection, or None."""
        with self.read_connection() as conn:
            row = self._select_turn_row(conn, "t.client_request_id = ?", (client_request_id,))
        if row is None:
            return None
        return self._to_turn(row), str(row["input_content"])

    def get_turn(self, turn_id: str) -> TurnRecord:
        with self.read_connection() as conn:
            row = self._select_turn_row(conn, "t.id = ?", (turn_id,))
        if row is None:
            raise TurnNotFoundError("Turn tidak ditemukan.")
        return self._to_turn(row)

    def accept_turn(
        self,
        conversation_id: str,
        client_request_id: str,
        content: str,
        mode: str,
    ) -> tuple[TurnRecord, bool]:
        """Atomically handle replay/conflict or store a new pending turn + user message."""
        with self.transaction(immediate=True) as conn:
            existing = self._select_turn_row(conn, "t.client_request_id = ?", (client_request_id,))
            if existing is not None:
                if (
                    existing["conversation_id"] != conversation_id
                    or existing["input_content"] != content
                    or existing["mode"] != mode
                ):
                    raise RequestConflictError(
                        "Identitas permintaan sudah dipakai dengan isi atau mode berbeda."
                    )
                return self._to_turn(existing), False

            pending = conn.execute("SELECT id FROM turns WHERE state = 'pending' LIMIT 1").fetchone()
            if pending is not None:
                raise InferenceBusyError("Masih ada jawaban yang sedang diproses.")

            turn_id, _ = self.record_user_turn_in_tx(
                conn,
                conversation_id=conversation_id,
                client_request_id=client_request_id,
                content=content,
                mode=mode,
            )
            created_row = self._select_turn_row(conn, "t.id = ?", (turn_id,))
            assert created_row is not None
            return self._to_turn(created_row), True

    def mark_turn_started(self, turn_id: str) -> bool:
        now = utc_now_iso()
        with self.transaction(immediate=True) as conn:
            cursor = conn.execute(
                """
                UPDATE turns
                SET started_at = ?
                WHERE id = ? AND state = 'pending' AND started_at IS NULL
                """,
                (now, turn_id),
            )
            return cursor.rowcount > 0

    def complete_turn(
        self,
        turn_id: str,
        conversation_id: str,
        answer: dict[str, Any],
    ) -> bool:
        """Persist assistant message and mark turn completed only if still pending."""
        now = utc_now_iso()
        asst_msg_id = str(uuid.uuid4())
        encoded_answer = json.dumps(answer, ensure_ascii=False)
        with self.transaction(immediate=True) as conn:
            turn_row = conn.execute(
                "SELECT state FROM turns WHERE id = ? AND conversation_id = ?",
                (turn_id, conversation_id),
            ).fetchone()
            if turn_row is None or turn_row["state"] != "pending":
                return False

            seq_row = conn.execute(
                "SELECT COALESCE(MAX(sequence), 0) + 1 AS next_seq FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()
            next_seq = int(seq_row["next_seq"])

            conn.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, turn_id, sequence, role,
                    content, answer_json, answer_schema_version, created_at
                )
                VALUES (?, ?, ?, ?, 'assistant', NULL, ?, ?, ?)
                """,
                (asst_msg_id, conversation_id, turn_id, next_seq, encoded_answer, ANSWER_SCHEMA_VERSION, now),
            )
            conn.execute(
                """
                UPDATE turns
                SET state = 'completed', finished_at = ?
                WHERE id = ? AND state = 'pending'
                """,
                (now, turn_id),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            return True

    def fail_turn(
        self,
        turn_id: str,
        conversation_id: str,
        error_code: str,
        error_message: str,
    ) -> bool:
        """Transition a pending turn to failed without creating an assistant message."""
        now = utc_now_iso()
        with self.transaction(immediate=True) as conn:
            cursor = conn.execute(
                """
                UPDATE turns
                SET state = 'failed',
                    error_code = ?,
                    error_message = ?,
                    finished_at = ?
                WHERE id = ? AND conversation_id = ? AND state = 'pending'
                """,
                (error_code, error_message, now, turn_id, conversation_id),
            )
            if cursor.rowcount == 0:
                return False
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            return True

    @staticmethod
    def _select_turn_row(conn: sqlite3.Connection, where_clause: str, params: tuple[Any, ...]) -> sqlite3.Row | None:
        return conn.execute(
            f"""
            SELECT
                t.id,
                t.conversation_id,
                t.client_request_id,
                t.input_content,
                t.state,
                t.mode,
                t.error_code,
                t.error_message,
                t.created_at,
                t.started_at,
                t.finished_at,
                (SELECT m.id FROM messages m WHERE m.turn_id = t.id AND m.role = 'user') AS user_message_id,
                (SELECT m.id FROM messages m WHERE m.turn_id = t.id AND m.role = 'assistant') AS assistant_message_id,
                (SELECT m.answer_json FROM messages m WHERE m.turn_id = t.id AND m.role = 'assistant') AS answer_json,
                (SELECT m.answer_schema_version FROM messages m WHERE m.turn_id = t.id AND m.role = 'assistant') AS answer_schema_version
            FROM turns t
            WHERE {where_clause}
            """,
            params,
        ).fetchone()

    def record_user_turn_in_tx(
        self,
        conn: sqlite3.Connection,
        conversation_id: str,
        client_request_id: str,
        content: str,
        mode: str,
    ) -> tuple[str, str]:
        """Insert a pending turn + user message and set initial conversation title if default."""
        conv_row = conn.execute(
            "SELECT id, title FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if conv_row is None:
            raise ConversationNotFoundError("Percakapan tidak ditemukan.")

        now = utc_now_iso()
        turn_id = str(uuid.uuid4())
        user_msg_id = str(uuid.uuid4())
        seq_row = conn.execute(
            "SELECT COALESCE(MAX(sequence), 0) + 1 AS next_seq FROM messages WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
        next_seq = int(seq_row["next_seq"])

        conn.execute(
            """
            INSERT INTO turns (
                id, conversation_id, client_request_id, input_content,
                mode, state, error_code, error_message, created_at
            )
            VALUES (?, ?, ?, ?, ?, 'pending', NULL, NULL, ?)
            """,
            (turn_id, conversation_id, client_request_id, content, mode, now),
        )
        conn.execute(
            """
            INSERT INTO messages (
                id, conversation_id, turn_id, sequence, role,
                content, answer_json, answer_schema_version, created_at
            )
            VALUES (?, ?, ?, ?, 'user', ?, NULL, NULL, ?)
            """,
            (user_msg_id, conversation_id, turn_id, next_seq, content, now),
        )
        new_title = (
            build_conversation_title(content)
            if conv_row["title"] == DEFAULT_CONVERSATION_TITLE and next_seq == 1
            else conv_row["title"]
        )
        conn.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (new_title, now, conversation_id),
        )
        return turn_id, user_msg_id

    @staticmethod
    def _to_conversation(row: sqlite3.Row) -> ConversationRecord:
        return ConversationRecord(
            id=row["id"],
            creation_request_id=row["creation_request_id"],
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _to_turn(row: sqlite3.Row) -> TurnRecord:
        error = None
        if row["error_code"] is not None:
            error = {
                "code": row["error_code"],
                "message": row["error_message"] or "Pemrosesan gagal.",
            }
        answer = (
            _safe_parse_answer(row["answer_json"], row["answer_schema_version"], row["assistant_message_id"] or row["id"])
            if row["assistant_message_id"] is not None
            else None
        )
        return TurnRecord(
            id=row["id"],
            conversation_id=row["conversation_id"],
            client_request_id=row["client_request_id"],
            state=row["state"],
            mode=row["mode"],
            user_message_id=row["user_message_id"],
            assistant_message_id=row["assistant_message_id"],
            answer=answer,
            error=error,
            created_at=row["created_at"],
            started_at=row["started_at"],
            finished_at=row["finished_at"],
        )
