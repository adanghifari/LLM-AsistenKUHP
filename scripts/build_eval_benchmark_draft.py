"""Build a marked evaluation benchmark draft from RAG v2.

Positive cases are exact source lookups from in-force statute articles absent
from all current SFT candidate splits. Draft rows are marked as archived and
non-blocking; freeze requires human approval or recorded owner-delegated AI review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "rag" / "v2"
CANDIDATE = ROOT / "data" / "sft" / "candidate" / "v1"
MANUAL_CASES = ROOT / "data" / "eval" / "benchmark_v1_manual_cases.jsonl"
DEFAULT_OUTPUT = ROOT / "data" / "eval" / "benchmark_v1_draft.jsonl"
DEFAULT_MANIFEST = ROOT / "data" / "eval" / "benchmark_v1_draft_manifest.json"
TOP_K = 5
TEXT_NOISE_PATTERNS = {
    "page_number_artifact": re.compile(r"(?m)^\s*[-–]\s*\d{2,3}\s*[-–]\s*$"),
    "known_ocr_token": re.compile(r"\bsqmbilan\b|\bl2\b|^\s*tl\s*$|rEIItrtr", re.IGNORECASE | re.MULTILINE),
    "malformed_ayat_marker": re.compile(r"\(\s*(?:[2-9]1|[1-9][0-9]*[lI])\s"),
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{line_number}: {exc}") from exc
    return rows


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def article_from_evidence_id(value: str, chunks_by_id: dict[str, dict[str, Any]] | None = None) -> str | None:
    chunk = chunks_by_id.get(value) if chunks_by_id else None
    if chunk and chunk.get("article") is not None:
        return str(chunk["article"])
    match = re.match(r"^rag-v2:article:([^:]+):", value)
    return match.group(1) if match else None


def lookup_question(article: str, locator: dict[str, Any], variant: int) -> str:
    locator_type = locator.get("type")
    paragraph = locator.get("paragraph")
    letter = locator.get("letter")
    if locator_type == "ayat" and paragraph is not None:
        templates = (
            "Apa pokok ketentuan Pasal {article} ayat ({paragraph}) dalam snapshot KUHP?",
            "Pasal {article} ayat ({paragraph}) mengatur hal apa menurut snapshot KUHP?",
            "Ringkas aturan Pasal {article} ayat ({paragraph}) yang tersedia di snapshot.",
            "Jelaskan inti ketentuan Pasal {article} ayat ({paragraph}) dari snapshot KUHP.",
        )
        return templates[variant % len(templates)].format(article=article, paragraph=paragraph)
    if locator_type == "letter" and letter:
        templates = (
            "Apa pokok ketentuan Pasal {article} huruf {letter} dalam snapshot KUHP?",
            "Pasal {article} huruf {letter} mengatur hal apa menurut snapshot KUHP?",
            "Ringkas aturan Pasal {article} huruf {letter} yang tersedia di snapshot.",
            "Jelaskan inti ketentuan Pasal {article} huruf {letter} dari snapshot KUHP.",
        )
        return templates[variant % len(templates)].format(article=article, letter=letter)
    templates = (
        "Apa pokok ketentuan Pasal {article} dalam snapshot KUHP?",
        "Pasal {article} mengatur hal apa menurut snapshot KUHP?",
        "Ringkas aturan Pasal {article} yang tersedia di snapshot KUHP.",
        "Jelaskan inti ketentuan Pasal {article} dari snapshot KUHP.",
    )
    return templates[variant % len(templates)].format(article=article)


def text_quality_flags(text: str) -> list[str]:
    return [name for name, pattern in TEXT_NOISE_PATTERNS.items() if pattern.search(text)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing draft output")
    args = parser.parse_args()
    if not args.overwrite and (args.output.exists() or args.manifest.exists()):
        raise SystemExit("Draft already exists; choose another path or pass --overwrite deliberately.")

    chunks_path = SNAPSHOT / "chunks.jsonl"
    chunks = read_jsonl(chunks_path)
    chunks_by_id = {row["chunk_id"]: row for row in chunks}
    sft_article_ids: set[str] = set()
    candidate_files = [CANDIDATE / name for name in ("train.jsonl", "valid.jsonl", "test.jsonl")]
    for path in candidate_files:
        for row in read_jsonl(path):
            for evidence_id in row.get("evidence_ids", []):
                article = article_from_evidence_id(evidence_id, chunks_by_id)
                if article:
                    sft_article_ids.add(article)

    eligible: dict[tuple[str, str, int | None, str | None], list[dict[str, Any]]] = defaultdict(list)
    excluded_chunks = []
    for chunk in chunks:
        if (
            chunk.get("record_type") != "statute_article"
            or chunk.get("retrieval_eligible") is not True
            or chunk.get("legal_status") != "in_force_as_of_snapshot"
        ):
            continue
        article = str(chunk.get("article", ""))
        if not article or article in sft_article_ids:
            continue
        flags = text_quality_flags(chunk.get("text", ""))
        if flags:
            excluded_chunks.append({"article": article, "chunk_id": chunk["chunk_id"], "flags": flags})
            continue
        locator = chunk.get("locator") or {}
        key = (article, str(locator.get("type", "article")), locator.get("paragraph"), locator.get("letter"))
        eligible[key].append(chunk)

    # Keep one case per unseen article to avoid inflating scores with correlated
    # questions about several ayat of the same article.
    selected: dict[str, tuple[tuple[str, str, int | None, str | None], list[dict[str, Any]]]] = {}
    for key, group in eligible.items():
        article = key[0]
        if len(group) > TOP_K:
            continue
        current = selected.get(article)
        if current is None:
            selected[article] = (key, group)
            continue
        old_key, _ = current
        # Prefer a precisely located ayat/letter question over a whole-article query.
        if key[1] in {"ayat", "letter"} and old_key[1] not in {"ayat", "letter"}:
            selected[article] = (key, group)

    cases: list[dict[str, Any]] = []
    for number, article in enumerate(sorted(selected, key=lambda x: (int(re.match(r"\d+", x).group()), x)), 1):
        locator_key, group = selected[article]
        locator = group[0].get("locator") or {}
        evidence_ids = sorted({row["chunk_id"] for row in group})
        cases.append({
            "id": f"draft-lookup-{number:03d}",
            "question": lookup_question(article, locator, number - 1),
            "expected_status": "supported",
            "gold_evidence_ids": evidence_ids,
            "category": "exact_article_lookup",
            "source_article_ids": [article],
            "review_criteria": [
                "Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.",
                "Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.",
                "Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.",
            ],
            "review_guidance": "Periksa bunyi pasal, ayat/locator, status berlaku, dan kecocokan gold evidence ID terhadap snapshot.",
            "review_status": "marked",
            "reviewed_by": None,
            "review_notes": "",
        })

    manual_cases = read_jsonl(MANUAL_CASES)
    for case in manual_cases:
        required = {"id", "question", "expected_status", "gold_evidence_ids", "category", "source_article_ids", "review_criteria", "review_guidance", "review_status", "reviewed_by", "review_notes"}
        missing = required - case.keys()
        if missing:
            raise SystemExit(f"Manual case {case.get('id', '<unknown>')} missing fields: {sorted(missing)}")
        evidence_articles: set[str] = set()
        for evidence_id in case["gold_evidence_ids"]:
            if evidence_id not in chunks_by_id:
                raise SystemExit(f"Manual case {case['id']} references unknown evidence: {evidence_id}")
            chunk = chunks_by_id[evidence_id]
            if case["expected_status"] in {"supported", "needs_facts"} and chunk.get("legal_status") != "in_force_as_of_snapshot":
                raise SystemExit(f"Manual case {case['id']} references evidence not in force in this snapshot: {evidence_id}")
            article = article_from_evidence_id(evidence_id, chunks_by_id)
            if article:
                evidence_articles.add(article)
        if case["expected_status"] in {"supported", "needs_facts"} and set(case["source_article_ids"]) != evidence_articles:
            raise SystemExit(f"Manual case {case['id']} source_article_ids do not match its gold evidence articles.")
        cases.append(case)

    case_ids = [case["id"] for case in cases]
    if len(case_ids) != len(set(case_ids)):
        raise SystemExit("Duplicate case IDs across generated and manual cases.")

    candidate_rows = sum(len(read_jsonl(path)) for path in candidate_files)
    article_overlap = sorted(
        article
        for case in cases
        for article in case["source_article_ids"]
        if article in sft_article_ids
    )
    if article_overlap:
        raise SystemExit(f"Internal leakage check failed; SFT article overlap: {article_overlap}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    serialized = "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in cases)
    serialized_bytes = serialized.encode("utf-8")
    snapshot_manifest = json.loads((SNAPSHOT / "manifest.json").read_text(encoding="utf-8"))
    candidate_manifest_path = CANDIDATE / "manifest.json"
    manifest = {
        "benchmark_id": "kuhp_rag_independent_v1",
        "status": "marked_archive",
        "created_on": date.today().isoformat(),
        "cases_file": args.output.name,
        "cases_sha256": hashlib.sha256(serialized_bytes).hexdigest(),
        "case_count": len(cases),
        "review_status_counts": {
            status: sum(case.get("review_status") == status for case in cases)
            for status in sorted({case.get("review_status", "") for case in cases})
        },
        "archive_status": "marked_non_blocking",
        "category_counts": {
            category: sum(case["category"] == category for case in cases)
            for category in sorted({case["category"] for case in cases})
        },
        "corpus_chunks_sha256": snapshot_manifest["output_sha256"]["chunks.jsonl"],
        "snapshot_date": snapshot_manifest["snapshot_date"],
        "sft_candidate_manifest_sha256": sha256_file(candidate_manifest_path),
        "sft_candidate_rows": candidate_rows,
        "sft_candidate_article_count": len(sft_article_ids),
        "positive_case_article_count": len({article for case in cases if case["expected_status"] in {"supported", "needs_facts"} for article in case["source_article_ids"]}),
        "positive_case_article_overlap_with_sft": len(article_overlap),
        "manual_case_file": MANUAL_CASES.name,
        "manual_case_file_sha256": sha256_file(MANUAL_CASES),
        "source_quality_screen": {
            "method": "Conservative text-pattern flags for obvious page-number/OCR artifacts in exact-lookup source chunks.",
            "excluded_chunks": excluded_chunks,
            "limitations": "Heuristic only; it does not verify the PDF image or prove the remaining source text is error-free. Excluded source chunks and the RAG corpus were not edited.",
        },
        "positive_case_scope": "Deterministic exact lookups for clean in-force statute chunks outside current SFT candidate articles, plus manually authored paraphrase, comparison, needs-facts, boundary, and abstention cases.",
        "limitations": [
            "This is a draft, not a frozen benchmark or a claim of complete evaluation coverage.",
            "Exact-lookup cases remain the largest category; report per-category metrics and do not rely on one overall score.",
            "Rows are marked in the source draft; a frozen benchmark requires either human approval or an explicit owner-delegated AI pre-review manifest. Manual reference points are not legal advice or certified answer keys.",
            "Benchmark source independence is article-level against the current SFT candidate, not a claim that question types are unseen.",
            "Re-check article overlap against the final approved SFT set before training; reserve these benchmark articles from training or revise the benchmark and hash.",
        ],
        "review_gate": "Source draft rows use the marked archive label. Freeze a separate copy only after recorded human approval or explicit owner-delegated AI pre-review.",
    }
    args.output.write_bytes(serialized_bytes)
    args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"cases": len(cases), "candidate_articles": len(sft_article_ids), "positive_article_overlap": len(article_overlap), "status": manifest["status"], "output": str(args.output), "manifest": str(args.manifest)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
