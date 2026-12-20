"""Shared validation, zero-boilerplate checks, benchmark isolation, and completion-only token checks for SFT V5."""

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
    OUT_OF_SCOPE_FORBIDDEN_RE,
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
V5_LOSS_MASK_MODE = "final_assistant_completion_only"
V5_MAX_LENGTH = 3072

# Banned stiff V3 robotic templates that must NEVER appear in V5 targets.
BANNED_V3_BOILERPLATE = (
    "kutipan ini berasal dari bagian ketentuan yang diminta",
    "kutipan diambil utuh dari unit sumber terverifikasi",
    "bukti terverifikasi memuat kutipan ketentuan yang diminta",
    "ketentuan ini membatasi perbuatan pada",
    "bukan semua pengambilan",
    "penjelasan membatasi penerapan pada unsur yang disebut sumber",
    "bukti menjelaskan ruang lingkup norma dan unsur yang membatasi",
    "keterangan yang belum tersedia berpengaruh terhadap pemenuhan",
    "ilustrasi digunakan untuk menjelaskan norma secara umum",
)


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


def runtime_v5_prompts(corpus: SnapshotCorpus | None = None) -> dict[str, str]:
    """Return the exact runtime chat-v10 system prompts keyed by task_type."""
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


def format_article_refs(evidences: list[Evidence]) -> str:
    """Format all unique cited articles/ayats naturally, e.g. 'Pasal 477 ayat (1) dan ayat (2) KUHP'."""
    by_article: dict[str, list[tuple[bool, int | None]]] = {}
    order: list[str] = []
    for ev in evidences:
        art = str(ev.article or "").strip()
        if not art:
            continue
        if art not in by_article:
            by_article[art] = []
            order.append(art)
        is_exp = ev.record_type == "statute_explanation"
        para = ev.locator.get("paragraph")
        entry = (is_exp, int(para) if isinstance(para, int) else None)
        if entry not in by_article[art]:
            by_article[art].append(entry)

    if not order:
        return "ketentuan KUHP dalam bukti"

    parts: list[str] = []
    for art in order:
        entries = by_article[art]
        body_paras = sorted({p for is_exp, p in entries if not is_exp and p is not None})
        has_body_no_para = any(not is_exp and p is None for is_exp, p in entries)
        exp_paras = sorted({p for is_exp, p in entries if is_exp and p is not None})
        has_exp_no_para = any(is_exp and p is None for is_exp, p in entries)

        article_pieces: list[str] = []
        if body_paras:
            if len(body_paras) == 1:
                article_pieces.append(f"Pasal {art} ayat ({body_paras[0]})")
            else:
                joined = ", ".join(f"ayat ({p})" for p in body_paras[:-1]) + f" dan ayat ({body_paras[-1]})"
                article_pieces.append(f"Pasal {art} {joined}")
        elif has_body_no_para:
            article_pieces.append(f"Pasal {art}")

        if exp_paras:
            if len(exp_paras) == 1:
                article_pieces.append(f"Penjelasan Pasal {art} ayat ({exp_paras[0]})")
            else:
                joined = ", ".join(f"ayat ({p})" for p in exp_paras[:-1]) + f" dan ayat ({exp_paras[-1]})"
                article_pieces.append(f"Penjelasan Pasal {art} {joined}")
        elif has_exp_no_para:
            article_pieces.append(f"Penjelasan Pasal {art}")

        if article_pieces:
            parts.append(" dan ".join(article_pieces))

    if len(parts) == 1:
        return f"{parts[0]} KUHP"
    if len(parts) == 2:
        return f"{parts[0]} serta {parts[1]} KUHP"
    return ", ".join(parts[:-1]) + f", dan {parts[-1]} KUHP"


