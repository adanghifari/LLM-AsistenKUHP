"""Shared validation, benchmark-overlap, and completion-only token checks for SFT V4."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.chat_engine import (
    ChatEngine,
    PROMPT_VERSION,
    extract_articles,
    validate_chat_model_output,
    validate_intent_route,
)
from kuhp_assistant.engine import validate_model_output
from kuhp_assistant.rag_snapshot import Evidence, SnapshotCorpus, load_snapshot


BENCHMARKS = (
    "benchmark_v1_frozen.jsonl",
    "benchmark_v2_sft_holdout.jsonl",
    "benchmark_v2_behavior_holdout.jsonl",
)
V4_LOSS_MASK_MODE = "final_assistant_completion_only"
V4_MAX_LENGTH = 3072


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def serialize_jsonl_row(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def write_bytes_if_changed(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def runtime_v4_prompts(corpus: SnapshotCorpus | None = None) -> dict[str, str]:
    """Return the exact runtime chat-v9 system prompts keyed by task_type."""
    active_corpus = corpus or load_snapshot()
    engine = ChatEngine(corpus=active_corpus, retriever=None, generator=None)
    return {
        "router": engine._build_router_system_prompt(),
        "legal_answer": engine._build_system_prompt(),
    }


def load_benchmark_exclusions(corpus: SnapshotCorpus) -> dict[str, Any]:
    """Collect all articles, gold IDs, and normalized questions from the 3 frozen benchmarks."""
    chunk_by_id = {item.id: item for item in corpus.evidence}
    articles: set[str] = set()
    gold_ids: set[str] = set()
    questions: set[str] = set()
    hashes: dict[str, str] = {}

    for name in BENCHMARKS:
        path = ROOT / "data" / "eval" / name
        hashes[name] = sha256_file(path)
        for row in read_jsonl(path):
            gold_ids.update(row.get("gold_evidence_ids", []))
            articles.update(str(a).upper() for a in row.get("source_article_ids", []))
            for eid in row.get("gold_evidence_ids", []):
                ev = chunk_by_id.get(eid)
                if ev is not None and ev.article:
                    articles.add(str(ev.article).upper())
            questions.add(re.sub(r"\s+", " ", str(row.get("question", ""))).strip().casefold())

    return {
        "articles": articles,
        "gold_ids": gold_ids,
        "questions": questions,
        "hashes": hashes,
    }


def is_valid_role_sequence(roles: list[str]) -> bool:
    return (
        len(roles) >= 3
        and len(roles) % 2 == 1
        and roles[0] == "system"
        and all(role == "user" for role in roles[1::2])
        and all(role == "assistant" for role in roles[2::2])
    )


def validate_v4_records(
    records: list[dict[str, Any]],
    corpus: SnapshotCorpus,
    prompts_by_task: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Strictly validate all V4 multi-task/multi-turn records against production guards and benchmark isolation."""
    prompts = prompts_by_task or runtime_v4_prompts(corpus)
    prompt_hashes = {task: sha256_text(text) for task, text in prompts.items()}
    evidence_by_id: dict[str, Evidence] = {item.id: item for item in corpus.evidence}
    exclusions = load_benchmark_exclusions(corpus)

    seen_ids: set[str] = set()
    seen_prompt_keys: set[tuple[str, str]] = set()
    article_splits: dict[str, set[str]] = defaultdict(set)
    checks: Counter[str] = Counter()
    overlap_counts: dict[str, Counter[str]] = defaultdict(Counter)

    for r in records:
        rid = str(r.get("id", ""))
        assert rid and rid not in seen_ids, f"Empty or duplicate record id: {rid}"
        seen_ids.add(rid)

        split = str(r.get("split", ""))
        assert split in {"train", "validation", "valid"}, f"Invalid split in {rid}: {split}"
        norm_split = "valid" if split == "validation" else split

        task_type = str(r.get("task_type", ""))
        assert task_type in prompts, f"Invalid task_type in {rid}: {task_type}"

        messages = r.get("messages")
        assert isinstance(messages, list), f"Messages must be a list in {rid}"
        roles = [str(m.get("role", "")) for m in messages]
        assert is_valid_role_sequence(roles), f"Invalid role sequence in {rid}: {roles}"

        system_content = messages[0].get("content", "")
        assert sha256_text(system_content) == prompt_hashes[task_type], (
            f"System prompt drift for task {task_type} in {rid}"
        )

        # Deduplicate exact (task_type, full prompt conversation) pairs
        prompt_sig = json.dumps(
            [(m["role"], re.sub(r"\s+", " ", m["content"]).strip().casefold()) for m in messages[:-1]],
            ensure_ascii=False,
        )
        prompt_key = (task_type, prompt_sig)
        assert prompt_key not in seen_prompt_keys, f"Duplicate prompt in {rid}"
        seen_prompt_keys.add(prompt_key)

        question = str(r.get("question", "")).strip()
        assert question, f"Missing question in {rid}"
        norm_q = re.sub(r"\s+", " ", question).strip().casefold()
        target_raw = messages[-1].get("content", "")
        target = json.loads(target_raw)
        assert isinstance(target, dict), f"Target JSON must be object in {rid}"

        if task_type == "router":
            validated_route = validate_intent_route(target)
            checks["validate_intent_route"] += 1
            intent = validated_route["intent"]
            assert intent == r.get("answerability"), f"Router intent mismatch in {rid}"
            if intent in {"small_talk", "assistant_info"}:
                validate_chat_model_output(
                    {
                        "status": intent,
                        "summary": validated_route["summary"],
                        "reason": "",
                        "missing_facts": [],
                        "evidence_ids": [],
                    },
                    [],
                    question,
                )
                checks["validate_chat_model_output_conversational"] += 1
            elif intent == "legal":
                # Model-led rewrite must not invent article numbers when user didn't state one.
                if not extract_articles(question):
                    assert not extract_articles(validated_route["retrieval_query"]), (
                        f"Router query invented article number without user reference in {rid}: "
                        f"{validated_route['retrieval_query']}"
                    )
            else:
                assert validated_route["summary"] == "" and validated_route["retrieval_query"] == "", (
                    f"out_of_scope router must leave summary and retrieval_query empty in {rid}"
                )

            # Check question overlap against frozen benchmarks
            q_overlap = norm_q in exclusions["questions"]
            overlap_counts[norm_split]["records"] += 1
            overlap_counts[norm_split]["question"] += int(q_overlap)
            overlap_counts[norm_split]["any"] += int(q_overlap)
            assert not q_overlap, f"Router question overlaps frozen benchmark in {rid}: {question}"
            continue

        # task_type == "legal_answer"
        context_rows = r.get("context")
        assert isinstance(context_rows, list), f"Missing context list in {rid}"
        context_evidences: list[Evidence] = []
        user_turn_content = messages[-2]["content"]
        for c in context_rows:
            cid = str(c["evidence_id"])
            assert cid in evidence_by_id, f"Unknown active RAG v2 chunk_id {cid} in {rid}"
            ev = evidence_by_id[cid]
            assert ev.prompt_block() in user_turn_content, f"Prompt block for {cid} missing in user prompt of {rid}"
            context_evidences.append(ev)

        assert set(target.keys()) == {"status", "summary", "reason", "missing_facts", "evidence_ids"}, (
            f"Unexpected target keys in {rid}: {sorted(target.keys())}"
        )
        assert target["status"] == r.get("answerability"), f"Status mismatch in {rid}"
        assert target["evidence_ids"] == r.get("evidence_ids"), f"evidence_ids mismatch in {rid}"
        expected_gold = [c["evidence_id"] for c in context_rows if c.get("role") == "gold"]
        assert set(target["evidence_ids"]) == set(expected_gold), (
            f"Gold role mismatch in {rid}: {target['evidence_ids']} vs {expected_gold}"
        )

        try:
            validate_model_output(target, context_evidences)  # type: ignore[arg-type]
            checks["validate_model_output"] += 1
            validate_chat_model_output(target, context_evidences, question)
            checks["validate_chat_model_output"] += 1
        except Exception as exc:
            raise AssertionError(f"Production validator failed on {rid}: {exc}") from exc

        src_articles = {str(a).upper() for a in r.get("source_articles", []) if str(a).strip()}
        for art in src_articles:
            article_splits[art].add(norm_split)

        # Benchmark zero-overlap checks
        art_overlap = bool(src_articles & exclusions["articles"])
        gold_overlap = bool(set(target["evidence_ids"]) & exclusions["gold_ids"])
        q_overlap = norm_q in exclusions["questions"]
        ctx_overlap = any(
            ev.id in exclusions["gold_ids"] or str(ev.article).upper() in exclusions["articles"]
            for ev in context_evidences
        )
        any_overlap = art_overlap or gold_overlap or q_overlap or ctx_overlap
        overlap_counts[norm_split]["records"] += 1
        overlap_counts[norm_split]["article"] += int(art_overlap)
        overlap_counts[norm_split]["gold"] += int(gold_overlap)
        overlap_counts[norm_split]["question"] += int(q_overlap)
        overlap_counts[norm_split]["context"] += int(ctx_overlap)
        overlap_counts[norm_split]["any"] += int(any_overlap)
        assert not any_overlap, (
            f"Benchmark overlap in {rid}: art={art_overlap}, gold={gold_overlap}, q={q_overlap}, ctx={ctx_overlap}"
        )

    leaked_split_articles = sorted(art for art, splits in article_splits.items() if len(splits) > 1)
    assert not leaked_split_articles, (
        f"Articles leaked between train and validation splits: {leaked_split_articles[:10]}"
    )

    # Negative controls: verify production guards reject invalid inputs.
    try:
        validate_model_output(
            {
                "status": "supported",
                "summary": "Pasal 476 mengatur pencurian.",
                "reason": "Bukti mendukung.",
                "missing_facts": [],
                "evidence_ids": ["invented-chunk-id"],
            },
            [],
        )
    except ValueError:
        checks["negative_control_invented_evidence"] += 1
    else:
        raise AssertionError("Production validator failed to reject invented evidence ID")

    try:
        validate_chat_model_output(
            {
                "status": "small_talk",
                "summary": "Halo! Pasal 476 mengatur sanksi penjara.",
                "reason": "",
                "missing_facts": [],
                "evidence_ids": [],
            },
            [],
            "Halo",
        )
    except ValueError:
        checks["negative_control_small_talk_legal_claim"] += 1
    else:
        raise AssertionError("Production validator failed to reject legal claim in small_talk")

    return {
        "prompt_version": PROMPT_VERSION,
        "system_prompt_sha256_by_task": prompt_hashes,
        "production_function_checks": dict(checks),
        "unique_source_articles": len(article_splits),
        "split_article_leakage": 0,
        "benchmark_overlap": {
            "counts": {k: dict(v) for k, v in overlap_counts.items()},
            "benchmark_hashes": exclusions["hashes"],
        },
    }


def measure_completion_only_tokens(record: dict[str, Any], tokenizer: Any) -> tuple[int, int]:
    """Verify exact prefix and measure total + final-completion tokens with enable_thinking=False."""
    messages = record["messages"]
    prompt_msgs = messages[:-1]
    full_msgs = messages

    p_enc = tokenizer.apply_chat_template(
        prompt_msgs,
        tokenize=True,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    pc_enc = tokenizer.apply_chat_template(
        full_msgs,
        tokenize=True,
        add_generation_prompt=False,
        enable_thinking=False,
    )
    prompt_ids = p_enc["input_ids"] if hasattr(p_enc, "__getitem__") and not isinstance(p_enc, list) else p_enc
    full_ids = pc_enc["input_ids"] if hasattr(pc_enc, "__getitem__") and not isinstance(pc_enc, list) else pc_enc

    if len(full_ids) <= len(prompt_ids) or full_ids[: len(prompt_ids)] != prompt_ids:
        raise ValueError(f"Non-prefix prompt/completion tokenization for record {record.get('id')}")
    completion_tokens = len(full_ids) - len(prompt_ids)
    if completion_tokens <= 0:
        raise ValueError(f"Zero completion tokens for record {record.get('id')}")
    return len(full_ids), completion_tokens
