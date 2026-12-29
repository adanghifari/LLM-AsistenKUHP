"""BM25 + local multilingual-E5 retrieval over verified snapshot chunks."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from .rag_snapshot import Evidence, SnapshotCorpus, index_dir, sha256_file


RRF_CONSTANT = 60.0
# Leaves room for the everyday wording within the reranker's 512 tokens.
RERANK_SOURCE_CHARS = 900
ARTICLE_REFERENCE_RE = re.compile(r"\bpasal\s+(\d{1,3}\s*[a-z]?)\b", re.IGNORECASE)
PARAGRAPH_REFERENCE_RE = re.compile(r"\bayat\s*\(?\s*(\d+)\s*\)?", re.IGNORECASE)
BROAD_ARTICLE_QUERY_RE = re.compile(
    r"\b(?:pasal[\s-]+pasal|pasal\s+(?:berapa|apa|mana)\s+(?:saja|aja)|daftar\s+pasal|apa\s+(?:saja|aja)\s+pasal)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SearchSettings:
    """Knobs of `search_many`. Tune them on data/eval/lay_dev_v1.jsonl only, never on the final suite."""

    pool_size: int = 40
    pool_per_article: int = 3
    results_per_article: int = 2
    lay_weight: float = 1.0
    companions_of_named_article: int = 2


@dataclass(frozen=True)
class SearchResult:
    evidence: tuple[Evidence, ...]
    # Reranker score (0-1) of the best chunk for the question; None when no reranker is installed.
    relevance: float | None = None


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.casefold())


def is_empty_explanation(item: Evidence) -> bool:
    """True for official explanations that only say "Cukup jelas": nothing to search or to cite."""
    if item.record_type != "statute_explanation":
        return False
    body = item.text.partition("\n")[2]
    return re.fullmatch(r"\W*cukup jelas\W*", body, flags=re.IGNORECASE) is not None


def named_articles(text: str) -> list[str]:
    """Article numbers written in the text, in order and without repeats."""
    return list(dict.fromkeys(re.sub(r"\s+", "", raw).upper() for raw in ARTICLE_REFERENCE_RE.findall(text)))


class HybridRetriever:
    def __init__(
        self,
        corpus: SnapshotCorpus,
        vector_dir: Path | None = None,
        top_k: int = 5,
        *,
        lay_index: Any = None,
        reranker: Any = None,
        settings: SearchSettings = SearchSettings(),
    ):
        self.lay_index = lay_index
        self.reranker = reranker
        self.settings = settings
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
        self.embedding_sha256 = manifest.get("model_weights_sha256")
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

    def search_many(
        self,
        queries: Sequence[str],
        *,
        question: str,
        limit: int | None = None,
    ) -> SearchResult:
        """Search several wordings of one question, then order the hits by fit with `question`.

        `search` stays as it was because the frozen benchmarks were measured with it. This method
        adds everyday wording per article, skips empty explanations, and reranks the pooled hits.
        """
        texts = list(dict.fromkeys(text.strip() for text in queries if text and text.strip()))
        if not texts:
            return SearchResult(())
        count = min(limit or self.top_k, len(self.evidence))
        named = self._named_chunks(texts, count)
        if not named and named_articles("\n".join(texts)):
            # The user asked for an article that is not in the snapshot; another one is no substitute.
            return SearchResult(())
        ranked, relevance = self._ranked_chunks(texts, question.strip() or texts[0])
        if named:
            companions = self.settings.companions_of_named_article
            named_keys = {item.article for item in named}
            extra = [item for item in ranked if item.article not in named_keys]
            return SearchResult(tuple([*named, *extra[:companions]][:count]), relevance)
        return SearchResult(tuple(ranked[:count]), relevance)

    def _named_chunks(self, texts: Sequence[str], count: int) -> list[Evidence]:
        """Chunks of articles the user named: wording of the article first, then real explanations."""
        joined = "\n".join(texts)
        articles = named_articles(joined)
        if not articles:
            return []
        paragraph_match = PARAGRAPH_REFERENCE_RE.search(joined) if len(articles) == 1 else None
        paragraph = int(paragraph_match.group(1)) if paragraph_match else None
        buckets = [
            sorted(
                (
                    item
                    for item in self.evidence
                    if item.article.upper() == article and not is_empty_explanation(item)
                ),
                key=lambda item: (
                    paragraph is not None and item.locator.get("paragraph") != paragraph,
                    item.record_type == "statute_explanation",
                ),
            )
            for article in articles
        ]
        interleaved = [
            bucket[depth]
            for depth in range(max(map(len, buckets), default=0))
            for bucket in buckets
            if depth < len(bucket)
        ]
        return interleaved[:count]

    def _ranked_chunks(self, texts: Sequence[str], question: str) -> tuple[list[Evidence], float | None]:
        fused = self._fused_scores(texts)
        pool: list[Evidence] = []
        per_article: dict[str, int] = {}
        for index in np.argsort(-fused, kind="stable"):
            if fused[int(index)] <= 0.0 or len(pool) >= self.settings.pool_size:
                break
            item = self.evidence[int(index)]
            key = item.article or item.id
            if per_article.get(key, 0) < self.settings.pool_per_article:
                per_article[key] = per_article.get(key, 0) + 1
                pool.append(item)

        relevance: float | None = None
        if self.reranker is not None and pool:
            scores = self.reranker.score(question, [self._rerank_text(item) for item in pool])
            relevance = max(scores)
            pool = [pool[i] for i in sorted(range(len(pool)), key=lambda i: -scores[i])]

        selected: list[Evidence] = []
        if BROAD_ARTICLE_QUERY_RE.search(question):
            # When the user asks which articles cover a topic/case, maximize distinct statute articles first
            # so Penjelasan chunks of one article do not crowd out core sibling articles from top-k.
            seen_articles: set[str] = set()
            seen_ids: set[str] = set()
            for prefer_statute in (True, False):
                for item in pool:
                    if item.id in seen_ids:
                        continue
                    if prefer_statute and item.record_type != "statute_article":
                        continue
                    key = item.article or item.id
                    if key in seen_articles:
                        continue
                    seen_articles.add(key)
                    seen_ids.add(item.id)
                    selected.append(item)
            for item in pool:
                if item.id not in seen_ids:
                    seen_ids.add(item.id)
                    selected.append(item)
            return selected, relevance

        per_article = {}
        for item in pool:
            key = item.article or item.id
            if per_article.get(key, 0) < self.settings.results_per_article:
                per_article[key] = per_article.get(key, 0) + 1
                selected.append(item)
        return selected, relevance

    def _rerank_text(self, item: Evidence) -> str:
        wording = getattr(self.lay_index, "wording", {}).get(item.article.upper())
        return f"{item.text[:RERANK_SOURCE_CHARS]}\nContoh: {wording}" if wording else item.text

    def _fused_scores(self, texts: Sequence[str]) -> np.ndarray:
        """Reciprocal-rank fusion of every query over word match, meaning, and everyday wording."""
        fused = np.zeros(len(self.evidence), dtype=np.float64)
        vectors = self.model.encode(
            [f"query: {text}" for text in texts],
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        ).astype(np.float32, copy=False)
        searchable = np.array([not is_empty_explanation(item) for item in self.evidence])
        for text, vector in zip(texts, vectors):
            lexical = np.asarray(self.bm25.get_scores(tokenize(text)), dtype=np.float32)
            lexical_order = [int(i) for i in np.argsort(-lexical, kind="stable") if lexical[int(i)] > 0.0 and searchable[int(i)]]
            semantic = np.asarray(self.vectors @ vector, dtype=np.float32)
            semantic_order = [int(i) for i in np.argsort(-semantic, kind="stable") if searchable[int(i)]]
            for order in (lexical_order, semantic_order):
                for rank, index in enumerate(order, 1):
                    fused[index] += 1.0 / (RRF_CONSTANT + rank)
            if self.lay_index is None:
                continue
            for articles in (self.lay_index.lexical_order(text), self.lay_index.semantic_order(vector)):
                article_rank = {article: rank for rank, article in enumerate(articles, 1)}
                for index, item in enumerate(self.evidence):
                    rank = article_rank.get(item.article.upper())
                    if rank is not None and searchable[index]:
                        fused[index] += self.settings.lay_weight / (RRF_CONSTANT + rank)
        return fused


def load_search_stack(corpus: SnapshotCorpus) -> HybridRetriever:
    """The search the app runs: hybrid index, everyday wording, and the reranker when installed."""
    from .lay_index import load_lay_index
    from .reranker import load_reranker

    retriever = HybridRetriever(corpus, index_dir())
    retriever.lay_index = load_lay_index(corpus.chunks_sha256, retriever.embedding_sha256)
    retriever.reranker = load_reranker()
    return retriever
