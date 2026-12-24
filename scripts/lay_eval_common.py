"""Schema, scoring, and self-test helpers for the lay-question evaluation suites.

The suites hold everyday questions that never name an article number. Every turn is scored on
content, not only on status and citation: required elements, forbidden claims, and the penalty
stated by the source. This module uses the standard library only so that suites can be checked
without loading any model.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = ROOT / "data" / "eval"
DEV_SUITE = EVAL_DIR / "lay_dev_v1.jsonl"
FINAL_SUITE = EVAL_DIR / "lay_final_v1.jsonl"
SELFTEST_SUITE = EVAL_DIR / "lay_v1_scoring_selftest.jsonl"

ANSWER_STATUSES = {
    "supported",
    "needs_facts",
    "out_of_scope",
    "unsupported_time",
    "validation_failed",
    "invalid_input",
    "small_talk",
    "assistant_info",
}
CONVERSATIONAL_STATUSES = {"small_talk", "assistant_info"}
CATEGORIES = {
    "harta_benda",
    "nyawa_tubuh_kebebasan",
    "kehormatan_privasi_siber",
    "kesusilaan_keluarga",
    "ketertiban_umum",
    "dokumen_uang_jabatan",
    "aturan_umum",
    "luar_cakupan",
    "obrolan",
}
KINDS = {
    "cerita_awam",
    "norma_umum",
    "kontras",
    "ancaman",
    "butuh_fakta",
    "luar_cakupan",
    "obrolan",
    "lanjutan",
}
ARTICLE_MENTION_RE = re.compile(r"\bpasal\s*\d+", re.IGNORECASE)
_SPELLED = r"(?:\([^)]*\)\s*)?"
PRISON_TERM_RES = (
    re.compile(rf"\b(?:penjara|kurungan)\b[^.;\d]{{0,60}}(\d+)\s*{_SPELLED}(tahun|bulan)", re.IGNORECASE),
    re.compile(rf"\b(\d+)\s*{_SPELLED}(tahun|bulan)\s+(?:pidana\s+)?(?:penjara|kurungan)\b", re.IGNORECASE),
)
DURATION_RE = re.compile(rf"\b(\d+)\s*{_SPELLED}(tahun|bulan)", re.IGNORECASE)
FINE_CATEGORY_RE = re.compile(r"\bkategori\s+(VIII|VII|VI|IV|V|III|II|I)\b")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON at {path}:{number}: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"Expected an object at {path}:{number}")
        rows.append(row)
    return rows


def normalize_text(text: str) -> str:
    text = str(text).replace("“", '"').replace("”", '"').replace("’", "'").replace("–", "-")
    return re.sub(r"\s+", " ", text).strip()


def _group_matches(text: str, group: dict[str, Any]) -> str | None:
    for pattern in group["any"]:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return pattern
    return None


def penalty_patterns(expected: dict[str, Any]) -> list[tuple[str, str]]:
    """Turn {'prison_max': '4 tahun', 'fine_category': 'IV'} into named regular expressions."""
    patterns: list[tuple[str, str]] = []
    prison = expected.get("prison_max")
    if prison:
        match = re.fullmatch(r"(\d+)\s*(tahun|bulan|hari)(?:\s+(\d+)\s*(bulan|hari))?", prison.strip(), re.IGNORECASE)
        if match:
            number = rf"\b{match.group(1)}\s*(?:\([^)]*\)\s*)?{match.group(2)}"
            if match.group(3):
                number += rf"\s*(?:dan\s+)?{match.group(3)}\s*(?:\([^)]*\)\s*)?{match.group(4)}"
            patterns.append(("prison_max", number))
        else:
            patterns.append(("prison_max", re.escape(prison.strip())))
    category = expected.get("fine_category")
    if category:
        patterns.append(("fine_category", rf"\bkategori\s+{re.escape(category.strip())}\b"))
    return patterns


def answer_prose(answer: dict[str, Any]) -> str:
    parts = [str(answer.get("summary") or ""), str(answer.get("reason") or "")]
    parts.extend(str(item) for item in answer.get("missing_facts") or [])
    return normalize_text(" ".join(parts))


def penalty_block_text(answer: dict[str, Any]) -> dict[str, str]:
    """Text the backend prints from the source article itself, keyed by article number."""
    blocks: dict[str, list[str]] = defaultdict(list)
    for item in answer.get("legal_basis") or []:
        article = str(item.get("article") or "").upper()
        if article:
            blocks[article].append(normalize_text(json.dumps(item, ensure_ascii=False)))
    return {article: " ".join(texts) for article, texts in blocks.items()}


def cited_articles(answer: dict[str, Any]) -> list[str]:
    return sorted({str(src.get("article") or "").upper() for src in answer.get("sources") or [] if src.get("article")})


def unsupported_penalties(prose: str, source_text: str) -> list[str]:
    """Prison terms and fine categories in the prose that the cited articles do not contain."""
    known_terms = {(int(n), unit.casefold()) for n, unit in DURATION_RE.findall(source_text)}
    known_categories = set(FINE_CATEGORY_RE.findall(source_text))
    wrong: list[str] = []
    for pattern in PRISON_TERM_RES:
        for number, unit in pattern.findall(prose):
            if (int(number), unit.casefold()) not in known_terms:
                wrong.append(f"{number} {unit.casefold()}")
    for category in FINE_CATEGORY_RE.findall(prose):
        if category not in known_categories:
            wrong.append(f"kategori {category}")
    return sorted(set(wrong))


def score_turn(
    spec: dict[str, Any],
    answer: dict[str, Any],
    article_texts: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Score one answer. `passed` needs a correct status, article, content, and penalty."""
    status = str(answer.get("status") or "")
    prose = answer_prose(answer)
    cited = cited_articles(answer)
    problems: list[str] = []

    status_ok = status in spec["expected_statuses"]
    if not status_ok:
        problems.append(f"status {status!r} not in {spec['expected_statuses']}")

    missing_groups = [group for group in spec.get("required_articles", []) if not set(group) & set(cited)]
    forbidden_cited = sorted(set(spec.get("forbidden_articles", [])) & set(cited))
    allowed = set(spec.get("allowed_articles", [])) | {a for g in spec.get("required_articles", []) for a in g}
    extra_cited = sorted(set(cited) - allowed) if allowed else []
    # A clarification or refusal that is explicitly accepted may legitimately cite nothing.
    citation_expected = status in {"supported", "needs_facts"}
    articles_ok = not forbidden_cited and (not missing_groups or not citation_expected)
    if missing_groups and citation_expected:
        problems.append(f"missing article from {missing_groups}")
    if forbidden_cited:
        problems.append(f"cited forbidden article {forbidden_cited}")

    missing_points = [group["name"] for group in spec.get("must_say", []) if _group_matches(prose, group) is None]
    forbidden_said = {
        group["name"]: hit
        for group in spec.get("must_not_say", [])
        if (hit := _group_matches(prose, group)) is not None
    }
    content_ok = not missing_points and not forbidden_said
    if missing_points:
        problems.append(f"content missing {missing_points}")
    if forbidden_said:
        problems.append(f"wrong claim {sorted(forbidden_said)}")

    blocks = penalty_block_text(answer)
    penalty_in_prose = True
    penalty_visible = True
    for expected in spec.get("penalty", []):
        shown = blocks.get(str(expected["article"]).upper(), "")
        for name, pattern in penalty_patterns(expected):
            in_prose = re.search(pattern, prose, flags=re.IGNORECASE) is not None
            in_block = re.search(pattern, shown, flags=re.IGNORECASE) is not None
            penalty_in_prose = penalty_in_prose and in_prose
            if not in_prose and not in_block:
                penalty_visible = False
                problems.append(f"penalty {name} of article {expected['article']} not shown")

    wrong_penalties: list[str] = []
    if cited:
        shown_text = " ".join(str(src.get("text") or "") for src in answer.get("sources") or [])
        if article_texts:
            shown_text += " " + " ".join(article_texts.get(article, "") for article in cited)
        if shown_text.strip():
            wrong_penalties = unsupported_penalties(prose, normalize_text(shown_text))
    if wrong_penalties:
        problems.append(f"penalty not in cited articles {wrong_penalties}")
    penalty_ok = penalty_visible and not wrong_penalties

    passed = status_ok and articles_ok and content_ok and penalty_ok
    return {
        "passed": passed,
        "status_ok": status_ok,
        "articles_ok": articles_ok,
        "content_ok": content_ok,
        "penalty_ok": penalty_ok,
        "penalty_in_prose": penalty_in_prose if spec.get("penalty") else None,
        "validation_failed": status == "validation_failed",
        "cited_articles": cited,
        "extra_articles": extra_cited,
        "problems": problems,
    }


