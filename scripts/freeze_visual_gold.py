#!/usr/bin/env python3
"""Freeze independently transcribed visual audit records for a frozen sample.

This script does not extract PDF text, compare OCR engines, or update curation
statuses. It only binds a staged visual transcription to the immutable sample
selection and rendered source-image hashes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_sha256(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="Dataset repository root")
    parser.add_argument(
        "--staging",
        type=Path,
        default=Path("audit/full_corpus_v1/agreement_audit/visual_transcriptions_staging.jsonl"),
    )
    args = parser.parse_args()
    root = args.root.resolve()
    audit_dir = root / "audit/full_corpus_v1/agreement_audit"
    selection_path = audit_dir / "selection.json"
    staging_path = root / args.staging
    output_path = audit_dir / "visual_gold.jsonl"
    manifest_path = audit_dir / "visual_gold_manifest.json"

    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    selected = {row["unit_id"]: row for row in selection["units"]}
    staging_rows = [
        json.loads(line)
        for line in staging_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    staged = {row["unit_id"]: row for row in staging_rows}
    if len(staged) != len(staging_rows):
        raise SystemExit("FAIL: duplicate unit_id in visual transcription staging file")
    if set(staged) != set(selected):
        missing = sorted(set(selected) - set(staged))
        extra = sorted(set(staged) - set(selected))
        raise SystemExit(f"FAIL: staging/selection mismatch; missing={missing}, extra={extra}")

    frozen_rows = []
    image_hashes = {}
    for unit_id in sorted(selected):
        selection_row = selected[unit_id]
        staging_row = staged[unit_id]
        text = staging_row.get("visual_text")
        if not isinstance(text, str) or not text.strip():
            raise SystemExit(f"FAIL: empty visual transcription for {unit_id}")
        if staging_row.get("visual_method") != "independent_visual_transcription_before_candidate_text_review":
            raise SystemExit(f"FAIL: unexpected visual method for {unit_id}")
        if staging_row.get("review_status") != "provisional_single_pass":
            raise SystemExit(f"FAIL: unexpected review status for {unit_id}")

        image_records = []
        for selected_image in selection_row["images"]:
            image_path = root / selected_image["image_path"]
            actual_hash = sha256(image_path)
            if actual_hash != selected_image["image_sha256"]:
                raise SystemExit(f"FAIL: image hash mismatch for {unit_id}: {image_path}")
            image_hashes[str(selected_image["image_path"])] = actual_hash
            image_records.append(
                {
                    "pdf_page": selected_image["pdf_page"],
                    "image_path": selected_image["image_path"],
                    "image_sha256": actual_hash,
                }
            )

        frozen_rows.append(
            {
                "audit_id": selection["audit_id"],
                "unit_id": unit_id,
                "unit_kind": selection_row["unit_kind"],
                "law_id": selection_row["law_id"],
                "pdf_pages": selection_row["pdf_pages"],
                "source_sha256": selection_row["source_sha256"],
                "stratum": selection_row["stratum"],
                "expected_comparison_class": selection_row["comparison_class"],
                "visual_text": text.strip(),
                "visual_method": staging_row["visual_method"],
                "review_status": staging_row["review_status"],
                "reviewer": staging_row.get("reviewer", "assistant_visual_transcriber"),
                "transcription_date": staging_row.get("transcription_date", "2026-12-14"),
                "images": image_records,
            }
        )

    output_bytes = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in frozen_rows
    ).encode("utf-8")
    output_path.write_bytes(output_bytes)
    manifest = {
        "audit_id": selection["audit_id"],
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "selection_sha256": sha256(selection_path),
        "staging_sha256": sha256(staging_path),
        "visual_gold_sha256": hashlib.sha256(output_bytes).hexdigest(),
        "visual_gold_content_sha256": canonical_sha256(frozen_rows),
        "selected_units": len(selected),
        "transcribed_units": len(frozen_rows),
        "unique_source_pages": len(image_hashes),
        "image_hashes_verified": len(image_hashes),
        "review_status": "provisional_single_pass",
        "promotion_authorized": False,
        "curation_statuses_changed": False,
        "limitations": [
            "Assistant visual transcription is a single-pass audit reference, not legal adjudication.",
            "Visual records are frozen before candidate OCR text comparison.",
            "This artifact does not promote any curated record or establish corpus-wide accuracy.",
        ],
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
