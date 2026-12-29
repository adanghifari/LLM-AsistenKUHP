"""Validate the SFT V5 candidate dataset and materialize final training files inside Colab."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.chat_engine import PROMPT_VERSION
from kuhp_assistant.rag_snapshot import load_snapshot
from sft_v5_common import (
    V5_LOSS_MASK_MODE,
    V5_MAX_LENGTH,
    measure_completion_only_tokens,
    read_jsonl,
    runtime_v5_prompts,
    serialize_jsonl_row,
    sha256_file,
    sha256_text,
    validate_v5_records,
    write_bytes_if_changed,
)

DEFAULT_INPUT = ROOT / "data" / "sft" / "candidate" / "v5"
DEFAULT_FINAL = ROOT / "data" / "sft" / "final" / "v5"

PINNED_TOKENIZER_AND_TEMPLATE: dict[str, Any] = {
    "id": "Qwen/Qwen3-4B",
    "revision": "1cfa9a7208912126459214e8b04321603b3df60c",
    "tokenizer_json_sha256": "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
    "tokenizer_config_sha256": "d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101",
    "trl_version": "1.20.0",
    "transformers_version": "5.27.1",
    "training_template_sha256": "a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8",
    "loss_mask_mode": V5_LOSS_MASK_MODE,
    "enable_thinking": False,
}


def _write_output(path: Path, value: Any, *, jsonl: bool = False) -> None:
    if jsonl:
        data = b"".join(serialize_jsonl_row(row) for row in value)
    else:
        data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_bytes_if_changed(path, data)


def verify_system_prompts(
    records: list[dict[str, Any]],
    candidate_manifest: dict[str, Any],
    *,
    root: Path = ROOT,
    runtime_prompts: dict[str, str] | None = None,
) -> dict[str, str]:
    """Verify candidate prompt files, manifest hashes, record content, and chat-v10 equivalence."""
    pinned_prompts = candidate_manifest.get("system_prompts")
    if not isinstance(pinned_prompts, dict) or set(pinned_prompts) != {"router", "legal_answer"}:
        raise AssertionError("V5 candidate manifest must pin router and legal_answer system prompts")

    loaded: dict[str, str] = {}
    for task_type, entry in pinned_prompts.items():
        prompt_path = root / entry["path"]
        if not prompt_path.is_file():
            raise AssertionError(f"Missing V5 system prompt file: {prompt_path}")
        actual_hash = sha256_file(prompt_path)
        if actual_hash != entry["sha256"]:
            raise AssertionError(f"V5 system prompt hash mismatch for {task_type}")
        text = prompt_path.read_text(encoding="utf-8")
        if runtime_prompts is not None and text != runtime_prompts[task_type]:
            raise AssertionError(f"V5 system prompt drift vs active chat-v10 runtime for {task_type}")
        loaded[task_type] = text

    if not records:
        raise AssertionError("V5 candidate dataset is empty")
    for row in records:
        task_type = row.get("task_type")
        if task_type not in loaded:
            raise AssertionError(f"Unknown V5 task_type: {task_type}")
        if row["messages"][0]["content"] != loaded[task_type]:
            raise AssertionError(f"System prompt drift in record {row.get('id')} ({task_type})")
    return loaded


def verify_candidate_files(input_dir: Path, candidate_manifest: dict[str, Any]) -> None:
    files = candidate_manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise AssertionError("V5 candidate manifest has no files ledger")
    for name, entry in files.items():
        path = input_dir / name
        if not path.is_file():
            raise AssertionError(f"Missing candidate file: {path}")
        if sha256_file(path) != entry["sha256"]:
            raise AssertionError(f"Candidate file hash mismatch: {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--final-dir", type=Path, default=DEFAULT_FINAL)
    parser.add_argument("--model", type=Path, help="Local pinned Qwen/Qwen3-4B directory")
    parser.add_argument("--static-only", action="store_true", help="Run static/validator checks without tokenizer")
    parser.add_argument(
        "--accept-ai-review",
        action="store_true",
        help="Owner explicitly accepts AI-assisted experimental data after sample & audit review; never claims legal expert review.",
    )
    args = parser.parse_args()

    input_dir = args.input_dir.resolve()
    final_dir = args.final_dir.resolve()
    manifest_path = input_dir / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"V5 candidate manifest not found: {manifest_path}")

    candidate_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verify_candidate_files(input_dir, candidate_manifest)

    rag_chunks_rel = candidate_manifest["rag_chunks_path"]
    rag_chunks_path = ROOT / rag_chunks_rel
    if not rag_chunks_path.is_file() or sha256_file(rag_chunks_path) != candidate_manifest["rag_chunks_sha256"]:
        raise AssertionError("Active RAG chunks hash mismatch vs V5 candidate manifest")

    corpus = load_snapshot()
    live_prompts = runtime_v5_prompts(corpus)
    records = [
        row
        for split_name in ("train", "validation")
        for row in read_jsonl(input_dir / f"{split_name}.jsonl")
    ]
    prompts_by_task = verify_system_prompts(records, candidate_manifest, root=ROOT, runtime_prompts=live_prompts)
    validation = validate_v5_records(records, corpus, prompts_by_task=prompts_by_task)

    split_counts = dict(Counter(row["split"] for row in records))
    task_counts = dict(Counter(row["task_type"] for row in records))
    multi_turn_count = sum(1 for row in records if len(row["messages"]) > 3)

    report: dict[str, Any] = {
        "status": "STATIC_PASS_TOKEN_PENDING",
        "dataset_id": candidate_manifest.get("dataset_id", "kuhp-sft-v5-conversational"),
        "prompt_version": PROMPT_VERSION,
        "loss_mask_mode": V5_LOSS_MASK_MODE,
        "records": len(records),
        "split_counts": split_counts,
        "task_counts": task_counts,
        "multi_turn_rows": multi_turn_count,
        "style_counts": validation["style_counts"],
        "explicit_article_mention_ratio": validation["explicit_article_mention_ratio"],
        "banned_v3_boilerplate_matches": validation["banned_v3_boilerplate_matches"],
        "production_function_checks": validation["production_function_checks"],
        "unique_source_articles": validation["unique_source_articles"],
        "split_article_leakage": validation["split_article_leakage"],
        "benchmark_overlap": validation["benchmark_overlap"],
        "system_prompt_sha256_by_task": validation["system_prompt_sha256_by_task"],
        "runtime_prompt_equivalence_verified": True,
        "runtime_inference_executed": False,
        "hybrid_retrieval_executed": False,
        "independent_legal_review": False,
        "training_started": False,
    }

    if args.static_only:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return

    if not args.model or not args.model.is_dir():
        raise SystemExit("--model must point to the pinned local Qwen3-4B directory.")
    if not args.accept_ai_review:
        raise SystemExit(
            "Owner must acknowledge experimental AI-assisted dataset with --accept-ai-review; legal/expert review remains false."
        )

    pinned = candidate_manifest.get("tokenizer_and_template") or PINNED_TOKENIZER_AND_TEMPLATE
    for package, key in (("transformers", "transformers_version"), ("trl", "trl_version")):
        actual_ver = importlib.metadata.version(package)
        if actual_ver != pinned[key]:
            raise AssertionError(f"{package} version differs from project pin: expected {pinned[key]}, got {actual_ver}")

    for filename, key in (("tokenizer.json", "tokenizer_json_sha256"), ("tokenizer_config.json", "tokenizer_config_sha256")):
        if sha256_file(args.model / filename) != pinned[key]:
            raise AssertionError(f"{filename} hash mismatch vs pinned tokenizer")

    from kuhp_assistant.model import local_huggingface_revision
    from transformers import AutoTokenizer

    actual_revision, _ = local_huggingface_revision(args.model)
    if actual_revision != pinned["revision"]:
        raise AssertionError(f"Model revision mismatch: expected {pinned['revision']}, got {actual_revision}")

    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if not isinstance(tokenizer.chat_template, str) or not tokenizer.chat_template.strip():
        raise AssertionError("Pinned tokenizer has no chat_template")
    if sha256_text(tokenizer.chat_template) != pinned["training_template_sha256"]:
        raise AssertionError("Tokenizer chat_template SHA-256 differs from V5 pin")

    selected: dict[str, list[dict[str, Any]]] = {"train": [], "valid": []}
    ledger: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for row in records:
        total_tokens, completion_tokens = measure_completion_only_tokens(row, tokenizer)
        decision = "excluded_over_budget" if total_tokens > V5_MAX_LENGTH else "selected"
        ledger_entry = {
            "id": row["id"],
            "split": row["split"],
            "task_type": row["task_type"],
            "turns": len(row["messages"]),
            "total_tokens": total_tokens,
            "completion_tokens": completion_tokens,
            "decision": decision,
        }
        ledger.append(ledger_entry)
        if decision == "excluded_over_budget":
            excluded.append(ledger_entry)
            continue

        out_row = dict(row)
        out_row["split"] = "valid" if row["split"] == "validation" else "train"
        out_row["target_token_count"] = total_tokens
        out_row["completion_token_count"] = completion_tokens
        out_row["review_status"] = "ai_pre_review_pass"
        out_row["reviewer_type"] = "ai"
        out_row["reviewed_by"] = "owner-delegated-ai"
        out_row["training_ready"] = True
        selected[out_row["split"]].append(out_row)

    if not selected["train"] or not selected["valid"]:
        raise AssertionError("Empty train or validation split after token filtering")

    selected_max_tokens = max(
        entry["total_tokens"] for entry in ledger if entry["decision"] == "selected"
    )
    report.update(
        {
            "status": "PASS_TECHNICAL_OWNER_AI_EXPERIMENT",
            "selected_counts": {k: len(v) for k, v in selected.items()},
            "selected_task_counts": {
                k: dict(Counter(row["task_type"] for row in v)) for k, v in selected.items()
            },
            "excluded_over_budget": len(excluded),
            "tokenized_records": len(records),
            "max_length": V5_MAX_LENGTH,
            "selected_max_token_count": selected_max_tokens,
            "training_started": False,
            "independent_test_available": False,
            "pending": [
                "independent legal expert review",
                "Colab V5 training & adapter handoff",
                "post-training live chat-v10 and frozen benchmark evaluation",
            ],
        }
    )

    for split_name, split_rows in selected.items():
        _write_output(final_dir / f"{split_name}.jsonl", split_rows, jsonl=True)
    _write_output(final_dir / "token_ledger.jsonl", ledger, jsonl=True)
    _write_output(final_dir / "excluded_over_budget.jsonl", excluded, jsonl=True)
    _write_output(final_dir / "validation.json", report, jsonl=False)

    final_manifest: dict[str, Any] = {
        "dataset_id": "kuhp-sft-v5-conversational",
        "version": "5",
        "status": "ready_for_training",
        "training_ready": True,
        "readiness_scope": "Technical owner-delegated-AI experiment (owner reviewed 25 representative samples + 10-point audit); not legal expert approval or independent evaluation.",
        "approval_mode": "owner_delegated_ai",
        "owner_accepted_ai_review": True,
        "owner_reviewed_sample_count": 25,
        "human_review_performed": False,
        "legal_expert_review_performed": False,
        "prompt_version": PROMPT_VERSION,
        "tokenizer_and_template": pinned,
        "files": {
            f"{split_name}.jsonl": {
                "sha256": sha256_file(final_dir / f"{split_name}.jsonl"),
                "record_count": len(split_rows),
            }
            for split_name, split_rows in selected.items()
        },
        "token_budget": {
            "trainer_max_length": V5_MAX_LENGTH,
            "selected_max_token_count": selected_max_tokens,
            "loss_mask_mode": V5_LOSS_MASK_MODE,
            "measurement": "Pinned Qwen3-4B tokenizer with enable_thinking=False exact prompt/completion prefix check; full records excluded over budget without truncation.",
        },
        "provenance": {
            "system_prompt_sha256": None,
            "system_prompt_sha256_by_task": {
                task_type: sha256_text(text) for task_type, text in sorted(prompts_by_task.items())
            },
            "rag_chunks_path": rag_chunks_rel,
            "rag_chunks_sha256": sha256_file(rag_chunks_path),
            "candidate_manifest_sha256": sha256_file(manifest_path),
            "candidate_validation_sha256": sha256_file(final_dir / "validation.json"),
        },
        "heldout_test": {
            "benchmark_path": "data/eval/benchmark_v2_sft_holdout.jsonl",
            "benchmark_manifest_path": "data/eval/benchmark_v2_sft_holdout_manifest.json",
            "record_count": 148,
            "use_for_training_or_checkpoint_selection": False,
            "use": "legacy regression only; strictly zero overlap with V5 train/valid",
        },
        "independent_legal_review": False,
        "independent_test_available": False,
    }
    _write_output(final_dir / "manifest.json", final_manifest, jsonl=False)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
