"""Build the V6 SFT candidate from the V5 final data and the team's lay question table.

No answer text is written here. Rows are converted, filtered, or cleaned by fixed rules, and every
prompt is rebuilt with the app's own ChatEngine so that training sees what the app sends:

- Team table (`data/sft/source/v6/lay_qa_team_v1.jsonl`): rows close to a test question, rows the
  overlap review found to be the same case as a test turn, and rows whose claim no cited text holds
  are dropped. An answer is split into summary (the first sentence, sentences naming an offence, and
  penalties, in the team's order), reason (other sentences), and missing_facts (its questions). The
  cited articles are named at the start of the summary unless the answer already names one. A fine
  stays in rupiah only when the question asks about a fine, as the app then adds Pasal 79; otherwise
  the category from the article text is used. Context is the app's search result plus the cited chunks.
- V5 rows: rows close to a lay test or a benchmark question are dropped, repeated filler sentences
  and template reasons (the same reason for 3 or more articles) are removed, identical refusals and
  quote requests are capped, legal router queries from V5's word-picking generator (ids
  `router-broad` and `router-mt-broad`) are replaced by the question without its topic-change opener,
  and supported answers get the app's search results up to 5 chunks, except the parts the answer says
  are missing.

Usage:
  python scripts/build_sft_v6_candidate.py --import-team <Pertanyaan_KUHP_200.xlsx>
  python scripts/build_sft_v6_candidate.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
for folder in (SCRIPTS, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from build_sft_v5_candidate import (  # noqa: E402
    build_legal_messages,
    build_router_messages,
    compact_json,
    lowercase_first_safe,
    make_context_meta,
)
from kuhp_assistant.chat_engine import (  # noqa: E402
    FINE_QUESTION_RE,
    ChatEngine,
    validate_chat_model_output,
    validate_intent_route,
)
from kuhp_assistant.hybrid_retrieval import is_empty_explanation, load_search_stack  # noqa: E402
from kuhp_assistant.rag_snapshot import Evidence, load_snapshot  # noqa: E402
from lay_eval_common import read_jsonl  # noqa: E402
from sft_v5_common import load_benchmark_exclusions, measure_completion_only_tokens, sha256_file, sha256_text  # noqa: E402
from sft_v6_common import (  # noqa: E402
    ALLOWED_BENCHMARK_ARTICLES,
    BENCHMARK_WORDING_LIMIT,
    CANDIDATE_DIR as OUT_DIR,
    FILLER_REASON_REPEATS,
    FILLER_SENTENCE_REPEATS,
    LAY_SUITES,
    TEAM_TABLE,
    TEMPLATE_REASON_ARTICLES,
    V5_DIR,
    V6_MAX_LENGTH,
    mask_articles,
    sentences,
    test_questions,
)

SEED = 6
CONTEXT_CHUNKS = 5
MAX_CITED = 4
# A team row is dropped when its wording or meaning is this close to a lay test question.
TEST_WORDING_LIMIT = 0.40
TEST_MEANING_LIMIT = 0.92
TEST_MEANING_SAME_ARTICLE_LIMIT = 0.90
OVERLAP_REVIEW = TEAM_TABLE.parent / "lay_test_overlap_review.json"
# Team answers whose deciding claim is not in any cited chunk (from the AI review of all team rows).
UNSUPPORTED_CLAIM_ROWS = {
    59: "the judge weighing the reason is not in the cited text",
    94: "the judge weighing the surrender is not in the cited text",
    142: "the intent requirement is not in the cited text; Penjelasan Pasal 466 leaves the term to the judge",
}
# Fixed rules for V5 filler.
SAME_REFUSAL_REPEATS = 5
SAME_REFUSAL_KEEP = 5
QUOTE_REQUESTS_KEEP = {"train": 100, "valid": 15}
QUOTE_REQUEST_RE = re.compile(r"mohon tuliskan kutipan|kutip teks|tampilkan kutipan|bunyi lengkap|tanpa parafrase", re.IGNORECASE)
QUOTED_ARTICLE_RE = re.compile(r"\bPasal \d+[A-Z]?(?: ayat \(\d+\))?(?: huruf [a-z]\b)?")
TOPIC_OPENER_RE = re.compile(
    r"^(?:Kalau bahas hal lain|Dalam contoh (?:diskusi|kelas|pembelajaran|hipotetis)|Dalam ilustrasi|"
    r"Dalam bahasa sederhana),\s*",
    re.IGNORECASE,
)
# A target that says part of an article is missing must not get that part from search.
MISSING_PART_RE = re.compile(
    r"tidak (?:tersedia|disertakan|dimuat|memuat|ada dalam konteks)|belum (?:tersedia|disertakan|dimuat)", re.IGNORECASE
)
FINE_IN_RUPIAH = {
    "Rp1 juta": "I", "Rp10 juta": "II", "Rp50 juta": "III", "Rp200 juta": "IV",
    "Rp500 juta": "V", "Rp2 miliar": "VI", "Rp5 miliar": "VII", "Rp50 miliar": "VIII",
}
FINE_PHRASE_RE = re.compile(r"(denda paling banyak) (Rp\d+ (?:juta|miliar))", re.IGNORECASE)
# Definitions the team answers rely on, cited when the answer uses the defined term.
DEFINITIONS = {
    "147": re.compile(r"listrik|bensin|\bgas\b|uang giral", re.IGNORECASE),
    "155": re.compile(r"luka berat.*(buta|lumpuh|cacat|daya pikir|kandungan|keguguran|putus)|"
                      r"(buta|lumpuh|cacat|daya pikir|kandungan|keguguran|putus).*luka berat", re.IGNORECASE | re.DOTALL),
    "165": re.compile(r"memanjat", re.IGNORECASE),
    "166": re.compile(r"kunci (T|palsu)|anak kunci", re.IGNORECASE),
}
PETTY_LIMIT_RE = re.compile(r"500 ribu|Rp500\.000", re.IGNORECASE)
# Pasal 478 decides between ordinary and petty theft (value limit, house or closed yard).
PETTY_RULE_RE = re.compile(r"pencurian ringan|pencurian biasa|pekarangan tertutup|dalam (?:sebuah )?rumah", re.IGNORECASE)
OFFENCE_RE = re.compile(r"\b(?:pencurian|pembunuhan|penganiayaan|penggelapan|penipuan)\b", re.IGNORECASE)
FINE_CATEGORY_TEXT_RE = re.compile(r"\bkategori\s+[IVX]+\b")
EXPLANATION_STOPWORDS = {"merupakan", "sebagian", "seluruhnya", "dimaksud"}
SHORT_REPLY_RE = re.compile(r"^((?:\w+\s){0,1}\w+),\s+(.*)$", re.DOTALL)
PENALTY_SENTENCE_RE = re.compile(r"paling lama|paling banyak|seumur hidup|ditambah 1/3|ditambah sepertiga", re.IGNORECASE)
ARTICLE_MENTION_RE = re.compile(r"\bPasal\s+(\d+[A-Z]?)\b")


def fill_context(base: list[Evidence], extra: list[Evidence], key: str, build: Any, fits: Any) -> tuple[list[Evidence], Any]:
    """Add search results to `base` while the row still fits the trainer's max length.

    `build(context)` makes the row's messages; the last extra chunk is dropped until they fit.
    """
    while True:
        context = [*base, *extra]
        if extra:
            random.Random(stable_order(key)).shuffle(context)
        messages = build(context)
        if not extra or fits(messages):
            return context, messages
        extra = extra[:-1]


def stable_order(key: str) -> str:
    return hashlib.sha256(f"{SEED}:{key}".encode()).hexdigest()


# --- team table ---------------------------------------------------------------------------------

def read_xlsx_rows(path: Path) -> list[list[str]]:
    """First sheet of an .xlsx file as rows of text, without extra packages."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(path) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = ["".join(node.text or "" for node in item.iter(ns + "t")) for item in root.iter(ns + "si")]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.iter(ns + "row"):
        cells = {}
        for cell in row.iter(ns + "c"):
            column = re.sub(r"\d", "", cell.get("r", ""))
            value = cell.find(ns + "v")
            if cell.get("t") == "inlineStr":
                text = "".join(node.text or "" for node in cell.iter(ns + "t"))
            elif cell.get("t") == "s" and value is not None:
                text = shared[int(value.text)]
            else:
                text = value.text if value is not None else ""
            cells[column] = (text or "").strip()
        rows.append([cells.get(column, "") for column in "ABCD"])
    return rows


