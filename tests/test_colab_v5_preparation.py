"""Unit tests for Colab V5 preparation, LoRA Option B preflight, zero-boilerplate gate, and bundle integrity."""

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

import prepare_sft_v5_colab as prepare_v5
import sft_v5_common as v5_common

_trainer_spec = importlib.util.spec_from_file_location("v5_trainer_test", ROOT / "scripts" / "train.py")
trainer = importlib.util.module_from_spec(_trainer_spec)
_trainer_spec.loader.exec_module(trainer)


class ColabV5PreparationTests(unittest.TestCase):
    def test_v5_prompt_pin_matches_chat_v10_runtime_and_rejects_drift(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kuhp-v5-prompt-") as folder:
            root = Path(folder)
            router_path = root / "router.txt"
            legal_path = root / "legal.txt"
            router_path.write_text("Router prompt V5", encoding="utf-8")
            legal_path.write_text("Legal prompt V5", encoding="utf-8")
            manifest = {
                "system_prompts": {
                    "router": {"path": router_path.name, "sha256": v5_common.sha256_file(router_path)},
                    "legal_answer": {"path": legal_path.name, "sha256": v5_common.sha256_file(legal_path)},
                }
            }
            records = [
                {"id": "r1", "task_type": "router", "messages": [{"role": "system", "content": "Router prompt V5"}]},
                {"id": "r2", "task_type": "legal_answer", "messages": [{"role": "system", "content": "Legal prompt V5"}]},
            ]
            live = {"router": "Router prompt V5", "legal_answer": "Legal prompt V5"}
            self.assertEqual(prepare_v5.verify_system_prompts(records, manifest, root=root, runtime_prompts=live), live)
            with self.assertRaisesRegex(AssertionError, "active chat-v10 runtime"):
                prepare_v5.verify_system_prompts(
                    records, manifest, root=root, runtime_prompts={"router": "Drifted", "legal_answer": "Legal prompt V5"}
                )

    def test_v5_preflight_lora_option_b_without_loading_weights(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kuhp-v5-preflight-") as folder:
            p = Path(folder)
            rag = p / "chunks.jsonl"
            rag.write_text("{}\n", encoding="utf-8")
            router_sys = "synthetic v5 router"
            legal_sys = "synthetic v5 legal"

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
                "dataset_id": "kuhp-sft-v5-conversational",
                "version": "5",
                "status": "ready_for_training",
                "training_ready": True,
                "approval_mode": "owner_delegated_ai",
                "owner_accepted_ai_review": True,
                "files": {"train.jsonl": train_meta, "valid.jsonl": valid_meta},
                "token_budget": {"trainer_max_length": 3072, "loss_mask_mode": "final_assistant_completion_only"},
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
                "--lora-rank",
                "16",
                "--lora-alpha",
                "32",
                "--lora-target-modules",
                "q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj",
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
                self.assertEqual(payload["lora"]["r"], 16)
                self.assertEqual(payload["lora"]["alpha"], 32)
                self.assertEqual(len(payload["lora"]["target_modules"]), 7)
                self.assertFalse((p / "output").exists())

    def test_v5_bundle_integrity_notebook_and_lazy_rank_bm25(self) -> None:
        zip_path = ROOT / "colab" / "kuhp_colab_v5_bundle.zip"
        manifest_path = ROOT / "colab" / "kuhp_colab_v5_bundle.manifest.json"
        nb_path = ROOT / "colab" / "colab_finetune_qwen3_4b_v5.ipynb"
        self.assertTrue(zip_path.is_file(), "V5 bundle ZIP missing")
        self.assertTrue(manifest_path.is_file(), "V5 bundle manifest missing")
        self.assertTrue(nb_path.is_file(), "V5 Colab notebook missing")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["bundle_id"], "kuhp-sft-qwen3-4b-colab-v5-conversational")
        self.assertEqual(manifest["lora"]["r"], 16)
        self.assertEqual(manifest["lora"]["alpha"], 32)
        self.assertEqual(manifest["training_data"]["banned_v3_boilerplate_matches"], 0)
        self.assertEqual(manifest["training_data"]["explicit_article_mention_ratio"], 1.0)
        self.assertEqual(manifest["training_data"]["benchmark_overlap_any"], {"train": 0, "valid": 0})
        self.assertEqual(manifest["training_data"]["split_article_leakage"], 0)

        cand_val = json.loads((ROOT / "data" / "sft" / "candidate" / "v5" / "validation.json").read_text(encoding="utf-8"))
        train_qtypes = cand_val["train_stats"]["by_question_type"]
        total_near_miss = train_qtypes.get("near_miss_hard_negative", 0) + train_qtypes.get("near_miss_missing_core_kuhp", 0)
        self.assertGreaterEqual(total_near_miss, 140)
        self.assertGreaterEqual(train_qtypes.get("near_miss_missing_core_kuhp", 0), 30)
        self.assertGreaterEqual(train_qtypes.get("router_out_of_scope", 0), 75)
        self.assertGreaterEqual(train_qtypes.get("civil_vs_criminal_needs_facts", 0), 18)
        self.assertGreater(cand_val.get("lexical_trap_mining", {}).get("real_retriever_chunks", 0), 1000)

        with zipfile.ZipFile(zip_path) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(json.loads(archive.read("COLAB_BUNDLE.json").decode("utf-8")), manifest)
            for item in manifest["files"]:
                actual = hashlib.sha256(archive.read(item["path"])).hexdigest()
                self.assertEqual(actual, item["sha256"], item["path"])
            retrieval_src = archive.read("src/kuhp_assistant/retrieval.py").decode("utf-8")
            # Confirm rank_bm25 is NOT imported at top level in retrieval.py
            tree = ast.parse(retrieval_src)
            top_imports = [
                node for node in tree.body
                if isinstance(node, (ast.Import, ast.ImportFrom))
            ]
            for node in top_imports:
                if isinstance(node, ast.ImportFrom):
                    self.assertNotEqual(node.module, "rank_bm25")

        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        # The V5 notebook belongs to the trainer inside its own bundle; scripts/train.py has moved on.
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
            ast.parse("\n".join(clean_lines), filename=f"v5_cell_{idx}.py")

        self.assertIn(f"expected_train_script_sha256 = '{train_sha}'", all_code)
        self.assertIn("OWNER_ACCEPTS_AI_REVIEW = False", all_code)
        self.assertIn("RUN_TRAINING = False", all_code)
        self.assertIn("'--lora-rank', '16'", all_code)
        self.assertIn("'--lora-alpha', '32'", all_code)
        self.assertIsNone(re.search(r"v4_bundle|v4_multitask|V4_ARGS|V4_PREFLIGHT|final/v4", all_code))


if __name__ == "__main__":
    unittest.main()
