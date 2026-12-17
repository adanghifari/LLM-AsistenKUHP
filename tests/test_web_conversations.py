import concurrent.futures
import json
import os
import sqlite3
import tempfile
import unittest
import uuid
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import PROJECT_ROOT, WebConfig, default_db_path
from kuhp_assistant.web.repository import (
    ANSWER_SCHEMA_VERSION,
    SCHEMA_VERSION,
    ConversationRepository,
    DatabaseBackupError,
    DatabaseVersionError,
    build_conversation_title,
)


BASE_URL = "http://127.0.0.1:8000"
MUTATION_HEADERS = {
    "Origin": BASE_URL,
    "Content-Type": "application/json",
}


class WebConversationsTests(unittest.TestCase):
    def _make_app(self, tmp_dir: Path, db_name: str = "chat.sqlite3"):
        return create_app(
            WebConfig(
                source_only=True,
                dist_dir=tmp_dir / "dist",
                db_path=tmp_dir / db_name,
            )
        )

    def test_default_db_path_resolves_relative_to_project_root(self):
        old = os.environ.get("KUHP_CHAT_DB")
        try:
            os.environ["KUHP_CHAT_DB"] = "var/custom_test.sqlite3"
            self.assertEqual(default_db_path(), (PROJECT_ROOT / "var" / "custom_test.sqlite3").resolve())
        finally:
            if old is None:
                os.environ.pop("KUHP_CHAT_DB", None)
            else:
                os.environ["KUHP_CHAT_DB"] = old

    def test_schema_version_wal_foreign_keys_and_indexes_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "schema.sqlite3"
            repo = ConversationRepository(db_path)
            repo.initialize()

            with closing(sqlite3.connect(db_path)) as conn:
                version = conn.execute("PRAGMA user_version;").fetchone()[0]
                journal = conn.execute("PRAGMA journal_mode;").fetchone()[0]
                indexes = {
                    row[0]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'index' AND name LIKE 'idx_%'"
                    ).fetchall()
                }
            self.assertEqual(version, SCHEMA_VERSION)
            self.assertEqual(journal.lower(), "wal")
            self.assertTrue(
                {
                    "idx_conversations_updated_at_id",
                    "idx_messages_conversation_sequence",
                    "idx_turns_state",
                }.issubset(indexes)
            )

    def test_idempotent_conversation_creation_and_unknown_field_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self._make_app(Path(tmp))
            req_id = str(uuid.uuid4())
            with TestClient(app, base_url=BASE_URL) as client:
                first = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": req_id},
                )
                self.assertEqual(first.status_code, 201)
                data = first.json()
                self.assertEqual(data["title"], "Chat baru")
                self.assertTrue(data["created_at"].endswith("Z"))

                replay = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": req_id},
                )
                self.assertEqual(replay.status_code, 200)
                self.assertEqual(replay.json(), data)

                unknown_field = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4()), "extra": "nope"},
                )
                self.assertEqual(unknown_field.status_code, 422)
                self.assertEqual(unknown_field.json()["error"]["code"], "invalid_request")

    def test_persistence_across_reopening_database_and_startup_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "persist.sqlite3"
            app1 = self._make_app(tmp_dir, "persist.sqlite3")
            with TestClient(app1, base_url=BASE_URL) as client1:
                created = client1.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()
                conv_id = created["id"]

                repo = ConversationRepository(db_path)
                with repo.transaction(immediate=True) as conn:
                    turn1_id, user_msg1_id = repo.record_user_turn_in_tx(
                        conn,
                        conv_id,
                        str(uuid.uuid4()),
                        "  Apa   isi\nPasal 492?  ",
                        "source_only",
                    )
                    asst_msg_id = str(uuid.uuid4())
                    answer_payload = {
                        "status": "source_only",
                        "summary": "Kandidat ditemukan.",
                        "reason": "",
                        "missing_facts": [],
                        "sources": [],
                        "snapshot_date": "2026-12-15",
                        "model_mode": "source_only",
                        "model_revision": None,
                        "adapter_id": None,
                        "prompt_version": "chat-v1",
                        "corpus_chunks_sha256": "abc",
                        "context_truncated": False,
                        "clarification_origin": None,
                    }
                    conn.execute(
                        """
                        INSERT INTO messages (
                            id, conversation_id, turn_id, sequence, role,
                            content, answer_json, answer_schema_version, created_at
                        )
                        VALUES (?, ?, ?, 2, 'assistant', NULL, ?, ?, '2026-12-16T10:00:00.000000Z')
                        """,
                        (
                            asst_msg_id,
                            conv_id,
                            turn1_id,
                            json.dumps(answer_payload),
                            ANSWER_SCHEMA_VERSION,
                        ),
                    )
                    conn.execute(
                        "UPDATE turns SET state = 'completed', finished_at = '2026-12-16T10:00:00.000000Z' WHERE id = ?",
                        (turn1_id,),
                    )
                    # Add a second turn left pending to verify startup recovery on reopen.
                    repo.record_user_turn_in_tx(
                        conn,
                        conv_id,
                        str(uuid.uuid4()),
                        "Pertanyaan lanjutan yang terhenti saat restart.",
                        "source_only",
                    )

            # Reopen in a fresh app instance pointing to the same DB file.
            app2 = self._make_app(tmp_dir, "persist.sqlite3")
            with TestClient(app2, base_url=BASE_URL) as client2:
                listed = client2.get("/api/v1/conversations").json()
                self.assertEqual(len(listed["items"]), 1)
                self.assertEqual(listed["items"][0]["id"], conv_id)
                self.assertEqual(listed["items"][0]["title"], "Apa isi Pasal 492?")

                detail_resp = client2.get(f"/api/v1/conversations/{conv_id}")
                self.assertEqual(detail_resp.status_code, 200)
                detail = detail_resp.json()
                self.assertIsNone(detail["active_turn"])
                self.assertEqual([m["sequence"] for m in detail["messages"]], [1, 2, 3])
                self.assertEqual(detail["messages"][0]["id"], user_msg1_id)
                self.assertEqual(detail["messages"][0]["turn_state"], "completed")
                self.assertIsNone(detail["messages"][0]["turn_error_code"])
                self.assertEqual(detail["messages"][1]["answer"]["summary"], "Kandidat ditemukan.")
                self.assertEqual(detail["messages"][2]["turn_state"], "failed")
                self.assertEqual(detail["messages"][2]["turn_error_code"], "interrupted")

    def test_pagination_cursor_ordering_and_corrupted_cursor_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "page.sqlite3"
            app = self._make_app(tmp_dir, "page.sqlite3")
            with TestClient(app, base_url=BASE_URL) as client:
                ids = []
                for _ in range(3):
                    resp = client.post(
                        "/api/v1/conversations",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": str(uuid.uuid4())},
                    )
                    ids.append(resp.json()["id"])

                # Set explicit timestamps including a tie on updated_at to verify deterministic tie-break.
                repo = ConversationRepository(db_path)
                with repo.transaction(immediate=True) as conn:
                    conn.execute(
                        "UPDATE conversations SET updated_at = '2026-12-16T10:00:01.000000Z' WHERE id = ?",
                        (ids[0],),
                    )
                    conn.execute(
                        "UPDATE conversations SET updated_at = '2026-12-16T10:00:01.000000Z' WHERE id = ?",
                        (ids[1],),
                    )
                    conn.execute(
                        "UPDATE conversations SET updated_at = '2026-12-16T10:00:05.000000Z' WHERE id = ?",
                        (ids[2],),
                    )

                expected_order = [ids[2]] + sorted([ids[0], ids[1]], reverse=True)

                page1 = client.get("/api/v1/conversations?limit=2")
                self.assertEqual(page1.status_code, 200)
                p1 = page1.json()
                self.assertEqual([item["id"] for item in p1["items"]], expected_order[:2])
                self.assertIsNotNone(p1["next_cursor"])

                page2 = client.get(f"/api/v1/conversations?limit=2&cursor={p1['next_cursor']}")
                self.assertEqual(page2.status_code, 200)
                p2 = page2.json()
                self.assertEqual([item["id"] for item in p2["items"]], expected_order[2:])
                self.assertIsNone(p2["next_cursor"])

                for bad_cursor in ("not-base64!!!", "e30=", "Zm9v", p1["next_cursor"][:-2] + "AA"):
                    bad_resp = client.get(f"/api/v1/conversations?cursor={bad_cursor}")
                    self.assertEqual(bad_resp.status_code, 422, bad_cursor)
                    self.assertEqual(bad_resp.json()["error"]["code"], "invalid_cursor")

                bad_limit = client.get("/api/v1/conversations?limit=101")
                self.assertEqual(bad_limit.status_code, 422)
                self.assertEqual(bad_limit.json()["error"]["code"], "invalid_request")

    def test_delete_cascade_other_conversations_intact_and_busy_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "delete.sqlite3"
            app = self._make_app(tmp_dir, "delete.sqlite3")
            with TestClient(app, base_url=BASE_URL) as client:
                c1 = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]
                c2 = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]

                repo = ConversationRepository(db_path)
                with repo.transaction(immediate=True) as conn:
                    t1, _ = repo.record_user_turn_in_tx(conn, c1, str(uuid.uuid4()), "Pesan c1", "source_only")
                    conn.execute("UPDATE turns SET state = 'completed' WHERE id = ?", (t1,))
                    repo.record_user_turn_in_tx(conn, c2, str(uuid.uuid4()), "Pesan c2 pending", "source_only")

                # Deleting c2 while pending turn exists must be rejected with 409 conversation_busy.
                busy_delete = client.delete(f"/api/v1/conversations/{c2}", headers=MUTATION_HEADERS)
                self.assertEqual(busy_delete.status_code, 409)
                self.assertEqual(busy_delete.json()["error"]["code"], "conversation_busy")

                # Non-empty body on DELETE must be rejected cleanly.
                non_empty_delete = client.request(
                    "DELETE",
                    f"/api/v1/conversations/{c1}",
                    headers=MUTATION_HEADERS,
                    content=b"{}",
                )
                self.assertEqual(non_empty_delete.status_code, 422)

                # Deleting c1 succeeds (204) and cascades to turns/messages while c2 stays intact.
                ok_delete = client.delete(f"/api/v1/conversations/{c1}", headers=MUTATION_HEADERS)
                self.assertEqual(ok_delete.status_code, 204)
                self.assertEqual(ok_delete.headers.get("cache-control"), "no-store")

                not_found_after = client.get(f"/api/v1/conversations/{c1}")
                self.assertEqual(not_found_after.status_code, 404)
                self.assertEqual(not_found_after.json()["error"]["code"], "not_found")

                delete_again = client.delete(f"/api/v1/conversations/{c1}", headers=MUTATION_HEADERS)
                self.assertEqual(delete_again.status_code, 404)

                with closing(sqlite3.connect(db_path)) as conn:
                    c1_turns = conn.execute("SELECT COUNT(*) FROM turns WHERE conversation_id = ?", (c1,)).fetchone()[0]
                    c1_msgs = conn.execute("SELECT COUNT(*) FROM messages WHERE conversation_id = ?", (c1,)).fetchone()[0]
                    c2_msgs = conn.execute("SELECT COUNT(*) FROM messages WHERE conversation_id = ?", (c2,)).fetchone()[0]
                self.assertEqual(c1_turns, 0)
                self.assertEqual(c1_msgs, 0)
                self.assertEqual(c2_msgs, 1)

    def test_title_normalization_and_unicode_code_point_truncation(self):
        self.assertEqual(build_conversation_title("  \n  Pasal\t\t492   KUHP  "), "Pasal 492 KUHP")
        self.assertEqual(build_conversation_title("   "), "Chat baru")
        exact_60 = "a" * 60
        self.assertEqual(build_conversation_title(exact_60), exact_60)
        emoji_61 = "⚖" * 58 + "😀" * 3  # 61 code points (astral emojis must stay intact)
        title = build_conversation_title(emoji_61)
        self.assertEqual(len(title), 60)
        self.assertTrue(title.endswith("…"))
        self.assertEqual(title, ("⚖" * 58 + "😀") + "…")

        # Only the first user message sets the title; subsequent messages keep it.
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "title.sqlite3"
            repo = ConversationRepository(db_path)
            repo.initialize()
            conv, _ = repo.create_conversation(str(uuid.uuid4()))
            with repo.transaction(immediate=True) as conn:
                repo.record_user_turn_in_tx(conn, conv.id, str(uuid.uuid4()), "  Judul\nPertama  ", "source_only")
            with repo.transaction(immediate=True) as conn:
                repo.record_user_turn_in_tx(conn, conv.id, str(uuid.uuid4()), "Pesan Kedua", "source_only")
            loaded, messages, _ = repo.get_conversation_detail(conv.id)
            self.assertEqual(loaded.title, "Judul Pertama")
            self.assertEqual(len(messages), 2)

    def test_transaction_rollback_leaves_no_partial_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "rollback.sqlite3"
            repo = ConversationRepository(db_path)
            repo.initialize()
            conv, _ = repo.create_conversation(str(uuid.uuid4()))

            with self.assertRaises(RuntimeError):
                with repo.transaction(immediate=True) as conn:
                    repo.record_user_turn_in_tx(conn, conv.id, str(uuid.uuid4()), "Harus rollback", "source_only")
                    raise RuntimeError("Simulated persistence failure")

            loaded, messages, active_turn = repo.get_conversation_detail(conv.id)
            self.assertEqual(loaded.title, "Chat baru")
            self.assertEqual(messages, [])
            self.assertIsNone(active_turn)

    def test_corrupted_answer_payload_does_not_crash_or_delete_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "corrupt.sqlite3"
            app = self._make_app(tmp_dir, "corrupt.sqlite3")
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]

                repo = ConversationRepository(db_path)
                with repo.transaction(immediate=True) as conn:
                    turn_id, _ = repo.record_user_turn_in_tx(conn, conv_id, str(uuid.uuid4()), "Pertanyaan", "base")
                    conn.execute(
                        """
                        INSERT INTO messages (
                            id, conversation_id, turn_id, sequence, role,
                            content, answer_json, answer_schema_version, created_at
                        )
                        VALUES (?, ?, ?, 2, 'assistant', NULL, '{bad-json', 1, '2026-12-16T10:00:00.000000Z')
                        """,
                        (str(uuid.uuid4()), conv_id, turn_id),
                    )
                    conn.execute("UPDATE turns SET state = 'completed' WHERE id = ?", (turn_id,))

                detail = client.get(f"/api/v1/conversations/{conv_id}")
                self.assertEqual(detail.status_code, 200)
                msgs = detail.json()["messages"]
                self.assertEqual(len(msgs), 2)
                self.assertEqual(msgs[1]["role"], "assistant")
                self.assertIsNone(msgs[1]["answer"])

    def test_newer_schema_version_is_rejected_without_deleting_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "future.sqlite3"
            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute("CREATE TABLE legacy_notes (note TEXT NOT NULL)")
                conn.execute("INSERT INTO legacy_notes (note) VALUES ('keep-me')")
                conn.execute("PRAGMA user_version = 99;")
                conn.commit()

            repo = ConversationRepository(db_path)
            with self.assertRaises(DatabaseVersionError):
                repo.initialize()

            # Verify API startup stays alive, reports database=error, and rejects chat operations with 503.
            app = self._make_app(tmp_dir, "future.sqlite3")
            with TestClient(app, base_url=BASE_URL) as client:
                health = client.get("/api/v1/health")
                self.assertEqual(health.status_code, 200)
                self.assertFalse(health.json()["ready"])
                self.assertEqual(health.json()["components"]["database"], "error")

                list_resp = client.get("/api/v1/conversations")
                self.assertEqual(list_resp.status_code, 503)
                self.assertEqual(list_resp.json()["error"]["code"], "service_not_ready")

            with closing(sqlite3.connect(db_path)) as conn:
                row = conn.execute("SELECT note FROM legacy_notes").fetchone()
                version = conn.execute("PRAGMA user_version;").fetchone()[0]
            self.assertEqual(row[0], "keep-me")
            self.assertEqual(version, 99)

    def test_pre_migration_backup_and_abort_on_backup_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "v0.sqlite3"
            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute("CREATE TABLE prior_data (id INTEGER PRIMARY KEY)")
                conn.execute("INSERT INTO prior_data (id) VALUES (42)")
                conn.commit()

            # Force backup failure by pointing backup_dir to an existing file path.
            blocker_file = tmp_dir / "not_a_dir"
            blocker_file.write_text("x", encoding="utf-8")
            failing_repo = ConversationRepository(db_path, backup_dir=blocker_file)
            with self.assertRaises(DatabaseBackupError):
                failing_repo.initialize()

            with closing(sqlite3.connect(db_path)) as conn:
                self.assertEqual(conn.execute("PRAGMA user_version;").fetchone()[0], 0)

            # Successful backup and migration to v1.
            backup_dir = tmp_dir / "backups"
            ok_repo = ConversationRepository(db_path, backup_dir=backup_dir)
            ok_repo.initialize()
            backups = list(backup_dir.glob("*.backup.sqlite3"))
            self.assertEqual(len(backups), 1)
            with closing(sqlite3.connect(db_path)) as conn:
                self.assertEqual(conn.execute("PRAGMA user_version;").fetchone()[0], SCHEMA_VERSION)

    def test_concurrent_thread_operations_use_isolated_connections(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "threads.sqlite3"
            repo = ConversationRepository(db_path)
            repo.initialize()

            def create_one(_index: int) -> str:
                record, created = repo.create_conversation(str(uuid.uuid4()))
                self.assertTrue(created)
                return record.id

            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                created_ids = list(pool.map(create_one, range(12)))

            items, next_cursor = repo.list_conversations(limit=30)
            self.assertIsNone(next_cursor)
            self.assertEqual({item.id for item in items}, set(created_ids))


if __name__ == "__main__":
    unittest.main()
