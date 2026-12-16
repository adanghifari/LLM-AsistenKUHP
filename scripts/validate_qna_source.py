"""Validate the imported raw KUHP Q&A source against the bundled RAG snapshot.

This is a structural/source-alignment check. It does not certify human review,
legal interpretation, or training readiness.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "sft" / "source" / "v1" / "qna_kuhp_2012.jsonl"
SOURCE_MANIFEST = SOURCE.with_name("manifest.json")
SNAPSHOT = ROOT / "data" / "rag" / "v2"
REPORT = ROOT / "audit" / "qna_import" / "validation.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def answer_body(answer: str) -> str:
    ends = [pos for marker in ("\n\nDasar:", "\n\nRujukan:") if (pos := answer.find(marker)) >= 0]
    body = answer[: min(ends)] if ends else answer
    return body.split(":\n", 1)[1] if ":\n" in body else body


def load_jsonl(path: Path) -> tuple[list[dict], list[str]]:
    records: list[dict] = []
    errors: list[str] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            errors.append(f"blank line {line_number}")
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_number}: {exc}")
    return records, errors


def main() -> int:
    manifest = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8"))
    rows, jsonl_errors = load_jsonl(SOURCE)
    articles, article_errors = load_jsonl(SNAPSHOT / "current_articles.jsonl")
    chunks, chunk_errors = load_jsonl(SNAPSHOT / "chunks.jsonl")
    effects, effect_errors = load_jsonl(SNAPSHOT / "legal_effects.jsonl")
    snapshot_manifest = json.loads((SNAPSHOT / "manifest.json").read_text(encoding="utf-8"))

    article_by_number = {str(row["article"]).upper(): row for row in articles}
    chunks_by_article: dict[str, list[dict]] = {}
    for chunk in chunks:
        if chunk.get("record_type") == "statute_article":
            chunks_by_article.setdefault(str(chunk.get("article") or "").upper(), []).append(chunk)

    full_pattern = re.compile(
        r"^Apa isi Pasal (\d+[A-Za-z]?) KUHP berdasarkan snapshot hukum per 2026-12-15\?$",
        re.IGNORECASE,
    )
    subunit_pattern = re.compile(
        r"^Apa bunyi ketentuan Pasal (\d+[A-Za-z]?)(?: ayat \((\d+)\))?(?: huruf ([a-z]))? KUHP\?$",
        re.IGNORECASE,
    )

    full_matches = 0
    subunit_matches = 0
    subunit_single_chunk_matches = 0
    subunit_chunk_exceptions: list[dict] = []
    unmatched_article_records: list[dict] = []
    special_rows: list[dict] = []
    special_effect_ids: Counter[str] = Counter()
    nonoperative_article_rows: list[dict] = []
    article_status_counts: Counter[str] = Counter()

    for row_number, row in enumerate(rows, start=1):
        question = row.get("question", "")
        answer = row.get("answer", "")
        body = answer_body(answer)
        full = full_pattern.fullmatch(question)
        subunit = subunit_pattern.fullmatch(question)

        if full or subunit:
            article_number = (full or subunit).group(1).upper()
            article = article_by_number.get(article_number)
            if not article:
                unmatched_article_records.append(
                    {"row": row_number, "article": article_number, "question": question}
                )
                continue
            article_status_counts[str(article.get("legal_status", "unknown"))] += 1
            if article.get("legal_status") != "in_force_as_of_snapshot":
                nonoperative_article_rows.append(
                    {"row": row_number, "article": article_number, "question": question}
                )

            if full:
                if normalized(body) == normalized(article["text"]):
                    full_matches += 1
                else:
                    unmatched_article_records.append(
                        {"row": row_number, "article": article_number, "question": question}
                    )
            else:
                if normalized(body) in normalized(article["text"]):
                    subunit_matches += 1
                else:
                    unmatched_article_records.append(
                        {"row": row_number, "article": article_number, "question": question}
                    )

                matching_chunks = [
                    chunk
                    for chunk in chunks_by_article.get(article_number, [])
                    if normalized(body) and normalized(body) in normalized(chunk.get("source_excerpt", ""))
                ]
                if matching_chunks:
                    subunit_single_chunk_matches += 1
                else:
                    subunit_chunk_exceptions.append(
                        {"row": row_number, "article": article_number, "question": question}
                    )
            continue

        special_rows.append({"row": row_number, "question": question, "answer": answer})

    effects_by_decision = {
        str(effect.get("decision_number")): effect
        for effect in effects
        if effect.get("decision_number")
    }
    for row in special_rows:
        text = row["question"] + "\n" + row["answer"]
        effect = None
        decision = next((number for number in effects_by_decision if number in text), None)
        if decision:
            effect = effects_by_decision[decision]
        else:
            article_number = re.search(r"\bPasal\s+(615|616)\b", text, re.IGNORECASE)
            if article_number:
                effect_id = f"legal-effect:repeal:pasal-{article_number.group(1)}"
                effect = next((item for item in effects if item.get("effect_id") == effect_id), None)
        if effect:
            special_effect_ids[str(effect["effect_id"])] += 1
            row["effect_id"] = effect["effect_id"]
        else:
            row["effect_id"] = None

    questions = [row.get("question", "") for row in rows]
    expected_chunk_hash = manifest.get("rag_chunks_sha256")
    actual_chunk_hash = sha256(SNAPSHOT / "chunks.jsonl")
    errors = jsonl_errors + article_errors + chunk_errors + effect_errors
    if len(rows) != manifest.get("record_count"):
        errors.append("record count differs from source manifest")
    if sha256(SOURCE) != manifest.get("source_sha256"):
        errors.append("Q&A source file hash differs from source manifest")
    if actual_chunk_hash != expected_chunk_hash:
        errors.append("RAG chunks hash differs from source manifest")
    if snapshot_manifest.get("snapshot_date") != manifest.get("snapshot_date"):
        errors.append("RAG snapshot date differs from source manifest")
    if any(not isinstance(row, dict) or set(row) != {"question", "answer"} for row in rows):
        errors.append("one or more rows do not have exactly question and answer fields")
    if any(not isinstance(row.get("question"), str) or not row["question"].strip() for row in rows):
        errors.append("one or more questions are empty or not text")
    if any(not isinstance(row.get("answer"), str) or not row["answer"].strip() for row in rows):
        errors.append("one or more answers are empty or not text")
    if len(set(questions)) != len(questions):
        errors.append("duplicate questions found")
    if unmatched_article_records:
        errors.append("one or more direct Q&A bodies do not match their parent snapshot record")
    if any(row["effect_id"] is None for row in special_rows):
        errors.append("one or more special status/effect questions did not map to a legal-effect record")

    report = {
        "result": "PASS_WITH_WARNINGS" if not errors else "FAIL",
        "training_ready": False,
        "source_file": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": sha256(SOURCE),
        "snapshot_date": snapshot_manifest.get("snapshot_date"),
        "snapshot_chunks_sha256": actual_chunk_hash,
        "record_count": len(rows),
        "jsonl_errors": len(jsonl_errors),
        "duplicate_questions": len(questions) - len(set(questions)),
        "empty_questions": sum(not isinstance(row.get("question"), str) or not row["question"].strip() for row in rows),
        "empty_answers": sum(not isinstance(row.get("answer"), str) or not row["answer"].strip() for row in rows),
        "schema_fields": sorted(set().union(*(row.keys() for row in rows))) if rows else [],
        "full_article_rows": sum(bool(full_pattern.fullmatch(row.get("question", ""))) for row in rows),
        "full_article_exact_matches": full_matches,
        "subunit_rows": sum(bool(subunit_pattern.fullmatch(row.get("question", ""))) for row in rows),
        "subunit_parent_text_matches": subunit_matches,
        "subunit_single_chunk_matches": subunit_single_chunk_matches,
        "subunit_chunk_mapping_exceptions": subunit_chunk_exceptions,
        "special_status_or_effect_rows": len(special_rows),
        "special_effect_mapping_counts": dict(special_effect_ids),
        "article_status_counts_for_direct_questions": dict(article_status_counts),
        "nonoperative_direct_question_rows": nonoperative_article_rows,
        "missing_or_mismatched_parent_records": unmatched_article_records,
        "context_field_present": any("context" in row for row in rows),
        "evidence_ids_field_present": any("evidence_ids" in row for row in rows),
        "split_field_present": any("split" in row for row in rows),
        "reviewer_field_present": any("reviewed_by" in row for row in rows),
        "explicit_answerability_labels_present": any("answerability" in row or "status" in row for row in rows),
        "errors": errors,
        "warnings": [
            "Subunit answers without one exact containing retrieval chunk need multi-chunk/context resolution before SFT conversion.",
            "The raw Q&A has no reviewer metadata, evidence IDs, retrieved context, or split.",
            "The examples primarily ask for verbatim provisions; the source does not cover out-of-snapshot or needs-facts behavior.",
            "This report checks structure and text alignment, not legal interpretation, answer quality, or human review."
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
