"""Everyday wording per article, used only to find candidate articles for a lay question.

The wording never becomes evidence and never enters a prompt. It maps "nilep barang titipan" to the
right article; the answer is still written from the verified corpus text of that article.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .rag_snapshot import PROJECT_ROOT, read_jsonl, sha256_file


DEFAULT_LAY_DIR = PROJECT_ROOT / "data" / "retrieval" / "lay_v1"


def lay_dir() -> Path:
    return Path(os.environ.get("KUHP_LAY_INDEX_DIR", DEFAULT_LAY_DIR)).expanduser().resolve()


def lay_passages(rows: Sequence[dict[str, Any]]) -> list[tuple[str, str]]:
    """One passage with the article's terms, then one passage per everyday situation."""
    passages: list[tuple[str, str]] = []
    for row in rows:
        article = str(row["article"]).upper()
        passages.append((article, ", ".join(row["terms"])))
        passages.extend((article, situation) for situation in row["situations"])
    return passages


class LayIndex:
    def __init__(self, directory: Path, corpus_chunks_sha256: str, model_weights_sha256: str | None):
        from rank_bm25 import BM25Okapi

        from .hybrid_retrieval import tokenize

        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        terms_path = directory / "lay_terms.jsonl"
        vectors_path = directory / "vectors.npy"
        if manifest.get("corpus_chunks_sha256") != corpus_chunks_sha256:
            raise ValueError("Indeks istilah awam dibuat dari snapshot berbeda; jalankan ulang scripts/build_lay_index.py")
        if sha256_file(terms_path) != manifest.get("terms_sha256"):
            raise ValueError("Hash lay_terms.jsonl tidak cocok dengan manifest indeks istilah awam")
        if sha256_file(vectors_path) != manifest.get("vectors_sha256"):
            raise ValueError("Hash vektor istilah awam tidak cocok dengan manifest")
        if manifest.get("model_weights_sha256") != model_weights_sha256:
            raise ValueError("Indeks istilah awam memakai bobot model embedding yang berbeda")
        rows = read_jsonl(terms_path)
        self.sha256 = str(manifest["terms_sha256"])
        self.articles = [str(row["article"]).upper() for row in rows]
        self.passages = lay_passages(rows)
        # One text per article for the reranker: legal wording alone fits a lay question poorly.
        self.wording = {
            str(row["article"]).upper(): ", ".join(row["terms"]) + ". " + " ".join(row["situations"]) for row in rows
        }
        self.vectors = np.load(vectors_path, mmap_mode="r")
        if self.vectors.shape[0] != len(self.passages):
            raise ValueError("Jumlah vektor istilah awam tidak cocok dengan jumlah teks")
        self._tokenize = tokenize
        self._bm25 = BM25Okapi([tokenize(" ".join([*row["terms"], *row["situations"]])) for row in rows])

    def lexical_order(self, query: str) -> list[str]:
        scores = np.asarray(self._bm25.get_scores(self._tokenize(query)), dtype=np.float32)
        return [self.articles[int(i)] for i in np.argsort(-scores, kind="stable") if scores[int(i)] > 0.0]

    def semantic_order(self, query_vector: np.ndarray) -> list[str]:
        """Articles ordered by their single best matching passage."""
        ordered: list[str] = []
        seen: set[str] = set()
        for index in np.argsort(-np.asarray(self.vectors @ query_vector), kind="stable"):
            article = self.passages[int(index)][0]
            if article not in seen:
                seen.add(article)
                ordered.append(article)
        return ordered


def load_lay_index(corpus_chunks_sha256: str, model_weights_sha256: str | None) -> LayIndex | None:
    """Return None only when the index was never built; a damaged or mismatched index is an error."""
    directory = lay_dir()
    if not (directory / "manifest.json").is_file():
        return None
    return LayIndex(directory, corpus_chunks_sha256, model_weights_sha256)
