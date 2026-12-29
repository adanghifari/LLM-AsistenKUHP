"""End-to-end live ChatEngine evaluator for the chat-v9 multi-turn suite."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.chat_engine import ChatEngine, ChatHistoryPair, PROMPT_VERSION
from kuhp_assistant.hybrid_retrieval import HybridRetriever
from kuhp_assistant.model import HFGenerator
from kuhp_assistant.rag_snapshot import load_snapshot

DEFAULT_CASES = ROOT / "data" / "eval" / "chat_v9_live_eval.jsonl"
DEFAULT_MODEL = ROOT / ".models" / "Qwen3-4B"
VALID_STATUSES = {
    "supported",
    "needs_facts",
    "out_of_scope",
    "unsupported_time",
    "small_talk",
    "assistant_info",
}


def load_suite(path: Path) -> list[dict[str, Any]]:
    cases = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]
    if not cases:
        raise ValueError(f"Evaluation suite is empty: {path}")
    seen_ids: set[str] = set()
    for case in cases:
        cid = case.get("id")
        if not isinstance(cid, str) or not cid or cid in seen_ids:
            raise ValueError(f"Invalid or duplicate case id: {cid}")
        seen_ids.add(cid)
        turns = case.get("turns")
        if not isinstance(turns, list) or not turns:
            raise ValueError(f"Case {cid} must define at least one turn")
        for idx, turn in enumerate(turns):
            if not isinstance(turn.get("question"), str) or not turn["question"].strip():
                raise ValueError(f"Case {cid} turn {idx} missing question")
            statuses = turn.get("expected_statuses")
            if not isinstance(statuses, list) or not statuses or not set(statuses).issubset(VALID_STATUSES):
                raise ValueError(f"Case {cid} turn {idx} has invalid expected_statuses: {statuses}")
    return cases


def evaluate_turn_result(turn_spec: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    sources = result.get("sources") or []
    cited_articles = sorted({str(src.get("article", "")).upper() for src in sources if src.get("article")})
    status = str(result.get("status", ""))
    status_ok = status in set(turn_spec["expected_statuses"])
    validation_ok = (not turn_spec.get("must_not_fail_validation", True)) or (status != "validation_failed")
    req_articles = [str(a).upper() for a in turn_spec.get("required_articles", [])]
    forb_articles = [str(a).upper() for a in turn_spec.get("forbidden_articles", [])]
    required_articles_ok = all(art in cited_articles for art in req_articles)
    forbidden_articles_ok = all(art not in cited_articles for art in forb_articles)
    empty_evidence_ok = (not turn_spec.get("require_empty_evidence", False)) or (len(sources) == 0)
    combined_text = f"{result.get('summary', '')} {result.get('reason', '')}".casefold()
    req_substrings = [s.casefold() for s in turn_spec.get("required_substrings", [])]
    substrings_ok = all(sub in combined_text for sub in req_substrings)

    passed = (
        status_ok
        and validation_ok
        and required_articles_ok
        and forbidden_articles_ok
        and empty_evidence_ok
        and substrings_ok
    )
    return {
        "question": turn_spec["question"],
        "passed": passed,
        "status": status,
        "expected_statuses": turn_spec["expected_statuses"],
        "cited_articles": cited_articles,
        "required_articles": req_articles,
        "forbidden_articles": forb_articles,
        "evidence_ids": [src.get("id") for src in sources],
        "summary": result.get("summary", ""),
        "reason": result.get("reason", ""),
        "missing_facts": list(result.get("missing_facts") or []),
        "checks": {
            "status_ok": status_ok,
            "validation_ok": validation_ok,
            "required_articles_ok": required_articles_ok,
            "forbidden_articles_ok": forbidden_articles_ok,
            "empty_evidence_ok": empty_evidence_ok,
            "substrings_ok": substrings_ok,
        },
        "prompt_version": result.get("prompt_version"),
        "model_mode": result.get("model_mode"),
    }


def run_suite_with_engine(
    cases: list[dict[str, Any]],
    engine: ChatEngine,
    *,
    mode: str,
) -> dict[str, Any]:
    started = time.perf_counter()
    case_reports: list[dict[str, Any]] = []
    passed_turns = 0
    passed_cases = 0
    total_turns = sum(len(c["turns"]) for c in cases)

    for case in cases:
        history: list[ChatHistoryPair] = []
        turn_reports: list[dict[str, Any]] = []
        case_ok = True
        for turn_spec in case["turns"]:
            result = engine.answer_turn(turn_spec["question"], mode=mode, history_pairs=history)
            report = evaluate_turn_result(turn_spec, result)
            turn_reports.append(report)
            if report["passed"]:
                passed_turns += 1
            else:
                case_ok = False
            history.append(ChatHistoryPair(user_content=turn_spec["question"], assistant_answer=result))
        if case_ok:
            passed_cases += 1
        case_reports.append(
            {
                "id": case["id"],
                "category": case["category"],
                "passed": case_ok,
                "turns": turn_reports,
            }
        )

    elapsed = round(time.perf_counter() - started, 2)
    return {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "prompt_version": PROMPT_VERSION,
        "case_count": len(cases),
        "passed_cases": passed_cases,
        "turn_count": total_turns,
        "passed_turns": passed_turns,
        "elapsed_seconds": elapsed,
        "cases": case_reports,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--adapter", type=Path, default=None, help="Path to LoRA adapter directory (omit with --base-only)")
    parser.add_argument("--base-only", action="store_true", help="Evaluate base model without adapter")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON report output path")
    parser.add_argument(
        "--validate-suite-only",
        action="store_true",
        help="Validate suite schema only without loading models or running inference.",
    )
    args = parser.parse_args()

    cases = load_suite(args.cases)
    total_turns = sum(len(c["turns"]) for c in cases)
    if args.validate_suite_only:
        print(
            json.dumps(
                {
                    "status": "SUITE_VALID",
                    "prompt_version": PROMPT_VERSION,
                    "cases_path": args.cases.as_posix(),
                    "case_count": len(cases),
                    "turn_count": total_turns,
                    "inference_executed": False,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    if not args.base_only and args.adapter is None:
        raise SystemExit("Provide --adapter <path> or --base-only.")

    corpus = load_snapshot()
    retriever = HybridRetriever(corpus)
    mode = "base" if args.base_only else "finetuned"
    generator = HFGenerator(
        model_id=args.model,
        adapter=None if args.base_only else args.adapter,
        max_new_tokens=args.max_new_tokens,
        local_files_only=True,
    )
    engine = ChatEngine(corpus=corpus, retriever=retriever, generator=generator)
    payload = run_suite_with_engine(cases, engine, mode=mode)
    payload["model"] = str(args.model)
    payload["adapter"] = None if args.base_only else str(args.adapter)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