def validate_suite(cases: Iterable[dict[str, Any]], chunk_articles: dict[str, str] | None = None) -> list[str]:
    """Return every schema problem instead of stopping at the first one."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_questions: set[str] = set()
    known_articles = set(chunk_articles.values()) if chunk_articles else None
    for case in cases:
        cid = str(case.get("id") or "<no id>")
        if cid in seen_ids:
            errors.append(f"{cid}: duplicate id")
        seen_ids.add(cid)
        if case.get("category") not in CATEGORIES:
            errors.append(f"{cid}: unknown category {case.get('category')!r}")
        if case.get("kind") not in KINDS:
            errors.append(f"{cid}: unknown kind {case.get('kind')!r}")
        turns = case.get("turns")
        if not isinstance(turns, list) or not turns:
            errors.append(f"{cid}: no turns")
            continue
        for index, turn in enumerate(turns, 1):
            tid = f"{cid}#{index}"
            question = str(turn.get("question") or "").strip()
            if not question or len(question) > 1000:
                errors.append(f"{tid}: question is empty or over 1,000 characters")
            if ARTICLE_MENTION_RE.search(question):
                errors.append(f"{tid}: question names an article number")
            key = re.sub(r"\W+", " ", question).casefold().strip()
            if len(turns) == 1 and key in seen_questions:
                errors.append(f"{tid}: duplicate question")
            seen_questions.add(key)
            statuses = turn.get("expected_statuses")
            if not isinstance(statuses, list) or not statuses or set(statuses) - ANSWER_STATUSES:
                errors.append(f"{tid}: invalid expected_statuses {statuses!r}")
                continue
            groups = turn.get("required_articles", [])
            if not isinstance(groups, list) or any(not isinstance(g, list) or not g for g in groups):
                errors.append(f"{tid}: required_articles must be a list of non-empty lists")
                groups = []
            legal = bool(set(statuses) & {"supported", "needs_facts"})
            gold = turn.get("gold_evidence_ids", [])
            if legal and (not groups or not gold):
                errors.append(f"{tid}: legal turn needs required_articles and gold_evidence_ids")
            if legal and not turn.get("must_say"):
                errors.append(f"{tid}: legal turn needs must_say content checks")
            if legal and not turn.get("answer_points"):
                errors.append(f"{tid}: legal turn needs answer_points for human review")
            if chunk_articles is not None:
                for eid in gold:
                    if eid not in chunk_articles:
                        errors.append(f"{tid}: unknown evidence id {eid}")
                for article in [a for g in groups for a in g] + list(turn.get("forbidden_articles", [])):
                    if article not in known_articles:  # type: ignore[operator]
                        errors.append(f"{tid}: article {article} is not in the corpus")
                gold_articles = {chunk_articles[e] for e in gold if e in chunk_articles}
                for group in groups:
                    if gold and not set(group) & gold_articles:
                        errors.append(f"{tid}: no gold evidence for required group {group}")
            overlap = {a for g in groups for a in g} & set(turn.get("forbidden_articles", []))
            if overlap:
                errors.append(f"{tid}: article both required and forbidden {sorted(overlap)}")
            for field in ("must_say", "must_not_say"):
                for group in turn.get(field, []):
                    if not isinstance(group, dict) or not group.get("name") or not group.get("any"):
                        errors.append(f"{tid}: {field} entries need name and any")
                        continue
                    for pattern in group["any"]:
                        try:
                            re.compile(pattern)
                        except re.error as exc:
                            errors.append(f"{tid}: bad pattern {pattern!r}: {exc}")
            for expected in turn.get("penalty", []):
                if not expected.get("article") or not (expected.get("prison_max") or expected.get("fine_category")):
                    errors.append(f"{tid}: penalty needs article and prison_max or fine_category")
    return errors


def example_as_answer(example: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": example.get("status"),
        "summary": example.get("summary", ""),
        "reason": example.get("reason", ""),
        "missing_facts": example.get("missing_facts", []),
        "sources": [{"article": article} for article in example.get("cited_articles", [])],
        "legal_basis": [],
    }


def run_selftest(
    cases: Iterable[dict[str, Any]],
    examples: dict[str, dict[str, Any]],
    article_texts: dict[str, str] | None = None,
) -> list[str]:
    """Good example answers must pass and wrong example answers must fail."""
    failures: list[str] = []
    for case in cases:
        for index, turn in enumerate(case["turns"], 1):
            key = f"{case['id']}#{index}"
            pair = examples.get(key)
            if not pair:
                failures.append(f"{key}: no self-test examples")
                continue
            for good in pair.get("good", []):
                result = score_turn(turn, example_as_answer(good), article_texts)
                if not result["passed"]:
                    failures.append(f"{key}: correct example rejected: {result['problems']}")
            for bad in pair.get("bad", []):
                result = score_turn(turn, example_as_answer(bad), article_texts)
                if result["passed"]:
                    failures.append(f"{key}: wrong example accepted: {bad.get('why') or bad.get('summary', '')[:80]}")
    return failures


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-turn scores. Each result carries `case_id`, `category`, `kind`, and `score`."""
    def block(rows: list[dict[str, Any]]) -> dict[str, Any]:
        count = len(rows)
        by_case: dict[str, bool] = {}
        for row in rows:
            by_case[row["case_id"]] = by_case.get(row["case_id"], True) and row["score"]["passed"]
        share = lambda key: round(sum(bool(r["score"][key]) for r in rows) / count, 4) if count else None
        retrieval = [r["retrieval_hit"] for r in rows if r.get("retrieval_hit") is not None]
        prose = [r["score"]["penalty_in_prose"] for r in rows if r["score"].get("penalty_in_prose") is not None]
        return {
            "turns": count,
            "passed_turns": sum(r["score"]["passed"] for r in rows),
            "cases": len(by_case),
            "passed_cases": sum(by_case.values()),
            "status_ok": share("status_ok"),
            "articles_ok": share("articles_ok"),
            "content_ok": share("content_ok"),
            "penalty_ok": share("penalty_ok"),
            "penalty_in_prose": round(sum(prose) / len(prose), 4) if prose else None,
            "validation_failed": sum(r["score"]["validation_failed"] for r in rows),
            "retrieval_hit": round(sum(retrieval) / len(retrieval), 4) if retrieval else None,
        }

    summary = block(results)
    for field in ("category", "kind"):
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in results:
            groups[row[field]].append(row)
        summary[f"by_{field}"] = {name: block(rows) for name, rows in sorted(groups.items())}
    summary["problem_counts"] = dict(
        Counter(problem.split(" ")[0] for row in results for problem in row["score"]["problems"]).most_common()
    )
    return summary


