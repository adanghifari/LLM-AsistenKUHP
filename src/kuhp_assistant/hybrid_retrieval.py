"""BM25 + local multilingual-E5 retrieval over verified snapshot chunks."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from .rag_snapshot import Evidence, SnapshotCorpus, index_dir, sha256_file


TOPIC_ARTICLES = {
    "pencurian": ("476", "477", "478", "479"),
    "penggelapan": ("486", "487"),
    "penipuan": ("492", "493", "494", "495"),
}
TOPIC_PATTERNS = {
    "pencurian": re.compile(
        r"\b(?:pencurian|pencuri|mencuri|dicuri|curi|mengambil|diambil)\b", re.IGNORECASE
    ),
    "penggelapan": re.compile(
        r"\b(?:penggelapan|menggelapkan|digelapkan|titip|dititipkan|meminjam|menguasai|dikuasai)\b",
        re.IGNORECASE,
    ),
    "penipuan": re.compile(
        r"\b(?:penipuan|penipu|menipu|ditipu|tipu|muslihat|bohong|palsu)\b", re.IGNORECASE
    ),
}


def query_topics(question: str) -> tuple[str, ...]:
    return tuple(topic for topic, pattern in TOPIC_PATTERNS.items() if pattern.search(question))


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.casefold())


class HybridRetriever:
    def __init__(self, corpus: SnapshotCorpus, vector_dir: Path | None = None, top_k: int = 5):
        self.corpus = corpus
        self.evidence = corpus.evidence
        self.top_k = top_k
        self.vector_dir = (vector_dir or index_dir()).resolve()
        manifest_path = self.vector_dir / "manifest.json"
        vectors_path = self.vector_dir / "vectors.npy"
        if not manifest_path.is_file() or not vectors_path.is_file():
            raise FileNotFoundError(
                f"Indeks RAG belum tersedia di {self.vector_dir}. Jalankan scripts/build_rag_v2_index.py."
            )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("corpus_chunks_sha256") != corpus.chunks_sha256:
            raise ValueError("Indeks dibuat dari snapshot berbeda; jalankan ulang scripts/build_rag_v2_index.py")
        if manifest.get("chunk_count") != len(self.evidence):
            raise ValueError("Jumlah metadata indeks tidak cocok dengan snapshot")
        if sha256_file(vectors_path) != manifest.get("vectors_sha256"):
            raise ValueError("Hash vectors.npy tidak cocok dengan manifest indeks")
        self.vectors = np.load(vectors_path, mmap_mode="r")
        if self.vectors.ndim != 2 or self.vectors.shape[0] != len(self.evidence):
            raise ValueError("Dimensi vector index tidak cocok dengan jumlah chunk")

        default_model = Path(__file__).resolve().parents[2] / ".models" / "multilingual-e5-small"
        model_path = Path(os.environ.get("KUHP_EMBED_MODEL", default_model)).expanduser().resolve()
        if not model_path.is_dir():
            raise FileNotFoundError(f"Model embedding lokal tidak ditemukan: {model_path}")
        model_weights = model_path / "model.safetensors"
        if not model_weights.is_file() or sha256_file(model_weights) != manifest.get("model_weights_sha256"):
            raise ValueError("Bobot model embedding berbeda dari yang digunakan untuk membuat indeks")
        try:
            import torch

            device = os.environ.get("KUHP_EMBED_DEVICE", "cpu")
            if device == "auto":
                device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            device = "cpu"
        self.model = SentenceTransformer(str(model_path), device=device, local_files_only=True)
        self.model.max_seq_length = int(manifest.get("max_seq_length", 512))

        self.bm25 = BM25Okapi([tokenize(item.text) for item in self.evidence])

    def search(self, question: str, limit: int | None = None) -> list[Evidence]:
        question = question.strip()
        if not question:
            return []
        count = min(limit or self.top_k, len(self.evidence))

        article_matches = re.findall(r"\bpasal\s+(\d{1,3}\s*[a-z]?)\b", question, flags=re.IGNORECASE)
        if article_matches:
            article = re.sub(r"\s+", "", article_matches[-1]).upper()
            explicit = [item for item in self.evidence if item.article.upper() == article]
            paragraph_match = re.search(r"\bayat\s*\(?\s*(\d+)\s*\)?", question, flags=re.IGNORECASE)
            if paragraph_match:
                paragraph = int(paragraph_match.group(1))
                exact = [item for item in explicit if item.locator.get("paragraph") == paragraph]
                if exact:
                    return exact[:count]
            return explicit[:count]

        topics = query_topics(question)
        scoped_articles = {article for topic in topics for article in TOPIC_ARTICLES[topic]}
        candidates = [idx for idx, item in enumerate(self.evidence) if item.article in scoped_articles]
        if not candidates:
            return []
        lexical = np.asarray(self.bm25.get_scores(tokenize(question)), dtype=np.float32)
        query_vector = self.model.encode(
            [f"query: {question}"], normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
        )[0].astype(np.float32, copy=False)
        semantic = np.asarray(self.vectors @ query_vector, dtype=np.float32)
        lexical_order = np.argsort(-lexical)
        semantic_order = np.argsort(-semantic)
        rank_constant = 60.0
        fused = np.zeros(len(self.evidence), dtype=np.float64)
        for rank, idx in enumerate(lexical_order, 1):
            fused[idx] += 1.0 / (rank_constant + rank)
        for rank, idx in enumerate(semantic_order, 1):
            fused[idx] += 1.0 / (rank_constant + rank)
        order = sorted(candidates, key=lambda idx: -fused[idx])

        # For named topics, include the verified general offense article first.
        selected: list[Evidence] = []
        for topic in topics:
            primary = TOPIC_ARTICLES[topic][0]
            matches = [
                item for item in self.evidence
                if item.article == primary and item.record_type == "statute_article"
            ]
            if matches:
                selected.append(matches[0])

        # Keep adjacent ayat useful while avoiding a result list dominated by one article.
        per_article: dict[str, int] = {}
        for item in selected:
            per_article[item.article] = per_article.get(item.article, 0) + 1
        for idx in order:
            item = self.evidence[int(idx)]
            if item in selected:
                continue
            key = item.article or item.id
            if per_article.get(key, 0) >= 2:
                continue
            selected.append(item)
            per_article[key] = per_article.get(key, 0) + 1
            if len(selected) >= count:
                break
        return selected
