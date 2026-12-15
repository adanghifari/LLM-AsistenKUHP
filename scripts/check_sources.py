"""Audit the local legal source files and the small hand-checked corpus.

This is a mechanical check. It cannot replace reading the rendered PDF or
checking the current status of a law at its official source.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "source_manifest.json"
ARTICLES = ROOT / "data" / "curated" / "articles.jsonl"


def normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def audit() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    articles = load_jsonl(ARTICLES)
    report: dict = {"snapshot_date": manifest["snapshot_date"], "sources": [], "articles": [], "errors": []}
    readers: dict[str, PdfReader] = {}

    for source in manifest["sources"]:
        path = ROOT / source["local_path"]
        result = {"id": source["id"], "path": str(path), "exists": path.is_file()}
        if not path.is_file():
            report["errors"].append(f"Missing PDF: {path}")
            report["sources"].append(result)
            continue
        result["sha256"] = sha256(path)
        result["sha256_ok"] = result["sha256"] == source["sha256"]
        if not result["sha256_ok"]:
            report["errors"].append(f"SHA-256 mismatch: {source['id']}")
        reader = PdfReader(str(path))
        readers[source["id"]] = reader
        result["pdf_pages"] = len(reader.pages)
        result["page_count_ok"] = len(reader.pages) == source["pdf_pages"]
        if not result["page_count_ok"]:
            report["errors"].append(f"Page count mismatch: {source['id']}")
        report["sources"].append(result)

    seen: set[str] = set()
    for article in articles:
        article_id = article["id"]
        result = {"id": article_id, "status": article["status"], "pages": article["pdf_pages"]}
        if article_id in seen:
            report["errors"].append(f"Duplicate article ID: {article_id}")
        seen.add(article_id)
        if article["status"] != "verified":
            report["errors"].append(f"Unverified article in active corpus: {article_id}")
        reader = readers.get(article["law_id"])
        if reader is None:
            report["errors"].append(f"Unknown or missing source for {article_id}")
            report["articles"].append(result)
            continue
        pages = article["pdf_pages"]
        if any(page < 1 or page > len(reader.pages) for page in pages):
            report["errors"].append(f"Invalid PDF page for {article_id}")
            report["articles"].append(result)
            continue
        extracted = " ".join(reader.pages[page - 1].extract_text() for page in pages)
        # A short prefix gives a useful OCR sanity check while tolerating noise
        # elsewhere on a page. Full text was separately checked visually.
        prefix = normalized(article["text"][:80])
        result["text_prefix_found_in_pdf_layer"] = prefix in normalized(extracted)
        result["article_heading_found_in_pdf_layer"] = bool(
            re.search(rf"Pasal\s+{re.escape(article['article'])}\b", extracted, re.IGNORECASE)
        )
        if not result["article_heading_found_in_pdf_layer"]:
            report["errors"].append(f"Article heading not found: {article_id}")
        if not result["text_prefix_found_in_pdf_layer"]:
            report["errors"].append(f"Article prefix differs from OCR layer: {article_id}; inspect image")
        report["articles"].append(result)

    # The checked passage in UU 1/2026 moves directly from amendment item 44
    # (Pasal 473) to item 45 (Pasal 521). This only checks direct amendments
    # to the active pilot articles, not every effect of the 2026 law.
    amendment = readers.get("UU-1-2026")
    if amendment:
        section = " ".join(amendment.pages[page - 1].extract_text() for page in (32, 33, 34))
        direct_mentions = [
            article["article"] for article in articles
            if re.search(rf"Pasal\s+{re.escape(article['article'])}\b", section)
        ]
        report["direct_amendment_check"] = {
            "pages": [32, 33, 34],
            "pilot_articles_mentioned": direct_mentions,
            "section_has_473_and_521": bool(re.search(r"Pasal\s+473\b", section))
            and bool(re.search(r"Pasal\s+521\b", section)),
        }
        if direct_mentions:
            report["errors"].append(f"Pilot article appears in amendment section: {direct_mentions}")
        if not report["direct_amendment_check"]["section_has_473_and_521"]:
            report["errors"].append("Amendment boundary not found; inspect 2026 PDF images")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "corpus_audit.json")
    args = parser.parse_args()
    report = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Sources: {len(report['sources'])}; articles: {len(report['articles'])}; errors: {len(report['errors'])}")
    for error in report["errors"]:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"Report: {args.output}")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
