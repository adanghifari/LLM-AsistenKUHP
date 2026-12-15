"""Extract article candidates from the selected KUHP chapters.

All output is marked needs_review. OCR text must never enter the active
answering corpus without a page-image and legal-version check.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PDF = ROOT / "data" / "raw" / "UU Nomor 1 Tahun 2023.pdf"
DEFAULT_OUTPUT = ROOT / "data" / "candidates" / "articles_2023.jsonl"
HEADING = re.compile(r"^\s*Pasal\s+(\d{2,3}|48[oO]|49[oO])\s*$", re.IGNORECASE)
# These two OCR headings were checked against the rendered PDF pages.
VISUAL_HEADING_CORRECTIONS = {(168, "48o"): 480, (171, "49o"): 490}


def extract(pdf: Path, first_page: int, last_page: int) -> list[dict]:
    reader = PdfReader(str(pdf))
    if first_page < 1 or last_page > len(reader.pages) or first_page > last_page:
        raise ValueError("Invalid PDF page range")
    records = []
    current = None
    for page_number in range(first_page, last_page + 1):
        page_text = reader.pages[page_number - 1].extract_text()
        for line in page_text.splitlines():
            heading = HEADING.match(line)
            if heading:
                raw_label = heading.group(1)
                number = VISUAL_HEADING_CORRECTIONS.get((page_number, raw_label.casefold()))
                if number is None and raw_label.isdigit():
                    number = int(raw_label)
                if number is None:
                    continue
                if 476 <= number <= 508:
                    if current:
                        records.append(current)
                    current = {
                        "id": f"UU-1-2023:{number}",
                        "article": str(number),
                        "law_id": "UU-1-2023",
                        "status": "needs_review",
                        "raw_ocr_lines": [],
                        "pdf_pages": [page_number],
                        "heading_correction": f"OCR read {raw_label}; visually checked PDF page {page_number}"
                        if raw_label != str(number) else None,
                    }
                    continue
            if current:
                if page_number not in current["pdf_pages"]:
                    current["pdf_pages"].append(page_number)
                current["raw_ocr_lines"].append(line)
    if current:
        records.append(current)
    for record in records:
        record["raw_ocr_text"] = "\n".join(record.pop("raw_ocr_lines")).strip()
        record["quality_flags"] = []
    for previous, following in zip(records, records[1:]):
        previous_number = int(previous["article"])
        following_number = int(following["article"])
        if following_number > previous_number + 1:
            missing = list(range(previous_number + 1, following_number))
            previous["quality_flags"].append(f"Next article heading missing in OCR: {missing}")
            following["quality_flags"].append(f"Previous article heading missing in OCR: {missing}")
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--first-page", type=int, default=166)
    parser.add_argument("--last-page", type=int, default=176)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    records = extract(args.pdf, args.first_page, args.last_page)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8"
    )
    numbers = [int(item["article"]) for item in records]
    missing = sorted(set(range(476, 509)) - set(numbers))
    duplicates = sorted({number for number in numbers if numbers.count(number) > 1})
    print(f"Candidates: {len(records)}; missing OCR headings: {missing}; duplicate headings: {duplicates}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
