"""Freeze a benchmark after human review or explicitly owner-delegated AI pre-review."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DRAFT = ROOT / "data" / "eval" / "benchmark_v1_draft.jsonl"
DEFAULT_DRAFT_MANIFEST = ROOT / "data" / "eval" / "benchmark_v1_draft_manifest.json"
DEFAULT_OUTPUT = ROOT / "data" / "eval" / "benchmark_v1_frozen.jsonl"
DEFAULT_OUTPUT_MANIFEST = ROOT / "data" / "eval" / "benchmark_v1_frozen_manifest.json"
DEFAULT_AI_REVIEW_MANIFEST = ROOT / "data" / "eval" / "benchmark_v1_ai_pre_review_manifest.json"
SNAPSHOT = ROOT / "data" / "rag" / "v2"
SFT_CANDIDATE = ROOT / "data" / "sft" / "candidate" / "v1"
SFT_FINAL = ROOT / "data" / "sft" / "final" / "v1"

MINIMUM_CATEGORY_COUNTS = {
    "exact_article_lookup": 50,
    "plain_language_lookup": 10,
    "comparison": 3,
    "needs_facts": 5,
    "out_of_scope": 8,
    "unknown_article": 2,
    "unsupported_time": 3,
    "effective_date_boundary": 1,
}
ALLOWED_STATUSES = {"supported", "needs_facts", "out_of_scope", "unsupported_time"}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON at {path}:{line_number}: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"Expected JSON object at {path}:{line_number}")
        rows.append(row)
    return rows


def article_from_evidence_id(value: str, chunks_by_id: dict[str, dict[str, Any]] | None = None) -> str | None:
    chunk = chunks_by_id.get(value) if chunks_by_id else None
    if chunk and chunk.get("article") is not None:
        return str(chunk["article"])
    match = re.match(r"^rag-v2:article:([^:]+):", value)
    return match.group(1) if match else None


def articles_used_by_sft(paths: list[Path], chunks_by_id: dict[str, dict[str, Any]]) -> set[str]:
    articles: set[str] = set()
    for path in paths:
        if not path.is_file():
            continue
        for row in read_jsonl(path):
            for evidence_id in row.get("evidence_ids", []):
                article = article_from_evidence_id(evidence_id, chunks_by_id)
                if article:
                    articles.add(article)
    return articles


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", type=Path, default=DEFAULT_DRAFT)
    parser.add_argument("--draft-manifest", type=Path, default=DEFAULT_DRAFT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--output-manifest", type=Path, default=DEFAULT_OUTPUT_MANIFEST)
    parser.add_argument(
        "--approval-mode",
        choices=("human", "owner_delegated_ai"),
        default="human",
        help="Use recorded human approvals, or the project owner's explicit AI-review delegation.",
    )
    parser.add_argument("--ai-review-manifest", type=Path, default=DEFAULT_AI_REVIEW_MANIFEST)
    args = parser.parse_args()

    if args.output.exists() or args.output_manifest.exists():
        raise SystemExit("Frozen output already exists; choose new paths to preserve benchmark history.")
    draft_manifest = json.loads(args.draft_manifest.read_text(encoding="utf-8"))
    if draft_manifest.get("status") != "marked_archive":
        raise SystemExit("Input manifest must describe a marked archive draft.")
    cases = read_jsonl(args.draft)
    if len(cases) != draft_manifest.get("case_count"):
        raise SystemExit("Draft row count differs from its manifest.")
    if len({case.get("id") for case in cases}) != len(cases):
        raise SystemExit("Case IDs are missing or duplicated.")

    ai_review_manifest = None
    if args.approval_mode == "owner_delegated_ai":
        ai_review_manifest = json.loads(args.ai_review_manifest.read_text(encoding="utf-8"))
        if ai_review_manifest.get("status") != "pass":
            raise SystemExit("AI pre-review manifest must have status 'pass'.")
        if ai_review_manifest.get("owner_waived_human_review") is not True:
            raise SystemExit("AI freeze requires the project owner's recorded waiver of row-by-row human review.")
        if ai_review_manifest.get("draft_sha256") != sha256_file(args.draft):
            raise SystemExit("AI pre-review manifest points to a different draft hash.")
        if ai_review_manifest.get("case_count") != len(cases):
            raise SystemExit("AI pre-review manifest case count differs from the draft.")
        checks = ai_review_manifest.get("consistency_checks", {})
        if checks.get("passed") != checks.get("total") or checks.get("total") != 18:
            raise SystemExit("AI pre-review manifest does not record all 18 consistency checks as passing.")

    chunks = read_jsonl(SNAPSHOT / "chunks.jsonl")
    chunks_by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    snapshot_manifest = json.loads((SNAPSHOT / "manifest.json").read_text(encoding="utf-8"))
    corpus_hash = snapshot_manifest["output_sha256"]["chunks.jsonl"]
    if draft_manifest.get("corpus_chunks_sha256") != corpus_hash:
        raise SystemExit("Draft points to a different RAG snapshot; rebuild/review it before freezing.")
    if args.approval_mode == "owner_delegated_ai" and ai_review_manifest.get("corpus_chunks_sha256") != corpus_hash:
        raise SystemExit("AI pre-review manifest points to a different RAG snapshot.")

    candidate_files = [SFT_CANDIDATE / name for name in ("train.jsonl", "valid.jsonl", "test.jsonl")]
    final_files = sorted(SFT_FINAL.glob("*.jsonl")) if SFT_FINAL.exists() else []
    sft_articles = articles_used_by_sft(candidate_files + final_files, chunks_by_id)
    case_ids: set[str] = set()
    article_overlap: set[str] = set()
    categories: Counter[str] = Counter()
    reviewers: Counter[str] = Counter()

    for case in cases:
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in case_ids:
            raise SystemExit(f"Invalid or duplicate case id: {case_id!r}")
        case_ids.add(case_id)
        categories[case.get("category", "")] += 1
        required = {"question", "expected_status", "gold_evidence_ids", "source_article_ids", "review_criteria", "review_guidance", "review_status", "reviewed_by"}
        missing = required - case.keys()
        if missing:
            raise SystemExit(f"Case {case_id} missing fields: {sorted(missing)}")
        if not isinstance(case["question"], str) or not case["question"].strip():
            raise SystemExit(f"Case {case_id} has no question text.")
        if case["expected_status"] not in ALLOWED_STATUSES:
            raise SystemExit(f"Case {case_id} has an unsupported expected_status.")
        if args.approval_mode == "human":
            if case["review_status"] != "approved":
                raise SystemExit(f"Case {case_id} is not approved by a human reviewer.")
            if not isinstance(case["reviewed_by"], str) or not case["reviewed_by"].strip():
                raise SystemExit(f"Case {case_id} has no human reviewer recorded.")
        elif case["review_status"] != "marked":
            raise SystemExit(f"AI freeze expects the archived source draft to remain marked for {case_id}.")
        if not isinstance(case["review_criteria"], list) or not case["review_criteria"]:
            raise SystemExit(f"Case {case_id} has no review criteria.")
        if not isinstance(case["gold_evidence_ids"], list) or len(set(case["gold_evidence_ids"])) != len(case["gold_evidence_ids"]):
            raise SystemExit(f"Case {case_id} has invalid or duplicate gold evidence IDs.")
        if case["expected_status"] in {"supported", "needs_facts"} and not case["gold_evidence_ids"]:
            raise SystemExit(f"Case {case_id} needs gold evidence.")
        if case["expected_status"] in {"out_of_scope", "unsupported_time"} and case["gold_evidence_ids"]:
            raise SystemExit(f"Negative control {case_id} must not carry gold evidence IDs.")

        gold_articles: set[str] = set()
        for evidence_id in case["gold_evidence_ids"]:
            chunk = chunks_by_id.get(evidence_id)
            if chunk is None:
                raise SystemExit(f"Case {case_id} references unknown evidence: {evidence_id}")
            if case["expected_status"] in {"supported", "needs_facts"} and chunk.get("legal_status") != "in_force_as_of_snapshot":
                raise SystemExit(f"Case {case_id} references evidence outside current legal status: {evidence_id}")
            article = article_from_evidence_id(evidence_id, chunks_by_id)
            if article:
                gold_articles.add(article)
        declared_articles = set(case["source_article_ids"])
        if case["expected_status"] in {"supported", "needs_facts"} and declared_articles != gold_articles:
            raise SystemExit(f"Case {case_id} source_article_ids do not match gold evidence articles.")
        if case["expected_status"] in {"out_of_scope", "unsupported_time"} and declared_articles:
            raise SystemExit(f"Negative control {case_id} must have an empty source_article_ids list.")
        overlap = declared_articles & sft_articles
        article_overlap.update(overlap)
        if overlap:
            raise SystemExit(f"SFT article leakage in case {case_id}: {sorted(overlap)}")
        if args.approval_mode == "human":
            reviewers[case["reviewed_by"].strip()] += 1

    missing_coverage = {
        category: {"actual": categories[category], "required": minimum}
        for category, minimum in MINIMUM_CATEGORY_COUNTS.items()
        if categories[category] < minimum
    }
    if missing_coverage:
        raise SystemExit(f"Benchmark coverage gate failed: {json.dumps(missing_coverage, ensure_ascii=False)}")

    draft_bytes = args.draft.read_bytes()
    output_cases = cases
    if args.approval_mode == "owner_delegated_ai":
        output_cases = []
        for case in cases:
            frozen_case = dict(case)
            frozen_case["review_status"] = "ai_pre_review_pass"
            frozen_case["reviewed_by"] = "Codex AI"
            frozen_case["reviewer_type"] = "ai"
            frozen_case["owner_accepted_ai_review"] = True
            frozen_case["review_notes"] = (
                "AI pre-review PASS accepted by project owner; human row review waived. "
                "See benchmark_v1_ai_pre_review_manifest.json."
            )
            output_cases.append(frozen_case)
        reviewers["Codex AI"] = len(output_cases)
    frozen_bytes = "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in output_cases).encode("utf-8")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output_manifest.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(frozen_bytes)
    frozen_manifest = {
        "benchmark_id": draft_manifest.get("benchmark_id"),
        "status": "frozen",
        "frozen_on": date.today().isoformat(),
        "cases_file": args.output.name,
        "cases_sha256": sha256_file(args.output),
        "case_count": len(cases),
        "category_counts": dict(sorted(categories.items())),
        "reviewer_case_counts": dict(sorted(reviewers.items())),
        "approval_mode": args.approval_mode,
        "owner_accepted_ai_review": args.approval_mode == "owner_delegated_ai",
        "ai_pre_review_manifest_sha256": sha256_file(args.ai_review_manifest) if args.approval_mode == "owner_delegated_ai" else None,
        "case_review_status": "ai_pre_review_pass" if args.approval_mode == "owner_delegated_ai" else "approved",
        "human_review_required": args.approval_mode == "human",
        "corpus_chunks_sha256": corpus_hash,
        "snapshot_date": snapshot_manifest["snapshot_date"],
        "sft_candidate_manifest_sha256": sha256_file(SFT_CANDIDATE / "manifest.json"),
        "final_sft_files_checked": [str(path.relative_to(ROOT)) for path in final_files],
        "sft_article_overlap": sorted(article_overlap),
        "source_draft_manifest_sha256": sha256_file(args.draft_manifest),
        "reviewed_draft_sha256": sha256_bytes(draft_bytes),
        "source_quality_screen": draft_manifest.get("source_quality_screen"),
        "review_gate": (
            "Owner-delegated AI pre-review PASS; original draft and CSV retain marked as archived labels, not blockers."
            if args.approval_mode == "owner_delegated_ai"
            else "All benchmark cases recorded as approved by human reviewers; re-check article holdout before any future SFT promotion/training."
        ),
    }
    args.output_manifest.write_text(json.dumps(frozen_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": frozen_manifest["status"], "cases": len(cases), "categories": frozen_manifest["category_counts"], "sft_article_overlap": sorted(article_overlap), "output": str(args.output), "manifest": str(args.output_manifest)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
