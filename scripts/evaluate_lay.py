"""Run a lay-question suite through the real chat flow and score the content of every answer.

  python scripts/evaluate_lay.py --suite data/eval/lay_dev_v1.jsonl --run-id base-v11 --mode base
  python scripts/evaluate_lay.py --suite ... --run-id v6-step400 --mode finetuned --adapter PATH

Results are written per case, so an interrupted run continues with the same command. Use the dev suite
for tuning and checkpoint choice; run the final suite once per model after everything is frozen.
"""

from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
# PYTHONPATH may point at an older checkout to measure its flow with the same suite.
if importlib.util.find_spec("kuhp_assistant") is None:
    sys.path.insert(0, str(ROOT / "src"))

import kuhp_assistant  # noqa: E402
from kuhp_assistant.chat_engine import PROMPT_VERSION, ChatEngine, ChatHistoryPair  # noqa: E402
from kuhp_assistant.model import HFGenerator  # noqa: E402
from kuhp_assistant.rag_snapshot import load_snapshot  # noqa: E402
from lay_eval_common import corpus_article_texts, read_jsonl, score_turn, sha256_file, summarize  # noqa: E402


def load_retriever(corpus: Any) -> tuple[Any, dict[str, Any]]:
    from kuhp_assistant import hybrid_retrieval

    loader = getattr(hybrid_retrieval, "load_search_stack", None)
    if loader is None:
        return hybrid_retrieval.HybridRetriever(corpus), {"search": "single query (before chat-v11)"}
    retriever = loader(corpus)
    return retriever, {
        "search": "search_many",
        "lay_terms_sha256": getattr(retriever.lay_index, "sha256", None),
        "reranker": getattr(retriever.reranker, "model_id", None),
        "reranker_device": getattr(retriever.reranker, "device", None),
        "settings": vars(retriever.settings),
    }


def retrieval_hit(turn: dict[str, Any], evidence_ids: list[str] | None, articles: dict[str, str]) -> bool | None:
    """True when every required article reached the prompt; None when nothing was searched or required."""
    groups = turn.get("required_articles") or []
    if evidence_ids is None or not groups:
        return None
    found = {articles[item] for item in evidence_ids if item in articles}
    return all(set(group) & found for group in groups)


def run_case(engine: ChatEngine, case: dict[str, Any], mode: str, texts: dict[str, str], articles: dict[str, str]) -> list[dict[str, Any]]:
    supports_trace = "trace" in inspect.signature(engine.answer_turn).parameters
    history: list[ChatHistoryPair] = []
    rows: list[dict[str, Any]] = []
    for index, turn in enumerate(case["turns"], 1):
        trace: dict[str, Any] = {}
        started = time.perf_counter()
        extra = {"trace": trace} if supports_trace else {}
        answer = engine.answer_turn(turn["question"], mode=mode, history_pairs=tuple(history), **extra)
        seconds = round(time.perf_counter() - started, 2)
        history.append(ChatHistoryPair(user_content=turn["question"], assistant_answer=answer))
        rows.append(
            {
                "case_id": case["id"],
                "turn": index,
                "category": case["category"],
                "kind": case["kind"],
                "question": turn["question"],
                "seconds": seconds,
                "score": score_turn(turn, answer, texts),
                "retrieval_hit": retrieval_hit(turn, trace.get("prompt_evidence_ids"), articles),
                "answer": {
                    **{key: answer.get(key) for key in ("status", "summary", "reason", "missing_facts")},
                    "evidence_ids": [source["id"] for source in answer.get("sources") or []],
                    "legal_basis": answer.get("legal_basis") or [],
                },
                "trace": trace,
            }
        )
    return rows


def code_state() -> dict[str, Any]:
    package = Path(kuhp_assistant.__file__).resolve().parent
    git = lambda *args: subprocess.run(["git", "-C", str(package), *args], capture_output=True, text=True).stdout.strip()
    return {
        "commit": git("rev-parse", "HEAD") or None,
        "uncommitted_changes": bool(git("status", "--porcelain", "--", ".")),
        "files_sha256": {path.name: sha256_file(path) for path in sorted(package.glob("*.py"))},
    }


