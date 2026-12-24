"""Check and index everyday wording for every KUHP article.

The wording only helps search find an article from a lay question. It is never shown as evidence and
never enters a prompt; the assistant still answers from the verified corpus text.

  python scripts/build_lay_index.py --check PART.jsonl --first 476 --last 528
  python scripts/build_lay_index.py --merge PART1.jsonl PART2.jsonl ...
  python scripts/build_lay_index.py --embed
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "scripts", ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from lay_eval_common import read_jsonl, sha256_file  # noqa: E402

CHUNKS_PATH = ROOT / "data" / "rag" / "v2" / "chunks.jsonl"
LAY_DIR = ROOT / "data" / "retrieval" / "lay_v1"
TERMS_PATH = LAY_DIR / "lay_terms.jsonl"


def corpus_articles() -> list[str]:
    """Article numbers in corpus order, without the constitutional-court and repeal notices."""
    ordered: list[str] = []
    for row in read_jsonl(CHUNKS_PATH):
        article = str(row.get("article") or "").upper()
        if row["record_type"] == "statute_article" and article and article not in ordered:
            ordered.append(article)
    return ordered


def check_rows(rows: list[dict[str, Any]], expected: list[str]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for row in rows:
        article = str(row.get("article") or "").upper()
        label = f"article {article or '?'}"
        if article in seen:
            errors.append(f"{label}: duplicate")
        seen.add(article)
        terms, situations = row.get("terms"), row.get("situations")
        if not isinstance(terms, list) or not 2 <= len(terms) <= 14 or not all(isinstance(t, str) and t.strip() for t in terms):
            errors.append(f"{label}: needs 2-14 terms")
            continue
        if not isinstance(situations, list) or not 1 <= len(situations) <= 6 or not all(isinstance(t, str) and t.strip() for t in situations):
            errors.append(f"{label}: needs 1-6 situations")
            continue
        for text in terms:
            if len(text) > 70:
                errors.append(f"{label}: term too long: {text[:50]!r}")
        for text in situations:
            if not 4 <= len(text.split()) <= 32:
                errors.append(f"{label}: situation should have 4-32 words: {text[:60]!r}")
        for text in [*terms, *situations]:
            if re.search(r"\bpasal\s*\d|\bayat\b", text, re.IGNORECASE):
                errors.append(f"{label}: do not mention article numbers: {text[:60]!r}")
    missing = [article for article in expected if article not in seen]
    unknown = sorted(seen - set(expected))
    if missing:
        errors.append(f"missing articles: {missing}")
    if unknown:
        errors.append(f"articles outside the expected range: {unknown}")
    return errors


def merge(paths: list[Path]) -> None:
    order = corpus_articles()
    rows = [row for path in paths for row in read_jsonl(path)]
    errors = check_rows(rows, order)
    if errors:
        raise SystemExit("\n".join(errors))
    by_article = {str(row["article"]).upper(): row for row in rows}
    LAY_DIR.mkdir(parents=True, exist_ok=True)
    clean = lambda items: list(dict.fromkeys(re.sub(r"\s+", " ", item).strip() for item in items))
    with TERMS_PATH.open("w", encoding="utf-8", newline="\n") as stream:
        for article in order:
            row = by_article[article]
            payload = {"article": article, "terms": clean(row["terms"]), "situations": clean(row["situations"])}
            stream.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps({"articles": len(order), "path": TERMS_PATH.relative_to(ROOT).as_posix()}))


def embed() -> None:
    import numpy as np
    from sentence_transformers import SentenceTransformer

    from kuhp_assistant.lay_index import lay_passages

    model_path = ROOT / ".models" / "multilingual-e5-small"
    rows = read_jsonl(TERMS_PATH)
    passages = lay_passages(rows)
    model = SentenceTransformer(str(model_path), device="cpu", local_files_only=True)
    model.max_seq_length = 512
    vectors = model.encode(
        [f"passage: {text}" for _, text in passages],
        batch_size=64,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    ).astype(np.float32)
    vectors_path = LAY_DIR / "vectors.npy"
    np.save(vectors_path, vectors)
    manifest = {
        "index_id": "kuhp-lay-terms-v1",
        "purpose": "Search aid only. Never shown as evidence and never placed in a prompt.",
        "authoring": "AI-written from the verified article text; not reviewed by a legal expert.",
        "article_count": len(rows),
        "passage_count": len(passages),
        "corpus_chunks_sha256": sha256_file(CHUNKS_PATH),
        "terms_sha256": sha256_file(TERMS_PATH),
        "vectors_sha256": sha256_file(vectors_path),
        "model_id": "intfloat/multilingual-e5-small",
        "model_weights_sha256": sha256_file(model_path / "model.safetensors"),
        "dimension": int(vectors.shape[1]),
    }
    (LAY_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", type=Path)
    action.add_argument("--merge", type=Path, nargs="+")
    action.add_argument("--embed", action="store_true")
    parser.add_argument("--first", help="First article of the checked range")
    parser.add_argument("--last", help="Last article of the checked range")
    args = parser.parse_args()
    if args.check:
        order = corpus_articles()
        start = order.index(args.first.upper()) if args.first else 0
        stop = order.index(args.last.upper()) + 1 if args.last else len(order)
        errors = check_rows(read_jsonl(args.check), order[start:stop])
        print("\n".join(errors) if errors else f"OK: {stop - start} articles")
        raise SystemExit(1 if errors else 0)
    if args.merge:
        merge(args.merge)
        return
    embed()


if __name__ == "__main__":
    main()
