"""Build and validate the multi-task, multi-turn, semi-formal SFT V4 candidate dataset.

Outputs strictly to data/sft/candidate/v4/ without modifying v1, v2, v3, active RAG v2,
or any frozen benchmark. Uses active data/rag/v2/chunks.jsonl and exact chat-v9 runtime prompts.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from kuhp_assistant.chat_engine import (
    ChatEngine,
    ChatHistoryPair,
    PROMPT_VERSION,
    extract_articles,
    format_history_assistant_message,
)
from kuhp_assistant.hybrid_retrieval import HybridRetriever
from kuhp_assistant.rag_snapshot import Evidence, SnapshotCorpus, load_snapshot
from sft_v4_common import (
    V4_LOSS_MASK_MODE,
    V4_MAX_LENGTH,
    load_benchmark_exclusions,
    measure_completion_only_tokens,
    read_jsonl,
    runtime_v4_prompts,
    serialize_jsonl_row,
    sha256_file,
    sha256_text,
    validate_v4_records,
    write_bytes_if_changed,
)
from sft_v4_curated_data import (
    FLAGSHIP_LEGAL_SPECS,
    MULTI_TURN_LEGAL_SPECS,
    NEAR_MISS_SPECS,
    NON_KUHP_OOS_QUESTIONS_TRAIN,
    NON_KUHP_OOS_QUESTIONS_VALID,
    ROUTER_ASSISTANT_INFO_TRAIN,
    ROUTER_ASSISTANT_INFO_VALID,
    ROUTER_LEGAL_MULTITURN_TRAIN,
    ROUTER_LEGAL_MULTITURN_VALID,
    ROUTER_LEGAL_SINGLE_TRAIN,
    ROUTER_LEGAL_SINGLE_VALID,
    ROUTER_OOS_TRAIN,
    ROUTER_OOS_VALID,
    ROUTER_SMALL_TALK_TRAIN,
    ROUTER_SMALL_TALK_VALID,
)


V3_HANDOFF_FINAL = ROOT / "colab" / "kuhp-sft-colab-handoff-132d6a58" / "data" / "sft" / "final" / "v3"
V4_CANDIDATE_DIR = ROOT / "data" / "sft" / "candidate" / "v4"

# Move Pasal 486 (Penggelapan pokok) into V4 train while keeping 468, 493, 495 in V4 valid.
FORCE_TRAIN_ARTICLES = {"486"}
FORCE_VALID_ARTICLES = {"468", "493", "495"}

STOPWORDS_QUERY = {
    "apa", "apakah", "bagaimana", "berapa", "bisa", "boleh", "buat", "coba", "dalam", "dan",
    "dari", "dengan", "di", "gimana", "hal", "ini", "itu", "jadi", "jika", "kalau", "kapan",
    "ke", "kena", "ketentuan", "kuhp", "lalu", "lebih", "mana", "masih", "menurut", "misalnya",
    "nggak", "oleh", "orang", "pada", "perlu", "saja", "saya", "sebuah", "secara", "seorang",
    "seperti", "siapa", "snapshot", "soal", "sudah", "tanya", "tentang", "terhadap", "terkait",
    "tersebut", "tidak", "tolong", "untuk", "yang", "ya", "dong", "jelaskan", "tampilkan",
    "kutipan", "bunyi", "isi", "aturan", "berdasarkan", "hukum", "per", "2026", "12", "15",
}


def compact_json(obj: dict[str, Any]) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def build_legal_messages(
    engine: ChatEngine,
    history: list[tuple[str, dict[str, Any]]],
    question: str,
    evidences: list[Evidence],
    target: dict[str, Any],
) -> list[dict[str, str]]:
    pairs = [ChatHistoryPair(user_content=u, assistant_answer=a) for u, a in history]
    msgs = engine._build_messages(pairs, question, evidences)
    msgs.append({"role": "assistant", "content": compact_json(target)})
    return msgs


def build_router_messages(
    engine: ChatEngine,
    history: list[tuple[str, dict[str, Any]]],
    question: str,
    target: dict[str, str],
) -> list[dict[str, str]]:
    pairs = [ChatHistoryPair(user_content=u, assistant_answer=a) for u, a in history]
    msgs = engine._build_router_messages(pairs, question, question)
    msgs.append({"role": "assistant", "content": compact_json(target)})
    return msgs


def make_context_meta(evidences: list[Evidence], gold_ids: set[str]) -> list[dict[str, Any]]:
    return [
        {
            "evidence_id": ev.id,
            "article": ev.article,
            "record_type": ev.record_type,
            "role": "gold" if ev.id in gold_ids else "distractor",
            "source_text_sha256": sha256_text(ev.text),
        }
        for ev in evidences
    ]


def polish_v3_target(
    target: dict[str, Any],
    evidences: list[Evidence],
    question: str,
    question_type: str,
) -> dict[str, Any]:
    """Refine stiff boilerplate reasons in inherited V3 rows without altering verified legal facts."""
    updated = {
        "status": target["status"],
        "summary": str(target["summary"]).strip(),
        "reason": str(target["reason"]).strip(),
        "missing_facts": list(target.get("missing_facts", [])),
        "evidence_ids": list(target.get("evidence_ids", [])),
    }

    if updated["status"] == "out_of_scope":
        if updated["summary"] in {
            "Bukti dalam konteks ini belum mendukung jawaban atas pertanyaan tersebut.",
            "Bukti yang tersedia belum mendukung pertanyaan tersebut.",
        }:
            updated["summary"] = (
                "Maaf, bukti yang tersedia dalam snapshot KUHP ini belum cukup relevan untuk menjawab "
                "pertanyaan tersebut karena topiknya belum tercakup atau membutuhkan ketentuan di luar konteks ini."
            )
        if updated["reason"] in {
            "Pertanyaan memerlukan sumber khusus yang tidak tersedia atau tidak relevan dalam konteks.",
            "Bukti yang tersedia belum cukup untuk menjawab pertanyaan.",
        }:
            updated["reason"] = (
                "Kandidat pasal yang tersedia membahas ketentuan lain dan tidak memuat dasar hukum yang sesuai "
                "dengan pertanyaan Anda."
            )
        return updated

    gold_evs = [ev for ev in evidences if ev.id in set(updated["evidence_ids"])]
    primary_label = gold_evs[0].citation_label if gold_evs else "ketentuan dalam bukti"

    # Replace ultra-dry boilerplate reasons with clearer, grounded semi-formal reasons.
    boilerplate_reasons = {
        "Bukti terverifikasi memuat kutipan ketentuan yang diminta.": (
            f"Jawaban ini merujuk langsung pada rumusan {primary_label} yang tersedia dalam bukti terverifikasi."
        ),
        "Bukti konteks memuat bunyi pasal yang diminta.": (
            f"Ringkasan tersebut bersumber langsung dari teks {primary_label} pada snapshot KUHP."
        ),
        "Bukti menjelaskan kedua norma tersebut.": (
            "Perbedaan dan ruang lingkup kedua ketentuan tersebut dijelaskan langsung dalam bukti pasal yang dikutip."
        ),
        "Ketentuan ini memerlukan konteks kejadian konkret yang belum tersedia.": (
            f"Penerapan {primary_label} pada peristiwa nyata bergantung pada pemenuhan unsur fakta yang belum lengkap."
        ),
    }
    if updated["reason"] in boilerplate_reasons:
        updated["reason"] = boilerplate_reasons[updated["reason"]]

    # Clean up awkward exact-lookup imperative framing while keeping factual accuracy intact.
    if question_type == "exact_article_lookup" and gold_evs:
        ev = gold_evs[0]
        if len(updated["reason"]) < 45 and ev.article and f"Pasal {ev.article}" not in updated["reason"]:
            updated["reason"] = (
                f"Ketentuan di atas bersumber langsung dari {ev.citation_label} pada snapshot KUHP."
            )

    return updated


def extract_semantic_query(question: str) -> str:
    """Derive a clean semantic Indonesian retrieval query without inventing article numbers."""
    explicit_arts = extract_articles(question)
    if explicit_arts:
        if len(explicit_arts) == 1:
            return f"Pasal {explicit_arts[0]} KUHP"
        return " ".join(f"Pasal {a}" for a in explicit_arts[:2]) + " KUHP"

    words = re.findall(r"[a-zA-Z0-9À-ÿ]+", question.casefold())
    kept: list[str] = []
    seen: set[str] = set()
    for w in words:
        if len(w) <= 2 or w in STOPWORDS_QUERY or w.isdigit():
            continue
        if w not in seen:
            seen.add(w)
            kept.append(w)
        if len(kept) >= 10:
            break
    query = " ".join(kept).strip()
    if len(query) < 6:
        query = re.sub(r"[?!.,]+$", "", question).strip()
    return query[:180]


def pick_split_safe_distractors(
    retriever: HybridRetriever,
    query: str,
    *,
    exclude_ids: set[str],
    forbidden_articles: set[str],
    allowed_pool: list[Evidence],
    needed: int,
    rng: random.Random,
    max_chunk_chars: int = 950,
) -> list[Evidence]:
    """Retrieve realistic top-k distractors while strictly respecting benchmark, split, and length budgets."""
    chosen: list[Evidence] = []
    seen_ids = set(exclude_ids)

    # First try real HybridRetriever hits (top-30) filtered to allowed non-benchmark/non-other-split chunks.
    for ev in retriever.search(query, limit=30):
        if len(chosen) >= needed:
            break
        if ev.id in seen_ids or str(ev.article).upper() in forbidden_articles:
            continue
        if len(ev.text) > max_chunk_chars:
            continue
        seen_ids.add(ev.id)
        chosen.append(ev)

    # Deterministic fallback from allowed_pool if needed
    if len(chosen) < needed:
        candidates = [
            ev for ev in allowed_pool
            if ev.id not in seen_ids
            and str(ev.article).upper() not in forbidden_articles
            and len(ev.text) <= max_chunk_chars
        ]
        rng.shuffle(candidates)
        for ev in candidates:
            if len(chosen) >= needed:
                break
            seen_ids.add(ev.id)
            chosen.append(ev)

    return chosen


def main() -> None:
    rng = random.Random(20261220)
    corpus = load_snapshot()
    retriever = HybridRetriever(corpus)
    engine = ChatEngine(corpus=corpus, retriever=None, generator=None)
    prompts_by_task = runtime_v4_prompts(corpus)
    evidence_by_id: dict[str, Evidence] = {ev.id: ev for ev in corpus.evidence}
    exclusions = load_benchmark_exclusions(corpus)
    benchmark_articles: set[str] = exclusions["articles"]
    benchmark_gold: set[str] = exclusions["gold_ids"]
    benchmark_questions: set[str] = exclusions["questions"]

    # -----------------------------------------------------------------------
    # Step 1: Load V3 train & valid and establish strict V4 article partition
    # -----------------------------------------------------------------------
    v3_train_raw = read_jsonl(V3_HANDOFF_FINAL / "train.jsonl")
    v3_valid_raw = read_jsonl(V3_HANDOFF_FINAL / "valid.jsonl")

    # Determine V4 train vs valid article ownership (100% disjoint, 0 benchmark articles)
    valid_articles: set[str] = set(FORCE_VALID_ARTICLES)
    train_articles: set[str] = set(FORCE_TRAIN_ARTICLES)

    for r in v3_valid_raw:
        arts = {str(a).upper() for a in r.get("source_articles", []) if str(a).strip()}
        if not arts or arts & benchmark_articles or arts & FORCE_TRAIN_ARTICLES:
            continue
        valid_articles.update(arts)

    for r in v3_train_raw:
        arts = {str(a).upper() for a in r.get("source_articles", []) if str(a).strip()}
        if not arts or arts & benchmark_articles or arts & valid_articles:
            continue
        train_articles.update(arts)

    # Ensure flagship train articles are owned by train and NOT in valid
    flagship_train_arts = {
        str(evidence_by_id[eid].article).upper()
        for spec in FLAGSHIP_LEGAL_SPECS
        if spec["split"] == "train"
        for eid in spec["gold_ids"]
    }
    valid_articles -= flagship_train_arts
    train_articles |= flagship_train_arts

    # Pool of split-safe evidences for realistic distractor sampling
    train_pool = [
        ev for ev in corpus.evidence
        if str(ev.article).upper() not in benchmark_articles
        and str(ev.article).upper() not in valid_articles
        and ev.id not in benchmark_gold
    ]
    valid_pool = [
        ev for ev in corpus.evidence
        if str(ev.article).upper() not in benchmark_articles
        and str(ev.article).upper() not in train_articles
        and ev.id not in benchmark_gold
    ]

    records: list[dict[str, Any]] = []
    seen_prompt_keys: set[tuple[str, str]] = set()
    skipped_v3 = Counter()

    def register_record(rec: dict[str, Any]) -> bool:
        prompt_sig = json.dumps(
            [(m["role"], re.sub(r"\s+", " ", m["content"]).strip().casefold()) for m in rec["messages"][:-1]],
            ensure_ascii=False,
        )
        key = (rec["task_type"], prompt_sig)
        if key in seen_prompt_keys:
            return False
        norm_q = re.sub(r"\s+", " ", rec["question"]).strip().casefold()
        if norm_q in benchmark_questions:
            return False
        seen_prompt_keys.add(key)
        records.append(rec)
        return True

    # -----------------------------------------------------------------------
    # Step 2: Rebase & refine V3 single-turn legal rows onto active RAG v2 + chat-v9
    # -----------------------------------------------------------------------
    v3_inherited_by_split: dict[str, list[dict[str, Any]]] = {"train": [], "validation": []}

    for orig_split, raw_rows in (("train", v3_train_raw), ("validation", v3_valid_raw)):
        for r in raw_rows:
            ctx_ids = [c["evidence_id"] for c in r.get("context", [])]
            if not all(cid in evidence_by_id for cid in ctx_ids):
                skipped_v3["missing_chunk"] += 1
                continue
            # Ensure active RAG v2 chunk text matches V3 source text verbatim (drops the 31 isolated-patch rows)
            if any(evidence_by_id[c["evidence_id"]].text.strip() not in c["text"] for c in r.get("context", [])):
                skipped_v3["chunk_text_diff_from_active_v2"] += 1
                continue

            evidences = [evidence_by_id[cid] for cid in ctx_ids]
            row_arts = {str(a).upper() for a in r.get("source_articles", []) if str(a).strip()}
            ctx_arts = {str(ev.article).upper() for ev in evidences if ev.article}
            all_row_arts = row_arts | ctx_arts

            if all_row_arts & benchmark_articles or any(ev.id in benchmark_gold for ev in evidences):
                skipped_v3["benchmark_overlap"] += 1
                continue

            # Assign split cleanly respecting article ownership
            if row_arts and row_arts <= valid_articles and not (ctx_arts & train_articles):
                target_split = "validation"
            elif not row_arts and orig_split == "validation" and not (ctx_arts & train_articles):
                target_split = "validation"
            elif not (all_row_arts & valid_articles):
                target_split = "train"
            else:
                skipped_v3["cross_split_article_conflict"] += 1
                continue

            old_target = json.loads(r["messages"][-1]["content"])
            question = str(r["question"]).strip()
            qtype = str(r.get("question_type", "plain_language"))

            # Upgrade OOS rows with < 5 distractors to realistic top-5 distractors
            if old_target["status"] == "out_of_scope" and len(evidences) < 5:
                forbidden = benchmark_articles | (valid_articles if target_split == "train" else train_articles)
                pool = train_pool if target_split == "train" else valid_pool
                extra = pick_split_safe_distractors(
                    retriever,
                    question,
                    exclude_ids={ev.id for ev in evidences},
                    forbidden_articles=forbidden,
                    allowed_pool=pool,
                    needed=5 - len(evidences),
                    rng=rng,
                )
                evidences = evidences + extra

            new_target = polish_v3_target(old_target, evidences, question, qtype)
            messages = build_legal_messages(engine, [], question, evidences, new_target)
            gold_set = set(new_target["evidence_ids"])

            rec = {
                "id": f"sft-v4-{target_split}-legal-v3ref-{len(v3_inherited_by_split[target_split]) + 1:04d}",
                "split": target_split,
                "task_type": "legal_answer",
                "question_type": qtype,
                "answerability": new_target["status"],
                "question": question,
                "source_articles": sorted(row_arts),
                "evidence_ids": new_target["evidence_ids"],
                "context": make_context_meta(evidences, gold_set),
                "messages": messages,
                "prompt_version": PROMPT_VERSION,
                "candidate_origin": f"v3_refined:{r['id']}",
                "snapshot_chunks_sha256": corpus.chunks_sha256,
                "review_status": "ai_pre_review_pass",
                "reviewer_type": "ai",
                "reviewed_by": "owner-delegated-ai",
            }
            if register_record(rec):
                v3_inherited_by_split[target_split].append(rec)

    # -----------------------------------------------------------------------
    # Step 3: Add Flagship Semi-Formal Single-Turn Legal Examples
    # -----------------------------------------------------------------------
    flagship_counter = Counter()
    for spec in FLAGSHIP_LEGAL_SPECS:
        split = spec["split"]
        gold_evs = [evidence_by_id[eid] for eid in spec["gold_ids"]]
        gold_set = set(spec["gold_ids"])
        forbidden = benchmark_articles | (valid_articles if split == "train" else train_articles)
        pool = train_pool if split == "train" else valid_pool
        distractors = pick_split_safe_distractors(
            retriever,
            spec["question"],
            exclude_ids=gold_set,
            forbidden_articles=forbidden,
            allowed_pool=pool,
            needed=max(0, 5 - len(gold_evs)),
            rng=rng,
        )
        evidences = gold_evs + distractors
        rng.shuffle(evidences)
        target = {
            "status": spec["status"],
            "summary": spec["summary"],
            "reason": spec["reason"],
            "missing_facts": spec["missing_facts"],
            "evidence_ids": spec["gold_ids"],
        }
        messages = build_legal_messages(engine, [], spec["question"], evidences, target)
        src_arts = sorted({str(ev.article).upper() for ev in gold_evs if ev.article})
        flagship_counter[split] += 1
        register_record(
            {
                "id": f"sft-v4-{split}-legal-flagship-{flagship_counter[split]:04d}",
                "split": split,
                "task_type": "legal_answer",
                "question_type": spec["category"],
                "answerability": spec["status"],
                "question": spec["question"],
                "source_articles": src_arts,
                "evidence_ids": spec["gold_ids"],
                "context": make_context_meta(evidences, gold_set),
                "messages": messages,
                "prompt_version": PROMPT_VERSION,
                "candidate_origin": "v4_flagship_curated",
                "snapshot_chunks_sha256": corpus.chunks_sha256,
                "review_status": "ai_pre_review_pass",
                "reviewer_type": "ai",
                "reviewed_by": "owner-delegated-ai",
            }
        )

    # -----------------------------------------------------------------------
    # Step 4: Add Hard-Negative / Near-Miss & Top-5 Non-KUHP OOS Examples
    # -----------------------------------------------------------------------
    hard_neg_counter = Counter()

    # 4a. Hand-crafted Near-Miss specs (train)
    for spec in NEAR_MISS_SPECS:
        split = spec["split"]
        evidences = [evidence_by_id[eid] for eid in spec["distractor_ids"]]
        target = {
            "status": "out_of_scope",
            "summary": (
                "Bukti yang tersedia dalam konteks saat ini hanya memuat ketentuan khusus atau pasal lain yang "
                "tidak memuat rumusan pokok yang Anda tanyakan, sehingga saya belum bisa menjawabnya secara tepat."
            ),
            "reason": (
                "Kandidat pasal yang ada memiliki unsur berbeda atau khusus dan tidak dapat dipaksakan sebagai "
                "dasar jawaban untuk pertanyaan ini."
            ),
            "missing_facts": [],
            "evidence_ids": [],
        }
        messages = build_legal_messages(engine, [], spec["question"], evidences, target)
        hard_neg_counter[split] += 1
        register_record(
            {
                "id": f"sft-v4-{split}-legal-nearmiss-{hard_neg_counter[split]:04d}",
                "split": split,
                "task_type": "legal_answer",
                "question_type": "near_miss_hard_negative",
                "answerability": "out_of_scope",
                "question": spec["question"],
                "source_articles": [],
                "evidence_ids": [],
                "context": make_context_meta(evidences, set()),
                "messages": messages,
                "prompt_version": PROMPT_VERSION,
                "candidate_origin": "v4_near_miss_curated",
                "snapshot_chunks_sha256": corpus.chunks_sha256,
                "review_status": "ai_pre_review_pass",
                "reviewer_type": "ai",
                "reviewed_by": "owner-delegated-ai",
            }
        )

    # 4b. Systematic Near-Miss Hard Negatives across non-benchmark V3 questions (remove true article, keep 5 other KUHP chunks!)
    for split, target_count in (("train", 80), ("validation", 14)):
        forbidden = benchmark_articles | (valid_articles if split == "train" else train_articles)
        pool = train_pool if split == "train" else valid_pool
        candidates = [
            r for r in v3_inherited_by_split[split]
            if r["answerability"] == "supported"
            and r["question_type"] in {"plain_language", "conceptual_explanation", "exact_article_lookup"}
            and r["source_articles"]
        ]
        rng.shuffle(candidates)
        added = 0
        for src in candidates:
            if added >= target_count:
                break
            true_arts = set(src["source_articles"])
            # Construct a clean variant question explicitly asking within this missing-article context
            q_orig = src["question"].strip()
            if extract_articles(q_orig):
                q_nm = f"Berdasarkan konteks yang tersedia di sini, {q_orig[0].lower() + q_orig[1:]}"
            else:
                q_nm = f"Dari bukti pasal yang ada, {q_orig[0].lower() + q_orig[1:]}"
            # Pick 5 distractors that strictly EXCLUDE the true article(s) of the question!
            distractors = pick_split_safe_distractors(
                retriever,
                q_orig,
                exclude_ids=set(src["evidence_ids"]),
                forbidden_articles=forbidden | true_arts,
                allowed_pool=pool,
                needed=5,
                rng=rng,
            )
            if len(distractors) < 5:
                continue
            target = {
                "status": "out_of_scope",
                "summary": (
                    "Ketentuan yang relevan dengan pertanyaan Anda belum tersedia di antara potongan bukti "
                    "yang ditampilkan, sehingga saya belum bisa menyimpulkan jawabannya dari konteks ini."
                ),
                "reason": (
                    "Pasal-pasal dalam konteks mengatur hal yang berbeda dan tidak cukup untuk mendukung "
                    "jawaban atas pertanyaan tersebut."
                ),
                "missing_facts": [],
                "evidence_ids": [],
            }
            messages = build_legal_messages(engine, [], q_nm, distractors, target)
            hard_neg_counter[split] += 1
            if register_record(
                {
                    "id": f"sft-v4-{split}-legal-nearmiss-{hard_neg_counter[split]:04d}",
                    "split": split,
                    "task_type": "legal_answer",
                    "question_type": "near_miss_hard_negative",
                    "answerability": "out_of_scope",
                    "question": q_nm,
                    "source_articles": [],
                    "evidence_ids": [],
                    "context": make_context_meta(distractors, set()),
                    "messages": messages,
                    "prompt_version": PROMPT_VERSION,
                    "candidate_origin": f"v4_near_miss_systematic:{src['id']}",
                    "snapshot_chunks_sha256": corpus.chunks_sha256,
                    "review_status": "ai_pre_review_pass",
                    "reviewer_type": "ai",
                    "reviewed_by": "owner-delegated-ai",
                }
            ):
                added += 1

    # 4c. Realistic Top-5 Non-KUHP OOS examples
    oos_counter = Counter()
    for split, q_list in (("train", NON_KUHP_OOS_QUESTIONS_TRAIN), ("validation", NON_KUHP_OOS_QUESTIONS_VALID)):
        forbidden = benchmark_articles | (valid_articles if split == "train" else train_articles)
        pool = train_pool if split == "train" else valid_pool
        for q in q_list:
            distractors = pick_split_safe_distractors(
                retriever,
                q,
                exclude_ids=set(),
                forbidden_articles=forbidden,
                allowed_pool=pool,
                needed=5,
                rng=rng,
            )
            target = {
                "status": "out_of_scope",
                "summary": (
                    "Pertanyaan tersebut berada di luar cakupan snapshot KUHP lokal ini, sehingga belum ada "
                    "bukti yang relevan untuk menjawabnya."
                ),
                "reason": (
                    "Potongan pasal KUHP dalam konteks tidak mengatur topik atau peraturan di luar KUHP yang ditanyakan."
                ),
                "missing_facts": [],
                "evidence_ids": [],
            }
            messages = build_legal_messages(engine, [], q, distractors, target)
            oos_counter[split] += 1
            register_record(
                {
                    "id": f"sft-v4-{split}-legal-oos-{oos_counter[split]:04d}",
                    "split": split,
                    "task_type": "legal_answer",
                    "question_type": "insufficient_evidence_top5",
                    "answerability": "out_of_scope",
                    "question": q,
                    "source_articles": [],
                    "evidence_ids": [],
                    "context": make_context_meta(distractors, set()),
                    "messages": messages,
                    "prompt_version": PROMPT_VERSION,
                    "candidate_origin": "v4_non_kuhp_top5",
                    "snapshot_chunks_sha256": corpus.chunks_sha256,
                    "review_status": "ai_pre_review_pass",
                    "reviewer_type": "ai",
                    "reviewed_by": "owner-delegated-ai",
                }
            )

    # -----------------------------------------------------------------------
    # Step 5: Multi-Turn Legal Conversations (Curated + Systematic Split-Safe)
    # -----------------------------------------------------------------------
    mt_counter = Counter()
    for spec in MULTI_TURN_LEGAL_SPECS:
        split = spec["split"]
        gold_evs = [evidence_by_id[eid] for eid in spec["gold_ids"]]
        gold_set = set(spec["gold_ids"])
        forbidden = benchmark_articles | (valid_articles if split == "train" else train_articles)
        pool = train_pool if split == "train" else valid_pool
        distractors = pick_split_safe_distractors(
            retriever,
            spec["question"],
            exclude_ids=gold_set,
            forbidden_articles=forbidden,
            allowed_pool=pool,
            needed=max(0, 5 - len(gold_evs)),
            rng=rng,
        )
        evidences = gold_evs + distractors
        rng.shuffle(evidences)
        target = {
            "status": spec["status"],
            "summary": spec["summary"],
            "reason": spec["reason"],
            "missing_facts": spec["missing_facts"],
            "evidence_ids": spec["gold_ids"],
        }
        messages = build_legal_messages(engine, spec["history"], spec["question"], evidences, target)
        src_arts = sorted({str(ev.article).upper() for ev in gold_evs if ev.article})
        mt_counter[split] += 1
        register_record(
            {
                "id": f"sft-v4-{split}-legal-mt-{mt_counter[split]:04d}",
                "split": split,
                "task_type": "legal_answer",
                "question_type": f"multi_turn_{spec['pattern']}",
                "answerability": spec["status"],
                "question": spec["question"],
                "source_articles": src_arts,
                "evidence_ids": spec["gold_ids"],
                "context": make_context_meta(evidences, gold_set),
                "messages": messages,
                "prompt_version": PROMPT_VERSION,
                "candidate_origin": "v4_multiturn_curated",
                "snapshot_chunks_sha256": corpus.chunks_sha256,
                "review_status": "ai_pre_review_pass",
                "reviewer_type": "ai",
                "reviewed_by": "owner-delegated-ai",
            }
        )

    # Systematic multi-turn legal pairs (topic shift & same-article follow-up from V3 inherited rows within same split!)
    for split, target_mt in (("train", 220), ("validation", 32)):
        pool_rows = [
            r for r in v3_inherited_by_split[split]
            if r["answerability"] in {"supported", "needs_facts"} and r["source_articles"]
        ]
        rng.shuffle(pool_rows)
        added = 0
        for idx in range(0, len(pool_rows) - 1):
            if added >= target_mt:
                break
            turn1 = pool_rows[idx]
            turn2 = pool_rows[(idx + 7) % len(pool_rows)]
            if turn1["id"] == turn2["id"]:
                continue
            t1_ans = json.loads(turn1["messages"][-1]["content"])
            t2_ans = json.loads(turn2["messages"][-1]["content"])
            t2_evidences = [evidence_by_id[c["evidence_id"]] for c in turn2["context"]]
            t2_gold = set(turn2["evidence_ids"])

            # Mix natural multi-turn transitions: topic shift (~75%) & OOS shift after legal turn (~25%)
            if added % 4 == 3:
                oos_q = (
                    f"Oh begitu. Kalau untuk kasus seperti itu, bagaimana prosedur melapor ke polisi "
                    f"dan biaya berperkara di pengadilan? (konteks topik: {turn1['question'][:60]})"
                )
                # Keep OOS question natural without parenthetical noise
                oos_variants = [
                    "Kalau mau melaporkan kasus seperti itu ke polisi, bagaimana prosedur penyidikannya menurut KUHAP?",
                    "Apakah sengketa seperti ini bisa juga digugat perdata dan berapa biaya panjar pengadilannya?",
                    "Berapa lama batas penahanan tersangka di kepolisian untuk perkara seperti itu menurut KUHAP?",
                    "Bagaimana cara mengurus bantuan hukum atau memilih pengacara untuk perkara tersebut?",
                    "Kalau kejadian seperti ini terjadi di luar negeri, bagaimana prosedur ekstradisi administratifnya?",
                ]
                oos_q_clean = oos_variants[(added // 4) % len(oos_variants)]
                oos_target = {
                    "status": "out_of_scope",
                    "summary": (
                        "Prosedur pelaporan, hukum acara (KUHAP), atau aspek perdata/administratif tersebut "
                        "berada di luar cakupan snapshot KUHP ini, sehingga saya belum bisa menjawabnya."
                    ),
                    "reason": "Snapshot KUHP tidak memuat hukum acara KUHAP, hukum perdata, atau biaya perkara.",
                    "missing_facts": [],
                    "evidence_ids": [],
                }
                messages = build_legal_messages(engine, [(turn1["question"], t1_ans)], oos_q_clean, t2_evidences, oos_target)
                mt_counter[split] += 1
                if register_record(
                    {
                        "id": f"sft-v4-{split}-legal-mt-{mt_counter[split]:04d}",
                        "split": split,
                        "task_type": "legal_answer",
                        "question_type": "multi_turn_oos_shift",
                        "answerability": "out_of_scope",
                        "question": oos_q_clean,
                        "source_articles": [],
                        "evidence_ids": [],
                        "context": make_context_meta(t2_evidences, set()),
                        "messages": messages,
                        "prompt_version": PROMPT_VERSION,
                        "candidate_origin": f"v4_multiturn_oos:{turn1['id']}",
                        "snapshot_chunks_sha256": corpus.chunks_sha256,
                        "review_status": "ai_pre_review_pass",
                        "reviewer_type": "ai",
                        "reviewed_by": "owner-delegated-ai",
                    }
                ):
                    added += 1
            else:
                # Topic / aspect shift follow-up: Turn 2 asks a completely fresh legal question after Turn 1
                prefixes = [
                    "Paham, terima kasih. Lanjut pertanyaan lain: ",
                    "Oke, jelas. Kalau soal hal lain: ",
                    "Baik, mengerti. Bagaimana pula dengan pertanyaan ini: ",
                    "Kalau bergeser ke ketentuan lain: ",
                    "",
                ]
                prefix = prefixes[added % len(prefixes)]
                q2 = (
                    f"{prefix}{turn2['question'][0].lower() + turn2['question'][1:]}"
                    if prefix
                    else turn2["question"]
                )
                messages = build_legal_messages(engine, [(turn1["question"], t1_ans)], q2, t2_evidences, t2_ans)
                mt_counter[split] += 1
                if register_record(
                    {
                        "id": f"sft-v4-{split}-legal-mt-{mt_counter[split]:04d}",
                        "split": split,
                        "task_type": "legal_answer",
                        "question_type": "multi_turn_topic_shift",
                        "answerability": t2_ans["status"],
                        "question": q2,
                        "source_articles": turn2["source_articles"],
                        "evidence_ids": turn2["evidence_ids"],
                        "context": make_context_meta(t2_evidences, t2_gold),
                        "messages": messages,
                        "prompt_version": PROMPT_VERSION,
                        "candidate_origin": f"v4_multiturn_shift:{turn1['id']}->{turn2['id']}",
                        "snapshot_chunks_sha256": corpus.chunks_sha256,
                        "review_status": "ai_pre_review_pass",
                        "reviewer_type": "ai",
                        "reviewed_by": "owner-delegated-ai",
                    }
                ):
                    added += 1

    # -----------------------------------------------------------------------
    # Step 6: Stage 1 Intent Router & Semantic Query Rewrite (task_type="router")
    # -----------------------------------------------------------------------
    router_counter = Counter()

    def add_router_row(
        split: str,
        qtype: str,
        history: list[tuple[str, dict[str, Any]]],
        question: str,
        intent: str,
        summary: str,
        retrieval_query: str,
        origin: str,
    ) -> bool:
        target = {
            "intent": intent,
            "summary": summary,
            "retrieval_query": retrieval_query,
        }
        messages = build_router_messages(engine, history, question, target)
        router_counter[split] += 1
        return register_record(
            {
                "id": f"sft-v4-{split}-router-{router_counter[split]:04d}",
                "split": split,
                "task_type": "router",
                "question_type": qtype,
                "answerability": intent,
                "question": question,
                "source_articles": [],
                "evidence_ids": [],
                "context": [],
                "messages": messages,
                "prompt_version": PROMPT_VERSION,
                "candidate_origin": origin,
                "snapshot_chunks_sha256": corpus.chunks_sha256,
                "review_status": "ai_pre_review_pass",
                "reviewer_type": "ai",
                "reviewed_by": "owner-delegated-ai",
            }
        )

    # 6a. Curated small_talk, assistant_info, out_of_scope, legal single-turn, legal multi-turn
    for split, items in (("train", ROUTER_SMALL_TALK_TRAIN), ("validation", ROUTER_SMALL_TALK_VALID)):
        for q, s in items:
            add_router_row(split, "router_small_talk", [], q, "small_talk", s, "", "v4_router_curated")

    # Post-legal small_talk (thanks/closing after a legal turn!)
    post_legal_thanks_train = [
        ("Terima kasih, penjelasannya sangat jelas!", "Sama-sama, senang bisa membantu! Jika ada pertanyaan KUHP lain, silakan tanyakan kapan saja."),
        ("Oke makasih banyak ya!", "Sama-sama! Semoga informasinya bermanfaat."),
        ("Sip, paham banget sekarang.", "Senang mendengarnya! Silakan tanyakan lagi bila ada topik KUHP lain yang ingin dibahas."),
        ("Baik, terima kasih infonya.", "Terima kasih kembali! Kabari saja kalau masih ada yang ingin ditanyakan."),
        ("Mantap, cukup jelas.", "Baik! Jika nanti butuh cek pasal KUHP lain, silakan kembali kapan saja."),
    ]
    post_legal_thanks_valid = [
        ("Oke deh, makasih ya.", "Sama-sama! Silakan tanyakan lagi bila masih ada pertanyaan seputar KUHP."),
        ("Sip, terima kasih penjelasannya.", "Sama-sama, senang bisa membantu!"),
    ]
    sample_hist = [
        (
            "Apa isi Pasal 492?",
            {"status": "supported", "summary": "Pasal 492 mengatur tindak pidana penipuan.", "reason": "Memakai nama palsu/tipu muslihat/rangkaian kebohongan.", "missing_facts": []},
        )
    ]
    for split, items in (("train", post_legal_thanks_train), ("validation", post_legal_thanks_valid)):
        for q, s in items:
            add_router_row(split, "router_small_talk_post_legal", sample_hist, q, "small_talk", s, "", "v4_router_curated")

    for split, items in (("train", ROUTER_ASSISTANT_INFO_TRAIN), ("validation", ROUTER_ASSISTANT_INFO_VALID)):
        for q, s in items:
            add_router_row(split, "router_assistant_info", [], q, "assistant_info", s, "", "v4_router_curated")

    for split, items in (("train", ROUTER_OOS_TRAIN), ("validation", ROUTER_OOS_VALID)):
        for q in items:
            add_router_row(split, "router_out_of_scope", [], q, "out_of_scope", "", "", "v4_router_curated")

    # Also route non-KUHP OOS questions (train/valid) as router OOS
    for split, items in (("train", NON_KUHP_OOS_QUESTIONS_TRAIN), ("validation", NON_KUHP_OOS_QUESTIONS_VALID)):
        for q in items:
            add_router_row(split, "router_out_of_scope", [], q, "out_of_scope", "", "", "v4_router_non_kuhp")

    for split, items in (("train", ROUTER_LEGAL_SINGLE_TRAIN), ("validation", ROUTER_LEGAL_SINGLE_VALID)):
        for q, rq in items:
            add_router_row(split, "router_legal_single", [], q, "legal", "", rq, "v4_router_curated")

    for split, items in (("train", ROUTER_LEGAL_MULTITURN_TRAIN), ("validation", ROUTER_LEGAL_MULTITURN_VALID)):
        for spec in items:
            add_router_row(
                split,
                "router_legal_multiturn",
                spec["history"],
                spec["question"],
                "legal",
                "",
                spec["retrieval_query"],
                "v4_router_curated",
            )

    # 6b. Systematic legal single-turn & multi-turn router examples from V3 inherited rows (balanced, clean!)
    for split, single_cap, mt_cap in (("train", 160, 100), ("validation", 24, 16)):
        pool_rows = [
            r for r in v3_inherited_by_split[split]
            if r["answerability"] in {"supported", "needs_facts"} and r["source_articles"]
        ]
        rng.shuffle(pool_rows)
        added_s = 0
        for r in pool_rows:
            if added_s >= single_cap:
                break
            rq = extract_semantic_query(r["question"])
            if add_router_row(
                split,
                "router_legal_single_v3",
                [],
                r["question"],
                "legal",
                "",
                rq,
                f"v4_router_v3:{r['id']}",
            ):
                added_s += 1

        added_m = 0
        for i in range(0, len(pool_rows) - 1):
            if added_m >= mt_cap:
                break
            t1 = pool_rows[i]
            t2 = pool_rows[(i + 13) % len(pool_rows)]
            if t1["id"] == t2["id"]:
                continue
            t1_ans = json.loads(t1["messages"][-1]["content"])
            rq2 = extract_semantic_query(t2["question"])
            if add_router_row(
                split,
                "router_legal_multiturn_v3",
                [(t1["question"], t1_ans)],
                t2["question"],
                "legal",
                "",
                rq2,
                f"v4_router_mt_v3:{t1['id']}->{t2['id']}",
            ):
                added_m += 1

    # -----------------------------------------------------------------------
    # Step 7: Validate ALL V4 records strictly against production validators
    # -----------------------------------------------------------------------
    validation_report = validate_v4_records(records, corpus, prompts_by_task)

    # -----------------------------------------------------------------------
    # Step 8: Measure exact Qwen3 enable_thinking=False tokens locally (read-only)
    # -----------------------------------------------------------------------
    model_dir = ROOT / ".models" / "Qwen3-4B"
    token_stats: dict[str, Any] = {"measured_locally": False}
    if model_dir.is_dir():
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
        lengths_by_split: dict[str, list[int]] = defaultdict(list)
        over_budget: list[dict[str, Any]] = []
        kept_records: list[dict[str, Any]] = []
        for r in records:
            total_tok, comp_tok = measure_completion_only_tokens(r, tokenizer)
            # Mirror runtime ChatEngine._apply_prompt_budget: drop lowest-priority distractor(s) whole
            # if a curated/top-5 legal_answer row exceeds max_length while keeping all gold chunks intact.
            if total_tok > V4_MAX_LENGTH and r["task_type"] == "legal_answer":
                ctx = list(r["context"])
                gold_set = set(r["evidence_ids"])
                distractor_indices = [i for i, c in enumerate(ctx) if c["evidence_id"] not in gold_set]
                min_remaining = 1 if not gold_set else 0
                while total_tok > V4_MAX_LENGTH and len(distractor_indices) > min_remaining:
                    drop_idx = distractor_indices.pop()
                    ctx.pop(drop_idx)
                    evidences = [evidence_by_id[c["evidence_id"]] for c in ctx]
                    # Rebuild messages preserving history turns intact
                    history_pairs = []
                    for h_idx in range(1, len(r["messages"]) - 2, 2):
                        history_pairs.append((r["messages"][h_idx]["content"], r["messages"][h_idx + 1]["content"]))
                    target_obj = json.loads(r["messages"][-1]["content"])
                    rebuilt: list[dict[str, str]] = [{"role": "system", "content": r["messages"][0]["content"]}]
                    for hu, ha in history_pairs:
                        rebuilt.append({"role": "user", "content": hu})
                        rebuilt.append({"role": "assistant", "content": ha})
                    rebuilt.append(engine._build_messages([], r["question"], evidences)[-1])
                    rebuilt.append({"role": "assistant", "content": compact_json(target_obj)})
                    r["context"] = ctx
                    r["messages"] = rebuilt
                    total_tok, comp_tok = measure_completion_only_tokens(r, tokenizer)

            r["target_token_count"] = total_tok
            r["completion_token_count"] = comp_tok
            if total_tok > V4_MAX_LENGTH:
                over_budget.append({"id": r["id"], "split": r["split"], "total_tokens": total_tok})
                continue
            lengths_by_split[r["split"]].append(total_tok)
            kept_records.append(r)
        records = kept_records
        # Re-verify after over-budget filtering
        validation_report = validate_v4_records(records, corpus, prompts_by_task)
        token_stats = {
            "measured_locally": True,
            "max_length": V4_MAX_LENGTH,
            "excluded_over_budget": len(over_budget),
            "by_split": {
                sp: {
                    "count": len(vals),
                    "min": min(vals),
                    "median": sorted(vals)[len(vals) // 2],
                    "max": max(vals),
                }
                for sp, vals in lengths_by_split.items()
            },
        }

    # -----------------------------------------------------------------------
    # Step 9: Write deterministic JSONL splits, pinned prompts, and manifests
    # -----------------------------------------------------------------------
    train_rows = [r for r in records if r["split"] == "train"]
    valid_rows = [r for r in records if r["split"] == "validation"]
    rng.shuffle(train_rows)
    rng.shuffle(valid_rows)

    write_bytes_if_changed(V4_CANDIDATE_DIR / "train.jsonl", b"".join(serialize_jsonl_row(r) for r in train_rows))
    write_bytes_if_changed(V4_CANDIDATE_DIR / "validation.jsonl", b"".join(serialize_jsonl_row(r) for r in valid_rows))
    write_bytes_if_changed(V4_CANDIDATE_DIR / "system_prompt_router.txt", prompts_by_task["router"].encode("utf-8"))
    write_bytes_if_changed(V4_CANDIDATE_DIR / "system_prompt_legal_answer.txt", prompts_by_task["legal_answer"].encode("utf-8"))

    breakdown = {
        split_name: {
            "total": len(split_rows),
            "by_task_type": dict(Counter(r["task_type"] for r in split_rows)),
            "by_answerability": dict(Counter(r["answerability"] for r in split_rows)),
            "by_question_type": dict(Counter(r["question_type"] for r in split_rows)),
            "multi_turn_rows": sum(1 for r in split_rows if len(r["messages"]) > 3),
        }
        for split_name, split_rows in (("train", train_rows), ("validation", valid_rows))
    }

    summary = {
        "dataset_id": "kuhp-sft-v4-multitask",
        "version": "4",
        "prompt_version": PROMPT_VERSION,
        "loss_mask_mode": V4_LOSS_MASK_MODE,
        "rag_chunks_path": "data/rag/v2/chunks.jsonl",
        "rag_chunks_sha256": corpus.chunks_sha256,
        "skipped_v3_rows": dict(skipped_v3),
        "breakdown": breakdown,
        "validation": validation_report,
        "token_stats": token_stats,
        "status": "candidate_pending_owner_sample_review",
        "training_ready": False,
    }
    write_bytes_if_changed(
        V4_CANDIDATE_DIR / "validation.json",
        (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )

    manifest = {
        "dataset_id": "kuhp-sft-v4-multitask",
        "version": "4",
        "status": "candidate_pending_owner_sample_review",
        "training_ready": False,
        "prompt_version": PROMPT_VERSION,
        "loss_mask_mode": V4_LOSS_MASK_MODE,
        "rag_chunks_path": "data/rag/v2/chunks.jsonl",
        "rag_chunks_sha256": corpus.chunks_sha256,
        "system_prompts": {
            "router": {
                "path": "data/sft/candidate/v4/system_prompt_router.txt",
                "sha256": sha256_file(V4_CANDIDATE_DIR / "system_prompt_router.txt"),
            },
            "legal_answer": {
                "path": "data/sft/candidate/v4/system_prompt_legal_answer.txt",
                "sha256": sha256_file(V4_CANDIDATE_DIR / "system_prompt_legal_answer.txt"),
            },
        },
        "files": {
            name: {
                "sha256": sha256_file(V4_CANDIDATE_DIR / name),
                "size_bytes": (V4_CANDIDATE_DIR / name).stat().st_size,
            }
            for name in (
                "train.jsonl",
                "validation.jsonl",
                "validation.json",
                "system_prompt_router.txt",
                "system_prompt_legal_answer.txt",
            )
        },
    }
    write_bytes_if_changed(
        V4_CANDIDATE_DIR / "manifest.json",
        (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
