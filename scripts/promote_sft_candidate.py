"""Promote a fully validated SFT candidate under the owner's delegated AI-review policy."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/sft/candidate/v2"
CANDIDATE_AUDIT = ROOT / "audit/sft_curation_v2"
FINAL = ROOT / "data/sft/final/v1"
EVAL_BENCHMARK = ROOT / "data/eval/benchmark_v2_sft_holdout.jsonl"
EVAL_MANIFEST = ROOT / "data/eval/benchmark_v2_sft_holdout_manifest.json"
RAG = ROOT / "data/rag/v2"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise SystemExit(f"Blank JSONL line at {path}:{line_number}")
        row = json.loads(line)
        if not isinstance(row, dict):
            raise SystemExit(f"Expected JSON object at {path}:{line_number}")
        rows.append(row)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    for name in ("train.jsonl", "valid.jsonl", "manifest.json"):
        if (FINAL / name).exists():
            raise SystemExit(f"Refusing to overwrite final SFT artifact: {FINAL / name}")
    validation = read_json(CANDIDATE_AUDIT / "validation.json")
    if validation.get("status") != "PASS" or validation.get("training_ready") is not False:
        raise SystemExit("Candidate v2 must pass full validation before promotion.")
    candidate_manifest_path = CANDIDATE / "manifest.json"
    candidate_manifest = read_json(candidate_manifest_path)
    candidate_hash = sha256_file(candidate_manifest_path)
    if validation.get("provenance", {}).get("candidate_manifest_sha256") != candidate_hash:
        raise SystemExit("Validation report does not match the current candidate manifest.")
    if candidate_manifest.get("provenance", {}).get("snapshot_chunks_sha256") != read_json(RAG / "manifest.json")["output_sha256"]["chunks.jsonl"]:
        raise SystemExit("Candidate is bound to a different RAG snapshot.")
    benchmark_manifest = read_json(EVAL_MANIFEST)
    if benchmark_manifest.get("status") != "frozen":
        raise SystemExit("Heldout A/B benchmark is not frozen.")
    if sha256_file(EVAL_BENCHMARK) != benchmark_manifest.get("cases_sha256"):
        raise SystemExit("Heldout A/B benchmark hash mismatch.")
    if benchmark_manifest.get("sft_candidate_manifest_sha256") != candidate_hash:
        raise SystemExit("Heldout benchmark was not built from the current candidate.")
    if validation.get("candidate_benchmark_article_overlap"):
        raise SystemExit("Candidate overlaps broad benchmark v1 articles.")

    train = read_jsonl(CANDIDATE / "train.jsonl")
    valid = read_jsonl(CANDIDATE / "valid.jsonl")
    test = read_jsonl(CANDIDATE / "test.jsonl")
    benchmark_cases = read_jsonl(EVAL_BENCHMARK)
    if len(test) != len(benchmark_cases):
        raise SystemExit("Heldout benchmark count differs from the SFT test split.")
    test_ids = {row["id"] for row in test}
    if {case.get("source_candidate_id") for case in benchmark_cases} != test_ids:
        raise SystemExit("Heldout benchmark does not cover the SFT test split exactly.")
    train_articles = {str(row["source_article"]).upper() for row in train}
    valid_articles = {str(row["source_article"]).upper() for row in valid}
    test_articles = {str(row["source_article"]).upper() for row in test}
    if train_articles & valid_articles or train_articles & test_articles or valid_articles & test_articles:
        raise SystemExit("Article leakage detected across the SFT splits.")

    promoted_at = datetime.now(timezone.utc).isoformat()
    promoted = {}
    for split, rows in (("train", train), ("valid", valid)):
        prepared = []
        for original in rows:
            row = dict(original)
            row["review_status"] = "ai_pre_review_pass"
            row["reviewed_by"] = "owner-delegated-ai"
            row["reviewer_type"] = "ai"
            row["owner_accepted_ai_review"] = True
            row["review_notes"] = (
                "Lulus validator deterministik per-record terhadap QnA sumber, teks/bukti verified_source "
                "pada snapshot aktif, schema runtime, split, dan template/tokenizer. Status AI terdelegasi; "
                "bukan review manusia atau pendapat ahli hukum."
            )
            prepared.append(row)
        promoted[split] = prepared

    write_jsonl(FINAL / "train.jsonl", promoted["train"])
    write_jsonl(FINAL / "valid.jsonl", promoted["valid"])
    system_prompt = promoted["train"][0]["messages"][0]["content"] if promoted["train"] else ""
    manifest = {
        "dataset_id": "kuhp_sft_final_v1",
        "version": "final-v1",
        "status": "ready_for_training",
        "training_ready": True,
        "readiness_scope": "Data/schema/provenance gate only. No training or GPU QLoRA smoke run was executed.",
        "approval_mode": "owner_delegated_ai",
        "owner_accepted_ai_review": True,
        "human_review_performed": False,
        "legal_expert_review_performed": False,
        "review_method": "All promoted rows passed deterministic full-corpus validation after owner delegated AI review. No generative answers were used to form the supported targets.",
        "promoted_at_utc": promoted_at,
        "source_qna_records": candidate_manifest["raw_qna_records"],
        "candidate_eligible_records": candidate_manifest["eligible_one_chunk_runtime_compatible_records"],
        "selected_records_including_heldout": candidate_manifest["selected_records"],
        "train_validation_records": len(train) + len(valid),
        "counts": {
            "train": len(train),
            "valid": len(valid),
            "heldout_test_reserved_for_ab": len(test),
            "heldout_test_articles": len(test_articles),
        },
        "files": {
            "train.jsonl": {
                "sha256": sha256_file(FINAL / "train.jsonl"),
                "record_count": len(promoted["train"]),
                "use_for_gradient_training": True,
            },
            "valid.jsonl": {
                "sha256": sha256_file(FINAL / "valid.jsonl"),
                "record_count": len(promoted["valid"]),
                "use_for_checkpoint_selection_only": True,
            },
        },
        "heldout_test": {
            "benchmark_path": "data/eval/benchmark_v2_sft_holdout.jsonl",
            "benchmark_manifest_path": "data/eval/benchmark_v2_sft_holdout_manifest.json",
            "record_count": len(test),
            "article_count": len(test_articles),
            "cases_sha256": benchmark_manifest["cases_sha256"],
            "candidate_test_sha256": benchmark_manifest["sft_candidate_test_sha256"],
            "use_for_training_or_checkpoint_selection": False,
        },
        "provenance": {
            "source_qna_path": "data/sft/source/v1/qna_kuhp_2012.jsonl",
            "source_qna_sha256": candidate_manifest["provenance"]["source_qna_sha256"],
            "source_qna_import_snapshot_chunks_sha256": candidate_manifest["provenance"]["source_import_snapshot_chunks_sha256"],
            "rag_snapshot_date": candidate_manifest["provenance"]["snapshot_date"],
            "rag_chunks_sha256": candidate_manifest["provenance"]["snapshot_chunks_sha256"],
            "rag_manifest_sha256": candidate_manifest["provenance"]["snapshot_manifest_sha256"],
            "candidate_manifest_sha256": candidate_hash,
            "candidate_validation_sha256": sha256_file(CANDIDATE_AUDIT / "validation.json"),
            "sft_holdout_benchmark_manifest_sha256": sha256_file(EVAL_MANIFEST),
            "system_prompt_sha256": sha256_text(system_prompt),
        },
        "tokenizer_and_template": candidate_manifest["tokenizer"],
        "token_budget": candidate_manifest["token_budget"],
        "split_policy": candidate_manifest["split_policy"],
        "benchmark_v1_reserved_articles": candidate_manifest["benchmark_v1_reserved_articles"],
        "excluded_source_rows": candidate_manifest["excluded_reason_counts"],
        "limitations": [
            "The promoted examples are supported direct statute-lookups; the source does not provide representative negative, clarification, comparison, or legal-reasoning examples.",
            "The heldout test split is not copied into the final training directory and must remain evaluation-only.",
            "Machine/source checks and owner-delegated AI review do not prove legal accuracy or replace a legal expert.",
            "Source Q&A distribution license is not independently established in the local import metadata.",
            "GPU memory/time for 4-bit QLoRA at length 1,024 remains unverified; this data-ready status does not claim a successful training run.",
        ],
    }
    (FINAL / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": manifest["status"],
        "training_ready": manifest["training_ready"],
        "train": len(train),
        "valid": len(valid),
        "heldout_test": len(test),
        "candidate_eligible": candidate_manifest["eligible_one_chunk_runtime_compatible_records"],
        "active_snapshot_hash": manifest["provenance"]["rag_chunks_sha256"],
        "benchmark_hash": benchmark_manifest["cases_sha256"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
