"""Unit tests for Colab V4 preparation, multi-task/multi-turn preflight, bundle integrity, and chat-v9 eval."""

from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import evaluate_chat_v9 as eval_v9
import prepare_sft_v4_colab as prepare_v4
import sft_v4_common as v4_common

_trainer_spec = importlib.util.spec_from_file_location("v4_trainer_test", ROOT / "scripts" / "train.py")
trainer = importlib.util.module_from_spec(_trainer_spec)
_trainer_spec.loader.exec_module(trainer)


class ColabV4PreparationTests(unittest.TestCase):
    def test_v4_prompt_pin_matches_runtime_and_rejects_drift(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kuhp-v4-prompt-") as folder:
            root = Path(folder)
            router_path = root / "router.txt"
            legal_path = root / "legal.txt"
            router_path.write_text("Router prompt V4", encoding="utf-8")
            legal_path.write_text("Legal prompt V4", encoding="utf-8")
            manifest = {
                "system_prompts": {
                    "router": {"path": router_path.name, "sha256": v4_common.sha256_file(router_path)},
                    "legal_answer": {"path": legal_path.name, "sha256": v4_common.sha256_file(legal_path)},
                }
            }
            records = [
                {"id": "r1", "task_type": "router", "messages": [{"role": "system", "content": "Router prompt V4"}]},
                {"id": "r2", "task_type": "legal_answer", "messages": [{"role": "system", "content": "Legal prompt V4"}]},
            ]
            live = {"router": "Router prompt V4", "legal_answer": "Legal prompt V4"}
            loaded = prepare_v4.verify_system_prompts(records, manifest, root=root, runtime_prompts=live)
            self.assertEqual(loaded, live)

            with self.assertRaisesRegex(AssertionError, "active chat-v9 runtime"):
                prepare_v4.verify_system_prompts(
                    records,
                    manifest,
                    root=root,
                    runtime_prompts={"router": "Drifted", "legal_answer": "Legal prompt V4"},
                )

            records[0]["messages"][0]["content"] = "Wrong prompt"
            with self.assertRaisesRegex(AssertionError, "System prompt drift"):
                prepare_v4.verify_system_prompts(records, manifest, root=root, runtime_prompts=live)

            router_path.write_text("Tampered file", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "hash mismatch"):
                prepare_v4.verify_system_prompts(records, manifest, root=root, runtime_prompts=live)

    def test_completion_only_token_measurement_enforces_prefix_and_enable_thinking_false(self) -> None:
        class GoodTokenizer:
            def __init__(self) -> None:
                self.calls: list[dict[str, object]] = []

            def apply_chat_template(self, messages, **kwargs):
                self.calls.append(kwargs)
                if kwargs.get("add_generation_prompt"):
                    return {"input_ids": [1, 2, 3, 4]}
                return {"input_ids": [1, 2, 3, 4, 5, 6]}

        tok = GoodTokenizer()
        record = {
            "id": "good-1",
            "messages": [
                {"role": "system", "content": "s"},
                {"role": "user", "content": "u"},
                {"role": "assistant", "content": "a"},
            ],
        }
        total, comp = v4_common.measure_completion_only_tokens(record, tok)
        self.assertEqual((total, comp), (6, 2))
        self.assertTrue(all(call.get("enable_thinking") is False for call in tok.calls))

        class BadPrefixTokenizer:
            def apply_chat_template(self, messages, **kwargs):
                if kwargs.get("add_generation_prompt"):
                    return {"input_ids": [1, 2, 9]}
                return {"input_ids": [1, 2, 3, 4, 5]}

        with self.assertRaisesRegex(ValueError, "Non-prefix"):
            v4_common.measure_completion_only_tokens(record, BadPrefixTokenizer())

    def test_v4_preflight_multi_task_multi_turn_without_loading_weights(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kuhp-v4-preflight-") as folder:
            p = Path(folder)
            rag = p / "chunks.jsonl"
            rag.write_text("{}\n", encoding="utf-8")
            router_sys = "synthetic router prompt"
            legal_sys = "synthetic legal prompt"

            def write_split(split_name: str, rows: list[dict[str, object]]) -> tuple[Path, dict[str, object]]:
                path = p / f"{split_name}.jsonl"
                path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
                return path, {"sha256": trainer.sha256_file(path), "record_count": len(rows)}

            train_rows = [
                {
                    "id": "t1",
                    "split": "train",
                    "task_type": "router",
                    "review_status": "ai_pre_review_pass",
                    "target_token_count": 64,
                    "messages": [
                        {"role": "system", "content": router_sys},
                        {"role": "user", "content": "Halo"},
                        {"role": "assistant", "content": '{"intent":"small_talk","summary":"Halo!","retrieval_query":""}'},
                    ],
                },
                {
                    "id": "t2",
                    "split": "train",
                    "task_type": "legal_answer",
                    "review_status": "ai_pre_review_pass",
                    "target_token_count": 256,
                    "messages": [
                        {"role": "system", "content": legal_sys},
                        {"role": "user", "content": "Turn 1"},
                        {"role": "assistant", "content": "Ringkasan Turn 1"},
                        {"role": "user", "content": "Turn 2"},
                        {"role": "assistant", "content": '{"status":"out_of_scope","summary":"x","reason":"y","missing_facts":[],"evidence_ids":[]}'},
                    ],
                },
            ]
            valid_rows = [
                {
                    "id": "v1",
                    "split": "valid",
                    "task_type": "legal_answer",
                    "review_status": "ai_pre_review_pass",
                    "target_token_count": 128,
                    "messages": [
                        {"role": "system", "content": legal_sys},
                        {"role": "user", "content": "Q"},
                        {"role": "assistant", "content": '{"status":"out_of_scope","summary":"x","reason":"y","missing_facts":[],"evidence_ids":[]}'},
                    ],
                }
            ]
            train_path, train_meta = write_split("train", train_rows)
            valid_path, valid_meta = write_split("valid", valid_rows)

            manifest = {
                "dataset_id": "kuhp-sft-v4-multitask",
                "version": "4",
                "status": "ready_for_training",
                "training_ready": True,
                "approval_mode": "owner_delegated_ai",
                "owner_accepted_ai_review": True,
                "files": {"train.jsonl": train_meta, "valid.jsonl": valid_meta},
                "token_budget": {
                    "trainer_max_length": 3072,
                    "loss_mask_mode": "final_assistant_completion_only",
                },
                "tokenizer_and_template": {"revision": "synthetic-rev", "training_template_sha256": "abc"},
                "provenance": {
                    "system_prompt_sha256": None,
                    "system_prompt_sha256_by_task": {
                        "router": hashlib.sha256(router_sys.encode("utf-8")).hexdigest(),
                        "legal_answer": hashlib.sha256(legal_sys.encode("utf-8")).hexdigest(),
                    },
                    "rag_chunks_sha256": trainer.sha256_file(rag),
                },
            }
            mp = p / "manifest.json"
            mp.write_text(json.dumps(manifest), encoding="utf-8")

            argv = [
                "train.py",
                "--preflight-only",
                "--model",
                str(p / "absent-model"),
                "--max-length",
                "3072",
                "--train",
                str(train_path),
                "--valid",
                str(valid_path),
                "--manifest",
                str(mp),
                "--rag-chunks",
                str(rag),
                "--output",
                str(p / "output"),
            ]
            with (
                patch.object(sys, "argv", argv),
                patch("kuhp_assistant.model.local_huggingface_revision", return_value=("synthetic-rev", "snap")),
            ):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    trainer.main()
                payload = json.loads(out.getvalue())
                self.assertEqual(payload["status"], "PASS")
                self.assertFalse(payload["training_started"])
                self.assertEqual(payload["loss_mask_mode"], "final_assistant_completion_only")
                self.assertEqual(payload["train_records"], 2)
                self.assertEqual(payload["valid_records"], 1)
                self.assertFalse((p / "output").exists())

                # Tampering RAG chunks must fail preflight cleanly.
                rag.write_text("tampered\n", encoding="utf-8")
                with self.assertRaisesRegex(SystemExit, "RAG chunks hash"):
                    trainer.main()

    def test_v4_bundle_integrity_and_notebook_structure(self) -> None:
        zip_path = ROOT / "colab" / "kuhp_colab_v4_bundle.zip"
        manifest_path = ROOT / "colab" / "kuhp_colab_v4_bundle.manifest.json"
        nb_path = ROOT / "colab" / "colab_finetune_qwen3_4b_v4.ipynb"
        self.assertTrue(zip_path.is_file(), "V4 bundle ZIP missing")
        self.assertTrue(manifest_path.is_file(), "V4 bundle manifest missing")
        self.assertTrue(nb_path.is_file(), "V4 Colab notebook missing")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["bundle_id"], "kuhp-sft-qwen3-4b-colab-v4-multitask")
        self.assertEqual(manifest["training_data"]["loss_mask_mode"], "final_assistant_completion_only")
        self.assertEqual(manifest["training_data"]["benchmark_overlap_any"], {"train": 0, "valid": 0})
        self.assertEqual(manifest["training_data"]["split_article_leakage"], 0)

        with zipfile.ZipFile(zip_path) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(json.loads(archive.read("COLAB_BUNDLE.json").decode("utf-8")), manifest)
            for item in manifest["files"]:
                actual = hashlib.sha256(archive.read(item["path"])).hexdigest()
                self.assertEqual(actual, item["sha256"], item["path"])

        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        train_sha = next(item["sha256"] for item in manifest["files"] if item["path"] == "scripts/train.py")
        all_code = ""
        for idx, cell in enumerate(nb["cells"]):
            if cell["cell_type"] != "code":
                continue
            self.assertIsNone(cell["execution_count"], f"Cell {idx} has execution_count")
            self.assertEqual(cell["outputs"], [], f"Cell {idx} has non-empty outputs")
            src = "".join(cell["source"])
            all_code += "\n" + src
            clean_lines = [
                "pass" if line.lstrip().startswith(("%", "!")) else line
                for line in src.splitlines()
            ]
            ast.parse("\n".join(clean_lines), filename=f"v4_cell_{idx}.py")

        self.assertIn(f"expected_train_script_sha256 = '{train_sha}'", all_code)
        self.assertIn("OWNER_ACCEPTS_AI_REVIEW = False", all_code)
        self.assertIn("RUN_TRAINING = False", all_code)
        self.assertIsNone(re.search(r"v3_bundle|v3_reviewed|V3_ARGS|V3_PREFLIGHT|final/v3", all_code))

    def test_evaluate_chat_v9_suite_and_scoring(self) -> None:
        cases = eval_v9.load_suite(ROOT / "data" / "eval" / "chat_v9_live_eval.jsonl")
        self.assertGreaterEqual(len(cases), 10)

        class FakeEngine:
            def answer_turn(self, question: str, mode: str = "finetuned", history_pairs=()):
                if "handphone" in question.casefold():
                    return {
                        "status": "supported",
                        "summary": "Pasal 476 KUHP mengatur pencurian biasa.",
                        "reason": "Mengambil barang milik orang lain secara melawan hukum.",
                        "missing_facts": [],
                        "sources": [{"id": "rag-v2:article:476:body:part-1", "article": "476"}],
                        "prompt_version": "chat-v9",
                        "model_mode": mode,
                    }
                return {
                    "status": "out_of_scope",
                    "summary": "Di luar cakupan.",
                    "reason": "",
                    "missing_facts": [],
                    "sources": [],
                    "prompt_version": "chat-v9",
                    "model_mode": mode,
                }

        hp_case = next(c for c in cases if c["category"] == "pencurian_hp_476")
        oos_case = next(c for c in cases if c["category"] == "oos_non_kuhp")
        report = eval_v9.run_suite_with_engine([hp_case, oos_case], FakeEngine(), mode="finetuned")
        self.assertEqual(report["passed_cases"], 2)
        self.assertEqual(report["passed_turns"], 2)

    def test_v4_eval_bundle_integrity_and_notebook_structure(self) -> None:
        zip_path = ROOT / "colab" / "kuhp_colab_eval_v4.zip"
        manifest_path = ROOT / "colab" / "kuhp_colab_eval_v4.manifest.json"
        nb_path = ROOT / "colab" / "colab_evaluate_v4.ipynb"
        self.assertTrue(zip_path.is_file(), "V4 eval bundle ZIP missing")
        self.assertTrue(manifest_path.is_file(), "V4 eval manifest missing")
        self.assertTrue(nb_path.is_file(), "V4 eval notebook missing")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["bundle_id"], "kuhp-eval-qwen3-4b-colab-v4-multitask")
        with zipfile.ZipFile(zip_path) as archive:
            self.assertIsNone(archive.testzip())
            raw_manifest = archive.read("EVAL_BUNDLE.json")
            self.assertEqual(json.loads(raw_manifest.decode("utf-8")), manifest)
            for name, expected_sha in manifest["files"].items():
                self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(), expected_sha, name)

        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        expected_manifest_sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        all_code = ""
        for idx, cell in enumerate(nb["cells"]):
            if cell["cell_type"] != "code":
                continue
            self.assertIsNone(cell["execution_count"])
            self.assertEqual(cell["outputs"], [])
            src = "".join(cell["source"])
            all_code += "\n" + src
            ast.parse(src, filename=f"eval_v4_cell_{idx}.py")
        self.assertIn(expected_manifest_sha, all_code)
        self.assertIn("kuhp_colab_eval_v4.zip", all_code)
        self.assertIn("comparison.png", all_code)
        self.assertIn("chat_v9_base_vs_v4.png", all_code)


if __name__ == "__main__":
    unittest.main()
