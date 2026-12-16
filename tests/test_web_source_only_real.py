import json
import os
import shutil
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from kuhp_assistant.hybrid_retrieval import HybridRetriever
from kuhp_assistant.rag_snapshot import index_dir, snapshot_dir
from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import PROJECT_ROOT, WebConfig


BASE_URL = "http://127.0.0.1:8000"
MUTATION_HEADERS = {
    "Origin": BASE_URL,
    "Content-Type": "application/json",
}
EMBED_DIR = PROJECT_ROOT / ".models" / "multilingual-e5-small"


def wait_until(predicate, timeout: float = 30.0, interval: float = 0.05):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(interval)
    raise AssertionError("Condition was not met within timeout")


@unittest.skipUnless(EMBED_DIR.is_dir(), "Local multilingual-e5-small weights not available")
class WebSourceOnlyRealIntegrationTests(unittest.TestCase):
    def test_real_snapshot_and_e5_source_only_lifecycle_persistence_and_missing_article(self):
        manifest = json.loads((snapshot_dir() / "manifest.json").read_text(encoding="utf-8"))
        expected_sha256 = manifest["output_sha256"]["chunks.jsonl"]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "real_source_only.sqlite3"
            app = create_app(
                WebConfig(
                    source_only=True,
                    auto_load_runtime=True,
                    dist_dir=tmp_dir / "dist",
                    db_path=db_path,
                )
            )
            sys.modules.pop("kuhp_assistant.model", None)
            init_calls = 0
            original_init = HybridRetriever.__init__

            def counting_init(self_ret, *args, **kwargs):
                nonlocal init_calls
                init_calls += 1
                return original_init(self_ret, *args, **kwargs)

            with patch.object(HybridRetriever, "__init__", counting_init):
                with TestClient(app, base_url=BASE_URL) as client:
                    # Wait for single-lifecycle loader to report ready.
                    health = wait_until(
                        lambda: h if (h := client.get("/api/v1/health").json())["ready"] else None
                    )
                    self.assertEqual(health["components"]["database"], "ready")
                    self.assertEqual(health["components"]["retrieval"], "ready")
                    self.assertEqual(health["components"]["model"], "disabled")
                    self.assertEqual(health["available_modes"], ["source_only"])
                    self.assertEqual(health["snapshot_date"], "2026-12-15")
                    self.assertEqual(init_calls, 1)
                    self.assertNotIn("kuhp_assistant.model", sys.modules)

                    conv_id = client.post(
                        "/api/v1/conversations",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": str(uuid.uuid4())},
                    ).json()["id"]

                    # 1. Explicit article query with real snapshot + HybridRetriever.
                    t1 = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Apa isi Pasal 492?",
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(t1.status_code, 202)
                    turn1_id = t1.json()["id"]
                    done1 = wait_until(
                        lambda: t if (t := client.get(f"/api/v1/turns/{turn1_id}").json())["state"] == "completed" else None
                    )
                    ans1 = done1["answer"]
                    self.assertEqual(ans1["status"], "source_only")
                    self.assertEqual(ans1["model_mode"], "source_only")
                    self.assertIsNone(ans1["model_revision"])
                    self.assertIsNone(ans1["adapter_id"])
                    self.assertEqual(ans1["snapshot_date"], "2026-12-15")
                    self.assertEqual(ans1["corpus_chunks_sha256"], expected_sha256)
                    self.assertGreaterEqual(len(ans1["sources"]), 1)
                    first_src = ans1["sources"][0]
                    self.assertEqual(first_src["article"], "492")
                    self.assertEqual(first_src["review_status"], "verified_source")
                    self.assertIn("official_urls", first_src)
                    self.assertIn("legal_status", first_src)
                    self.assertIn("locator_label", first_src)

                    # 2. Real semantic + BM25 query across snapshot.
                    t2 = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Apa aturan KUHP tentang pembunuhan?",
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(t2.status_code, 202)
                    turn2_id = t2.json()["id"]
                    done2 = wait_until(
                        lambda: t if (t := client.get(f"/api/v1/turns/{turn2_id}").json())["state"] == "completed" else None
                    )
                    self.assertEqual(done2["answer"]["status"], "source_only")
                    self.assertGreaterEqual(len(done2["answer"]["sources"]), 1)

                    # 3. Unavailable explicit article must return out_of_scope with empty sources.
                    t3 = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Apa isi Pasal 999?",
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(t3.status_code, 202)
                    turn3_id = t3.json()["id"]
                    done3 = wait_until(
                        lambda: t if (t := client.get(f"/api/v1/turns/{turn3_id}").json())["state"] == "completed" else None
                    )
                    self.assertEqual(done3["answer"]["status"], "out_of_scope")
                    self.assertEqual(done3["answer"]["sources"], [])

                    # 4. Verify full SourceDTO was persisted in SQLite conversation detail and retriever loaded only once.
                    detail = client.get(f"/api/v1/conversations/{conv_id}").json()
                    self.assertEqual(len(detail["messages"]), 6)
                    persisted_sources = detail["messages"][1]["answer"]["sources"]
                    self.assertEqual(persisted_sources[0]["id"], first_src["id"])
                    self.assertEqual(persisted_sources[0]["text"], first_src["text"])
                    self.assertEqual(init_calls, 1)

                    # 5. Requesting base mode in source-only runtime returns 503 mode_unavailable.
                    bad_mode = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Apa isi Pasal 492?",
                            "mode": "base",
                        },
                    )
                    self.assertEqual(bad_mode.status_code, 503)
                    self.assertEqual(bad_mode.json()["error"]["code"], "mode_unavailable")
                    self.assertNotIn("kuhp_assistant.model", sys.modules)

    def test_resource_failure_blocks_turns_and_recovers_when_restored(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = tmp_dir / "recovery.sqlite3"
            missing_index = tmp_dir / "missing_index"
            old_index_env = os.environ.get("KUHP_RAG_INDEX_DIR")

            try:
                os.environ["KUHP_RAG_INDEX_DIR"] = str(missing_index)
                app = create_app(
                    WebConfig(
                        source_only=True,
                        auto_load_runtime=True,
                        dist_dir=tmp_dir / "dist",
                        db_path=db_path,
                    )
                )
                with TestClient(app, base_url=BASE_URL) as client:
                    err_health = wait_until(
                        lambda: h
                        if (h := client.get("/api/v1/health").json())["components"]["retrieval"] == "error"
                        else None
                    )
                    self.assertFalse(err_health["ready"])
                    self.assertEqual(err_health["available_modes"], [])
                    self.assertEqual(err_health["components"]["database"], "ready")

                    conv_id = client.post(
                        "/api/v1/conversations",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": str(uuid.uuid4())},
                    ).json()["id"]

                    rejected = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Apa isi Pasal 492?",
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(rejected.status_code, 503)
                    self.assertEqual(rejected.json()["error"]["code"], "service_not_ready")

                    # Fix index path and reload runtime -> recovers cleanly to ready=True.
                    os.environ.pop("KUHP_RAG_INDEX_DIR", None)
                    app.state.conversation_service.reload_runtime()
                    ok_health = wait_until(
                        lambda: h if (h := client.get("/api/v1/health").json())["ready"] else None
                    )
                    self.assertEqual(ok_health["components"]["retrieval"], "ready")
                    self.assertEqual(ok_health["available_modes"], ["source_only"])

                    accepted = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": "Apa isi Pasal 492?",
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(accepted.status_code, 202)
                    tid = accepted.json()["id"]
                    done = wait_until(
                        lambda: t if (t := client.get(f"/api/v1/turns/{tid}").json())["state"] == "completed" else None
                    )
                    self.assertEqual(done["answer"]["status"], "source_only")
                    self.assertEqual(done["answer"]["sources"][0]["article"], "492")
            finally:
                if old_index_env is None:
                    os.environ.pop("KUHP_RAG_INDEX_DIR", None)
                else:
                    os.environ["KUHP_RAG_INDEX_DIR"] = old_index_env

    def test_tampered_index_hash_is_rejected_without_rebuilding(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            bad_index = tmp_dir / "bad_index"
            bad_index.mkdir()
            shutil.copy2(index_dir() / "manifest.json", bad_index / "manifest.json")
            # Write mismatched vectors.npy content; loader must reject hash mismatch.
            (bad_index / "vectors.npy").write_bytes(b"corrupted-vectors")

            old_index_env = os.environ.get("KUHP_RAG_INDEX_DIR")
            try:
                os.environ["KUHP_RAG_INDEX_DIR"] = str(bad_index)
                app = create_app(
                    WebConfig(
                        source_only=True,
                        auto_load_runtime=True,
                        dist_dir=tmp_dir / "dist",
                        db_path=tmp_dir / "tampered.sqlite3",
                    )
                )
                with TestClient(app, base_url=BASE_URL) as client:
                    health = wait_until(
                        lambda: h
                        if (h := client.get("/api/v1/health").json())["components"]["retrieval"] == "error"
                        else None
                    )
                    self.assertFalse(health["ready"])
                    self.assertEqual(health["available_modes"], [])
            finally:
                if old_index_env is None:
                    os.environ.pop("KUHP_RAG_INDEX_DIR", None)
                else:
                    os.environ["KUHP_RAG_INDEX_DIR"] = old_index_env

    def test_missing_adapter_keeps_model_error_and_disables_finetuned_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=False,
                    auto_load_runtime=True,
                    model_path=PROJECT_ROOT / ".models" / "Qwen3-4B",
                    adapter_path=tmp_dir / "nonexistent-adapter",
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "missing_adapter.sqlite3",
                )
            )
            with TestClient(app, base_url=BASE_URL) as client:
                health = wait_until(
                    lambda: h
                    if (h := client.get("/api/v1/health").json())["components"]["retrieval"] == "ready"
                    and h["components"]["model"] == "error"
                    else None
                )
                self.assertTrue(health["ready"])
                self.assertEqual(health["available_modes"], ["source_only"])
                self.assertNotIn("finetuned", health["available_modes"])

                conv_id = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]
                rejected = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Apa isi Pasal 492?",
                        "mode": "finetuned",
                    },
                )
                self.assertEqual(rejected.status_code, 503)
                self.assertEqual(rejected.json()["error"]["code"], "mode_unavailable")


if __name__ == "__main__":
    unittest.main()
