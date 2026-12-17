import concurrent.futures
import json
import logging
import sqlite3
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from kuhp_assistant.chat_engine import serialize_source, validate_chat_model_output
from kuhp_assistant.rag_snapshot import Evidence, LegalEffect
from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import WebConfig
from kuhp_assistant.web.security import DEMO_CSP, MAX_MUTATION_BODY_BYTES
from kuhp_assistant.web.worker import TurnTask


CANONICAL_URL = "http://127.0.0.1:8000"
MUTATION_HEADERS = {
    "Origin": CANONICAL_URL,
    "Content-Type": "application/json",
}


class _ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(self.format(record))


def _make_demo_dist(root: Path) -> Path:
    dist = root / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text(
        '<!doctype html><html><head><title>Asisten KUHP</title></head><body><div id="root"></div></body></html>',
        encoding="utf-8",
    )
    (assets / "index-demo.js").write_text("console.log('demo');", encoding="utf-8")
    (dist / ".env").write_text("SECRET_ENV=SHOULD_NOT_LEAK", encoding="utf-8")
    return dist


def _fake_answer(summary: str = "Ringkasan aman.", status: str = "source_only") -> dict:
    return {
        "status": status,
        "summary": summary,
        "reason": "Mode sumber.",
        "missing_facts": [],
        "sources": [
            {
                "id": "src-492",
                "record_type": "statute_article",
                "law_id": "UU 1/2023",
                "article": "492",
                "citation_label": "Pasal 492 KUHP",
                "locator": {"pasal": "492"},
                "locator_label": "Pasal 492",
                "text": "<script>window.__xss=99</script>Setiap orang yang menipu.",
                "pdf_pages": [123],
                "official_urls": ["https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023"],
                "review_status": "verified",
                "legal_status": "berlaku",
                "related_legal_effects": [],
            }
        ],
        "snapshot_date": "2026-12-15",
        "model_mode": "source_only",
        "model_revision": None,
        "adapter_id": None,
        "prompt_version": "chat-v1",
        "corpus_chunks_sha256": "synthetic-sha256",
        "context_truncated": False,
        "clarification_origin": None,
    }


