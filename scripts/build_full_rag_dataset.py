"""Build a provenance-first KUHP RAG extraction from the two local PDFs.

This script never silently promotes OCR-derived text to verified legal text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pymupdf

HEADING = re.compile(r"(?m)^[ \t]*['‘]?[ \t]*(?:Pasa[l1iI7T\]\|]|Pasai)[ \t]*([0-9OIlT ]{1,6})[ \t]*(?:\.[ \t]*){0,3}$")
ROMAN = re.compile(r"(?m)^\s*Pasal\s+(VII|VIII)\s*$")
ITEM = re.compile(r"(?m)^\s*(\d{1,2})\.\s+(?=[A-Z])")
NOISE = re.compile(
    r"^\s*(?:SK\s*No\b.*|[-–]\s*\d+\s*[-–]?|PRESIDEN|REPUBLIK INDONESIA|REPUBUK INDONESIA)\s*$",
    re.IGNORECASE,
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def page_role(law_id: str, page: int) -> str:
    if law_id == "UU-1-2023":
        return "batang_tubuh" if page <= 229 else "penjelasan"
    if page <= 51:
        return "batang_tubuh"
    if page <= 71:
        return "penjelasan"
    return "lampiran"


def extract_pages(source: dict, path: Path) -> list[dict]:
    actual_hash = sha256(path)
    if actual_hash != source["sha256"]:
        raise RuntimeError(f"Hash differs for {path}: {actual_hash}")
    doc = pymupdf.open(path)
    if len(doc) != source["pdf_pages"]:
        raise RuntimeError(f"Page count differs for {path}: {len(doc)}")
    rows = []
    for index, page in enumerate(doc):
        # PDF text-object order is demonstrably wrong on 2023 p.111 (331/332).
        raw = page.get_text("text", sort=True)
        number = index + 1
        rows.append({
            "law_id": source["id"], "pdf_page": number,
            "page_label": page.get_label(), "section": page_role(source["id"], number),
            "raw_text": raw, "text_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "chars": len(raw), "extraction_method": "PyMuPDF text layer, spatially sorted",
            "read_status": "extracted" if raw.strip() else "empty_needs_review",
            "source_sha256": actual_hash, "official_url": source["official_url"],
        })
    return rows


def clean_layout(text: str) -> str:
    # Only remove recognizable running headers/footers; do not alter legal words.
    return "\n".join(line for line in text.splitlines() if not NOISE.match(line)).strip()


def normalize_number(raw: str) -> int | None:
    number = raw.replace(" ", "").translate(str.maketrans({"O": "0", "I": "1", "l": "1", "T": "7"}))
    return int(number) if number.isdigit() else None


def extract_articles_2023(pages: list[dict]) -> tuple[list[dict], dict]:
    units: list[dict] = []
    current: dict | None = None
    heading_events = []
    ignored_candidates = []
    for page in pages:
        if page["pdf_page"] > 229:
            break
        raw = page["raw_text"]
        matches = []
        last_number = current["article"] if current else 0
        for candidate in HEADING.finditer(raw):
            number = normalize_number(candidate.group(1))
            if number is not None and last_number < number <= 624:
                matches.append(candidate)
                last_number = number
            else:
                ignored_candidates.append({"raw_heading": candidate.group(0).strip(), "article": number, "pdf_page": page["pdf_page"]})
        if current is not None:
            current["parts"].append(raw[:matches[0].start()] if matches else raw)
            current["pdf_pages"].append(page["pdf_page"])
        for index, match in enumerate(matches):
            if current is not None:
                current["raw_text"] = "\n".join(current.pop("parts"))
                current["text"] = clean_layout(current["raw_text"])
                current["pdf_pages"] = sorted(set(current["pdf_pages"]))
                units.append(current)
            number = normalize_number(match.group(1))
            heading_events.append({"raw_heading": match.group(0).strip(), "article": number, "pdf_page": page["pdf_page"]})
            current = {
                "unit_id": f"UU-1-2023:pasal-{number}" if number else None,
                "law_id": "UU-1-2023", "unit_type": "pasal", "article": number,
                "heading_raw": match.group(0).strip(), "pdf_pages": [page["pdf_page"]],
                "review_status": "needs_review", "source_sha256": page["source_sha256"],
                "official_url": page["official_url"], "parts": [],
            }
            end = matches[index + 1].start() if index + 1 < len(matches) else len(raw)
            current["parts"].append(raw[match.end():end])
    if current is not None:
        current["raw_text"] = "\n".join(current.pop("parts"))
        current["text"] = clean_layout(current["raw_text"])
        current["pdf_pages"] = sorted(set(current["pdf_pages"]))
        units.append(current)
    numbers = [item["article"] for item in units if item["article"] is not None]
    counts = Counter(numbers)
    audit = {
        "heading_events": heading_events,
        "ignored_heading_candidates": ignored_candidates,
        "article_units": len(units), "min_article": min(numbers, default=None),
        "max_article": max(numbers, default=None),
        "missing_in_1_to_624": [number for number in range(1, 625) if number not in counts],
        "duplicate_numbers": {str(number): count for number, count in counts.items() if count > 1},
        "out_of_sequence": [
            {"previous": numbers[i - 1], "current": numbers[i], "index": i}
            for i in range(1, len(numbers)) if numbers[i] <= numbers[i - 1]
        ],
        "empty_text_units": [item["unit_id"] for item in units if not item["text"].strip()],
    }
    return units, audit


def extract_2026_amendments(pages: list[dict]) -> tuple[list[dict], dict]:
    # Bound the KUHP amendment section by the literal Roman article headings.
    body = [page for page in pages if page["pdf_page"] <= 51]
    start = end = None
    for page in body:
        for match in ROMAN.finditer(page["raw_text"]):
            if match.group(1) == "VII" and start is None:
                start = (page["pdf_page"], match.start())
            if match.group(1) == "VIII" and end is None:
                end = (page["pdf_page"], match.start())
    if start is None or end is None:
        raise RuntimeError("Could not locate Pasal VII/VIII boundaries in UU 1/2026")
    relevant = []
    for page in body:
        number = page["pdf_page"]
        if not start[0] <= number <= end[0]:
            continue
        raw = page["raw_text"]
        if number == start[0]:
            raw = raw[start[1]:]
        if number == end[0]:
            raw = raw[:end[1]]
        relevant.append({**page, "raw_text": raw})
    units = []
    current = None
    headings = []
    for page in relevant:
        raw = page["raw_text"]
        # The PDF repeats item numbers as page continuation markers. A second
        # occurrence of the same (or an earlier) number is not a new item.
        matches = []
        last_number = current["item_number"] if current else 0
        for candidate in ITEM.finditer(raw):
            number = int(candidate.group(1))
            if number > last_number:
                matches.append(candidate)
                last_number = number
        if current is not None:
            current["parts"].append(raw[:matches[0].start()] if matches else raw)
            current["pdf_pages"].append(page["pdf_page"])
        for index, match in enumerate(matches):
            if current is not None:
                current["raw_text"] = "\n".join(current.pop("parts"))
                current["text"] = clean_layout(current["raw_text"])
                current["pdf_pages"] = sorted(set(current["pdf_pages"]))
                units.append(current)
            item_number = int(match.group(1))
            headings.append({"item": item_number, "pdf_page": page["pdf_page"]})
            current = {
                "unit_id": f"UU-1-2026:pasal-vii:item-{item_number}",
                "law_id": "UU-1-2026", "unit_type": "amendment_item",
                "item_number": item_number, "pdf_pages": [page["pdf_page"]],
                "review_status": "needs_review", "source_sha256": page["source_sha256"],
                "official_url": page["official_url"], "parts": [],
            }
            limit = matches[index + 1].start() if index + 1 < len(matches) else len(raw)
            current["parts"].append(raw[match.start():limit])
    if current is not None:
        current["raw_text"] = "\n".join(current.pop("parts"))
        current["text"] = clean_layout(current["raw_text"])
        current["pdf_pages"] = sorted(set(current["pdf_pages"]))
        units.append(current)
    numbers = [item["item_number"] for item in units]
    counts = Counter(numbers)
    audit = {
        "section_start": start[0], "section_end": end[0], "item_headings": headings,
        "item_units": len(units), "missing_in_sequence": [n for n in range(1, max(numbers, default=0) + 1) if n not in counts],
        "duplicate_items": {str(n): c for n, c in counts.items() if c > 1},
        "out_of_sequence": [
            {"previous": numbers[i - 1], "current": numbers[i], "index": i}
            for i in range(1, len(numbers)) if numbers[i] <= numbers[i - 1]
        ],
    }
    return units, audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pilot", type=Path, help="Optional visually checked pilot articles for comparison")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    sources = {item["id"]: item for item in manifest["sources"]}
    all_pages = {}
    for law_id, source in sources.items():
        pages = extract_pages(source, args.source_root / Path(source["local_path"]).name)
        all_pages[law_id] = pages
        write_jsonl(args.output / "data" / "pages" / f"{law_id}.jsonl", pages)
    articles, article_audit = extract_articles_2023(all_pages["UU-1-2023"])
    amendments, amendment_audit = extract_2026_amendments(all_pages["UU-1-2026"])
    write_jsonl(args.output / "data" / "candidates" / "kuhp_2023_articles.jsonl", articles)
    write_jsonl(args.output / "data" / "candidates" / "uu_2026_kuhp_amendment_items.jsonl", amendments)
    explanation_pages = [page for pages in all_pages.values() for page in pages if page["section"] == "penjelasan"]
    explanation_chunks = [{
        "unit_id": f"{page['law_id']}:penjelasan-page-{page['pdf_page']}",
        "law_id": page["law_id"], "unit_type": "penjelasan_page",
        "text": clean_layout(page["raw_text"]), "pdf_pages": [page["pdf_page"]],
        "review_status": "needs_review", "source_sha256": page["source_sha256"],
        "official_url": page["official_url"],
    } for page in explanation_pages]
    candidate_chunks = [
        {key: value for key, value in item.items() if key != "raw_text"}
        for item in articles + amendments
    ] + explanation_chunks
    write_jsonl(args.output / "data" / "rag" / "candidate_chunks.jsonl", candidate_chunks)
    pilot_comparison = []
    if args.pilot:
        from difflib import SequenceMatcher

        by_article = {str(item["article"]): item for item in articles}
        pilot_rows = [json.loads(line) for line in args.pilot.read_text(encoding="utf-8").splitlines() if line.strip()]
        write_jsonl(args.output / "data" / "rag" / "verified_pilot_chunks.jsonl", [{
            "unit_id": item["id"], "law_id": item["law_id"], "unit_type": "pasal",
            "article": item["article"], "text": item["text"],
            "pdf_pages": item["pdf_pages"], "review_status": "verified_pilot",
            "verification_scope": item["verification_scope"],
            "source_sha256": sources[item["law_id"]]["sha256"],
            "official_url": item["official_url"], "effective_from": item["effective_from"],
        } for item in pilot_rows])
        for pilot in pilot_rows:
            extracted = by_article.get(pilot["article"])
            similarity = SequenceMatcher(
                None,
                re.sub(r"\W+", "", pilot["text"].casefold()),
                re.sub(r"\W+", "", extracted["text"].casefold()) if extracted else "",
            ).ratio()
            pilot_comparison.append({
                "article": pilot["article"], "found": extracted is not None,
                "pilot_pages": pilot["pdf_pages"], "extracted_pages": extracted["pdf_pages"] if extracted else [],
                "normalized_similarity": round(similarity, 4),
                "note": "Similarity is diagnostic, not legal verification",
            })
    audit = {
        "source_snapshot_date": manifest["snapshot_date"],
        "page_coverage": {
            law_id: {"expected": sources[law_id]["pdf_pages"], "actual": len(pages),
                     "empty_or_unreadable": [page["pdf_page"] for page in pages if page["read_status"] != "extracted"]}
            for law_id, pages in all_pages.items()
        },
        "articles_2023": article_audit, "amendments_2026": amendment_audit,
        "pilot_comparison": pilot_comparison,
        "rag_candidate_chunks": len(candidate_chunks),
        "warning": "Candidate OCR text is not verified legal text; do not use it as an authoritative answer index.",
    }
    audit_path = args.output / "audit" / "extraction_report.json"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "pages": {law_id: len(pages) for law_id, pages in all_pages.items()},
        "articles": len(articles), "missing_article_numbers": len(article_audit["missing_in_1_to_624"]),
        "amendment_items": len(amendments), "missing_amendment_numbers": len(amendment_audit["missing_in_sequence"]),
        "output": str(args.output),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
