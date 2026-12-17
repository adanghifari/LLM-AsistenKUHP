"""Apply reviewer decisions from the exported benchmark CSV without changing case content."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path

from export_eval_review_sheet import CONTENT_FIELDS, case_digest


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "data" / "eval" / "benchmark_v1_draft.jsonl"
DEFAULT_MANIFEST = ROOT / "data" / "eval" / "benchmark_v1_draft_manifest.json"
DEFAULT_SHEET = ROOT / "data" / "eval" / "benchmark_v1_review_sheet.csv"
VALID_DECISIONS = {"", "approve", "revise", "reject"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--backup", action="store_true", help="Keep a named backup before applying decisions")
    args = parser.parse_args()

    cases = [json.loads(line) for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {case["id"]: case for case in cases}
    with args.sheet.open("r", newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    sheet_ids = [row.get("id", "") for row in rows]
    if len(sheet_ids) != len(set(sheet_ids)) or set(sheet_ids) != set(by_id):
        raise SystemExit("Review sheet case IDs differ from the current draft. Re-export the sheet.")

    decisions: Counter[str] = Counter()
    reviewers: Counter[str] = Counter()
    for row in rows:
        case = by_id[row["id"]]
        if row.get("row_sha256") != case_digest(case):
            raise SystemExit(f"Stale or altered review row for {row['id']}; do not apply it. Re-export after editing the draft.")
        for field in CONTENT_FIELDS:
            expected = case.get(field)
            if field in {"gold_evidence_ids", "source_article_ids", "review_criteria"}:
                actual = json.loads(row[field])
            else:
                actual = row[field]
            if actual != expected:
                raise SystemExit(f"Case content was edited in the CSV for {row['id']}; edit the JSONL, then export a fresh sheet.")
        decision = (row.get("decision") or "").strip().casefold()
        if decision not in VALID_DECISIONS:
            raise SystemExit(f"Invalid decision {decision!r} for {row['id']}; use approve, revise, reject, or blank.")
        if not decision:
            decisions["no_decision"] += 1
            continue
        reviewer = (row.get("reviewed_by") or "").strip()
        if not reviewer:
            raise SystemExit(f"Reviewer name is required for {row['id']}.")
        reviewers[reviewer] += 1
        decisions[decision] += 1
        case["reviewed_by"] = reviewer
        case["review_notes"] = (row.get("review_notes") or "").strip()
        if decision == "approve":
            case["review_status"] = "approved"
        elif decision == "reject":
            case["review_status"] = "rejected"
        else:
            case["review_status"] = "marked"
            case["review_notes"] = "REVISION REQUESTED: " + case["review_notes"]

    if args.backup:
        backup_path = args.cases.with_name(args.cases.stem + ".pre_review_import.jsonl")
        if backup_path.exists():
            raise SystemExit(f"Refusing to overwrite existing backup: {backup_path}")
        backup_path.write_bytes(args.cases.read_bytes())

    serialized = "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in cases).encode("utf-8")
    args.cases.write_bytes(serialized)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    manifest["cases_sha256"] = hashlib.sha256(serialized).hexdigest()
    manifest["review_status_counts"] = dict(sorted(Counter(case["review_status"] for case in cases).items()))
    manifest["reviewer_case_counts"] = dict(sorted(reviewers.items()))
    manifest["last_review_import_on"] = date.today().isoformat()
    manifest["last_review_decisions"] = dict(sorted(decisions.items()))
    args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"decisions": dict(sorted(decisions.items())), "reviewers": dict(sorted(reviewers.items())), "approved": sum(case["review_status"] == "approved" for case in cases), "still_marked_or_rejected": sum(case["review_status"] != "approved" for case in cases)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
