"""Search the local KUHP RAG snapshot and print retrieved sources without an LLM."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kuhp_assistant.hybrid_retrieval import HybridRetriever  # noqa: E402
from kuhp_assistant.rag_snapshot import index_dir, load_snapshot  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--index-dir", type=Path, default=index_dir())
    args = parser.parse_args()
    corpus = load_snapshot()
    retriever = HybridRetriever(corpus, args.index_dir, top_k=args.top_k)
    hits = retriever.search(args.question, limit=args.top_k)
    print(json.dumps({
        "snapshot_date": corpus.snapshot_date,
        "query": args.question,
        "results": [
            {
                "chunk_id": item.id,
                "record_type": item.record_type,
                "citation": item.citation_label,
                "article": item.article,
                "locator": item.locator,
                "legal_status": item.legal_status,
                "pages": list(item.pdf_pages),
                "official_urls": list(item.official_urls),
                "text": item.text,
                "related_legal_effects": [
                    {
                        "decision_number": effect.decision_number,
                        "legal_effect": effect.legal_effect,
                        "text": effect.text,
                        "official_urls": list(effect.official_urls),
                    }
                    for effect in item.related_effects
                ],
            }
            for item in hits
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
