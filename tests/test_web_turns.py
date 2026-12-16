import concurrent.futures
import sqlite3
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import WebConfig
from kuhp_assistant.web.worker import TurnExecutionError, TurnTask


BASE_URL = "http://127.0.0.1:8000"
MUTATION_HEADERS = {
    "Origin": BASE_URL,
    "Content-Type": "application/json",
}


def fake_answer(status: str = "supported", mode: str = "source_only") -> dict:
    return {
        "status": status,
        "summary": "Ringkasan uji sintetis.",
        "reason": "",
        "missing_facts": [],
        "sources": [],
        "snapshot_date": "2026-12-15",
        "model_mode": mode,
        "model_revision": None,
        "adapter_id": None,
        "prompt_version": "chat-v1",
        "corpus_chunks_sha256": "synthetic-sha256",
        "context_truncated": False,
        "clarification_origin": None,
    }


def wait_until(predicate, timeout: float = 5.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(interval)
    raise AssertionError("Condition was not met within timeout")


class WebTurnsWorkerTests(unittest.TestCase):
    def _create_conversation(self, client: TestClient) -> str:
        resp = client.post(
            "/api/v1/conversations",
            headers=MUTATION_HEADERS,
            json={"client_request_id": str(uuid.uuid4())},
        )
        self.assertEqual(resp.status_code, 201)
        return resp.json()["id"]

    def test_real_app_without_injected_processor_rejects_turns_and_stores_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "real.sqlite3",
                )
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = self._create_conversation(client)
                health = client.get("/api/v1/health").json()
                self.assertFalse(health["ready"])
                self.assertEqual(health["available_modes"], [])

                resp = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Apa isi Pasal 492?",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(resp.status_code, 503)
                self.assertEqual(resp.json()["error"]["code"], "service_not_ready")

                detail = client.get(f"/api/v1/conversations/{conv_id}").json()
                self.assertEqual(detail["messages"], [])
                self.assertIsNone(detail["active_turn"])

    def test_unavailable_mode_and_content_validation_store_no_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "mode.sqlite3",
                ),
                turn_processor=lambda task, _cancel, _dl: fake_answer(mode=task.mode),
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = self._create_conversation(client)

                wrong_mode = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Apa isi Pasal 492?",
                        "mode": "base",
                    },
                )
                self.assertEqual(wrong_mode.status_code, 503)
                self.assertEqual(wrong_mode.json()["error"]["code"], "mode_unavailable")

                blank = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "   \n\t  ",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(blank.status_code, 422)
                self.assertEqual(blank.json()["error"]["code"], "invalid_request")

                too_long = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "😀" * 1001,
                        "mode": "source_only",
                    },
                )
                self.assertEqual(too_long.status_code, 422)
                self.assertEqual(too_long.json()["error"]["code"], "invalid_request")

                detail = client.get(f"/api/v1/conversations/{conv_id}").json()
                self.assertEqual(detail["messages"], [])

                # Exactly 1000 Unicode code points (astral emojis) is accepted.
                exact_1000 = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "  " + ("😀" * 1000) + "  ",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(exact_1000.status_code, 202)
                turn_id = exact_1000.json()["id"]
                wait_until(lambda: client.get(f"/api/v1/turns/{turn_id}").json()["state"] == "completed")

    def test_non_blocking_worker_active_turn_health_and_replay_conflict(self):
        worker_entered = threading.Event()
        release_worker = threading.Event()

        def slow_processor(task: TurnTask, _cancel: threading.Event, _deadline: float) -> dict:
            worker_entered.set()
            release_worker.wait(timeout=5.0)
            return fake_answer(status="validation_failed", mode=task.mode)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "turns.sqlite3",
                ),
                turn_processor=slow_processor,
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = self._create_conversation(client)
                req_id = str(uuid.uuid4())
                accepted = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": req_id,
                        "content": "  Apa isi Pasal 492?  ",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(accepted.status_code, 202)
                turn = accepted.json()
                self.assertEqual(turn["state"], "pending")
                self.assertIsNotNone(turn["user_message_id"])
                self.assertIsNone(turn["assistant_message_id"])
                turn_id = turn["id"]

                self.assertTrue(worker_entered.wait(timeout=2.0))

                # Health remains responsive while worker is active and reports inference_busy=True.
                health = client.get("/api/v1/health")
                self.assertEqual(health.status_code, 200)
                self.assertTrue(health.json()["inference_busy"])

                # Conversation detail exposes active_turn and updated title while pending.
                detail_pending = client.get(f"/api/v1/conversations/{conv_id}").json()
                self.assertEqual(detail_pending["title"], "Apa isi Pasal 492?")
                self.assertIsNotNone(detail_pending["active_turn"])
                self.assertEqual(detail_pending["active_turn"]["id"], turn_id)
                self.assertEqual(detail_pending["messages"][0]["turn_state"], "pending")

                # Identical replay while pending returns 202 even though slot is busy.
                replay_pending = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": req_id,
                        "content": "Apa isi Pasal 492?",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(replay_pending.status_code, 202)
                self.assertEqual(replay_pending.json()["id"], turn_id)

                # Different payload with same client_request_id returns 409 request_conflict.
                conflict = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": req_id,
                        "content": "Pasal berbeda",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(conflict.status_code, 409)
                self.assertEqual(conflict.json()["error"]["code"], "request_conflict")

                # Release worker and verify completed terminal state (including validation_failed domain status).
                release_worker.set()
                done_turn = wait_until(
                    lambda: (
                        r := client.get(f"/api/v1/turns/{turn_id}").json()
                    ) if r_ready(client, turn_id) else None
                )
                self.assertEqual(done_turn["state"], "completed")
                self.assertIsNotNone(done_turn["assistant_message_id"])
                self.assertEqual(done_turn["answer"]["status"], "validation_failed")
                self.assertIsNotNone(done_turn["started_at"])
                self.assertIsNotNone(done_turn["finished_at"])

                # Identical replay after terminal state returns 200 OK.
                replay_done = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": req_id,
                        "content": "Apa isi Pasal 492?",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(replay_done.status_code, 200)
                self.assertEqual(replay_done.json()["id"], turn_id)

                detail_done = client.get(f"/api/v1/conversations/{conv_id}").json()
                self.assertIsNone(detail_done["active_turn"])
                self.assertEqual([m["role"] for m in detail_done["messages"]], ["user", "assistant"])
                self.assertFalse(client.get("/api/v1/health").json()["inference_busy"])

    def test_two_concurrent_requests_allow_only_one_and_reject_second_with_busy(self):
        worker_entered = threading.Event()
        release_worker = threading.Event()

        def blocking_processor(task: TurnTask, _cancel: threading.Event, _deadline: float) -> dict:
            worker_entered.set()
            release_worker.wait(timeout=5.0)
            return fake_answer(mode=task.mode)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "concurrent.sqlite3",
                ),
                turn_processor=blocking_processor,
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=BASE_URL) as client:
                c1 = self._create_conversation(client)
                c2 = self._create_conversation(client)
                barrier = threading.Barrier(2)

                def submit_one(conv_id: str, text: str) -> tuple[int, dict]:
                    barrier.wait(timeout=3.0)
                    resp = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": text,
                            "mode": "source_only",
                        },
                    )
                    return resp.status_code, resp.json()

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    fut1 = pool.submit(submit_one, c1, "Pertanyaan satu")
                    fut2 = pool.submit(submit_one, c2, "Pertanyaan dua")
                    results = [fut1.result(), fut2.result()]

                statuses = sorted(status for status, _ in results)
                self.assertEqual(statuses, [202, 409])
                for status, body in results:
                    if status == 409:
                        self.assertEqual(body["error"]["code"], "inference_busy")
                        rejected_conv = c1 if body else c2
                # Verify only the accepted conversation stored a message.
                accepted_conv = next(
                    conv for conv, (status, _) in zip((c1, c2), results) if status == 202
                )
                rejected_conv = c2 if accepted_conv == c1 else c1
                self.assertEqual(len(client.get(f"/api/v1/conversations/{accepted_conv}").json()["messages"]), 1)
                self.assertEqual(len(client.get(f"/api/v1/conversations/{rejected_conv}").json()["messages"]), 0)

                release_worker.set()
                wait_until(lambda: not client.get("/api/v1/health").json()["inference_busy"])

    def test_timeout_with_unfinished_worker_keeps_slot_busy_and_discards_late_result(self):
        worker_entered = threading.Event()
        release_native_worker = threading.Event()

        def stuck_native_processor(task: TurnTask, _cancel: threading.Event, _deadline: float) -> dict:
            worker_entered.set()
            # Intentionally ignore cancel_event to simulate a native C++/GPU call not stopping on deadline.
            release_native_worker.wait(timeout=5.0)
            return fake_answer(mode=task.mode)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "timeout.sqlite3",
                    turn_timeout_seconds=0.15,
                    shutdown_grace_seconds=2.0,
                ),
                turn_processor=stuck_native_processor,
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = self._create_conversation(client)
                accepted = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Pertanyaan lambat",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(accepted.status_code, 202)
                turn_id = accepted.json()["id"]
                self.assertTrue(worker_entered.wait(timeout=2.0))

                # Wait until watchdog marks the turn failed/timeout while native worker is still blocked.
                timed_out = wait_until(
                    lambda: (
                        t if (t := client.get(f"/api/v1/turns/{turn_id}").json())["state"] == "failed" else None
                    ),
                    timeout=3.0,
                )
                self.assertEqual(timed_out["error"]["code"], "timeout")
                self.assertIsNone(timed_out["answer"])

                # Slot MUST remain busy and delete MUST remain blocked until native worker stops.
                self.assertTrue(client.get("/api/v1/health").json()["inference_busy"])
                busy_submit = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Permintaan saat slot belum lepas",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(busy_submit.status_code, 409)
                self.assertEqual(busy_submit.json()["error"]["code"], "inference_busy")

                busy_delete = client.delete(f"/api/v1/conversations/{conv_id}", headers=MUTATION_HEADERS)
                self.assertEqual(busy_delete.status_code, 409)
                self.assertEqual(busy_delete.json()["error"]["code"], "conversation_busy")

                # Let native worker finish late; late answer must be discarded and slot released.
                release_native_worker.set()
                wait_until(lambda: not client.get("/api/v1/health").json()["inference_busy"], timeout=3.0)

                turn_after = client.get(f"/api/v1/turns/{turn_id}").json()
                self.assertEqual(turn_after["state"], "failed")
                self.assertEqual(turn_after["error"]["code"], "timeout")
                self.assertIsNone(turn_after["assistant_message_id"])

                detail = client.get(f"/api/v1/conversations/{conv_id}").json()
                self.assertEqual(len(detail["messages"]), 1)
                self.assertEqual(detail["messages"][0]["turn_state"], "failed")
                self.assertEqual(detail["messages"][0]["turn_error_code"], "timeout")

                # New turn works normally once slot is actually released.
                follow_up = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Pertanyaan setelah slot pulih",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(follow_up.status_code, 202)
                follow_id = follow_up.json()["id"]
                wait_until(lambda: client.get(f"/api/v1/turns/{follow_id}").json()["state"] == "completed")

    def test_restart_recovery_marks_active_pending_turn_as_interrupted(self):
        worker_entered = threading.Event()
        release_hung_worker = threading.Event()

        def hung_processor(task: TurnTask, _cancel: threading.Event, _deadline: float) -> dict:
            worker_entered.set()
            release_hung_worker.wait(timeout=5.0)
            return fake_answer(mode=task.mode)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "restart.sqlite3"
            app1 = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=db_path,
                    shutdown_grace_seconds=0.05,
                ),
                turn_processor=hung_processor,
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app1, base_url=BASE_URL) as client1:
                conv_id = self._create_conversation(client1)
                resp = client1.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Pertanyaan saat server dimatikan",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(resp.status_code, 202)
                turn_id = resp.json()["id"]
                self.assertTrue(worker_entered.wait(timeout=2.0))

            # Restart app2 BEFORE the hung worker from app1 finishes so app2's startup
            # recovery handles the leftover pending row in SQLite.
            try:
                app2 = create_app(
                    WebConfig(
                        source_only=True,
                        dist_dir=tmp_dir / "dist",
                        db_path=db_path,
                    ),
                    turn_processor=lambda task, _cancel, _dl: fake_answer(mode=task.mode),
                    retrieval_status="ready",
                    model_status="disabled",
                    available_modes=("source_only",),
                    snapshot_date="2026-12-15",
                )
                with TestClient(app2, base_url=BASE_URL) as client2:
                    recovered_turn = client2.get(f"/api/v1/turns/{turn_id}").json()
                    self.assertEqual(recovered_turn["state"], "failed")
                    self.assertEqual(recovered_turn["error"]["code"], "interrupted")

                    detail = client2.get(f"/api/v1/conversations/{conv_id}").json()
                    self.assertIsNone(detail["active_turn"])
                    self.assertEqual(detail["messages"][0]["turn_state"], "failed")
                    self.assertEqual(detail["messages"][0]["turn_error_code"], "interrupted")
            finally:
                release_hung_worker.set()
                thread = app1.state.worker._active_thread
                if thread is not None:
                    thread.join(timeout=2.0)

    def test_send_and_delete_race_protection(self):
        worker_entered = threading.Event()
        release_worker = threading.Event()

        def processor(task: TurnTask, _cancel: threading.Event, _deadline: float) -> dict:
            worker_entered.set()
            release_worker.wait(timeout=5.0)
            return fake_answer(mode=task.mode)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "race.sqlite3",
                ),
                turn_processor=processor,
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = self._create_conversation(client)
                barrier = threading.Barrier(2)

                def send_turn() -> int:
                    barrier.wait(timeout=3.0)
                    return client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Balapan kirim dan hapus",
                            "mode": "source_only",
                        },
                    ).status_code

                def delete_conv() -> int:
                    barrier.wait(timeout=3.0)
                    return client.delete(
                        f"/api/v1/conversations/{conv_id}",
                        headers=MUTATION_HEADERS,
                    ).status_code

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    fut_send = pool.submit(send_turn)
                    fut_del = pool.submit(delete_conv)
                    send_status, del_status = fut_send.result(), fut_del.result()
                release_worker.set()
                # Either delete won first (204, send got 404) or send won first (202, delete got 409).
                self.assertIn((send_status, del_status), {(202, 409), (404, 204)})

    def test_accept_rollback_and_worker_storage_failure_handling(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "storage_fail.sqlite3"
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=db_path,
                ),
                turn_processor=lambda task, _cancel, _dl: fake_answer(mode=task.mode),
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = self._create_conversation(client)
                repo = app.state.repository

                # 1. Acceptance DB failure must rollback cleanly and release worker slot.
                with patch.object(repo, "record_user_turn_in_tx", side_effect=sqlite3.OperationalError("simulated")):
                    fail_accept = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Gagal simpan awal",
                            "mode": "source_only",
                        },
                    )
                self.assertEqual(fail_accept.status_code, 500)
                self.assertFalse(client.get("/api/v1/health").json()["inference_busy"])
                self.assertEqual(client.get(f"/api/v1/conversations/{conv_id}").json()["messages"], [])

                # 2. Typed worker execution failure maps to Turn.error without fake assistant message.
                app.state.worker.processor = lambda *_args: (_ for _ in ()).throw(
                    TurnExecutionError("retrieval_failed", "Indeks retrieval tidak tersedia.")
                )
                turn_err_resp = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Pemicu error retrieval",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(turn_err_resp.status_code, 202)
                err_turn_id = turn_err_resp.json()["id"]
                err_turn = wait_until(
                    lambda: t if (t := client.get(f"/api/v1/turns/{err_turn_id}").json())["state"] == "failed" else None
                )
                self.assertEqual(err_turn["error"]["code"], "retrieval_failed")
                self.assertIsNone(err_turn["assistant_message_id"])

                # 3. Persistence failure during both complete_turn and fail_turn flips health DB to error
                #    and blocks new submissions while keeping /health responsive.
                app.state.worker.processor = lambda task, _cancel, _dl: fake_answer(mode=task.mode)
                with patch.object(repo, "complete_turn", side_effect=sqlite3.OperationalError("disk full")):
                    with patch.object(repo, "fail_turn", side_effect=sqlite3.OperationalError("disk full")):
                        resp = client.post(
                            f"/api/v1/conversations/{conv_id}/turns",
                            headers=MUTATION_HEADERS,
                            json={
                                "client_request_id": str(uuid.uuid4()),
                                "content": "Pemicu gagal finalisasi",
                                "mode": "source_only",
                            },
                        )
                        self.assertEqual(resp.status_code, 202)
                        wait_until(lambda: app.state.worker.is_storage_blocked)

                health_after = client.get("/api/v1/health")
                self.assertEqual(health_after.status_code, 200)
                self.assertFalse(health_after.json()["ready"])
                self.assertEqual(health_after.json()["components"]["database"], "error")

                blocked_submit = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Ditolak saat storage error",
                        "mode": "source_only",
                    },
                )
                self.assertEqual(blocked_submit.status_code, 503)
                self.assertEqual(blocked_submit.json()["error"]["code"], "service_not_ready")


def r_ready(client: TestClient, turn_id: str) -> bool:
    return client.get(f"/api/v1/turns/{turn_id}").json()["state"] in {"completed", "failed"}


if __name__ == "__main__":
    unittest.main()