def markdown(summary: dict[str, Any], rows: list[dict[str, Any]], run: dict[str, Any]) -> str:
    percent = lambda value: "-" if value is None else f"{value:.0%}"
    lines = [
        f"# {run['run_id']}",
        "",
        f"Suite `{run['suite']}`, mode `{run['mode']}`, adapter `{run['adapter']}`, prompt `{run['prompt_version']}`.",
        "Automatic content scores; not a review by a legal expert.",
        "",
        "| Group | Cases passed | Status | Article | Content | Penalty | Withheld | Source found |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    groups = [("All", summary), *summary["by_category"].items(), *summary["by_kind"].items()]
    for name, block in groups:
        lines.append(
            f"| {name} | {block['passed_cases']}/{block['cases']} | {percent(block['status_ok'])} | "
            f"{percent(block['articles_ok'])} | {percent(block['content_ok'])} | {percent(block['penalty_ok'])} | "
            f"{block['validation_failed']} | {percent(block['retrieval_hit'])} |"
        )
    failed = [row for row in rows if not row["score"]["passed"]]
    lines += ["", f"## Failed turns ({len(failed)})", ""]
    for row in failed:
        lines += [
            f"- **{row['case_id']}#{row['turn']}** {row['question']}",
            f"  - {row['answer']['status']}: {row['answer']['summary']}",
            f"  - {'; '.join(row['score']['problems'])}",
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--suite", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--mode", choices=["base", "finetuned"], default="base")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--model", type=Path, default=ROOT / ".models" / "Qwen3-4B")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results" / "evaluation" / "lay")
    parser.add_argument("--limit", type=int, help="Only the first N cases, for a quick check")
    args = parser.parse_args()
    if (args.mode == "finetuned") != (args.adapter is not None):
        parser.error("--adapter is required for --mode finetuned and not used for --mode base")

    corpus = load_snapshot()
    retriever, search = load_retriever(corpus)
    # An older checkout has no chunked prefill; its answers then come from one full read of the prompt.
    chunked = {"prefill_chunk_size": 512} if "prefill_chunk_size" in inspect.signature(HFGenerator).parameters else {}
    generator = HFGenerator(args.model, args.adapter, max_new_tokens=512, local_files_only=True, **chunked)
    engine = ChatEngine(corpus=corpus, retriever=retriever, generator=generator)
    adapter_weights = args.adapter / "adapter_model.safetensors" if args.adapter else None
    run = {
        "run_id": args.run_id,
        "suite": args.suite.name,
        "suite_sha256": sha256_file(args.suite),
        "mode": args.mode,
        "adapter": args.adapter.name if args.adapter else None,
        "adapter_sha256": sha256_file(adapter_weights) if adapter_weights else None,
        "model_revision": generator.model_revision,
        "prompt_version": PROMPT_VERSION,
        "corpus_chunks_sha256": corpus.chunks_sha256,
        "search": search,
        "code": code_state(),
    }

    folder = args.output_dir / args.run_id
    folder.mkdir(parents=True, exist_ok=True)
    run_path, rows_path = folder / "run.json", folder / "turns.jsonl"
    if run_path.is_file():
        if json.loads(run_path.read_text(encoding="utf-8")) != run:
            raise SystemExit(f"{folder} holds a run with other settings or code; choose another --run-id")
    else:
        run_path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    cases = read_jsonl(args.suite)[: args.limit]
    turns_per_case = {case["id"]: len(case["turns"]) for case in cases}
    done = read_jsonl(rows_path) if rows_path.is_file() else []
    finished = {row["case_id"] for row in done if row["turn"] == turns_per_case.get(row["case_id"])}
    texts = corpus_article_texts()
    articles = {item.id: item.article.upper() for item in corpus.evidence}
    with rows_path.open("a", encoding="utf-8", newline="\n") as stream:
        for number, case in enumerate(cases, 1):
            if case["id"] in finished:
                continue
            rows = run_case(engine, case, args.mode, texts, articles)
            stream.write("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
            stream.flush()
            done += rows
            marks = " ".join("ok" if row["score"]["passed"] else "x" for row in rows)
            print(f"[{number}/{len(cases)}] {case['id']} {marks} {sum(row['seconds'] for row in rows):.0f}s", flush=True)

    rows = [row for row in done if row["case_id"] in turns_per_case]
    summary = summarize(rows)
    seconds = sorted(row["seconds"] for row in rows)
    summary["seconds_median"] = seconds[len(seconds) // 2] if seconds else None
    summary["seconds_max"] = seconds[-1] if seconds else None
    (folder / "summary.json").write_text(
        json.dumps({"run": run, "summary": summary}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (folder / "report.md").write_text(markdown(summary, rows, run), encoding="utf-8", newline="\n")
    print(json.dumps({key: value for key, value in summary.items() if not key.startswith("by_")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
