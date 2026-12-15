#!/usr/bin/env python3
"""Compare a frozen visual audit sample with both full-corpus OCR engines."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def normalize_unit_text(unit_id: str, text: str) -> str:
    value = normalize(text)
    # The leading item number is a structural locator already represented by
    # unit_id; omit that single prefix uniformly for every amendment item.
    if unit_id.startswith("UU-1-2026:pasal-vii:item-"):
        value = re.sub(r"^\d+\.\s*", "", value)
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="Dataset repository root")
    args = parser.parse_args()
    root = args.root.resolve()
    audit_dir = root / "audit/full_corpus_v1/agreement_audit"
    selection_path = audit_dir / "selection.json"
    gold_path = audit_dir / "visual_gold.jsonl"
    gold_manifest_path = audit_dir / "visual_gold_manifest.json"
    comparisons_path = root / "audit/full_corpus_v1/comparisons.jsonl"

    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    gold_manifest = json.loads(gold_manifest_path.read_text(encoding="utf-8"))
    if sha256(selection_path) != gold_manifest["selection_sha256"]:
        raise SystemExit("FAIL: frozen selection hash differs from gold manifest")
    if sha256(gold_path) != gold_manifest["visual_gold_sha256"]:
        raise SystemExit("FAIL: frozen visual-gold hash differs from gold manifest")

    selected = {row["unit_id"]: row for row in selection["units"]}
    gold_rows = load_jsonl(gold_path)
    gold = {row["unit_id"]: row for row in gold_rows}
    if len(gold) != len(gold_rows) or set(gold) != set(selected):
        raise SystemExit("FAIL: visual gold does not exactly match the frozen unit selection")

    comparisons = load_jsonl(comparisons_path)
    by_mode_unit: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in comparisons:
        if row.get("unit_id") in selected and row.get("mode") in {"baseline", "candidate"}:
            by_mode_unit[(row["mode"], row["unit_id"])].append(row)

    output_rows = []
    for mode in ("baseline", "candidate"):
        for unit_id in sorted(selected):
            matches = by_mode_unit[(mode, unit_id)]
            if len(matches) != 1:
                raise SystemExit(f"FAIL: expected exactly one {mode} row for {unit_id}, found {len(matches)}")
            row = matches[0]
            visual = normalize(gold[unit_id]["visual_text"])
            primary = normalize_unit_text(unit_id, row["normalized_primary"])
            secondary = normalize_unit_text(unit_id, row["normalized_secondary"])
            p_match = primary == visual
            s_match = secondary == visual
            output_rows.append(
                {
                    "audit_id": selection["audit_id"],
                    "unit_id": unit_id,
                    "mode": mode,
                    "stratum": selected[unit_id]["stratum"],
                    "comparison_class": row["comparison_class"],
                    "primary_engine": row["primary_engine"],
                    "secondary_engine": row["secondary_engine"],
                    "primary_exact_match_to_visual": p_match,
                    "secondary_exact_match_to_visual": s_match,
                    "both_engines_exact_match_to_visual": p_match and s_match,
                    "false_agreement_observed": row["comparison_class"] == "machine_agreement" and not (p_match and s_match),
                    "normalization": "collapse_whitespace; strip_leading_amendment_item_number_only",
                    "review_status": gold[unit_id]["review_status"],
                }
            )

    metrics = {"audit_id": selection["audit_id"], "n_units": len(selected), "modes": {}}
    for mode in ("baseline", "candidate"):
        subset = [row for row in output_rows if row["mode"] == mode]
        by_stratum: dict[str, list[dict]] = defaultdict(list)
        for row in subset:
            by_stratum[row["stratum"]].append(row)
        metrics["modes"][mode] = {
            "units": len(subset),
            "comparison_classes": dict(Counter(row["comparison_class"] for row in subset)),
            "primary_exact_matches": sum(row["primary_exact_match_to_visual"] for row in subset),
            "secondary_exact_matches": sum(row["secondary_exact_match_to_visual"] for row in subset),
            "both_engines_exact_matches": sum(row["both_engines_exact_match_to_visual"] for row in subset),
            "false_agreements_observed": sum(row["false_agreement_observed"] for row in subset),
            "by_stratum": {
                stratum: {
                    "n": len(items),
                    "both_engines_exact_matches": sum(row["both_engines_exact_match_to_visual"] for row in items),
                    "false_agreements_observed": sum(row["false_agreement_observed"] for row in items),
                }
                for stratum, items in sorted(by_stratum.items())
            },
        }

    metrics.update(
        {
            "selection_units": selection["selected_units"],
            "unique_source_pages": selection["unique_source_pages"],
            "sampling_basis": selection["sampling_basis"],
            "selected_before_visual_review": selection["selected_before_visual_review"],
            "selection_sha256": sha256(selection_path),
            "visual_gold_sha256": sha256(gold_path),
            "comparisons_sha256": sha256(comparisons_path),
            "computed_at_utc": datetime.now(timezone.utc).isoformat(),
            "curation_statuses_changed": False,
            "promotion_authorized": False,
            "limitations": [
                "Stratified diagnostic sample; the observed rate is not a corpus-wide accuracy estimate.",
                "Visual reference is a single-pass assistant transcription and is not legal adjudication.",
                "No status promotion or acceptance-gate override is implied by these results.",
            ],
        }
    )

    comparison_output = audit_dir / "visual_audit_comparison.jsonl"
    metrics_output = audit_dir / "visual_audit_metrics.json"
    comparison_output.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in output_rows),
        encoding="utf-8",
    )
    metrics_output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
