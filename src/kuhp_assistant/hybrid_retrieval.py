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
            unique_articles: list[str] = []
            for raw_article in article_matches:
                normalized = re.sub(r"\s+", "", raw_article).upper()
                if normalized not in unique_articles:
                    unique_articles.append(normalized)
            if len(unique_articles) == 1:
                article = unique_articles[0]
                explicit = [item for item in self.evidence if item.article.upper() == article]
                paragraph_match = re.search(r"\bayat\s*\(?\s*(\d+)\s*\)?", question, flags=re.IGNORECASE)
                if paragraph_match:
                    paragraph = int(paragraph_match.group(1))
                    exact = [item for item in explicit if item.locator.get("paragraph") == paragraph]
                    if exact:
                        return exact[:count]
                return explicit[:count]

            # Multiple explicit articles (e.g. "beda Pasal 476 dan Pasal 477"): interleave chunks
            # across all mentioned articles so none are silently dropped.
            buckets = [
                [item for item in self.evidence if item.article.upper() == art]
                for art in unique_articles
            ]
            selected_explicit: list[Evidence] = []
            depth = 0
            while len(selected_explicit) < count:
                added_any = False
                for bucket in buckets:
                    if depth < len(bucket):
                        selected_explicit.append(bucket[depth])
                        added_any = True
                        if len(selected_explicit) >= count:
                            break
                if not added_any:
                    break
                depth += 1
            return selected_explicit

        # Search every verified snapshot chunk; the evidence gate classifies relevance later.
        candidates = range(len(self.evidence))
        lexical = np.asarray(self.bm25.get_scores(tokenize(question)), dtype=np.float32)
        query_vector = self.model.encode(
            [f"query: {question}"], normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
        )[0].astype(np.float32, copy=False)
        semantic = np.asarray(self.vectors @ query_vector, dtype=np.float32)
        lexical_order = np.argsort(-lexical)
        semantic_order = np.argsort(-semantic)
        rank_constant = 60.0
        fused = np.zeros(len(self.evidence), dtype=np.float64)
        lexical_rank = 0
        for idx in lexical_order:
            if lexical[int(idx)] <= 0.0:
                break
            lexical_rank += 1
            fused[int(idx)] += 1.0 / (rank_constant + lexical_rank)
        for rank, idx in enumerate(semantic_order, 1):
            fused[int(idx)] += 1.0 / (rank_constant + rank)
        order = sorted(candidates, key=lambda idx: -fused[idx])

        selected: list[Evidence] = []

        # Keep adjacent ayat useful while avoiding a result list dominated by one article.
        per_article: dict[str, int] = {}
        for idx in order:
            item = self.evidence[int(idx)]
            key = item.article or item.id
            if per_article.get(key, 0) >= 2:
                continue
            selected.append(item)
            per_article[key] = per_article.get(key, 0) + 1
            if len(selected) >= count:
                break
        return selected
