"""Check the V6 SFT candidate and write the final training files (run in Colab or locally).

Nothing is dropped here: every candidate row must already fit the trainer's max length. The owner's
acceptance of the AI-made data is required before final files are written; that acceptance is never
a legal-expert review.

Usage:
  python scripts/prepare_sft_v6_colab.py --static-only
  python scripts/prepare_sft_v6_colab.py --model /content/models/Qwen3-4B --accept-ai-review
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
for folder in (SCRIPTS, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from prepare_sft_v5_colab import PINNED_TOKENIZER_AND_TEMPLATE as V5_PIN  # noqa: E402
from sft_v5_common import read_jsonl, runtime_v5_prompts, serialize_jsonl_row, sha256_file, sha256_text, write_bytes_if_changed  # noqa: E402
from sft_v6_common import CANDIDATE_DIR, FINAL_DIR, LOSS_MASK_MODE, PROMPT_VERSION, V6_MAX_LENGTH  # noqa: E402
from validate_sft_v6 import validate  # noqa: E402

PINNED_TOKENIZER_AND_TEMPLATE: dict[str, Any] = {**V5_PIN, "loss_mask_mode": LOSS_MASK_MODE}


def verify_candidate(candidate_dir: Path) -> dict[str, Any]:
    manifest = json.loads((candidate_dir / "manifest.json").read_text(encoding="utf-8"))
    for name, entry in manifest["files"].items():
        if sha256_file(candidate_dir / name) != entry["sha256"]:
            raise AssertionError(f"Candidate file differs from its manifest: {name}")
    if sha256_file(candidate_dir / "validation.json") != manifest["validation_sha256"]:
        raise AssertionError("Candidate validation report differs from its manifest")
    if sha256_file(ROOT / "data" / "rag" / "v2" / "chunks.jsonl") != manifest["inputs"]["rag_chunks_sha256"]:
        raise AssertionError("Source chunks differ from the ones the candidate was built on")
    return manifest


def write_json(path: Path, value: Any) -> None:
    write_bytes_if_changed(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", type=Path, help="Local pinned Qwen/Qwen3-4B folder")
    parser.add_argument("--static-only", action="store_true", help="Check the data without the tokenizer")
    parser.add_argument("--accept-ai-review", action="store_true",
                        help="The owner accepts the AI-made experimental data; this is not a legal-expert review")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

    candidate = verify_candidate(CANDIDATE_DIR)
    records = [row for split in ("train", "valid") for row in read_jsonl(CANDIDATE_DIR / f"{split}.jsonl")]
    if args.static_only:
        report, _ = validate(records, None)
        print(json.dumps({"status": "STATIC_PASS_TOKEN_PENDING", **report}, ensure_ascii=False, indent=2))
        return
    if not args.model or not args.model.is_dir():
        raise SystemExit("--model must point to the pinned local Qwen3-4B folder.")
    if not args.accept_ai_review:
        raise SystemExit("The owner must accept the AI-made experimental data with --accept-ai-review.")

    pin = PINNED_TOKENIZER_AND_TEMPLATE
    for package, key in (("transformers", "transformers_version"), ("trl", "trl_version")):
        if importlib.metadata.version(package) != pin[key]:
            raise AssertionError(f"{package} is not the pinned version {pin[key]}")
    for filename, key in (("tokenizer.json", "tokenizer_json_sha256"), ("tokenizer_config.json", "tokenizer_config_sha256")):
        if sha256_file(args.model / filename) != pin[key]:
            raise AssertionError(f"{filename} differs from the pinned tokenizer")
    from kuhp_assistant.model import local_huggingface_revision
    from transformers import AutoTokenizer

    if local_huggingface_revision(args.model)[0] != pin["revision"]:
        raise AssertionError("Model revision differs from the pin")
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if sha256_text(tokenizer.chat_template or "") != pin["training_template_sha256"]:
        raise AssertionError("Chat template differs from the pin")

    report, tokens = validate(records, tokenizer)
    by_id = {entry["id"]: entry for entry in tokens}
    selected: dict[str, list[dict[str, Any]]] = {"train": [], "valid": []}
    for row in records:
        selected[row["split"]].append({
            **row,
            "target_token_count": by_id[row["id"]]["total_tokens"],
            "completion_token_count": by_id[row["id"]]["completion_tokens"],
            "review_status": "ai_pre_review_pass",
            "reviewer_type": "ai",
            "reviewed_by": "owner-delegated-ai",
            "training_ready": True,
        })
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    for split, rows in selected.items():
        write_bytes_if_changed(FINAL_DIR / f"{split}.jsonl", b"".join(serialize_jsonl_row(row) for row in rows))
    write_bytes_if_changed(FINAL_DIR / "token_ledger.jsonl", b"".join(serialize_jsonl_row(entry) for entry in tokens))
    validation = {
        "status": "PASS_TECHNICAL_OWNER_AI_EXPERIMENT",
        **report,
        "selected_counts": {split: len(rows) for split, rows in selected.items()},
        "selected_task_counts": {split: dict(Counter(r["task_type"] for r in rows)) for split, rows in selected.items()},
        "excluded_over_budget": 0,
        "training_started": False,
    }
    write_json(FINAL_DIR / "validation.json", validation)
    prompts = runtime_v5_prompts()
    manifest = {
        "dataset_id": "kuhp-sft-v6-conversational",
        "version": "6",
        "status": "ready_for_training",
        "training_ready": True,
        "readiness_scope": "Technical experiment accepted by the owner; data made by fixed rules from V5 and an "
        "AI-written team table. Not a legal-expert review.",
        "approval_mode": "owner_delegated_ai",
        "owner_accepted_ai_review": True,
        "human_review_performed": False,
        "legal_expert_review_performed": False,
        "prompt_version": PROMPT_VERSION,
        "tokenizer_and_template": pin,
        "files": {
            f"{split}.jsonl": {"sha256": sha256_file(FINAL_DIR / f"{split}.jsonl"), "record_count": len(rows)}
            for split, rows in selected.items()
        },
        "token_budget": {
            "trainer_max_length": V6_MAX_LENGTH,
            "selected_max_token_count": max(entry["total_tokens"] for entry in tokens),
            "loss_mask_mode": LOSS_MASK_MODE,
            "measurement": "Pinned Qwen3-4B tokenizer, enable_thinking=False, exact prompt/completion prefix check; "
            "no row over budget.",
        },
        "provenance": {
            "system_prompt_sha256": None,
            "system_prompt_sha256_by_task": {task: sha256_text(text) for task, text in sorted(prompts.items())},
            "rag_chunks_path": "data/rag/v2/chunks.jsonl",
            "rag_chunks_sha256": candidate["inputs"]["rag_chunks_sha256"],
            "candidate_manifest_sha256": sha256_file(CANDIDATE_DIR / "manifest.json"),
            "candidate_validation_sha256": sha256_file(FINAL_DIR / "validation.json"),
        },
        "heldout_test": {
            "benchmark_path": "data/eval/benchmark_v2_sft_holdout.jsonl",
            "benchmark_manifest_path": "data/eval/benchmark_v2_sft_holdout_manifest.json",
            "record_count": 148,
            "use_for_training_or_checkpoint_selection": False,
            "use": "legacy regression only; its questions are not in V6 train/valid",
        },
        "checkpoint_selection": "data/eval/lay_dev_v1.jsonl (lay_final_v1 is used once, after selection)",
        "independent_legal_review": False,
    }
    write_json(FINAL_DIR / "manifest.json", manifest)
    print(json.dumps(validation, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
