import tempfile
import unittest
from unittest.mock import patch
import contextlib
import io
from pathlib import Path

from fastapi.testclient import TestClient

from kuhp_assistant.web.__main__ import build_parser
from kuhp_assistant.web.__main__ import main as web_main
from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import WebConfig


CANONICAL_BASE_URL = "http://127.0.0.1:8000"


class WebFoundationTests(unittest.TestCase):
    def test_cli_default_timeout_and_explicit_timeout_reach_runtime_config(self):
        with patch("kuhp_assistant.web.__main__.create_app") as create, patch(
            "kuhp_assistant.web.__main__.uvicorn.run"
        ):
            for argv, expected in (([], 180), (["--turn-timeout", "600"], 600)):
                with self.subTest(argv=argv):
                    web_main(argv)
                    self.assertEqual(create.call_args.args[0].turn_timeout_seconds, expected)

    def test_cli_rejects_invalid_timeout_before_app_creation(self):
        with patch("kuhp_assistant.web.__main__.create_app") as create, contextlib.redirect_stderr(io.StringIO()):
            for value in ("0", "-1", "inf"):
                with self.subTest(value=value), self.assertRaises(SystemExit) as error:
                    web_main(["--turn-timeout", value])
                self.assertEqual(error.exception.code, 2)
            create.assert_not_called()

    def test_loopback_host_is_enforced_in_config(self):
        with self.assertRaises(ValueError):
            WebConfig(host="0.0.0.0")

    def test_cli_parser_accepts_target_flags(self):
        parser = build_parser()
        args = parser.parse_args(["--dev", "--source-only", "--port", "8000"])
        self.assertTrue(args.dev)
        self.assertTrue(args.source_only)
        self.assertEqual(args.port, 8000)

    def test_health_reports_honest_not_ready_status_without_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_model = Path(tmp) / "missing-qwen"
            app = create_app(
                WebConfig(
                    model_path=missing_model,
                    dist_dir=Path(tmp) / "dist",
                    db_path=Path(tmp) / "test.sqlite3",
                )
            )
            with TestClient(app, base_url=CANONICAL_BASE_URL) as client:
                response = client.get("/api/v1/health")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers.get("cache-control"), "no-store")
            self.assertEqual(response.headers.get("x-content-type-options"), "nosniff")
            self.assertEqual(response.headers.get("referrer-policy"), "no-referrer")
            payload = response.json()
            self.assertEqual(payload["api_version"], "v1")
            self.assertFalse(payload["ready"])
            self.assertEqual(payload["available_modes"], [])
            self.assertEqual(payload["components"]["database"], "ready")
            self.assertEqual(payload["components"]["retrieval"], "disabled")
            self.assertEqual(payload["components"]["model"], "error")
            self.assertFalse(payload["inference_busy"])
            self.assertIsNone(payload["snapshot_date"])

    def test_health_source_only_marks_model_disabled_and_not_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=Path(tmp) / "dist",
                    db_path=Path(tmp) / "test.sqlite3",
                )
            )
            with TestClient(app, base_url=CANONICAL_BASE_URL) as client:
                response = client.get("/api/v1/health")
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertFalse(payload["ready"])
            self.assertEqual(payload["components"]["database"], "ready")
            self.assertEqual(payload["components"]["model"], "disabled")
            self.assertEqual(payload["available_modes"], [])

    def test_host_and_origin_boundaries_are_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=Path(tmp) / "dist",
                    db_path=Path(tmp) / "test.sqlite3",
                )
            )
            with TestClient(app, base_url=CANONICAL_BASE_URL) as client:
                bad_host = client.get("/api/v1/health", headers={"Host": "evil.example:8000"})
                self.assertEqual(bad_host.status_code, 403)
                self.assertEqual(bad_host.json()["error"]["code"], "forbidden_host")

                cross_site_get = client.get(
                    "/api/v1/health",
                    headers={"Sec-Fetch-Site": "cross-site"},
                )
                self.assertEqual(cross_site_get.status_code, 403)
                self.assertEqual(cross_site_get.json()["error"]["code"], "forbidden_origin")

                evil_origin_get = client.get(
                    "/api/v1/health",
                    headers={"Origin": "https://evil.example"},
                )
                self.assertEqual(evil_origin_get.status_code, 403)
                self.assertEqual(evil_origin_get.json()["error"]["code"], "forbidden_origin")

                dev_origin_in_demo = client.post(
                    "/api/v1/conversations",
                    headers={
                        "Origin": "http://127.0.0.1:5173",
                        "Content-Type": "application/json",
                    },
                    json={},
                )
                self.assertEqual(dev_origin_in_demo.status_code, 403)
                self.assertEqual(dev_origin_in_demo.json()["error"]["code"], "forbidden_origin")

                missing_origin = client.post(
                    "/api/v1/conversations",
                    headers={"Content-Type": "application/json"},
                    json={},
                )
                self.assertEqual(missing_origin.status_code, 403)

                bad_media = client.post(
                    "/api/v1/conversations",
                    headers={
                        "Origin": "http://127.0.0.1:8000",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                    content="a=1",
                )
                self.assertEqual(bad_media.status_code, 415)
                self.assertEqual(bad_media.json()["error"]["code"], "unsupported_media_type")

                oversized = client.post(
                    "/api/v1/conversations",
                    headers={
                        "Origin": "http://127.0.0.1:8000",
                        "Content-Type": "application/json",
                    },
                    content="x" * (16 * 1024 + 1),
                )
                self.assertEqual(oversized.status_code, 413)
                self.assertEqual(oversized.json()["error"]["code"], "payload_too_large")

    def test_dev_mode_allows_vite_origin_and_unknown_api_returns_json_404(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(
                WebConfig(
                    dev_mode=True,
                    source_only=True,
                    dist_dir=Path(tmp) / "dist",
                    db_path=Path(tmp) / "test.sqlite3",
                )
            )
            with TestClient(app, base_url=CANONICAL_BASE_URL) as client:
                unknown_get = client.get("/api/v1/does-not-exist")
                self.assertEqual(unknown_get.status_code, 404)
                self.assertEqual(unknown_get.json()["error"]["code"], "not_found")
                self.assertIn("request_id", unknown_get.json()["error"])

                dev_mutation = client.post(
                    "/api/v1/does-not-exist",
                    headers={
                        "Origin": "http://127.0.0.1:5173",
                        "Content-Type": "application/json",
                    },
                    json={},
                )
                self.assertEqual(dev_mutation.status_code, 404)
                self.assertEqual(dev_mutation.json()["error"]["code"], "not_found")

    def test_static_build_boundaries_and_traversal_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            secret = root / "secret.txt"
            secret.write_text("TOP_SECRET", encoding="utf-8")
            dist = root / "dist"
            assets = dist / "assets"
            assets.mkdir(parents=True)
            (dist / "index.html").write_text("<html><body>demo</body></html>", encoding="utf-8")
            (assets / "app.js").write_text("console.log('ok');", encoding="utf-8")
            (dist / ".hidden").write_text("hidden", encoding="utf-8")

            app = create_app(
                WebConfig(
                    source_only=True,
                    dist_dir=dist,
                    db_path=root / "test.sqlite3",
                )
            )
            with TestClient(app, base_url=CANONICAL_BASE_URL) as client:
                index = client.get("/")
                self.assertEqual(index.status_code, 200)
                self.assertIn("demo", index.text)
                self.assertIn("default-src 'self'", index.headers.get("content-security-policy", ""))

                js_asset = client.get("/assets/app.js")
                self.assertEqual(js_asset.status_code, 200)
                self.assertIn("console.log", js_asset.text)

                traversal = client.get("/%2e%2e/secret.txt")
                self.assertEqual(traversal.status_code, 404)
                self.assertNotIn("TOP_SECRET", traversal.text)

                dotfile = client.get("/.hidden")
                self.assertEqual(dotfile.status_code, 404)

                missing_api = client.get("/api/unknown")
                self.assertEqual(missing_api.status_code, 404)
                self.assertEqual(missing_api.json()["error"]["code"], "not_found")

                docs_disabled = client.get("/api/docs")
                self.assertEqual(docs_disabled.status_code, 404)
                self.assertEqual(docs_disabled.json()["error"]["code"], "not_found")


if __name__ == "__main__":
    unittest.main()
