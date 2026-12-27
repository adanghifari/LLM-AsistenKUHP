import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import start_v6_web


class StartV6WebTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.rag = self.root / "chunks.jsonl"
        self.rag.write_bytes(b"synthetic rag")
        self.handoff = self.root / "handoff"
        run = {
            "status": "completed",
            "run_id": "synthetic-run",
            "data_and_model": {
                "model_revision": start_v6_web.MODEL_REVISION,
                "rag_chunks_sha256": hashlib.sha256(self.rag.read_bytes()).hexdigest(),
            },
            "trainer": {
                "best_global_step": 700,
                "best_adapter_artifact_sha256": {
                    "adapter_model.safetensors": hashlib.sha256(b"synthetic adapter").hexdigest(),
                },
            },
        }
        files = {
            "audit/run_config.json": json.dumps(run).encode(),
            "best_adapter/adapter_config.json": b'{"peft_type":"LORA","task_type":"CAUSAL_LM"}',
            "best_adapter/adapter_model.safetensors": b"synthetic adapter",
        }
        inventory = []
        for name, data in files.items():
            path = self.handoff / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            inventory.append({"path": name, "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        manifest = {
            "run_id": "synthetic-run",
            "model_revision": start_v6_web.MODEL_REVISION,
            "best_global_step": 700,
            "files": inventory,
        }
        (self.handoff / "HANDOFF.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_valid_handoff_accepted_without_loading_model(self):
        self.assertEqual(start_v6_web.verify_handoff(self.handoff, self.rag), 3)

    def test_corrupted_adapter_is_rejected(self):
        (self.handoff / "best_adapter/adapter_model.safetensors").write_bytes(b"corrupted adapter")
        with self.assertRaisesRegex(ValueError, "Ukuran/hash"):
            start_v6_web.verify_handoff(self.handoff, self.rag)

    def test_different_rag_is_rejected(self):
        self.rag.write_bytes(b"different rag")
        with self.assertRaisesRegex(ValueError, "RAG lokal berbeda"):
            start_v6_web.verify_handoff(self.handoff, self.rag)

    def test_missing_prerequisites_never_start_server(self):
        with patch.object(start_v6_web, "ROOT", self.root), patch.object(
            start_v6_web, "verify_handoff", return_value=32
        ), patch.object(start_v6_web.subprocess, "call") as launch, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(start_v6_web.main([]), 2)
            launch.assert_not_called()

    def test_check_only_never_starts_server_with_present_prerequisites(self):
        for name in (
            ".venv/Scripts/python.exe",
            ".models/Qwen3-4B/config.json",
            ".models/Qwen3-4B/model.safetensors.index.json",
            ".models/multilingual-e5-small/config.json",
            "web/dist/index.html",
        ):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        with patch.object(start_v6_web, "ROOT", self.root), patch.object(
            start_v6_web, "verify_handoff", return_value=32
        ), patch.object(start_v6_web.subprocess, "call") as launch, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(start_v6_web.main(["--check-only"]), 0)
            launch.assert_not_called()

    def test_timeout_and_cpu_embed_default_are_forwarded_to_backend(self):
        for name in (
            ".venv/Scripts/python.exe",
            ".models/Qwen3-4B/config.json",
            ".models/Qwen3-4B/model.safetensors.index.json",
            ".models/multilingual-e5-small/config.json",
            "web/dist/index.html",
        ):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        with patch.object(start_v6_web, "ROOT", self.root), patch.object(
            start_v6_web, "verify_handoff", return_value=32
        ), patch.object(start_v6_web, "verify_local_pinned_model_snapshot"), patch.object(
            start_v6_web.subprocess, "call", return_value=0
        ) as launch, patch.dict(start_v6_web.os.environ, {}, clear=False), contextlib.redirect_stdout(io.StringIO()):
            start_v6_web.os.environ.pop("KUHP_EMBED_DEVICE", None)
            for argv, expected in (([], "600"), (["--turn-timeout", "420"], "420")):
                with self.subTest(argv=argv):
                    self.assertEqual(start_v6_web.main(argv), 0)
                    command = launch.call_args.args[0]
                    env = launch.call_args.kwargs["env"]
                    self.assertEqual(command[command.index("--turn-timeout") + 1], expected)
                    self.assertIn("--adapter", command)
                    self.assertEqual(env["KUHP_EMBED_DEVICE"], "cpu")

    def test_invalid_timeout_is_rejected_before_handoff_check(self):
        with patch.object(start_v6_web, "verify_handoff") as verify, contextlib.redirect_stderr(io.StringIO()):
            for value in ("0", "-1", "nan"):
                with self.subTest(value=value), self.assertRaises(SystemExit) as error:
                    start_v6_web.main(["--turn-timeout", value])
                self.assertEqual(error.exception.code, 2)
            verify.assert_not_called()


if __name__ == "__main__":
    unittest.main()