def import_team_table(path: Path) -> None:
    rows = read_xlsx_rows(path)
    header, body = rows[0], [row for row in rows[1:] if any(row)]
    if header != ["No", "Pertanyaan", "Jawaban singkat", "Pasal"]:
        raise SystemExit(f"Unexpected columns: {header}")
    records = [
        {"no": int(no), "question": question, "answer": answer, "articles": re.findall(r"\d+[A-Z]?", articles)}
        for no, question, answer, articles in body
    ]
    TEAM_TABLE.parent.mkdir(parents=True, exist_ok=True)
    TEAM_TABLE.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8", newline="\n"
    )
    manifest = {
        "source_file": path.name,
        "source_sha256": sha256_file(path),
        "rows": len(records),
        "table_sha256": sha256_file(TEAM_TABLE),
        "authoring": "Supplied by the project team; the file states that its questions and answers were "
        "written by AI and not reviewed by a legal expert.",
        "human_review_performed": False,
    }
    (TEAM_TABLE.parent / "lay_qa_team_v1_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


def close_to_tests(rows: list[dict[str, Any]], embed: Any) -> dict[int, str]:
    """Row number -> reason, for rows too close to a lay test question."""
    from lay_eval_common import nearest_overlaps

    tests = test_questions()
    long_tests = {test["id"]: test["question"] for test in tests if len(test["question"]) >= 40}
    questions = {str(row["no"]): row["question"] for row in rows}
    dropped: dict[int, str] = {}
    for score, number, _test in nearest_overlaps(questions, long_tests, TEST_WORDING_LIMIT):
        dropped.setdefault(int(number), f"wording {score}")
    row_vectors = embed([row["question"] for row in rows])
    test_vectors = embed([test["question"] for test in tests])
    similarity = row_vectors @ test_vectors.T
    for index, row in enumerate(rows):
        for test_index, score in enumerate(similarity[index]):
            same_article = bool(set(row["articles"]) & tests[test_index]["articles"])
            if score >= TEST_MEANING_LIMIT or (same_article and score >= TEST_MEANING_SAME_ARTICLE_LIMIT):
                dropped.setdefault(row["no"], f"meaning {score:.3f}{' same article' if same_article else ''}")
                break
    return dropped


def article_chunks(corpus_by_article: dict[str, list[Evidence]], article: str) -> list[Evidence]:
    return [item for item in corpus_by_article.get(article, []) if not is_empty_explanation(item)]


def explanation_fits(item: Evidence, chosen_paragraphs: set[Any], text: str) -> bool:
    """An explanation is cited when it explains the article as a whole or a part the answer uses."""
    paragraph, letter = item.locator.get("paragraph"), item.locator.get("letter")
    if paragraph is not None and paragraph not in chosen_paragraphs and not re.search(rf"ayat \({paragraph}\)", text):
        return False
    if letter is None:
        return True
    if re.search(rf"huruf {letter}\b", text):
        return True
    term = re.search(r"“([^”]+)”", item.text)
    words = {word for word in re.findall(r"\w+", term.group(1).casefold())} if term else set()
    return any(len(word) >= 8 and word not in EXPLANATION_STOPWORDS and word in text.casefold() for word in words)


def cited_chunks(
    row: dict[str, Any], answer: str, keep_rupiah: bool, by_article: dict[str, list[Evidence]]
) -> list[Evidence]:
    """Chunks the answer rests on, in priority order and at most MAX_CITED."""
    text = f"{row['question']} {answer}"
    body: list[Evidence] = []
    for article in row["articles"]:
        chunks = [item for item in article_chunks(by_article, article) if item.record_type == "statute_article"]
        for position, item in enumerate(chunks):
            numbers = set(re.findall(r"\b(\d+) \(\w+(?: \w+)?\) (?:tahun|bulan)", item.text, re.IGNORECASE))
            paragraph = item.locator.get("paragraph")
            mentioned = paragraph is not None and re.search(rf"ayat \({paragraph}\)", answer)
            if position == 0 or mentioned or any(re.search(rf"\b{n} (?:tahun|bulan)", answer) for n in numbers):
                body.append(item)
    support: list[Evidence] = []
    if "478" not in row["articles"] and (
        PETTY_LIMIT_RE.search(answer) or ("476" in row["articles"] and PETTY_RULE_RE.search(answer))
    ):
        support += [item for item in article_chunks(by_article, "478") if item.record_type == "statute_article"][:1]
    if "478" in row["articles"] and "476" not in row["articles"]:
        # Pasal 478 applies to the theft "sebagaimana dimaksud dalam Pasal 476".
        support += [item for item in article_chunks(by_article, "476") if item.record_type == "statute_article"][:1]
    if keep_rupiah and any(FINE_CATEGORY_TEXT_RE.search(item.text) for item in [*body, *support]):
        # As the app does: the rupiah table is added only when a source states a fine category.
        support += [item for item in article_chunks(by_article, "79") if item.record_type == "statute_article"][:1]
    paragraphs = {item.locator.get("paragraph") for item in body}
    explanations = [
        item for article in row["articles"] for item in article_chunks(by_article, article)
        if item.record_type == "statute_explanation" and explanation_fits(item, paragraphs, text)
    ]
    # The injury that makes "luka berat" is often told only in the question; the other terms name the object
    # the answer is about, so they are matched on the answer.
    definitions = [
        item for article, pattern in DEFINITIONS.items() if pattern.search(text if article == "155" else answer)
        for item in article_chunks(by_article, article)[:1]
    ]
    chosen: list[Evidence] = []
    for item in [*body, *support, *explanations, *definitions]:
        if item not in chosen and len(chosen) < MAX_CITED:
            chosen.append(item)
    return chosen


def named_articles(cited: list[Evidence]) -> list[str]:
    """Statute articles to name in the summary: every cited one except the rupiah table."""
    found = {str(item.article).upper() for item in cited if item.record_type == "statute_article"} - {"79"}
    return sorted(found, key=lambda article: (int(re.match(r"\d+", article).group()), article))


def team_target(row: dict[str, Any], keep_rupiah: bool, names: list[str] | None = None) -> dict[str, Any] | None:
    """Rearrange the team's answer into the app's answer fields; no words are added except the citation.

    Returns None when the answer cannot become a training target: a bare hedge, or no sentence that
    states an offence, a penalty or an article.
    """
    statements: list[str] = []
    missing: list[str] = []
    for part in sentences(row["answer"]):
        if not keep_rupiah:
            part = FINE_PHRASE_RE.sub(lambda match: f"{match.group(1)} kategori {FINE_IN_RUPIAH[match.group(2)]}", part)
        if part.endswith("?"):
            question = re.sub(r"^[^:?]{0,40}:\s*", "", part)
            missing.append(question[0].upper() + question[1:])
        elif missing and re.match(r"(Jika|Kalau)\b", part):
            # "Jika ya, ..." answers the question just asked, so it stays with that question.
            missing[-1] = f"{missing[-1]} {part}"
        else:
            statements.append(part)
    if not statements or (not missing and re.match(r"Tergantung\b", statements[0])):
        return None
    # The first sentence answers the question; sentences that state an offence, a penalty or an article
    # keep the team's order.
    def states_law(part: str) -> bool:
        return bool(OFFENCE_RE.search(part) or PENALTY_SENTENCE_RE.search(part) or ARTICLE_MENTION_RE.search(part))

    summary = statements[:1] + [part for part in statements[1:] if states_law(part)]
    if not any(states_law(part) for part in summary):
        return None
    others = [part for part in statements if part not in summary]
    names = names or row["articles"]
    labels = [f"Pasal {article}" for article in names]
    named = (labels[0] if len(labels) == 1 else f"{', '.join(labels[:-1])}, dan {labels[-1]}" if len(labels) > 2
             else " dan ".join(labels)) + " KUHP"
    if not set(names) & set(ARTICLE_MENTION_RE.findall(" ".join(summary))):
        short = SHORT_REPLY_RE.match(summary[0])
        if short and len(short.group(1).split()) <= 2:
            summary[0] = f"{short.group(1)}, berdasarkan {named}, {lowercase_first_safe(short.group(2))}"
        elif (
            len(summary) > 1 and len(summary[0].split()) <= 3 and "," not in summary[0]
            and not OFFENCE_RE.search(summary[0]) and not PENALTY_SENTENCE_RE.search(summary[1])
        ):
            summary[1] = f"Berdasarkan {named}, {lowercase_first_safe(summary[1])}"
        else:
            summary[0] = f"Menurut {named}, {lowercase_first_safe(summary[0])}"
    return {
        "status": "needs_facts" if missing else "supported",
        "summary": " ".join(summary),
        "reason": " ".join(others),
        "missing_facts": missing,
        "evidence_ids": [],
    }


def build_team_rows(
    engine: ChatEngine,
    retriever: Any,
    corpus_by_article: dict[str, list[Evidence]],
    blocked_articles: set[str],
    embed: Any,
    report: dict[str, Any],
    fits: Any,
) -> list[dict[str, Any]]:
    rows = read_jsonl(TEAM_TABLE)
    dropped = close_to_tests(rows, embed)
    review = json.loads(OVERLAP_REVIEW.read_text(encoding="utf-8"))
    if review["team_table_sha256"] != sha256_file(TEAM_TABLE):
        raise SystemExit(f"{OVERLAP_REVIEW.name} was made for another team table")
    same_case = {pair["team_row"]: pair["test_turn"] for pair in review["pairs"] if pair["strength"] == "same_case"}
    report["team"] = {
        "rows": len(rows),
        "close_to_tests": {str(k): v for k, v in sorted(dropped.items())},
        "same_case_as_test": {str(k): v for k, v in sorted(same_case.items()) if k not in dropped},
        "unsupported_claim": {str(k): v for k, v in UNSUPPORTED_CLAIM_ROWS.items()},
        "kept_sharing_deciding_point_with_tests": sorted({
            f"{pair['team_row']}~{pair['test_turn']}" for pair in review["pairs"]
            if pair["strength"] == "same_deciding_point" and pair["team_row"] not in dropped
            and pair["team_row"] not in same_case
        }),
    }
    records: list[dict[str, Any]] = []
    rejected: dict[str, str] = {}
    no_target: list[int] = []
    counter = Counter()
    for row in rows:
        if row["no"] in dropped or row["no"] in same_case or row["no"] in UNSUPPORTED_CLAIM_ROWS:
            continue
        question = row["question"]
        keep_rupiah = bool(FINE_QUESTION_RE.search(question))
        cited = cited_chunks(row, row["answer"], keep_rupiah, corpus_by_article)
        target = team_target(row, keep_rupiah, named_articles(cited))
        if target is None:
            no_target.append(row["no"])
            continue
        target["evidence_ids"] = [item.id for item in cited]
        found = retriever.search_many([question], question=question, limit=12).evidence
        distractors = [
            item for item in found
            if item not in cited and str(item.article).upper() not in blocked_articles
        ][: CONTEXT_CHUNKS - len(cited)]
        context, legal_messages = fill_context(
            cited, distractors, str(row["no"]),
            lambda chunks: build_legal_messages(engine, [], question, chunks, target), fits,
        )
        if not fits(legal_messages):
            rejected[str(row["no"])] = "over the token limit with only the cited chunks"
            continue
        try:
            validate_chat_model_output(target, context, question)
        except ValueError as exc:
            rejected[str(row["no"])] = str(exc)
            continue
        kind = "team_lay_needs_facts" if target["status"] == "needs_facts" else "team_lay_story"
        counter[kind] += 1
        number = f"{row['no']:03d}"
        base = {
            "split": "train",
            "style": "semi_formal",
            "question": question,
            "source": "team_table_lay_qa_v1",
            "source_row": row["no"],
            "review_status": "ai_pre_review_pass",
            "reviewer_type": "ai",
            "reviewed_by": "automatic-checks",
            "training_ready": True,
        }
        records.append({
            "id": f"sft-v6-train-team-legal-{number}",
            "task_type": "legal_answer",
            "question_type": kind,
            "source_article_ids": row["articles"],
            "context": make_context_meta(context, set(target["evidence_ids"])),
            "messages": legal_messages,
            **base,
        })
        route = {"intent": "legal", "summary": "", "retrieval_query": re.sub(r"\s+", " ", question).strip()}
        records.append({
            "id": f"sft-v6-train-team-router-{number}",
            "task_type": "router",
            "question_type": "team_lay_router",
            "messages": build_router_messages(engine, [], question, route),
            **base,
        })
    report["team"].update(no_statement_to_train=no_target, rejected_by_app_validator=rejected, kept=dict(counter))
    return records


# --- V5 rows ------------------------------------------------------------------------------------

GENERATED_ROUTER_ID_RE = re.compile(r"-router(?:-mt)?-broad-")


def question_as_query(question: str) -> str:
    """Router query for a V5 generated row: the question without its topic-change opener.

    A quote request keeps only the article it names, as the router prompt keeps explicit article numbers.
    """
    text = re.sub(r"\s+", " ", question).strip()
    text = TOPIC_OPENER_RE.sub("", text)
    quoted = QUOTED_ARTICLE_RE.search(text)
    if QUOTE_REQUEST_RE.search(text) and quoted:
        return f"kutipan {quoted.group()}"
    return text[:1].upper() + text[1:]


def close_v5_rows(rows: list[dict[str, Any]], embed: Any, benchmark_questions: set[str]) -> dict[str, str]:
    """Row id -> reason, for V5 rows whose question is close to a lay test or a benchmark question."""
    from lay_eval_common import nearest_overlaps

    tests = test_questions()
    long_tests = {test["id"]: test["question"] for test in tests if len(test["question"]) >= 40}
    questions = {row["id"]: row["question"] for row in rows}
    dropped: dict[str, str] = {}
    for score, row_id, test_id in nearest_overlaps(questions, long_tests, TEST_WORDING_LIMIT):
        dropped.setdefault(row_id, f"wording {score} vs {test_id}")
    benchmarks = {str(index): text for index, text in enumerate(sorted(benchmark_questions))}
    for score, row_id, _ in nearest_overlaps(questions, benchmarks, BENCHMARK_WORDING_LIMIT):
        dropped.setdefault(row_id, f"benchmark wording {score}")
    unique = sorted(set(questions.values()))
    similarity = embed(unique) @ embed([test["question"] for test in tests]).T
    close = {text: float(scores.max()) for text, scores in zip(unique, similarity) if scores.max() >= TEST_MEANING_LIMIT}
    for row in rows:
        if row["question"] in close:
            dropped.setdefault(row["id"], f"meaning {close[row['question']]:.3f}")
    return dropped


def clean_v5_rows(
    engine: ChatEngine,
    retriever: Any,
    corpus: dict[str, Evidence],
    blocked_articles: set[str],
    embed: Any,
    benchmark_questions: set[str],
    report: dict[str, Any],
    fits: Any,
) -> list[dict[str, Any]]:
    rows = [row for split in ("train", "valid") for row in read_jsonl(V5_DIR / f"{split}.jsonl")]
    close = close_v5_rows(rows, embed, benchmark_questions)
    report["v5_close_to_tests_or_benchmarks"] = dict(sorted(close.items()))
    targets = {row["id"]: json.loads(row["messages"][-1]["content"]) for row in rows}
    legal = [row for row in rows if row["task_type"] == "legal_answer"]
    later_sentences = Counter(
        mask_articles(part) for row in legal for part in sentences(targets[row["id"]]["summary"])[1:]
    )
    reasons = Counter(mask_articles(targets[row["id"]]["reason"]) for row in legal)
    # V5 wrote each article as a family of paraphrased rows sharing one reason; that reason is specific,
    # not filler. A reason is a template only when it is used for several different articles.
    reason_articles: dict[str, set[str]] = defaultdict(set)
    for row in legal:
        reason_articles[mask_articles(targets[row["id"]]["reason"])].update(row.get("source_article_ids") or [])
    summaries = Counter(mask_articles(targets[row["id"]]["summary"]) for row in legal)
    stats: Counter[str] = Counter()
    refusals_kept: Counter[str] = Counter()
    quotes_kept: Counter[str] = Counter()
    cleaned: list[dict[str, Any]] = []
    for row in sorted(rows, key=lambda item: stable_order(item["id"])):
        if row["id"] in close:
            stats["dropped_close_to_tests_or_benchmarks"] += 1
            continue
        target = dict(targets[row["id"]])
        split = row["split"]
        if row["task_type"] == "router":
            if target["intent"] == "legal" and GENERATED_ROUTER_ID_RE.search(row["id"]):
                target["retrieval_query"] = question_as_query(row["question"])
                stats["router_query_replaced_by_question"] += 1
            validate_intent_route(target)
            row = {**row, "messages": [*row["messages"][:-1], {"role": "assistant", "content": compact_json(target)}]}
            cleaned.append(row)
            continue
        if QUOTE_REQUEST_RE.search(row["question"]):
            if quotes_kept[split] >= QUOTE_REQUESTS_KEEP[split]:
                stats["quote_request_dropped"] += 1
                continue
            quotes_kept[split] += 1
        whole = mask_articles(target["summary"])
        if target["status"] == "out_of_scope" and summaries[whole] >= SAME_REFUSAL_REPEATS:
            if refusals_kept[whole] >= SAME_REFUSAL_KEEP:
                stats["same_refusal_dropped"] += 1
                continue
            refusals_kept[whole] += 1
        parts = sentences(target["summary"])
        kept = parts[:1] + [part for part in parts[1:] if later_sentences[mask_articles(part)] < FILLER_SENTENCE_REPEATS]
        if len(kept) < len(parts):
            stats["filler_sentence_removed"] += 1
        target["summary"] = " ".join(kept)
        masked_reason = mask_articles(target["reason"])
        template_reason = target["status"] == "out_of_scope" or len(reason_articles[masked_reason]) >= TEMPLATE_REASON_ARTICLES
        bridge_removed = len(kept) < len(parts)
        if (
            target["reason"] and template_reason and reasons[masked_reason] >= FILLER_REASON_REPEATS
            and not (target["status"] == "needs_facts" and bridge_removed)
        ):
            # A needs_facts row keeps its reason when its summary lost the bridge sentence, so it still says
            # why facts are needed.
            target["reason"] = ""
            stats["filler_reason_removed"] += 1
        original = [corpus[item["evidence_id"]] for item in row["context"]]
        question = row["question"]
        added: list[Evidence] = []
        if target["status"] != "out_of_scope" and len(original) < CONTEXT_CHUNKS:
            # A refusal is trained on the chunks that misled it; adding search results could add the answer.
            found = retriever.search_many([question], question=question, limit=12).evidence
            skip_articles = set(blocked_articles)
            if MISSING_PART_RE.search(f"{target['summary']} {target['reason']}"):
                skip_articles |= {str(corpus[eid].article).upper() for eid in target["evidence_ids"] if eid in corpus}
                stats["context_fill_skips_missing_part"] += 1
            added = [
                item for item in found
                if item not in original and str(item.article).upper() not in skip_articles
            ][: CONTEXT_CHUNKS - len(original)]

        def build(chunks: list[Evidence]) -> list[dict[str, str]]:
            final_user = engine._build_messages([], question, chunks)[-1]
            return [*row["messages"][:-2], final_user, {"role": "assistant", "content": compact_json(target)}]

        context, messages = fill_context(original, added, row["id"], build, fits)
        if len(context) > len(original):
            stats["context_filled_from_search"] += 1
        if len(context) < len(original) + len(added):
            stats["context_fill_limited_by_length"] += 1
        if not fits(messages):
            stats["dropped_over_token_limit"] += 1
            continue
        try:
            validate_chat_model_output(target, context, question)
        except ValueError as exc:
            stats["dropped_by_app_validator"] += 1
            report.setdefault("v5_rejected_by_app_validator", {})[row["id"]] = str(exc)
            continue
        gold = set(target["evidence_ids"])
        cleaned.append({**row, "context": make_context_meta(context, gold), "messages": messages})
    report["v5"] = {"rows_in": len(rows), "rows_out": len(cleaned), **dict(stats)}
    return cleaned


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--import-team", type=Path, help="Convert the team's .xlsx table and stop")
    parser.add_argument("--tokenizer", type=Path, default=ROOT / ".models" / "Qwen3-4B",
                        help="Local Qwen3-4B folder; rows must fit the trainer's max length")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    if args.import_team:
        import_team_table(args.import_team)
        return

    corpus = load_snapshot()
    retriever = load_search_stack(corpus)
    engine = ChatEngine(corpus=corpus, retriever=retriever, generator=None)
    by_id = {item.id: item for item in corpus.evidence}
    by_article: dict[str, list[Evidence]] = defaultdict(list)
    for item in corpus.evidence:
        by_article[str(item.article).upper()].append(item)
    exclusions = load_benchmark_exclusions(corpus)
    blocked = exclusions["articles"] - ALLOWED_BENCHMARK_ARTICLES

    def embed(texts: list[str]):
        return retriever.model.encode(
            [f"query: {text}" for text in texts], normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
        )

    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(str(args.tokenizer), local_files_only=True)

    def fits(messages: list[dict[str, str]]) -> bool:
        total, _ = measure_completion_only_tokens({"id": "budget", "messages": messages}, tokenizer)
        return total <= V6_MAX_LENGTH

    report: dict[str, Any] = {}
    records = clean_v5_rows(engine, retriever, by_id, blocked, embed, exclusions["questions"], report, fits)
    records += build_team_rows(engine, retriever, by_article, blocked, embed, report, fits)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for split in ("train", "valid"):
        chosen = sorted((row for row in records if row["split"] == split), key=lambda row: row["id"])
        (OUT_DIR / f"{split}.jsonl").write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in chosen), encoding="utf-8", newline="\n"
        )
    report["output"] = {
        split: {
            "rows": sum(row["split"] == split for row in records),
            "by_task": dict(Counter(row["task_type"] for row in records if row["split"] == split)),
            "sha256": sha256_file(OUT_DIR / f"{split}.jsonl"),
        }
        for split in ("train", "valid")
    }
    report["inputs"] = {
        "v5_train_sha256": sha256_file(V5_DIR / "train.jsonl"),
        "v5_valid_sha256": sha256_file(V5_DIR / "valid.jsonl"),
        "team_table_sha256": sha256_file(TEAM_TABLE),
        "overlap_review_sha256": sha256_file(OVERLAP_REVIEW),
        "rag_chunks_sha256": corpus.chunks_sha256,
        "lay_suites_sha256": {path.name: sha256_file(path) for path in LAY_SUITES},
        "builder_sha256": sha256_text(Path(__file__).read_text(encoding="utf-8")),
    }
    (OUT_DIR / "build_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({key: value for key, value in report.items() if key != "v5_rejected_by_app_validator"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