def validate_v5_records(
    records: list[dict[str, Any]],
    corpus: SnapshotCorpus,
    prompts_by_task: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Validate all V5 records against chat-v10 production guards, zero boilerplate, and benchmark isolation."""
    chunk_by_id = {ev.id: ev for ev in corpus.evidence}
    exclusions = load_benchmark_exclusions(corpus)
    expected_prompts = prompts_by_task or runtime_v5_prompts(corpus)
    prompt_hashes = {task: sha256_text(text) for task, text in expected_prompts.items()}

    checks: Counter[str] = Counter()
    style_counts: Counter[str] = Counter()
    explicit_article_opening = 0
    supported_or_needs_total = 0
    seen_ids: set[str] = set()
    article_splits: dict[str, set[str]] = defaultdict(set)
    overlap_counts: dict[str, Counter[str]] = defaultdict(Counter)

    for row in records:
        rid = row.get("id")
        assert isinstance(rid, str) and rid and rid not in seen_ids, f"Invalid/duplicate id: {rid}"
        seen_ids.add(rid)

        split = row.get("split")
        assert split in {"train", "validation", "valid"}, f"Invalid split in {rid}: {split}"
        norm_split = "valid" if split in {"validation", "valid"} else "train"

        task_type = row.get("task_type")
        assert task_type in {"router", "legal_answer"}, f"Invalid task_type in {rid}: {task_type}"

        messages = row.get("messages")
        assert isinstance(messages, list), f"Missing messages in {rid}"
        roles = [m.get("role") for m in messages]
        assert is_valid_role_sequence(roles), f"Invalid role sequence in {rid}: {roles}"
        assert messages[0]["content"] == expected_prompts[task_type], f"System prompt drift in {rid} ({task_type})"

        target_raw = messages[-1]["content"]
        target = json.loads(target_raw)
        assert isinstance(target, dict), f"Target is not JSON object in {rid}"

        # Enforce zero banned V3 boilerplate across ALL rows.
        combined_target_text = (
            str(target.get("summary", "")) + " " + str(target.get("reason", ""))
        ).casefold()
        for banned in BANNED_V3_BOILERPLATE:
            assert banned not in combined_target_text, f"Banned V3 boilerplate '{banned}' found in {rid}"

        question = str(row.get("question", "")).strip()
        assert question, f"Missing question field in {rid}"
        norm_q = re.sub(r"\s+", " ", question).strip().casefold()

        if task_type == "router":
            route = validate_intent_route(target)
            checks["validate_intent_route"] += 1
            if route["intent"] in {"small_talk", "assistant_info"}:
                conv_payload = {
                    "status": route["intent"],
                    "summary": route["summary"],
                    "reason": "",
                    "missing_facts": [],
                    "evidence_ids": [],
                }
                validate_chat_model_output(conv_payload, [], question)
                checks["validate_chat_model_output_conversational"] += 1
            elif route["intent"] == "out_of_scope":
                assert route["summary"], f"V5 router out_of_scope must include a natural semi-formal summary in {rid}"
                assert len(route["summary"]) <= 600, f"Router OOS summary too long in {rid}"
                assert not OUT_OF_SCOPE_FORBIDDEN_RE.search(route["summary"]), (
                    f"Router OOS summary contains forbidden legal citation/claim in {rid}: {route['summary']}"
                )
                checks["validate_router_oos_natural"] += 1

            q_overlap = norm_q in exclusions["questions"]
            overlap_counts[norm_split]["records"] += 1
            overlap_counts[norm_split]["question"] += int(q_overlap)
            overlap_counts[norm_split]["any"] += int(q_overlap)
            assert not q_overlap, f"Router question overlaps frozen benchmark in {rid}: {question}"
            continue

        # task_type == "legal_answer"
        style_tag = str(row.get("style", "semi_formal"))
        style_counts[style_tag] += 1

        ctx_items = row.get("context")
        assert isinstance(ctx_items, list) and ctx_items, f"Missing context list in {rid}"
        context_evidences: list[Evidence] = []
        for item in ctx_items:
            eid = item["evidence_id"]
            assert eid in chunk_by_id, f"Unknown chunk {eid} in {rid}"
            ev = chunk_by_id[eid]
            assert ev.review_status == "verified_source", f"Unverified chunk {eid} in {rid}"
            assert sha256_text(ev.text) == item["source_text_sha256"], f"Chunk text hash drift for {eid} in {rid}"
            assert ev.prompt_block() in messages[-2]["content"], f"Prompt block missing for {eid} in {rid}"
            context_evidences.append(ev)

        try:
            validate_model_output(target, context_evidences)
            checks["validate_model_output"] += 1
            validate_chat_model_output(target, context_evidences, question)
            checks["validate_chat_model_output"] += 1
        except Exception as exc:
            raise AssertionError(f"Production validator failed for {rid}: {exc}") from exc

        if target["status"] == "out_of_scope":
            assert target["summary"].strip(), f"Legal OOS summary must be non-empty in {rid}"
            assert len(target["summary"].strip()) <= 600, f"Legal OOS summary exceeds _safe_out_of_scope_summary cap in {rid}"
            assert not OUT_OF_SCOPE_FORBIDDEN_RE.search(target["summary"]), (
                f"Legal OOS summary contains forbidden citation/claim in {rid}: {target['summary']}"
            )
            checks["validate_legal_oos_natural"] += 1
        elif target["status"] in {"supported", "needs_facts"}:
            supported_or_needs_total += 1
            gold_arts = {chunk_by_id[eid].article.upper() for eid in target["evidence_ids"] if chunk_by_id[eid].article}
            mentioned_in_summary = set(extract_articles(target["summary"]))
            if gold_arts and gold_arts.issubset(mentioned_in_summary):
                explicit_article_opening += 1

        src_articles = {str(a).upper() for a in row.get("source_article_ids", []) if str(a).strip()}
        for eid in target["evidence_ids"]:
            art = chunk_by_id[eid].article
            if art:
                src_articles.add(str(art).upper())
        for art in src_articles:
            article_splits[art].add(norm_split)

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
    assert not leaked_split_articles, f"Articles leaked between train and validation: {leaked_split_articles[:10]}"

    explicit_ratio = explicit_article_opening / max(supported_or_needs_total, 1)
    assert explicit_ratio >= 0.90, (
        f"Explicit cited-article mention ratio too low: {explicit_article_opening}/{supported_or_needs_total} ({explicit_ratio:.1%})"
    )

    # Negative controls
    try:
        validate_model_output(
            {
                "status": "supported",
                "summary": "Menurut Pasal 476 KUHP, pencurian dilarang.",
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
                "summary": "Halo! Pasal 476 mengancam penjara.",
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
        "style_counts": dict(style_counts),
        "explicit_article_mention_ratio": round(explicit_ratio, 4),
        "explicit_article_mention_count": explicit_article_opening,
        "supported_or_needs_total": supported_or_needs_total,
        "banned_v3_boilerplate_matches": 0,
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
