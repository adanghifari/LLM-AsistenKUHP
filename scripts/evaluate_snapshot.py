"""Evaluate the frozen independent benchmark against the complete RAG v2 snapshot.

This script deliberately requires a frozen benchmark manifest. It never treats
the legacy pilot queries as a final test set. With no adapter it records the
base-model baseline; with an adapter it runs base and finetuned modes on the
same loaded backbone and the same retrieval pipeline.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import re
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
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


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1))
    return round(ordered[index], 3)


def generated_summary(row: dict[str, Any]) -> str | None:
    raw = row.get("raw_model_output")
    if not raw:
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        payload = json.loads(raw[start:end + 1])
    except json.JSONDecodeError:
        return None
    summary = payload.get("summary") if isinstance(payload, dict) else None
    if not isinstance(summary, str):
        return None
    lines = summary.strip().splitlines()
    if lines and re.match(r"^Bunyi(?: ketentuan)? Pasal [^:]+:\s*$", lines[0], flags=re.IGNORECASE):
        return "\n".join(lines[1:]).strip()
    return summary.strip()


def text_similarity(prediction: str, reference: str) -> tuple[bool, float]:
    normalize = lambda text: re.sub(r"\s+", " ", text).strip().casefold()
    exact = normalize(prediction) == normalize(reference)
    pred_tokens = re.findall(r"[^\W_]+", prediction.casefold(), flags=re.UNICODE)
    ref_tokens = re.findall(r"[^\W_]+", reference.casefold(), flags=re.UNICODE)
    if not pred_tokens or not ref_tokens:
        return exact, 0.0
    pred_counts = collections.Counter(pred_tokens)
    ref_counts = collections.Counter(ref_tokens)
    overlap = sum((pred_counts & ref_counts).values())
    precision = overlap / len(pred_tokens)
    recall = overlap / len(ref_tokens)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return exact, f1


def summarize_core(rows: list[dict[str, Any]]) -> dict[str, Any]:
    count = len(rows)
    status_rows = [row for row in rows if row["routing_correct"] is not None]
    gold_rows = [row for row in rows if row["expected_evidence_ids"]]
    retrieval_hits = [row for row in gold_rows if row["retrieved_gold_count"] > 0]
    citations_applicable = any(row.get("mode") != "source_only" for row in rows)
    citation_rows = [
        row for row in rows
        if row.get("mode") != "source_only"
        and row["actual_status"] != "validation_failed"
        and row["cited_evidence_ids"]
    ]
    citation_matches = sum(row["cited_gold_count"] for row in citation_rows)
    citation_total = sum(len(row["cited_evidence_ids"]) for row in citation_rows)
    all_gold = sum(len(row["expected_evidence_ids"]) for row in gold_rows)
    latency = [row["answer_latency_seconds"] for row in rows]
    reciprocal_ranks = [row["retrieval_reciprocal_rank"] for row in gold_rows]
    model_rows = [row for row in rows if row.get("mode") != "source_only"]
    failed_rows = [row for row in model_rows if row.get("actual_status") == "validation_failed"]
    generation_attempts = [row for row in model_rows if row.get("raw_model_output") is not None]
    validation_error_counts = collections.Counter(
        row.get("validation_error") or "unknown validation failure"
        for row in failed_rows
    )
    text_rows = [
        row for row in model_rows
        if isinstance(row.get("expected_answer_text"), str)
    ]
    text_scores = []
    for row in text_rows:
        prediction = generated_summary(row)
        if prediction is not None:
            exact, f1 = text_similarity(prediction, row["expected_answer_text"])
            text_scores.append((exact, f1))
    return {
        "cases": count,
        "status_scored_cases": len(status_rows),
        "status_accuracy": round(sum(row["routing_correct"] for row in status_rows) / len(status_rows), 4)
        if status_rows else None,
        "retrieval_gold_hit_rate_at_k": round(len(retrieval_hits) / len(gold_rows), 4) if gold_rows else None,
        "retrieval_gold_recall_at_k": round(
            sum(row["retrieved_gold_count"] for row in gold_rows) / all_gold, 4
        ) if all_gold else None,
        "retrieval_mrr_at_k": round(sum(reciprocal_ranks) / len(reciprocal_ranks), 4)
        if reciprocal_ranks else None,
        "citation_scored_cases": len(citation_rows),
        "citation_scored_citations": citation_total,
        "citation_precision": round(citation_matches / citation_total, 4) if citations_applicable and citation_total else None,
        "citation_recall": round(citation_matches / all_gold, 4) if citations_applicable and all_gold else None,
        "median_answer_latency_seconds": round(statistics.median(latency), 3) if latency else None,
        "p90_answer_latency_seconds": percentile(latency, 0.90),
        "manual_groundedness_reviewed": sum(row["manual_groundedness"] is not None for row in rows),
        "model_generation_attempts": len(generation_attempts),
        "validation_failed_cases": len(failed_rows),
        "validation_failure_rate": round(len(failed_rows) / len(generation_attempts), 4) if generation_attempts else None,
        "validation_error_counts": dict(validation_error_counts),
        "answer_text_expected_cases": len(text_rows),
        "answer_text_scored_cases": len(text_scores),
        "answer_text_parse_failures": len(text_rows) - len(text_scores),
        "answer_text_exact_match": round(sum(exact for exact, _ in text_scores) / len(text_scores), 4) if text_scores else None,
        "answer_text_token_f1": round(sum(f1 for _, f1 in text_scores) / len(text_scores), 4) if text_scores else None,
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    overall = summarize_core(rows)
    categories = sorted({row["category"] or "uncategorized" for row in rows})
    by_category = {
        category: summarize_core([
            row for row in rows if (row["category"] or "uncategorized") == category
        ])
        for category in categories
    }
    macro_keys = (
        "status_accuracy",
        "retrieval_gold_hit_rate_at_k",
        "retrieval_gold_recall_at_k",
        "retrieval_mrr_at_k",
        "citation_precision",
        "citation_recall",
    )
    macro_by_category = {
        key: round(
            sum(value[key] for value in by_category.values() if value[key] is not None)
            / sum(value[key] is not None for value in by_category.values()),
            4,
        ) if any(value[key] is not None for value in by_category.values()) else None
        for key in macro_keys
    }
    overall["by_category"] = by_category
    overall["macro_by_category"] = macro_by_category
    overall["macro_category_status_accuracy"] = macro_by_category["status_accuracy"]
    return overall


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True, help="Frozen benchmark JSONL")
    parser.add_argument("--manifest", type=Path, required=True, help="Frozen benchmark manifest JSON")
    parser.add_argument("--output", type=Path, required=True, help="Output JSONL path; metrics/run metadata are siblings")
    parser.add_argument("--model", default=str(ROOT / ".models" / "Qwen3-4B"))
    parser.add_argument("--adapter", type=Path, help="Adapter directory; enables paired base/finetuned evaluation")
    parser.add_argument("--source-only", action="store_true", help="Evaluate retrieval only; does not load Qwen")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument(
        "--case-id", action="append", dest="case_ids",
        help="Run a diagnostic subset of the frozen benchmark; repeat for multiple IDs.",
    )
    args = parser.parse_args()

    if args.source_only and args.adapter:
        parser.error("--source-only cannot be combined with --adapter")
    if args.max_new_tokens <= 0:
        parser.error("--max-new-tokens must be positive")
    if not args.source_only and not Path(args.model).exists():
        raise SystemExit(f"Local model path not found; provide an explicit local path: {args.model}")
    if args.adapter and not args.adapter.is_dir():
        raise SystemExit(f"Adapter directory not found: {args.adapter}")

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if manifest.get("status") != "frozen":
        raise SystemExit("Benchmark manifest status must be 'frozen'; review and freeze the benchmark first.")
    cases_hash = sha256_file(args.cases)
    if manifest.get("cases_sha256") != cases_hash:
        raise SystemExit("Benchmark hash differs from its frozen manifest; do not evaluate a modified set.")
    cases = read_jsonl(args.cases)
    if not cases:
        raise SystemExit("Benchmark contains no cases.")
    if manifest.get("case_count") != len(cases):
        raise SystemExit("Benchmark case count differs from its frozen manifest.")
    all_case_ids = {case.get("id") for case in cases}
    if args.case_ids:
        unknown_case_ids = set(args.case_ids) - all_case_ids
        if unknown_case_ids:
            raise SystemExit(f"Unknown diagnostic case IDs: {sorted(unknown_case_ids)}")
        selected_ids = set(args.case_ids)
        cases = [case for case in cases if case["id"] in selected_ids]
    if not cases:
        raise SystemExit("No cases selected for evaluation.")
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing evaluation output: {args.output}")
    for suffix in ("_metrics.json", "_run.json"):
        sibling = args.output.with_name(f"{args.output.stem}{suffix}")
        if sibling.exists():
            raise SystemExit(f"Refusing to overwrite existing evaluation output: {sibling}")

    approval_mode = manifest.get("approval_mode", "human")
    if approval_mode not in {"human", "owner_delegated_ai"}:
        raise SystemExit(f"Unsupported benchmark approval mode: {approval_mode}")
    if approval_mode == "owner_delegated_ai" and manifest.get("owner_accepted_ai_review") is not True:
        raise SystemExit("Owner-delegated AI benchmark is missing owner acceptance metadata.")

    expected_review_status = "approved" if approval_mode == "human" else "ai_pre_review_pass"
    seen = set()
    for case in cases:
        required = {"id", "question", "expected_status", "gold_evidence_ids", "review_status"}
        missing = required - case.keys()
        if missing:
            raise SystemExit(f"Case {case.get('id', '<unknown>')} is missing fields: {sorted(missing)}")
        if case["id"] in seen:
            raise SystemExit(f"Duplicate benchmark case id: {case['id']}")
        seen.add(case["id"])
        if case["review_status"] != expected_review_status:
            raise SystemExit(f"Case {case['id']} review status does not match manifest approval mode.")
        if not isinstance(case.get("reviewed_by"), str) or not case["reviewed_by"].strip():
            raise SystemExit(f"Case {case['id']} has no reviewer recorded.")
        if approval_mode == "owner_delegated_ai" and (
            case.get("reviewer_type") != "ai" or case.get("owner_accepted_ai_review") is not True
        ):
            raise SystemExit(f"Case {case['id']} is missing AI reviewer/owner acceptance metadata.")
        if case["expected_status"] not in {"supported", "needs_facts", "out_of_scope", "unsupported_time"}:
            raise SystemExit(f"Unsupported expected_status in case {case['id']}.")
        if not isinstance(case["gold_evidence_ids"], list):
            raise SystemExit(f"gold_evidence_ids must be a list in case {case['id']}.")
        if len(set(case["gold_evidence_ids"])) != len(case["gold_evidence_ids"]):
            raise SystemExit(f"Duplicate gold evidence ID in case {case['id']}.")
        if case["expected_status"] in {"supported", "needs_facts"} and not case["gold_evidence_ids"]:
            raise SystemExit(f"Supported/needs_facts case {case['id']} must have gold evidence.")
        expected_answer_text = case.get("expected_answer_text")
        if expected_answer_text is not None:
            if not isinstance(expected_answer_text, str):
                raise SystemExit(f"expected_answer_text must be a string in case {case['id']}.")
            expected_answer_hash = hashlib.sha256(expected_answer_text.encode("utf-8")).hexdigest()
            if case.get("expected_answer_sha256") != expected_answer_hash:
                raise SystemExit(f"Expected answer text hash mismatch in case {case['id']}.")

    from kuhp_assistant.snapshot_engine import SnapshotAssistant

    # Load and validate the corpus/retrieval assets before loading the larger LLM.
    assistant = SnapshotAssistant(generator=None)
    if manifest.get("corpus_chunks_sha256") != assistant.corpus.chunks_sha256:
        raise SystemExit("Benchmark was frozen against a different RAG snapshot.")
    known_evidence = {item.id for item in assistant.corpus.evidence}
    for case in cases:
        unknown = set(case["gold_evidence_ids"]) - known_evidence
        if unknown:
            raise SystemExit(f"Unknown evidence IDs in case {case['id']}: {sorted(unknown)}")

    if args.source_only:
        modes = ["source_only"]
        generator = None
    else:
        from kuhp_assistant.model import HFGenerator

        generator = HFGenerator(args.model, args.adapter, max_new_tokens=args.max_new_tokens)
        assistant.generator = generator
        modes = ["base", "finetuned"] if args.adapter else ["base"]

    rows: list[dict[str, Any]] = []
    for mode in modes:
        for case in cases:
            # Separate retrieval diagnostics from the answer's selected citations.
            retrieval_started = time.perf_counter()
            retrieved = assistant.retriever.search(case["question"])
            retrieval_latency = time.perf_counter() - retrieval_started
            retrieved_ids = [item.id for item in retrieved]
            gold_ids = case["gold_evidence_ids"]
            retrieved_gold = [item for item in gold_ids if item in set(retrieved_ids)]
            reciprocal_rank = next(
                (1.0 / rank for rank, evidence_id in enumerate(retrieved_ids, 1) if evidence_id in set(gold_ids)),
                0.0 if gold_ids else None,
            )

            started = time.perf_counter()
            answer = assistant.ask(case["question"], "base" if mode == "source_only" else mode)
            answer_latency = time.perf_counter() - started
            cited_ids = [] if mode == "source_only" else [source.id for source in answer.sources]
            cited_gold = [item for item in gold_ids if item in set(cited_ids)]
            if mode == "source_only":
                # Source-only mode cannot score generated statuses; only the
                # deterministic unsupported-time guard is directly comparable.
                routing_correct = answer.status == case["expected_status"] if case["expected_status"] == "unsupported_time" else None
            else:
                # Validation failures and unexpected statuses count as misses.
                routing_correct = answer.status == case["expected_status"]
            row = {
                "id": case["id"],
                "question": case["question"],
                "category": case.get("category"),
                "mode": mode,
                "expected_status": case["expected_status"],
                "actual_status": answer.status,
                "routing_correct": routing_correct,
                "expected_evidence_ids": gold_ids,
                "review_criteria": case.get("review_criteria", []),
                "retrieved_evidence_ids": retrieved_ids,
                "retrieved_context": [item.prompt_block() for item in retrieved],
                "retrieved_gold_count": len(retrieved_gold),
                "retrieval_reciprocal_rank": round(reciprocal_rank, 4) if reciprocal_rank is not None else None,
                "cited_evidence_ids": cited_ids,
                "cited_gold_count": len(cited_gold),
                "retrieval_latency_seconds": round(retrieval_latency, 3),
                "answer_latency_seconds": round(answer_latency, 3),
                "answer": answer.as_dict(),
                "validation_error": answer.validation_error,
                "raw_model_output": answer.raw_model_output,
                "expected_answer_text": case.get("expected_answer_text"),
                "expected_answer_sha256": case.get("expected_answer_sha256"),
                "manual_groundedness": None,
                "manual_citation_accuracy": None,
                "manual_notes": None,
            }
            rows.append(row)
            print(f"{mode}: {case['id']} -> {answer.status}; retrieval={len(retrieved_ids)}; {answer_latency:.1f}s")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    metrics = {mode: summarize([row for row in rows if row["mode"] == mode]) for mode in modes}
    metrics_path = args.output.with_name(f"{args.output.stem}_metrics.json")
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    run_info = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "benchmark_manifest": str(args.manifest),
        "benchmark_cases_sha256": cases_hash,
        "rag_chunks_sha256": assistant.corpus.chunks_sha256,
        "snapshot_date": assistant.corpus.snapshot_date,
        "model": None if args.source_only else str(args.model),
        "model_revision": None if args.source_only else getattr(generator, "model_revision", None),
        "model_revision_source": None if args.source_only else getattr(generator, "model_revision_source", None),
        "model_snapshot_manifest_sha256": None if args.source_only else getattr(generator, "model_snapshot_manifest_sha256", None),
        "adapter": str(args.adapter) if args.adapter else None,
        "selected_case_ids": [case["id"] for case in cases],
        "diagnostic_subset": bool(args.case_ids),
        "modes": modes,
        "top_k": assistant.retriever.top_k,
        "max_new_tokens": None if args.source_only else args.max_new_tokens,
        "generation": {"do_sample": False} if not args.source_only else None,
        "outputs": {"rows": str(args.output), "metrics": str(metrics_path)},
        "metrics": metrics,
        "note": (
            "Automatic scores do not prove legal accuracy. Raw generated text and validation exceptions are retained "
            "in this benchmark-only evaluation artifact for failure diagnosis; Answer.as_dict() does not expose them "
            "to the application UI."
        ),
    }
    args.output.with_name(f"{args.output.stem}_run.json").write_text(
        json.dumps(run_info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
