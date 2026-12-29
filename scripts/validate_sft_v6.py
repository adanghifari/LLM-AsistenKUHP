"""Check the V6 SFT candidate and write its validation report and manifest.

Checks every row with the app's own validators and prompts, then checks isolation:
- no question equal or close in wording to an old benchmark question, and no old-benchmark article except the ones D-25
  allows (these are counted separately);
- no article both in train and in valid;
- no question close in wording to a lay test question;
- no repeated filler sentence or template reason left (a template reason is one used for several
  articles; a needs_facts row may keep one when it says why facts are needed);
- every article a team answer cites is named in its summary, or is reported;
- with --tokenizer, every row fits the trainer's max length with a clean prompt/completion split.

Usage:
  python scripts/validate_sft_v6.py [--tokenizer .models/Qwen3-4B]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
for folder in (SCRIPTS, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from sft_v6_common import (  # noqa: E402
    ALLOWED_BENCHMARK_ARTICLES,
    BENCHMARK_WORDING_LIMIT,
    CANDIDATE_DIR as OUT_DIR,
    FILLER_REASON_REPEATS,
    FILLER_SENTENCE_REPEATS,
    LAY_SUITES,
    LAY_WORDING_LIMIT,
    PROMPT_VERSION,
    TEMPLATE_REASON_ARTICLES,
    V6_MAX_LENGTH,
    mask_articles,
    sentences,
    test_questions,
)
from kuhp_assistant.chat_engine import validate_chat_model_output, validate_intent_route  # noqa: E402
from kuhp_assistant.rag_snapshot import load_snapshot  # noqa: E402
from lay_eval_common import nearest_overlaps, read_jsonl  # noqa: E402
from sft_v5_common import (  # noqa: E402
    is_valid_role_sequence,
    load_benchmark_exclusions,
    measure_completion_only_tokens,
    runtime_v5_prompts,
    sha256_file,
    sha256_text,
)

ARTICLE_RE = re.compile(r"\bPasal\s+(\d+[A-Z]?)\b")


def validate(records: list[dict[str, Any]], tokenizer: Any | None) -> dict[str, Any]:
    corpus = load_snapshot()
    chunks = {item.id: item for item in corpus.evidence}
    exclusions = load_benchmark_exclusions(corpus)
    blocked = exclusions["articles"] - ALLOWED_BENCHMARK_ARTICLES
    prompts = runtime_v5_prompts(corpus)
    checks: Counter[str] = Counter()
    allowed_use: Counter[str] = Counter()
    articles_by_split: dict[str, set[str]] = defaultdict(set)
    summary_names_cited = Counter()
    # Filler is a V5 template problem; team answers repeat their article's penalty on purpose.
    later_sentences: Counter[str] = Counter()
    team_repeats: Counter[str] = Counter()
    reasons: Counter[str] = Counter()
    reason_articles: dict[str, set[str]] = defaultdict(set)
    team_unnamed: dict[str, list[str]] = {}
    tokens: list[dict[str, Any]] = []
    seen: set[str] = set()

    for row in records:
        rid = row["id"]
        assert rid not in seen, f"Duplicate id {rid}"
        seen.add(rid)
        split = row["split"]
        assert split in {"train", "valid"}, f"Bad split in {rid}"
        messages = row["messages"]
        assert is_valid_role_sequence([m["role"] for m in messages]), f"Bad roles in {rid}"
        assert messages[0]["content"] == prompts[row["task_type"]], f"System prompt differs from the app in {rid}"
        target = json.loads(messages[-1]["content"])
        question = row["question"]
        normalized = re.sub(r"\s+", " ", question).strip().casefold()
        assert normalized not in exclusions["questions"], f"Old benchmark question in {rid}"

        if row["task_type"] == "router":
            route = validate_intent_route(target)
            if route["intent"] in {"small_talk", "assistant_info"}:
                validate_chat_model_output(
                    {"status": route["intent"], "summary": route["summary"], "reason": "", "missing_facts": [],
                     "evidence_ids": []}, [], question,
                )
            checks[f"router_{route['intent']}"] += 1
        else:
            context = []
            for item in row["context"]:
                chunk = chunks[item["evidence_id"]]
                assert chunk.review_status == "verified_source", f"Unverified chunk in {rid}"
                assert sha256_text(chunk.text) == item["source_text_sha256"], f"Chunk text changed in {rid}"
                assert chunk.prompt_block() in messages[-2]["content"], f"Chunk missing from prompt in {rid}"
                context.append(chunk)
            try:
                validate_chat_model_output(target, context, question)
            except ValueError as exc:
                raise AssertionError(f"App validator rejects {rid}: {exc}") from exc
            checks[f"legal_{target['status']}"] += 1
            cited = {str(chunks[eid].article).upper() for eid in target["evidence_ids"] if chunks[eid].article}
            if target["status"] in {"supported", "needs_facts"}:
                named = set(ARTICLE_RE.findall(target["summary"]))
                summary_names_cited[row.get("source", "v5")] += 1
                summary_names_cited[f"{row.get('source', 'v5')}_named"] += int(bool(cited & named))
                statutes = {
                    str(chunks[eid].article).upper() for eid in target["evidence_ids"]
                    if chunks[eid].record_type == "statute_article"
                } - {"79"}
                if row.get("source") and statutes - named:
                    team_unnamed[rid] = sorted(statutes - named)
            for part in sentences(target["summary"])[1:]:
                (team_repeats if row.get("source") else later_sentences)[mask_articles(part)] += 1
            if target["reason"] and target["status"] != "needs_facts":
                masked = mask_articles(target["reason"])
                reasons[masked] += 1
                reason_articles[masked] |= {str(a).upper() for a in row.get("source_article_ids", [])} or {target["status"]}
            used = cited | {str(a).upper() for a in row.get("source_article_ids", [])}
            in_context = {str(chunk.article).upper() for chunk in context if chunk.article}
            assert not (used | in_context) & blocked, f"Old benchmark article {(used | in_context) & blocked} in {rid}"
            for article in (used | in_context) & ALLOWED_BENCHMARK_ARTICLES:
                allowed_use[article] += 1
            articles_by_split[split] |= used

        if tokenizer is not None:
            total, completion = measure_completion_only_tokens(row, tokenizer)
            assert total <= V6_MAX_LENGTH, f"{rid} has {total} tokens, over {V6_MAX_LENGTH}"
            tokens.append({"id": rid, "total_tokens": total, "completion_tokens": completion})

    leaked = articles_by_split["train"] & articles_by_split["valid"]
    assert not leaked, f"Articles in both train and valid: {sorted(leaked)[:10]}"
    filler = {text: n for text, n in later_sentences.items() if n >= FILLER_SENTENCE_REPEATS}
    assert not filler, f"Repeated filler sentences remain: {list(filler)[:3]}"
    repeated_reasons = {
        text: n for text, n in reasons.items()
        if n >= FILLER_REASON_REPEATS
        and (len(reason_articles[text]) >= TEMPLATE_REASON_ARTICLES or "out_of_scope" in reason_articles[text])
    }
    assert not repeated_reasons, f"Repeated reasons remain: {list(repeated_reasons)[:3]}"
    team = summary_names_cited["team_table_lay_qa_v1"]
    assert summary_names_cited["team_table_lay_qa_v1_named"] == team, "A team answer does not name its article"

    benchmarks = {str(index): text for index, text in enumerate(sorted(exclusions["questions"]))}
    questions = {row["id"]: row["question"] for row in records}
    near_benchmark = nearest_overlaps(questions, benchmarks, BENCHMARK_WORDING_LIMIT)
    assert not near_benchmark, f"Questions close to old benchmark questions: {near_benchmark[:5]}"

    tests = {test["id"]: test["question"] for test in test_questions() if len(test["question"]) >= 40}
    near = nearest_overlaps({row["id"]: row["question"] for row in records}, tests, LAY_WORDING_LIMIT)
    assert not near, f"Questions close to lay tests: {near[:5]}"

    report = {
        "prompt_version": PROMPT_VERSION,
        "checks": dict(checks),
        "rows": dict(Counter(f"{row['split']}:{row['task_type']}" for row in records)),
        "rows_by_source": dict(Counter(row.get("source", "v5") for row in records)),
        "summary_names_cited_article": {
            source: f"{summary_names_cited[source + '_named']}/{summary_names_cited[source]}"
            for source in ("v5", "team_table_lay_qa_v1")
        },
        "team_cited_articles_not_named": team_unnamed,
        "articles": {split: len(found) for split, found in articles_by_split.items()},
        "train_valid_article_overlap": 0,
        "old_benchmark": {
            "blocked_articles_found": 0,
            "question_matches": 0,
            "wording_limit": BENCHMARK_WORDING_LIMIT,
            "close_questions": 0,
            "allowed_articles_used": dict(sorted(allowed_use.items())),
            "benchmark_hashes": exclusions["hashes"],
        },
        "lay_tests": {
            "wording_limit": LAY_WORDING_LIMIT,
            "close_questions": 0,
            "suite_sha256": {path.name: sha256_file(path) for path in LAY_SUITES},
        },
        "filler": {
            "scope": "V5 rows",
            "sentences_repeated": 0,
            "reasons_repeated": 0,
            "team_sentences_repeated_10_or_more": {
                text: n for text, n in team_repeats.most_common() if n >= FILLER_SENTENCE_REPEATS
            },
        },
    }
    if tokens:
        report["tokens"] = {
            "max_length": V6_MAX_LENGTH,
            "max_total": max(t["total_tokens"] for t in tokens),
            "mean_total": round(sum(t["total_tokens"] for t in tokens) / len(tokens), 1),
            "completion_tokens_train": sum(t["completion_tokens"] for t, r in zip(tokens, records) if r["split"] == "train"),
        }
    return report, tokens


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tokenizer", type=Path, help="Local Qwen3-4B folder for token checks")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    records = [row for split in ("train", "valid") for row in read_jsonl(OUT_DIR / f"{split}.jsonl")]
    tokenizer = None
    if args.tokenizer:
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(str(args.tokenizer), local_files_only=True)
    report, tokens = validate(records, tokenizer)
    if tokens:
        (OUT_DIR / "token_ledger.jsonl").write_text(
            "".join(json.dumps(t) + "\n" for t in tokens), encoding="utf-8", newline="\n"
        )
    (OUT_DIR / "validation.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    build = json.loads((OUT_DIR / "build_report.json").read_text(encoding="utf-8"))
    manifest = {
        "dataset_id": "kuhp-sft-v6-conversational",
        "version": "6",
        "status": "candidate",
        "training_ready": False,
        "prompt_version": PROMPT_VERSION,
        "sources": {
            "v5_final": "colab/kuhp-sft-v5-colab-handoff-883c24aa/data/sft/final/v5 (cleaned by fixed rules)",
            "team_table": "data/sft/source/v6/lay_qa_team_v1.jsonl (AI-written per the file, not legal-expert reviewed)",
        },
        "human_review_performed": False,
        "legal_expert_review_performed": False,
        "files": {
            name: {"sha256": sha256_file(OUT_DIR / name), "record_count": len(read_jsonl(OUT_DIR / name))}
            for name in ("train.jsonl", "valid.jsonl")
        },
        "inputs": build["inputs"],
        "validation_sha256": sha256_file(OUT_DIR / "validation.json"),
        "trainer_max_length": V6_MAX_LENGTH,
    }
    (OUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
