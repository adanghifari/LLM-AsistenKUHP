import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
import uuid

from fastapi.testclient import TestClient

from kuhp_assistant.chat_engine import ChatEngine
from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import WebConfig
from kuhp_assistant.web.worker import TurnExecutionError
from test_chat_engine import FakeGenerator, FakeRetriever, make_corpus, make_evidence, whitespace_token_counter
from test_web_turns import fake_answer


class TurnProgressTests(unittest.TestCase):
    def make_engine(self, route=None, generate_fn=None):
        evidence = make_evidence()
        phases = []

        def default_generate(*_):
            self.assertEqual(phases[-1], "generating")
            return json.dumps(
                {
                    "status": "supported",
                    "summary": "Berikut informasi dalam sumber.",
                    "reason": "",
                    "missing_facts": [],
                    "evidence_ids": [evidence.id],
                }
            )

        generator = FakeGenerator(generate_fn or default_generate, route_fn=route)
        retriever = FakeRetriever(default=[evidence])
        engine = ChatEngine(
            make_corpus((evidence,)),
            retriever,
            generator,
            token_counter=whitespace_token_counter,
        )
        return engine, phases, retriever, evidence

    def test_legal_answer_emits_actual_pipeline_phases(self):
        engine, phases, _, _ = self.make_engine()
        answer = engine.answer_turn("Jelaskan Pasal 492", on_progress=phases.append)
        self.assertEqual(answer["status"], "supported")
        self.assertEqual(phases, ["understanding", "retrieving", "generating", "validating"])

    def test_repair_retry_emits_second_generating_and_validating_phases(self):
        calls = {"count": 0}
        evidence = make_evidence()

        def repair_generate(*_):
            calls["count"] += 1
            if calls["count"] == 1:
                return "not-json"
            return json.dumps(
                {
                    "status": "supported",
                    "summary": "Menurut Pasal 492 KUHP, penipuan diatur pada bukti ini.",
                    "reason": "",
                    "missing_facts": [],
                    "evidence_ids": [evidence.id],
                }
            )

        engine, phases, _, _ = self.make_engine(generate_fn=repair_generate)
        answer = engine.answer_turn("Jelaskan Pasal 492", on_progress=phases.append)
        self.assertEqual(answer["status"], "supported")
        self.assertEqual(
            phases,
            ["understanding", "retrieving", "generating", "validating", "generating", "validating"],
        )

    def test_social_answer_skips_search_and_answer_generation(self):
        engine, phases, retriever, _ = self.make_engine(
            route=lambda *_: {"intent": "small_talk", "summary": "Halo!", "retrieval_query": ""}
        )
        answer = engine.answer_turn("Halo", on_progress=phases.append)
        self.assertEqual(answer["status"], "small_talk")
        self.assertEqual(phases, ["understanding", "validating"])
        self.assertEqual(retriever.seen_queries, [])

    def test_source_only_never_reports_ai_generation(self):
        engine, phases, _, _ = self.make_engine()
        answer = engine.answer_turn("Jelaskan Pasal 492", mode="source_only", on_progress=phases.append)
        self.assertEqual(answer["status"], "source_only")
        self.assertEqual(phases, ["retrieving"])

    def test_progress_is_visible_via_poll_and_detail_then_cleared_on_terminal(self):
        for fail in (False, True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as temp:
                entered, release = threading.Event(), threading.Event()

                def processor(task, _cancel, _deadline):
                    task.on_progress("generating")
                    task.on_progress("synthetic private model text")
                    entered.set()
                    release.wait(3)
                    if fail:
                        raise TurnExecutionError("generation_failed", "Gangguan sintetis.")
                    return fake_answer(mode=task.mode)

                app = create_app(
                    WebConfig(db_path=Path(temp) / "test.sqlite3", source_only=True),
                    turn_processor=processor,
                    retrieval_status="ready",
                    model_status="disabled",
                    available_modes=("source_only",),
                    snapshot_date="2026-12-15",
                )
                headers = {"Origin": "http://127.0.0.1:8000", "Content-Type": "application/json"}
                with TestClient(app, base_url="http://127.0.0.1:8000") as client:
                    conv = client.post(
                        "/api/v1/conversations",
                        headers=headers,
                        json={"client_request_id": str(uuid.uuid4())},
                    ).json()["id"]
                    turn = client.post(
                        f"/api/v1/conversations/{conv}/turns",
                        headers=headers,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Pertanyaan sintetis",
                            "mode": "source_only",
                        },
                    ).json()["id"]
                    try:
                        self.assertTrue(entered.wait(2))
                        polled = client.get(f"/api/v1/turns/{turn}").json()
                        self.assertEqual(polled["progress_phase"], "generating")
                        self.assertIsNone(polled["answer"])
                        detail = client.get(f"/api/v1/conversations/{conv}").json()
                        self.assertEqual(detail["active_turn"]["progress_phase"], "generating")
                        self.assertIsNone(app.state.worker.get_progress("another-turn"))
                    finally:
                        release.set()
                    deadline = time.monotonic() + 3
                    while time.monotonic() < deadline:
                        terminal = client.get(f"/api/v1/turns/{turn}").json()
                        if terminal["state"] != "pending":
                            break
                        time.sleep(0.01)
                    self.assertEqual(terminal["state"], "failed" if fail else "completed")
                    self.assertIsNone(terminal["progress_phase"])


if __name__ == "__main__":
    unittest.main()
