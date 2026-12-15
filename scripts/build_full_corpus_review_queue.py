#!/usr/bin/env python3
"""Build a non-promoting, evidence-linked work queue for unresolved targets."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any


RUN_ID = "2026-12-14_full-corpus-diagnostic-v1"
ROUTES = {
    "missing_or_boundary": ("P0_boundary", "verify_source_boundary_and_text"),
    "critical_text": ("P1_critical_diff", "verify_all_differences_against_source"),
    "ordinary_text": ("P2_text_diff", "review_difference_against_source"),
    "machine_agreement": ("P3_agreement_gate", "await_preregistered_acceptance_and_audit"),
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def canonical_jsonl(rows: list[dict[str, Any]]) -> bytes:
    return ("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)).encode("utf-8")


def status_index(root: Path, scope: dict[str, Any]) -> dict[str, tuple[str, str]]:
    ledgers: dict[str, dict[str, dict[str, Any]]] = {}
    for relative, keys in {
        "data/curated/normative_units.jsonl": ("unit_id",),
        "data/curated/amendments_2026.jsonl": ("item_id", "unit_id"),
        "data/curated/explanations.jsonl": ("unit_id",),
    }.items():
        rows = read_jsonl(root / relative)
        ledgers[relative] = {next((row[k] for k in keys if row.get(k)), ""): row for row in rows}
    reviews_path = root / "audit/full_corpus_v1/source_reviews.jsonl"
    reviews = read_jsonl(reviews_path) if reviews_path.exists() else []
    review_by_id = {record.get("unit_id"): record for record in reviews}
    if len(review_by_id) != len(reviews):
        raise ValueError("Duplicate source-review unit IDs")
    output: dict[str, tuple[str, str]] = {}
    for target in scope["targets"]:
        relative, unit_id = target["input_record"], target["unit_id"]
        row = ledgers[relative].get(unit_id)
        if row is None:
            raise ValueError(f"Scope target missing from ledger: {relative}:{unit_id}")
        current = row.get("review_status")
        if current is None and relative.endswith("amendments_2026.jsonl"):
            current = row.get("text_2026_review_status") or row.get("text_2023_review_status") or row.get("mapping_review_status")
        if current != target.get("baseline_review_status"):
            evidence = review_by_id.get(unit_id)
            text_hash = hashlib.sha256(row.get("text", "").encode("utf-8")).hexdigest()
            image_refs = (evidence.get("images") or [{"image_path": evidence.get("image_path"),
                                                       "image_sha256": evidence.get("image_sha256"),
                                                       "pdf_page": (evidence.get("pdf_pages") or [None])[0]}]) if evidence else []
            image_evidence_valid = bool(image_refs) and all(
                item.get("image_path") and (root / item["image_path"]).exists()
                and item.get("image_sha256") == hashlib.sha256((root / item["image_path"]).read_bytes()).hexdigest()
                for item in image_refs)
            image_pages = {item.get("pdf_page") for item in image_refs}
            evidence_valid = bool(
                evidence
                and evidence.get("previous_review_status") == target.get("baseline_review_status")
                and evidence.get("review_status") == current == "verified_source"
                and evidence.get("source_sha256") == target.get("source_sha256")
                and evidence.get("scope_pdf_pages", evidence.get("pdf_pages")) == target.get("pdf_pages")
                and set(evidence.get("pdf_pages", [])).issubset(set(target.get("pdf_pages", [])))
                and evidence.get("before_text_sha256") == hashlib.sha256(evidence.get("previous_text", "").encode("utf-8")).hexdigest()
                and evidence.get("verified_text_sha256") == text_hash
                and image_evidence_valid
                and set(evidence.get("pdf_pages", [])).issubset(image_pages)
            )
            if not evidence_valid:
                raise ValueError(f"Unsubstantiated status change for {unit_id}: {current}")
        output[unit_id] = (relative, current)
    return output


def build(root: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    root = root.resolve()
    scope = read_json(root / "audit/automation_v2/scope_manifest.json")
    statuses = status_index(root, scope)
    source_reviews_path = root / "audit/full_corpus_v1/source_reviews.jsonl"
    source_reviews = read_jsonl(source_reviews_path) if source_reviews_path.exists() else []
    comparisons = read_jsonl(root / "audit/full_corpus_v1/comparisons.jsonl")
    candidates = {row["unit_id"]: row for row in comparisons if row.get("mode") == "candidate"}
    if len(candidates) != 1758:
        raise ValueError(f"Expected 1758 unique candidate comparisons; found {len(candidates)}")
    scope_by_id = {target["unit_id"]: target for target in scope["targets"]}
    entries = []
    for unit_id, (_, current_status) in statuses.items():
        if current_status != "needs_review":
            continue
        row = candidates.get(unit_id)
        target = scope_by_id[unit_id]
        if row is None:
            raise ValueError(f"Candidate comparison missing: {unit_id}")
        comparison_class = row["comparison_class"]
        if comparison_class not in ROUTES:
            raise ValueError(f"Unrecognized candidate class for {unit_id}: {comparison_class}")
        priority, route = ROUTES[comparison_class]
        differences = row.get("differences", [])
        entries.append({
            "run_id": RUN_ID,
            "unit_id": unit_id,
            "unit_kind": target["unit_kind"],
            "law_id": target["law_id"],
            "pdf_pages": target["pdf_pages"],
            "source_sha256": target["source_sha256"],
            "input_record": target["input_record"],
            "review_status": current_status,
            "candidate_class": comparison_class,
            "priority": priority,
            "next_action": route,
            "reason": row.get("reason"),
            "difference_count": len(differences),
            "critical_difference_count": sum(d.get("risk") == "critical_text" for d in differences),
        })
    priority_order = {"P0_boundary": 0, "P1_critical_diff": 1, "P2_text_diff": 2, "P3_agreement_gate": 3}
    entries.sort(key=lambda row: (priority_order[row["priority"]], row["law_id"], row["unit_kind"], row["unit_id"]))
    expected_needs_review = sum(status == "needs_review" for _, status in statuses.values())
    if len(entries) != expected_needs_review or len({row["unit_id"] for row in entries}) != expected_needs_review:
        raise ValueError(f"Expected {expected_needs_review} unique needs_review units; found {len(entries)}")
    payload = canonical_jsonl(entries)
    counts = Counter(row["candidate_class"] for row in entries)
    by_kind = Counter((row["unit_kind"], row["candidate_class"]) for row in entries)
    manifest = {
        "run_id": RUN_ID,
        "purpose": "Actionable queue only; diagnostic classes do not promote review statuses.",
        "scope_manifest_sha256": sha256_bytes((root / "audit/automation_v2/scope_manifest.json").read_bytes()),
        "comparisons_sha256": sha256_bytes((root / "audit/full_corpus_v1/comparisons.jsonl").read_bytes()),
        "source_reviews_sha256": sha256_bytes(source_reviews_path.read_bytes()) if source_reviews_path.exists() else None,
        "source_review_records": len(source_reviews),
        "review_queue_sha256": sha256_bytes(payload),
        "review_queue_rows": len(entries),
        "unique_unit_ids": len({row["unit_id"] for row in entries}),
        "status_counts": dict(Counter(status for _, status in statuses.values())),
        "candidate_class_counts_for_needs_review": dict(counts),
        "unit_kind_and_candidate_class_counts": {f"{kind}/{category}": count for (kind, category), count in sorted(by_kind.items())},
        "priority_order": ["P0_boundary", "P1_critical_diff", "P2_text_diff", "P3_agreement_gate"],
        "status_promotion_performed": False,
        "generated_at_asia_jakarta": datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds"),
    }
    return entries, manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    entries, manifest = build(root)
    output = root / "audit/full_corpus_v1/review_queue.jsonl"
    output.write_bytes(canonical_jsonl(entries))
    (root / "audit/full_corpus_v1/review_queue_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in (
        "review_queue_rows", "candidate_class_counts_for_needs_review",
        "unit_kind_and_candidate_class_counts", "status_promotion_performed")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