def _corpus_rows(chunks_path: Path | None) -> list[tuple[str, str, str]]:
    rows = []
    for row in read_jsonl(chunks_path or ROOT / "data" / "rag" / "v2" / "chunks.jsonl"):
        article = row.get("article")
        if article is None:
            article = row.get("article_ref", "")
        rows.append((row["chunk_id"], str(article).upper(), str(row["text"])))
    return rows


def corpus_chunk_articles(chunks_path: Path | None = None) -> dict[str, str]:
    return {chunk_id: article for chunk_id, article, _ in _corpus_rows(chunks_path)}


def corpus_article_texts(chunks_path: Path | None = None) -> dict[str, str]:
    texts: dict[str, list[str]] = defaultdict(list)
    for _, article, text in _corpus_rows(chunks_path):
        texts[article].append(text)
    return {article: normalize_text(" ".join(parts)) for article, parts in texts.items()}


def char_ngrams(text: str, size: int = 5) -> set[str]:
    cleaned = re.sub(r"[^\w]+", " ", str(text).casefold()).strip()
    if len(cleaned) <= size:
        return {cleaned} if cleaned else set()
    return {cleaned[i : i + size] for i in range(len(cleaned) - size + 1)}


def similarity(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def nearest_overlaps(
    questions: dict[str, str],
    references: dict[str, str],
    threshold: float,
) -> list[tuple[float, str, str]]:
    """Return (score, question id, reference id) for near-duplicate wording, highest first."""
    reference_grams = {key: char_ngrams(text) for key, text in references.items()}
    inverted: dict[str, list[str]] = defaultdict(list)
    for key, grams in reference_grams.items():
        for gram in grams:
            inverted[gram].append(key)
    hits: list[tuple[float, str, str]] = []
    for qid, text in questions.items():
        grams = char_ngrams(text)
        shared: Counter[str] = Counter()
        for gram in grams:
            shared.update(inverted.get(gram, ()))
        for key, count in shared.items():
            union = len(grams) + len(reference_grams[key]) - count
            score = count / union if union else 0.0
            if score >= threshold:
                hits.append((round(score, 3), qid, key))
    return sorted(hits, reverse=True)
