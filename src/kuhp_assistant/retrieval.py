"""Small local retrieval index for the selected-article pilot.

This deliberately uses simple lexical cues. Semantic retrieval can be added
after an independently labelled retrieval benchmark exists.
"""

from __future__ import annotations

import re
import os
from pathlib import Path

from .corpus import Article


STOPWORDS = {
    "apa", "apakah", "yang", "dan", "atau", "di", "ke", "dari", "dalam", "dengan", "saya",
    "orang", "barang", "pasal", "kuhp", "ini", "itu", "bisa", "dapat", "untuk", "pada",
    "menurut", "kalau", "jika", "tentang", "ada", "tidak", "berapa", "tahun", "hukum",
}

CUES = {
    "476": ("pencurian", "pencuri", "mencuri", "dicuri", "curi", "mengambil", "diambil", "ambil"),
    "486": ("penggelapan", "menggelapkan", "digelapkan", "gelap", "titip", "dititipkan", "pinjam", "kas", "kekuasaan", "dikuasai"),
    "492": ("penipuan", "menipu", "ditipu", "tipu", "bohong", "palsu", "muslihat"),
}


def specialized_cue(article_number: str, words: set[str]) -> float:
    if article_number == "478" and "ringan" in words and words & {"pencurian", "pencuri", "mencuri", "dicuri"}:
        return 2.0
    if article_number == "487" and "ringan" in words and words & {"penggelapan", "menggelapkan", "digelapkan"}:
        return 2.0
    if article_number == "493" and words & {"penjual", "pembeli"} and words & {"penipuan", "menipu", "ditipu", "tipu"}:
        return 2.0
    if article_number == "494" and "ringan" in words and words & {"penipuan", "menipu", "ditipu", "tipu"}:
        return 2.0
    if article_number == "495" and ({"kerugian", "ekonomi"} <= words or {"pengakuan", "palsu"} <= words):
        return 2.0
    return 0.0


def tokens(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-zA-ZÀ-ÿ]+", text.casefold()) if len(word) > 2 and word not in STOPWORDS]


class SemanticIndex:
    """CPU embedding fallback; never called for an explicit unknown article."""

    def __init__(self, articles: list[Article], model_id: str | None = None):
        from sentence_transformers import SentenceTransformer

        local = Path(__file__).resolve().parents[2] / ".models" / "multilingual-e5-small"
        model_id = model_id or os.environ.get("KUHP_EMBED_MODEL") or (
            str(local) if (local / "model.safetensors").is_file() else "intfloat/multilingual-e5-small"
        )
        self.articles = articles
        self.model = SentenceTransformer(model_id, device="cpu")
        passages = [f"passage: {item.topic}. {item.law_id} Pasal {item.article}. {item.text}" for item in articles]
        self.vectors = self.model.encode(passages, normalize_embeddings=True)

    def scores(self, question: str) -> list[tuple[float, Article]]:
        vector = self.model.encode([f"query: {question}"], normalize_embeddings=True)[0]
        scores = self.vectors @ vector
        return sorted(zip(map(float, scores), self.articles), key=lambda item: -item[0])


class Retriever:
    def __init__(self, articles: list[Article], semantic_threshold: float | None = None):
        from rank_bm25 import BM25Okapi

        self.articles = articles
        self.documents = [tokens(f"{article.topic} {article.text}") for article in articles]
        self.bm25 = BM25Okapi(self.documents)
        self.semantic_threshold = semantic_threshold
        self.semantic = SemanticIndex(articles) if semantic_threshold is not None else None

    def search(self, question: str, limit: int = 3) -> list[Article]:
        explicit = re.findall(r"\bpasal\s+(\d{1,4})\b", question.casefold())
        if explicit:
            # An unknown explicit article must not be silently replaced by a
            # semantically similar article.
            return [article for article in self.articles if article.article in explicit][:limit]

        words = tokens(question)
        if not words:
            return []
        lexical_scores = self.bm25.get_scores(words)
        scores = []
        word_set = set(words)
        for article, lexical_raw in zip(self.articles, lexical_scores):
            lexical = max(0.0, float(lexical_raw))
            cue_score = sum(2.0 for cue in CUES.get(article.article, ()) if cue in word_set)
            cue_score += specialized_cue(article.article, word_set)
            # Lexical overlap alone is noisy for these short, highly similar
            # statute passages. Require a topic cue until semantic retrieval
            # has been calibrated on a separate development set.
            if cue_score:
                scores.append((lexical + cue_score, article))
        matches = [(score, article) for score, article in scores if score >= 1.5]
        matches.sort(key=lambda item: (-item[0], item[1].article))
        if not matches:
            if self.semantic is None or self.semantic_threshold is None:
                return []
            # With no topic cue, only propose a general article. Specific
            # variants require their distinct facts to be present in the query.
            ranked = [
                (score, article) for score, article in self.semantic.scores(question)
                if article.article in {"476", "486", "492"}
            ]
            return [ranked[0][1]] if ranked and ranked[0][0] >= self.semantic_threshold else []
        best = matches[0][0]
        return [article for score, article in matches if score >= max(1.5, best * 0.35)][:limit]
