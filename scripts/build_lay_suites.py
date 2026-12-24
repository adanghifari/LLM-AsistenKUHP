"""Check drafted lay questions and freeze them into the development and final suites.

`--check DRAFT` is for authors: it validates the schema, runs the good/wrong example answers through
the scorer, and reports wording that is too close to existing training or benchmark questions.
`--freeze DRAFT...` writes the two suites, the scoring self-test, and their manifests.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from lay_eval_common import (  # noqa: E402
    DEV_SUITE,
    EVAL_DIR,
    FINAL_SUITE,
    ROOT,
    SELFTEST_SUITE,
    corpus_article_texts,
    corpus_chunk_articles,
    nearest_overlaps,
    read_jsonl,
    run_selftest,
    sha256_file,
    validate_suite,
)

NEAR_DUPLICATE_THRESHOLD = 0.45
EXAMPLE_FIELD = "examples"
V5_FINAL = ROOT / "colab" / "kuhp-sft-v5-colab-handoff-883c24aa" / "data" / "sft" / "final" / "v5"
V3_FINAL = ROOT / "colab" / "kuhp-sft-colab-handoff-132d6a58" / "data" / "sft" / "final" / "v3"
OLD_SUITES = (
    "benchmark_v1_frozen.jsonl",
    "benchmark_v2_sft_holdout.jsonl",
    "benchmark_v2_behavior_holdout.jsonl",
    "chat_v9_live_eval.jsonl",
)


def reference_questions() -> dict[str, str]:
    """Questions already used for training or in earlier evaluations."""
    references: dict[str, str] = {}
    for folder in (V3_FINAL, V5_FINAL):
        for name in ("train.jsonl", "valid.jsonl"):
            for row in read_jsonl(folder / name):
                references[f"{folder.name}/{name}:{row['id']}"] = str(row.get("question") or "")
    for name in OLD_SUITES:
        for row in read_jsonl(EVAL_DIR / name):
            turns = row.get("turns") or [row]
            for index, turn in enumerate(turns, 1):
                references[f"{name}:{row['id']}#{index}"] = str(turn.get("question") or "")
    return references


def split_examples(cases: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    clean_cases: list[dict[str, Any]] = []
    examples: dict[str, dict[str, Any]] = {}
    for case in cases:
        turns = []
        for index, turn in enumerate(case.get("turns") or [], 1):
            turn = dict(turn)
            pair = turn.pop(EXAMPLE_FIELD, None)
            if pair:
                examples[f"{case['id']}#{index}"] = pair
            turns.append(turn)
        clean_cases.append({**case, "turns": turns})
    return clean_cases, examples


def check(cases: list[dict[str, Any]]) -> dict[str, Any]:
    clean, examples = split_examples(cases)
    errors = validate_suite(clean, corpus_chunk_articles())
    selftest = run_selftest(clean, examples, corpus_article_texts()) if not errors else ["skipped until schema errors are fixed"]
    questions = {
        f"{case['id']}#{index}": turn["question"]
        for case in clean
        for index, turn in enumerate(case["turns"], 1)
        # Short follow-ups such as "Kalau malam hari?" are only meaningful with their history.
        if case["category"] != "obrolan" and len(turn["question"]) >= 40
    }
    references = reference_questions()
    overlaps = [
        {"score": score, "question": qid, "reference": key, "reference_text": references[key]}
        for score, qid, key in nearest_overlaps(questions, references, NEAR_DUPLICATE_THRESHOLD)
    ]
    inner = [
        (score, left, right)
        for score, left, right in nearest_overlaps(questions, questions, NEAR_DUPLICATE_THRESHOLD)
        if left < right
    ]
    return {
        "cases": len(clean),
        "splits": dict(Counter(case.get("split") for case in clean)),
        "categories": dict(Counter(case.get("category") for case in clean)),
        "kinds": dict(Counter(case.get("kind") for case in clean)),
        "schema_errors": errors,
        "selftest_failures": selftest,
        "near_duplicates_of_training_or_old_tests": overlaps,
        "near_duplicates_inside_draft": inner,
        "ok": not errors and not selftest and not overlaps and not inner,
    }


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8", newline="\n")


def freeze(cases: list[dict[str, Any]], frozen_on: str) -> dict[str, Any]:
    report = check(cases)
    if not report["ok"]:
        raise SystemExit(json.dumps(report, ensure_ascii=False, indent=2))
    clean, examples = split_examples(cases)
    outputs: dict[str, Any] = {}
    for split, path, purpose in (
        ("dev", DEV_SUITE, "Pipeline tuning and checkpoint choice. Do not report as the final result."),
        ("final", FINAL_SUITE, "Final comparison only. Do not tune prompts, search, data, or checkpoints on it."),
    ):
        rows = [
            {key: value for key, value in case.items() if key != "split"}
            for case in clean
            if case["split"] == split
        ]
        write_jsonl(path, rows)
        manifest = {
            "benchmark_id": path.stem,
            "status": "frozen",
            "frozen_on": frozen_on,
            "purpose": purpose,
            "cases_sha256": sha256_file(path),
            "case_count": len(rows),
            "turn_count": sum(len(case["turns"]) for case in rows),
            "categories": dict(Counter(case["category"] for case in rows)),
            "kinds": dict(Counter(case["kind"] for case in rows)),
            "corpus_chunks_sha256": sha256_file(ROOT / "data" / "rag" / "v2" / "chunks.jsonl"),
            "authoring": "AI-written lay questions, checked against the corpus text by a separate AI reviewer.",
            "human_review_performed": False,
            "legal_expert_review_performed": False,
            "training_use_allowed": False,
        }
        path.with_name(f"{path.stem}_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        outputs[split] = manifest
    ordered = sorted(examples)
    write_jsonl(SELFTEST_SUITE, [{"turn": key, **examples[key]} for key in ordered])
    return outputs


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drafts", nargs="+", type=Path)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    cases = [case for path in args.drafts for case in read_jsonl(path)]
    if args.freeze:
        print(json.dumps(freeze(cases, args.date), ensure_ascii=False, indent=2))
        return
    report = check(cases)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