def _wait_until(predicate, timeout: float = 5.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        res = predicate()
        if res:
            return res
        time.sleep(interval)
    raise AssertionError("Condition timed out")


class WebSecurityAuditTests(unittest.TestCase):
    def test_host_origin_sec_fetch_and_dev_origin_rejected_in_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = _make_demo_dist(root)
            app = create_app(
                WebConfig(source_only=True, dev_mode=False, dist_dir=dist, db_path=root / "sec.sqlite3")
            )
            with TestClient(app, base_url=CANONICAL_URL) as client:
                # Spoofed Host header
                bad_host = client.get("/api/v1/health", headers={"Host": "evil.example:8000"})
                self.assertEqual(bad_host.status_code, 403)
                self.assertEqual(bad_host.json()["error"]["code"], "forbidden_host")

                # Missing Origin on mutating requests (POST, DELETE, PUT, PATCH)
                for method, path in (
                    ("POST", "/api/v1/conversations"),
                    ("DELETE", "/api/v1/conversations/some-id"),
                    ("PUT", "/api/v1/conversations/some-id"),
                    ("PATCH", "/api/v1/conversations/some-id"),
                ):
                    missing_origin = client.request(method, path, headers={"Content-Type": "application/json"}, json={})
                    self.assertEqual(missing_origin.status_code, 403, f"Expected 403 for missing Origin on {method}")
                    self.assertEqual(missing_origin.json()["error"]["code"], "forbidden_origin")

                # Origin: null, external origin, and dev origin (5173) rejected in demo mode
                for bad_origin in ("null", "https://attacker.example", "http://127.0.0.1:5173", "http://localhost:5173"):
                    res = client.post(
                        "/api/v1/conversations",
                        headers={"Origin": bad_origin, "Content-Type": "application/json"},
                        json={},
                    )
                    self.assertEqual(res.status_code, 403, f"Origin {bad_origin} must be blocked in demo mode")
                    self.assertEqual(res.json()["error"]["code"], "forbidden_origin")

                # Sec-Fetch-Site: cross-site rejected on both GET and POST
                cross_get = client.get("/api/v1/health", headers={"Sec-Fetch-Site": "cross-site"})
                self.assertEqual(cross_get.status_code, 403)
                self.assertEqual(cross_get.json()["error"]["code"], "forbidden_origin")

                cross_post = client.post(
                    "/api/v1/conversations",
                    headers={**MUTATION_HEADERS, "Sec-Fetch-Site": "cross-site"},
                    json={},
                )
                self.assertEqual(cross_post.status_code, 403)
                self.assertEqual(cross_post.json()["error"]["code"], "forbidden_origin")

    def test_content_type_body_limit_streamed_limit_and_unknown_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = _make_demo_dist(root)
            app = create_app(
                WebConfig(source_only=True, dev_mode=False, dist_dir=dist, db_path=root / "sec.sqlite3")
            )
            with TestClient(app, base_url=CANONICAL_URL) as client:
                # Form-urlencoded / multipart / text/plain rejected 415
                form_req = client.post(
                    "/api/v1/conversations",
                    headers={"Origin": CANONICAL_URL, "Content-Type": "application/x-www-form-urlencoded"},
                    content="client_request_id=abc",
                )
                self.assertEqual(form_req.status_code, 415)
                self.assertEqual(form_req.json()["error"]["code"], "unsupported_media_type")

                multipart_req = client.post(
                    "/api/v1/conversations",
                    headers={"Origin": CANONICAL_URL},
                    files={"file": ("a.txt", b"hello", "text/plain")},
                )
                self.assertEqual(multipart_req.status_code, 415)

                text_req = client.post(
                    "/api/v1/conversations",
                    headers={"Origin": CANONICAL_URL, "Content-Type": "text/plain"},
                    content="{}",
                )
                self.assertEqual(text_req.status_code, 415)

                # Oversized body with Content-Length > 16 KiB -> 413
                oversized_payload = json.dumps({"content": "a" * (MAX_MUTATION_BODY_BYTES + 200)}).encode("utf-8")
                too_large = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    content=oversized_payload,
                )
                self.assertEqual(too_large.status_code, 413)
                self.assertEqual(too_large.json()["error"]["code"], "payload_too_large")

                # Streamed/chunked oversized body without Content-Length header -> 413
                def _chunked_stream():
                    chunk = b'{"x":"' + (b"z" * 4096)
                    for _ in range(5):
                        yield chunk
                    yield b'"}'

                stream_large = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    content=_chunked_stream(),
                )
                self.assertEqual(stream_large.status_code, 413)
                self.assertEqual(stream_large.json()["error"]["code"], "payload_too_large")

                # DELETE with non-empty JSON body rejected cleanly (not parsed/accepted)
                del_body = client.request(
                    "DELETE",
                    f"/api/v1/conversations/{uuid.uuid4()}",
                    headers=MUTATION_HEADERS,
                    content=b'{"unexpected": true}',
                )
                self.assertEqual(del_body.status_code, 422)

                # Demo disables interactive docs / OpenAPI and unknown /api/* returns JSON 404
                for hidden_api in ("/api/docs", "/api/redoc", "/api/openapi.json", "/api/v1/nonexistent"):
                    res = client.get(hidden_api)
                    self.assertEqual(res.status_code, 404, hidden_api)
                    self.assertEqual(res.json()["error"]["code"], "not_found")
                    self.assertEqual(res.headers.get("cache-control"), "no-store")

    def test_traversal_dotfiles_sensitive_repo_files_and_extra_routes_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = _make_demo_dist(root)
            (root / "secret_parent.txt").write_text("PARENT_SECRET_SHOULD_NOT_LEAK", encoding="utf-8")

            app = create_app(
                WebConfig(source_only=True, dev_mode=False, dist_dir=dist, db_path=root / "sec.sqlite3")
            )
            with TestClient(app, base_url=CANONICAL_URL) as client:
                home = client.get("/")
                self.assertEqual(home.status_code, 200)
                self.assertEqual(home.headers.get("content-security-policy"), DEMO_CSP)
                self.assertEqual(home.headers.get("x-content-type-options"), "nosniff")
                self.assertEqual(home.headers.get("referrer-policy"), "no-referrer")

                blocked_paths = (
                    "/%2e%2e/secret_parent.txt",
                    "/%252e%252e/secret_parent.txt",
                    "/..%5csecret_parent.txt",
                    "/%2e%2e/var/chat.sqlite3",
                    "/%2e%2e/src/kuhp_assistant/web/app.py",
                    "/%2e%2e/.models/Qwen3-4B/config.json",
                    "/%2e%2e/README.md",
                    "/.env",
                    "/.git/config",
                    "/login",
                    "/admin",
                    "/settings",
                )
                for path in blocked_paths:
                    res = client.get(path)
                    self.assertEqual(res.status_code, 404, f"Expected 404 for blocked path {path}")
                    self.assertNotIn("PARENT_SECRET", res.text)
                    self.assertNotIn("SECRET_ENV", res.text)

    def test_xss_url_schemes_and_model_prose_url_rejection(self):
        # 1. SourceDTO URL sanitizer strips non-HTTPS and credentialed URLs
        ev = Evidence(
            id="doc-1",
            record_type="statute_article",
            law_id="UU 1/2023",
            article="492",
            locator={"pasal": "492"},
            text="Setiap orang...",
            pdf_pages=(10,),
            citation_label="Pasal 492 KUHP",
            official_urls=(
                "javascript:alert(1)",
                "data:text/html,<script>alert(1)</script>",
                "file:///C:/Windows/System32/drivers/etc/hosts",
                "http://insecure.example/uu.pdf",
                "https://user:pass@evil.example/phish",
                "https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023",
            ),
            review_status="verified",
            legal_status="berlaku",
            related_effects=(
                LegalEffect(
                    id="eff-1",
                    decision_number="1/PUU/2026",
                    legal_effect="constitutional_note",
                    text="Catatan.",
                    citation_label="Putusan MK 1/PUU/2026",
                    official_urls=(
                        "javascript:void(0)",
                        "http://mkri.id/unsafe",
                        "https://www.mkri.id/safe",
                    ),
                ),
            ),
        )
        dto = serialize_source(ev)
        self.assertEqual(dto["official_urls"], ["https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023"])
        self.assertEqual(dto["related_legal_effects"][0]["official_urls"], ["https://www.mkri.id/safe"])

        # 2. Validator rejects fabricated URLs or HTML script-like URLs in model summary/reason
        for bad_url in ("https://evil.example", "http://evil.example", "javascript:alert(1)"):
            with self.assertRaises(ValueError):
                validate_chat_model_output(
                    {
                        "status": "supported",
                        "summary": f"Lihat {bad_url} untuk Pasal 492.",
                        "reason": "",
                        "missing_facts": [],
                        "evidence_ids": ["doc-1"],
                    },
                    [ev],
                    "Apa isi Pasal 492?",
                )

        # 3. Web API preserves XSS literal safely as JSON (no HTML interpretation/execution)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = _make_demo_dist(root)
            app = create_app(
                WebConfig(source_only=True, dist_dir=dist, db_path=root / "sec.sqlite3"),
                turn_processor=lambda task, _c, _d: _fake_answer(summary="Aman"),
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=CANONICAL_URL) as client:
                conv_id = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]
                xss_prompt = "<script>window.__xss=1</script><img src=x onerror=\"window.__xss=2\"> Pasal 492"
                turn = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": xss_prompt,
                        "mode": "source_only",
                    },
                )
                self.assertEqual(turn.status_code, 202)
                turn_id = turn.json()["id"]
                done = _wait_until(
                    lambda: (
                        r.json()
                        if (r := client.get(f"/api/v1/turns/{turn_id}")).json()["state"] == "completed"
                        else None
                    )
                )
                self.assertEqual(done["state"], "completed")
                detail = client.get(f"/api/v1/conversations/{conv_id}").json()
                self.assertEqual(detail["messages"][0]["content"], xss_prompt)
                self.assertIn("<script>window.__xss=99</script>", detail["messages"][1]["answer"]["sources"][0]["text"])

    def test_logs_and_error_responses_never_leak_chat_content_or_paths(self):
        sentinel = "RAHASIA_SYNTHETIC_SENTINEL_12345"
        secret_db_name = "secret_audit_db_9988.sqlite3"
        handler = _ListHandler()
        handler.setFormatter(logging.Formatter("%(name)s:%(levelname)s:%(message)s"))
        web_logger = logging.getLogger("kuhp_assistant")
        old_level = web_logger.level
        web_logger.setLevel(logging.INFO)
        web_logger.addHandler(handler)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                dist = _make_demo_dist(root)

                def _failing_processor(task: TurnTask, _c, _d):
                    raise RuntimeError(f"Internal raw trace containing {sentinel} and {secret_db_name}")

                app = create_app(
                    WebConfig(source_only=True, dist_dir=dist, db_path=root / secret_db_name),
                    turn_processor=_failing_processor,
                    retrieval_status="ready",
                    model_status="disabled",
                    available_modes=("source_only",),
                    snapshot_date="2026-12-15",
                )
                with TestClient(app, base_url=CANONICAL_URL) as client:
                    conv_id = client.post(
                        "/api/v1/conversations",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": str(uuid.uuid4())},
                    ).json()["id"]

                    # Trigger 422 validation error with sentinel inside body
                    bad_req = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": "not-a-uuid",
                            "content": sentinel,
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(bad_req.status_code, 422)
                    self.assertNotIn(sentinel, bad_req.text)
                    self.assertNotIn(secret_db_name, bad_req.text)

                    # Trigger worker TurnExecutionError with sentinel inside prompt & internal error message
                    turn = client.post(
                        f"/api/v1/conversations/{conv_id}/turns",
                        headers=MUTATION_HEADERS,
                        json={
                            "client_request_id": str(uuid.uuid4()),
                            "content": sentinel,
                            "mode": "source_only",
                        },
                    )
                    self.assertEqual(turn.status_code, 202)
                    turn_id = turn.json()["id"]
                    failed = _wait_until(
                        lambda: (
                            r.json()
                            if (r := client.get(f"/api/v1/turns/{turn_id}")).json()["state"] == "failed"
                            else None
                        )
                    )
                    self.assertEqual(failed["error"]["code"], "generation_failed")
                    self.assertNotIn(sentinel, json.dumps(failed))
                    self.assertNotIn(secret_db_name, json.dumps(failed))

                    # Trigger unexpected sqlite OperationalError (corrupt missing table simulation -> 500)
                    with sqlite3.connect(root / secret_db_name) as conn:
                        conn.execute("DROP TABLE messages")
                        conn.commit()
                    conn.close()
                    crash = client.get(f"/api/v1/conversations/{conv_id}")
                    self.assertEqual(crash.status_code, 500)
                    self.assertEqual(crash.json()["error"]["code"], "internal_error")
                    self.assertNotIn(secret_db_name, crash.text)
                    self.assertNotIn("Traceback", crash.text)

                joined_logs = "\n".join(handler.records)
                self.assertNotIn(sentinel, joined_logs)
                self.assertNotIn(secret_db_name, joined_logs)
                self.assertNotIn("Traceback", joined_logs)
                self.assertNotIn("?cursor=", joined_logs)
        finally:
            web_logger.removeHandler(handler)
            web_logger.setLevel(old_level)

    def test_concurrency_dedupe_delete_protection_and_restart_recovery_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = _make_demo_dist(root)
            db_path = root / "lifecycle.sqlite3"
            entered = threading.Event()
            release = threading.Event()

            def _blocking_processor(task: TurnTask, _c, _d):
                entered.set()
                release.wait(timeout=5.0)
                return _fake_answer(summary="Selesai")

            app = create_app(
                WebConfig(source_only=True, dist_dir=dist, db_path=db_path),
                turn_processor=_blocking_processor,
                retrieval_status="ready",
                model_status="disabled",
                available_modes=("source_only",),
                snapshot_date="2026-12-15",
            )
            with TestClient(app, base_url=CANONICAL_URL) as client:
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

                req_id = str(uuid.uuid4())
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    fut1 = pool.submit(
                        client.post,
                        f"/api/v1/conversations/{c1}/turns",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": req_id, "content": "Pertanyaan 1", "mode": "source_only"},
                    )
                    self.assertTrue(entered.wait(timeout=3.0))

                    # Second concurrent request in another conversation -> 409 inference_busy
                    fut2 = pool.submit(
                        client.post,
                        f"/api/v1/conversations/{c2}/turns",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": str(uuid.uuid4()), "content": "Pertanyaan 2", "mode": "source_only"},
                    )
                    r2 = fut2.result(timeout=3.0)
                    self.assertEqual(r2.status_code, 409)
                    self.assertEqual(r2.json()["error"]["code"], "inference_busy")

                    # Deleting without Content-Type: application/json must fail 415 even with empty body
                    del_no_ct = client.delete(f"/api/v1/conversations/{c1}", headers={"Origin": CANONICAL_URL})
                    self.assertEqual(del_no_ct.status_code, 415)

                    # Deleting busy conversation c1 with valid headers -> 409 conversation_busy
                    del_busy = client.delete(f"/api/v1/conversations/{c1}", headers=MUTATION_HEADERS)
                    self.assertEqual(del_busy.status_code, 409)
                    self.assertEqual(del_busy.json()["error"]["code"], "conversation_busy")

                    # Replay with same client_request_id & payload -> idempotent 202
                    replay = client.post(
                        f"/api/v1/conversations/{c1}/turns",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": req_id, "content": "Pertanyaan 1", "mode": "source_only"},
                    )
                    self.assertEqual(replay.status_code, 202)
                    self.assertEqual(replay.json()["id"], fut1.result(timeout=3.0).json()["id"])

                    # Replay same client_request_id with modified payload -> 409 request_conflict
                    conflict = client.post(
                        f"/api/v1/conversations/{c1}/turns",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": req_id, "content": "Diubah", "mode": "source_only"},
                    )
                    self.assertEqual(conflict.status_code, 409)
                    self.assertEqual(conflict.json()["error"]["code"], "request_conflict")

                    release.set()

                _wait_until(
                    lambda: (
                        True
                        if client.get(f"/api/v1/conversations/{c1}").json()["active_turn"] is None
                        else False
                    )
                )

                # Delete after completion succeeds 204 and cascades
                deleted = client.delete(f"/api/v1/conversations/{c1}", headers=MUTATION_HEADERS)
                self.assertEqual(deleted.status_code, 204)
                self.assertEqual(client.get(f"/api/v1/conversations/{c1}").status_code, 404)

                # Restart recovery against pending turn left after unclean shutdown -> failed/interrupted
                hung_entered = threading.Event()
                hung_release = threading.Event()
                hung_app = create_app(
                    WebConfig(
                        source_only=True,
                        dist_dir=dist,
                        db_path=db_path,
                        shutdown_grace_seconds=0.05,
                    ),
                    turn_processor=lambda _t, _c, _d: (hung_entered.set(), hung_release.wait(timeout=5.0), _fake_answer())[2],
                    retrieval_status="ready",
                    model_status="disabled",
                    available_modes=("source_only",),
                    snapshot_date="2026-12-15",
                )
                with TestClient(hung_app, base_url=CANONICAL_URL) as hung_client:
                    hung_turn = hung_client.post(
                        f"/api/v1/conversations/{c2}/turns",
                        headers=MUTATION_HEADERS,
                        json={"client_request_id": str(uuid.uuid4()), "content": "Pertanyaan tertunda", "mode": "source_only"},
                    )
                    self.assertEqual(hung_turn.status_code, 202)
                    turn_id = hung_turn.json()["id"]
                    self.assertTrue(hung_entered.wait(timeout=3.0))
                hung_release.set()

            restarted_app = create_app(WebConfig(source_only=True, dist_dir=dist, db_path=db_path))
            with TestClient(restarted_app, base_url=CANONICAL_URL) as client2:
                status_resp = client2.get(f"/api/v1/turns/{turn_id}")
                self.assertEqual(status_resp.status_code, 200)
                self.assertEqual(status_resp.json()["state"], "failed")
                self.assertEqual(status_resp.json()["error"]["code"], "interrupted")


if __name__ == "__main__":
    unittest.main()
