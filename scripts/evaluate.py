"""Run the held-out pilot questions; save comparable base/adapter outputs."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.engine import Assistant  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--source-only", action="store_true", help="Check retrieval and routing without downloading an LLM")
    parser.add_argument("--cases", type=Path, default=ROOT / "data" / "eval" / "heldout_queries.jsonl")
    parser.add_argument("--semantic-threshold", type=float, default=0.82)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "pilot_evaluation.jsonl")
    args = parser.parse_args()
    if not args.source_only and not args.adapter:
        parser.error("--adapter is required for a base-versus-finetuned comparison")

    cases = [json.loads(line) for line in args.cases.read_text(encoding="utf-8").splitlines() if line.strip()]
    if args.source_only:
        generator = None
        modes = ["source_only"]
    else:
        from kuhp_assistant.model import HFGenerator

        generator = HFGenerator(args.model, args.adapter)
        modes = ["base", "finetuned"]
    assistant = Assistant(generator, semantic_threshold=args.semantic_threshold)
    rows = []
    for mode in modes:
        for case in cases:
            started = time.perf_counter()
            answer = assistant.ask(case["question"], "base" if mode == "source_only" else mode)
            elapsed = time.perf_counter() - started
            actual_ids = [source.id for source in answer.sources]
            expected_ids = case["gold_evidence_ids"]
            if case["expected_status"] in {"out_of_scope", "unsupported_time"}:
                routing_ok = answer.status == case["expected_status"]
            elif mode == "source_only":
                routing_ok = answer.status == "source_only"
            else:
                routing_ok = answer.status == case["expected_status"]
            row = {
                "id": case["id"], "question": case["question"], "mode": mode,
                "expected_status": case["expected_status"], "expected_evidence_ids": expected_ids,
                "actual_evidence_ids": actual_ids, "routing_ok": routing_ok,
                "gold_evidence_retrieved": set(expected_ids).issubset(actual_ids),
                "elapsed_seconds": round(elapsed, 3), "answer": answer.as_dict(),
                "manual_groundedness": None, "manual_notes": None,
            }
            rows.append(row)
            print(f"{mode}: {case['id']} -> {answer.status}; sources={actual_ids}; {elapsed:.1f}s")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    metrics = {}
    for mode in modes:
        group = [row for row in rows if row["mode"] == mode]
        with_evidence = [row for row in group if row["expected_evidence_ids"]]
        metrics[mode] = {
            "cases": len(group),
            "routing_accuracy": round(sum(row["routing_ok"] for row in group) / len(group), 3),
            "gold_evidence_recall": round(sum(row["gold_evidence_retrieved"] for row in with_evidence) / len(with_evidence), 3),
            "median_latency_seconds": sorted(row["elapsed_seconds"] for row in group)[len(group) // 2],
        }
    (args.output.parent / f"{args.output.stem}_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
