#!/usr/bin/env python3
"""Apply a source-reviewed transcription batch with provenance checks.

The batch is a human-authored JSON record stored under audit/. This script
refuses stale or mismatched inputs, preserves raw extraction fields, appends
immutable review evidence, updates curated text/status, and rebuilds the
non-promoting full-corpus review queue plus a named snapshot.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any


REVIEWER = "OpenAI assistant (visual inspection of rendered source PDF)"
METHOD = (
    "Manual visual transcription against rendered source PDF page(s), read "
    "before comparing extracted text; complete unit wording, legal numbers, "
    "punctuation, and unit boundary checked. Raw extraction is retained. "
    "This records source-text verification only, not legal advice or current "
    "legal effect."
)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(value.encode("utf-8"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_jsonl_atomic(path: Path, rows: list[dict[str, Any]]) -> None:
    payload = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(payload, encoding="utf-8", newline="\n")
    temporary.replace(path)


def write_json_atomic(path: Path, value: Any) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(path)


def locate_record(rows: list[dict[str, Any]], unit_id: str, id_field: str) -> dict[str, Any]:
    matches = [row for row in rows if row.get(id_field) == unit_id]
    if len(matches) != 1:
        raise ValueError(f"Expected one {id_field}={unit_id} row, found {len(matches)}")
    return matches[0]


def apply(root: Path, batch_path: Path) -> dict[str, Any]:
    root = root.resolve()
    batch_path = batch_path.resolve()
    batch = read_json(batch_path)
    batch_id = batch["batch_id"]
    reviewed_at = batch["reviewed_at"]
    snapshot_name = batch["queue_snapshot"]
    if not snapshot_name.endswith(".jsonl") or Path(snapshot_name).name != snapshot_name:
        raise ValueError("queue_snapshot must be a simple .jsonl filename")
    run_dir = root / "audit/full_corpus_v1"
    snapshot_path = run_dir / snapshot_name
    snapshot_manifest_path = snapshot_path.with_name(snapshot_path.stem + "_manifest.json")
    if snapshot_path.exists() or snapshot_manifest_path.exists():
        raise ValueError(f"Refusing to overwrite existing queue snapshot: {snapshot_name}")
    source_pdf_path = root / batch["source_pdf"]
    source_hash = sha256_bytes(source_pdf_path.read_bytes())
    if source_hash != batch["source_sha256"]:
        raise ValueError(f"Source PDF hash mismatch: {source_hash} != {batch['source_sha256']}")

    scope_path = root / "audit/automation_v2/scope_manifest.json"
    scope = read_json(scope_path)
    scope_by_id = {target["unit_id"]: target for target in scope["targets"]}
    if len(scope_by_id) != len(scope["targets"]):
        raise ValueError("Duplicate unit IDs in scope manifest")

    images: dict[int, dict[str, Any]] = {}
    for image in batch["images"]:
        page = int(image["pdf_page"])
        image_path = root / image["image_path"]
        actual_hash = sha256_bytes(image_path.read_bytes())
        if actual_hash != image["image_sha256"]:
            raise ValueError(f"Image hash mismatch on PDF page {page}")
        if page in images:
            raise ValueError(f"Duplicate image page in batch: {page}")
        images[page] = image

    source_reviews_path = root / "audit/full_corpus_v1/source_reviews.jsonl"
    corrections_path = root / "audit/corrections.jsonl"
    findings_path = root / "audit/visual_findings.jsonl"
    existing_reviews = read_jsonl(source_reviews_path)
    existing_review_ids = {row.get("unit_id") for row in existing_reviews}
    if len(existing_review_ids) != len(existing_reviews):
        raise ValueError("Duplicate unit IDs already exist in source_reviews.jsonl")

    ledger_cache: dict[str, list[dict[str, Any]]] = {}
    records: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    seen: set[str] = set()
    for review in batch["reviews"]:
        unit_id = review["unit_id"]
        if unit_id in seen or unit_id in existing_review_ids:
            raise ValueError(f"Duplicate or previously reviewed unit: {unit_id}")
        seen.add(unit_id)
        target = scope_by_id.get(unit_id)
        if target is None:
            raise ValueError(f"Unit is outside frozen scope: {unit_id}")
        if target["input_record"] != review["ledger_path"]:
            raise ValueError(f"Ledger path does not match frozen scope for {unit_id}")
        if target["source_sha256"] != source_hash:
            raise ValueError(f"Scope source hash differs from supplied PDF for {unit_id}")
        scope_pages = target["pdf_pages"]
        if review["expected_scope_pdf_pages"] != scope_pages:
            raise ValueError(f"Stale scope pages for {unit_id}: {review['expected_scope_pdf_pages']} != {scope_pages}")
        actual_pages = review["verified_pdf_pages"]
        if not actual_pages or not set(actual_pages).issubset(set(scope_pages)):
            raise ValueError(f"Verified pages must be a non-empty subset of original scope for {unit_id}")
        if set(actual_pages) != set(review["image_pages"]):
            raise ValueError(f"Every verified page must have a stored image for {unit_id}")
        if any(page not in images for page in actual_pages):
            raise ValueError(f"Missing source image reference for {unit_id}")
        if any(span["pdf_page"] not in actual_pages for span in review["verified_source_spans"]):
            raise ValueError(f"Verified source span points outside actual source pages for {unit_id}")

        ledger_path = review["ledger_path"]
        ledger_cache.setdefault(ledger_path, read_jsonl(root / ledger_path))
        row = locate_record(ledger_cache[ledger_path], unit_id, review["id_field"])
        if row.get(review["status_field"]) != "needs_review":
            raise ValueError(f"Expected needs_review before applying {unit_id}, found {row.get(review['status_field'])}")
        before_text = row.get(review["text_field"], "")
        before_hash = sha256_text(before_text)
        if before_hash != review["expected_before_text_sha256"]:
            raise ValueError(f"Stale before-text hash for {unit_id}: {before_hash}")
        if not review.get("verified_text", "").strip():
            raise ValueError(f"Empty verified text for {unit_id}")
        records.append((review, target, row))

    batch_hash = sha256_bytes(batch_path.read_bytes())
    new_reviews: list[dict[str, Any]] = []
    new_corrections: list[dict[str, Any]] = []
    new_findings: list[dict[str, Any]] = []
    for review, target, row in records:
        unit_id = review["unit_id"]
        actual_pages = review["verified_pdf_pages"]
        image_refs = [images[page] for page in actual_pages]
        before_text = row[review["text_field"]]
        before_hash = sha256_text(before_text)
        verified_text = review["verified_text"]
        verified_hash = sha256_text(verified_text)
        before_pages = list(row.get("pdf_pages", []))
        before_spans = row.get("source_spans", [])
        row[review["text_field"]] = verified_text
        row[review["status_field"]] = "verified_source"
        row["pdf_pages"] = actual_pages
        row["source_spans"] = review["verified_source_spans"]

        source_review = {
            "review_id": f"source-visual:{batch_id}:{unit_id}",
            "batch_id": batch_id,
            "batch_sha256": batch_hash,
            "unit_id": unit_id,
            "unit_kind": target["unit_kind"],
            "law_id": target["law_id"],
            "source_version": target.get("source_version", target["law_id"]),
            "source_sha256": source_hash,
            "scope_pdf_pages": target["pdf_pages"],
            "pdf_pages": actual_pages,
            "images": image_refs,
            "image_path": image_refs[0]["image_path"],
            "image_sha256": image_refs[0]["image_sha256"],
            "review_scope": "complete_unit_text_and_boundary",
            "review_status": "verified_source",
            "previous_review_status": "needs_review",
            "before_text_sha256": before_hash,
            "previous_text": before_text,
            "before_source_spans": before_spans,
            "verified_source_spans": review["verified_source_spans"],
            "verified_text_sha256": verified_hash,
            "verified_text": verified_text,
            "reviewer": REVIEWER,
            "review_method": METHOD,
            "finding": review["finding"],
            "second_reviewer": "not_performed",
            "reviewed_at": reviewed_at,
        }
        new_reviews.append(source_review)
        correction_type = "text_and_source_boundary" if before_pages != actual_pages else "text"
        correction = {
            "correction_id": f"correction:source-review:{batch_id}:{unit_id}",
            "correction_type": correction_type,
            "unit_id": unit_id,
            "law_id": target["law_id"],
            "source_version": target.get("source_version", target["law_id"]),
            "source_sha256": source_hash,
            "pdf_pages": actual_pages,
            "before_pdf_pages": before_pages,
            "after_pdf_pages": actual_pages,
            "before": before_text,
            "after": verified_text,
            "reason": review["finding"],
            "reviewed_at": reviewed_at,
            "reviewer": REVIEWER,
            "image_sha256": [ref["image_sha256"] for ref in image_refs],
            "review_status": "verified_source",
            "second_reviewer": "not_performed",
            "batch_sha256": batch_hash,
        }
        new_corrections.append(correction)
        finding = {
            "review_type": target["unit_kind"],
            "unit_id": unit_id,
            "law_id": target["law_id"],
            "source_version": target.get("source_version", target["law_id"]),
            "source_sha256": source_hash,
            "pdf_pages": actual_pages,
            "text": verified_text,
            "reviewed_at": reviewed_at,
            "reviewer": REVIEWER,
            "reason": review["finding"],
            "image_sha256": [ref["image_sha256"] for ref in image_refs],
            "review_status": "verified_source",
            "second_reviewer": "not_performed",
            "batch_sha256": batch_hash,
        }
        if target["unit_kind"] == "article":
            finding["article"] = row.get("article")
        new_findings.append(finding)

    # Stage every artifact only after all inputs and hashes have passed checks.
    reviews = existing_reviews + new_reviews
    corrections = read_jsonl(corrections_path) + new_corrections
    findings = read_jsonl(findings_path) + new_findings
    for relative, rows in ledger_cache.items():
        write_jsonl_atomic(root / relative, rows)
    write_jsonl_atomic(source_reviews_path, reviews)
    write_jsonl_atomic(corrections_path, corrections)
    write_jsonl_atomic(findings_path, findings)

    sys.path.insert(0, str(root / "scripts"))
    import build_full_corpus_review_queue as queue_builder

    queue, queue_manifest = queue_builder.build(root)
    queue_bytes = queue_builder.canonical_jsonl(queue)
    queue_path = root / "audit/full_corpus_v1/review_queue.jsonl"
    queue_manifest_path = root / "audit/full_corpus_v1/review_queue_manifest.json"
    queue_temporary = queue_path.with_name(queue_path.name + ".tmp")
    queue_temporary.write_bytes(queue_bytes)
    queue_temporary.replace(queue_path)
    write_json_atomic(queue_manifest_path, queue_manifest)
    snapshot_path.write_bytes(queue_bytes)
    write_json_atomic(snapshot_manifest_path, queue_manifest)

    return {
        "batch_id": batch_id,
        "batch_sha256": batch_hash,
        "units_registered": len(new_reviews),
        "source_review_records": len(reviews),
        "review_queue_rows": len(queue),
        "queue_class_counts": queue_manifest["candidate_class_counts_for_needs_review"],
        "status_counts": queue_manifest["status_counts"],
        "snapshot": str(snapshot_path.relative_to(root)),
        "status_promotion_performed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--batch", type=Path, required=True)
    args = parser.parse_args()
    result = apply(args.root, args.batch if args.batch.is_absolute() else args.root / args.batch)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
