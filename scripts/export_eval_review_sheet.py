"""Export the benchmark draft to a four-session CSV review sheet for Excel."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "data" / "eval" / "benchmark_v1_draft.jsonl"
DEFAULT_OUTPUT = ROOT / "data" / "eval" / "benchmark_v1_review_sheet.csv"
CONTENT_FIELDS = (
    "id", "question", "expected_status", "gold_evidence_ids", "category",
    "source_article_ids", "review_criteria", "review_guidance",
)
CSV_FIELDS = (
    "review_session", "id", "question", "expected_status", "category",
    "gold_evidence_ids", "source_article_ids", "review_criteria", "review_guidance",
    "review_status", "reviewed_by", "review_notes", "decision", "row_sha256",
)


def case_digest(case: dict) -> str:
    stable = {field: case.get(field) for field in CONTENT_FIELDS}
    serialized = json.dumps(stable, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--sessions", type=int, default=4)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.sessions < 1:
        parser.error("--sessions must be at least one")
    if args.output.exists() and not args.overwrite:
        raise SystemExit(f"Refusing to overwrite existing review sheet: {args.output}")

    cases = [json.loads(line) for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip()]
    session_for: dict[str, str] = {}
    counts = [0] * args.sessions
    by_category: dict[str, list[dict]] = defaultdict(list)
    for case in cases:
        by_category[case.get("category", "uncategorized")].append(case)
    # Distribute each category across sessions so each reviewer gets a mix.
    for category in sorted(by_category):
        for case in by_category[category]:
            session_index = min(range(args.sessions), key=lambda index: (counts[index], index))
            session_for[case["id"]] = f"session_{session_index + 1:02d}"
            counts[session_index] += 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for case in cases:
            writer.writerow({
                "review_session": session_for[case["id"]],
                "id": case["id"],
                "question": case["question"],
                "expected_status": case["expected_status"],
                "category": case["category"],
                "gold_evidence_ids": json.dumps(case["gold_evidence_ids"], ensure_ascii=False),
                "source_article_ids": json.dumps(case["source_article_ids"], ensure_ascii=False),
                "review_criteria": json.dumps(case["review_criteria"], ensure_ascii=False),
                "review_guidance": case["review_guidance"],
                "review_status": case["review_status"],
                "reviewed_by": case.get("reviewed_by") or "",
                "review_notes": case.get("review_notes") or "",
                "decision": "",
                "row_sha256": case_digest(case),
            })
    summary = Counter(session_for.values())
    print(json.dumps({"rows": len(cases), "sessions": dict(sorted(summary.items())), "output": str(args.output)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
