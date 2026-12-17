"""Validate promoted final SFT files, provenance, review marks, and heldout separation."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FINAL = ROOT / "data/sft/final/v1"
CANDIDATE = ROOT / "data/sft/candidate/v2"
CANDIDATE_AUDIT = ROOT / "audit/sft_curation_v2"
RAG = ROOT / "data/rag/v2"
BENCHMARK_V1 = ROOT / "data/eval/benchmark_v1_frozen.jsonl"
BENCHMARK_V2 = ROOT / "data/eval/benchmark_v2_sft_holdout.jsonl"
BENCHMARK_V2_MANIFEST = ROOT / "data/eval/benchmark_v2_sft_holdout_manifest.json"
REPORT = ROOT / "audit/sft_curation_v2/final_validation.json"
errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            fail(f"Blank JSONL line: {path.relative_to(ROOT)}:{line_number}")
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            fail(f"Invalid JSON: {path.relative_to(ROOT)}:{line_number}: {exc}")
            continue
        if not isinstance(value, dict):
            fail(f"Expected JSON object: {path.relative_to(ROOT)}:{line_number}")
            continue
        rows.append(value)
    return rows


def canonical(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def main() -> int:
    manifest_path = FINAL / "manifest.json"
    if not manifest_path.is_file():
        fail("Final SFT manifest is missing.")
        return finish({})
    manifest = read_json(manifest_path)
    candidate_manifest_path = CANDIDATE / "manifest.json"
    candidate_manifest = read_json(candidate_manifest_path)
    candidate_validation = read_json(CANDIDATE_AUDIT / "validation.json")
    if candidate_validation.get("status") != "PASS":
        fail("Candidate v2 full validation did not pass.")
    if candidate_validation.get("provenance", {}).get("candidate_manifest_sha256") != sha256_file(candidate_manifest_path):
        fail("Candidate validation report hash is stale.")
    if manifest.get("training_ready") is not True or manifest.get("status") != "ready_for_training":
        fail("Final manifest does not mark the dataset data-ready.")
    if manifest.get("approval_mode") != "owner_delegated_ai" or manifest.get("owner_accepted_ai_review") is not True:
        fail("Final manifest is missing the delegated AI approval record.")
    if manifest.get("human_review_performed") is not False or manifest.get("legal_expert_review_performed") is not False:
        fail("Final manifest must accurately report review type.")
    if manifest.get("provenance", {}).get("candidate_manifest_sha256") != sha256_file(candidate_manifest_path):
        fail("Final data does not match the active candidate manifest.")
    if manifest.get("provenance", {}).get("candidate_validation_sha256") != sha256_file(CANDIDATE_AUDIT / "validation.json"):
        fail("Final manifest is not bound to the candidate validation report.")
    snapshot_manifest = read_json(RAG / "manifest.json")
    snapshot_hash = snapshot_manifest["output_sha256"]["chunks.jsonl"]
    if manifest.get("provenance", {}).get("rag_chunks_sha256") != snapshot_hash:
        fail("Final data is not bound to the active RAG snapshot.")

    if (FINAL / "test.jsonl").exists():
        fail("SFT test data must stay outside the training directory.")
    split_rows: dict[str, list[dict[str, Any]]] = {}
    candidate_rows: dict[str, dict[str, Any]] = {}
    metadata_fields = {
        "review_status", "reviewed_by", "reviewer_type",
        "owner_accepted_ai_review", "review_notes",
    }
    for split in ("train", "valid"):
        final_path = FINAL / f"{split}.jsonl"
        candidate_path = CANDIDATE / f"{split}.jsonl"
        if not final_path.is_file() or not candidate_path.is_file():
            fail(f"Missing {split} split in final or candidate dataset.")
            continue
        rows = read_jsonl(final_path)
        source_rows = read_jsonl(candidate_path)
        split_rows[split] = rows
        if len(rows) != len(source_rows):
            fail(f"{split} count differs from candidate source.")
        expected_hash = manifest.get("files", {}).get(f"{split}.jsonl", {}).get("sha256")
        if expected_hash != sha256_file(final_path):
            fail(f"{split} hash differs from final manifest.")
        if len(rows) != manifest.get("files", {}).get(f"{split}.jsonl", {}).get("record_count"):
            fail(f"{split} record count differs from final manifest.")
        for line_number, row in enumerate(rows, 1):
            candidate = source_rows[line_number - 1] if line_number <= len(source_rows) else None
            if row.get("split") != split:
                fail(f"{split}:{line_number}: wrong split label.")
            if row.get("review_status") != "ai_pre_review_pass":
                fail(f"{split}:{line_number}: missing delegated AI review status.")
            if row.get("reviewed_by") != "owner-delegated-ai" or row.get("reviewer_type") != "ai":
                fail(f"{split}:{line_number}: reviewer provenance missing or misleading.")
            if row.get("owner_accepted_ai_review") is not True:
                fail(f"{split}:{line_number}: owner acceptance metadata missing.")
            if row.get("target_token_count", 0) > manifest.get("token_budget", {}).get("trainer_max_length", 0):
                fail(f"{split}:{line_number}: target exceeds the trainer token limit.")
            if not isinstance(row.get("messages"), list) or [m.get("role") for m in row["messages"]] != ["system", "user", "assistant"]:
                fail(f"{split}:{line_number}: invalid chat message schema.")
            if candidate is not None:
                final_core = {key: value for key, value in row.items() if key not in metadata_fields}
                candidate_core = {key: value for key, value in candidate.items() if key not in metadata_fields}
                if canonical(final_core) != canonical(candidate_core):
                    fail(f"{split}:{line_number}: promoted content differs from validated candidate.")
                if row.get("id") in candidate_rows:
                    fail(f"Duplicate candidate ID in final dataset: {row.get('id')}")
                candidate_rows[row["id"]] = row

    train_rows = split_rows.get("train", [])
    valid_rows = split_rows.get("valid", [])
    train_articles = {str(row.get("source_article")).upper() for row in train_rows}
    valid_articles = {str(row.get("source_article")).upper() for row in valid_rows}
    if train_articles & valid_articles:
        fail("Article leakage between final train and validation splits.")
    observed_counts = {"train": len(train_rows), "valid": len(valid_rows)}
    if observed_counts != {k: manifest.get("counts", {}).get(k) for k in ("train", "valid")}:
        fail("Final split counts differ from manifest.")

    from kuhp_assistant.rag_snapshot import load_snapshot

    snapshot = load_snapshot(RAG)
    evidence_by_id = {item.id: item for item in snapshot.evidence}
    cases_v1 = read_jsonl(BENCHMARK_V1)
    benchmark_articles = set()
    for case in cases_v1:
        for evidence_id in case.get("gold_evidence_ids", []):
            item = evidence_by_id.get(evidence_id)
            if item and item.article:
                benchmark_articles.add(str(item.article).upper())
    if (train_articles | valid_articles) & benchmark_articles:
        fail("Final SFT overlaps broad benchmark v1 articles.")

    benchmark_v2_manifest = read_json(BENCHMARK_V2_MANIFEST)
    if sha256_file(BENCHMARK_V2) != benchmark_v2_manifest.get("cases_sha256"):
        fail("Heldout benchmark v2 hash mismatch.")
    cases_v2 = read_jsonl(BENCHMARK_V2)
    test_rows = read_jsonl(CANDIDATE / "test.jsonl")
    if len(cases_v2) != len(test_rows) or len(cases_v2) != manifest.get("counts", {}).get("heldout_test_reserved_for_ab"):
        fail("Heldout benchmark count differs from the candidate test split.")
    if benchmark_v2_manifest.get("sft_candidate_manifest_sha256") != sha256_file(candidate_manifest_path):
        fail("Heldout benchmark v2 was built from a different candidate version.")
    if (train_articles | valid_articles) & {str(case.get("source_article")).upper() for case in cases_v2}:
        fail("Heldout A/B articles overlap final train or validation.")
    if manifest.get("heldout_test", {}).get("cases_sha256") != benchmark_v2_manifest.get("cases_sha256"):
        fail("Final manifest heldout benchmark hash mismatch.")
    if manifest.get("heldout_test", {}).get("use_for_training_or_checkpoint_selection") is not False:
        fail("Heldout benchmark must be marked evaluation-only.")

    report = {
        "status": "PASS" if not errors else "FAIL",
        "training_ready": not errors,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "train_validation_counts": observed_counts,
        "candidate_eligible_records": candidate_manifest.get("eligible_one_chunk_runtime_compatible_records"),
        "heldout_cases": len(cases_v2),
        "heldout_articles": len({str(row.get("source_article")).upper() for row in cases_v2}),
        "benchmark_v1_article_overlap": sorted((train_articles | valid_articles) & benchmark_articles),
        "errors": errors,
        "limitations": [
            "This gate validates exact transfer from the validated candidate; it does not claim human/legal-expert review.",
            "No fine-tuning or QLoRA hardware smoke run was executed.",
        ],
    }
    return finish(report)


def finish(report: dict[str, Any]) -> int:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({key: report[key] for key in ("status", "training_ready", "train_validation_counts", "candidate_eligible_records", "heldout_cases", "errors") if key in report}, ensure_ascii=False, indent=2))
    return 0 if report.get("status") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
