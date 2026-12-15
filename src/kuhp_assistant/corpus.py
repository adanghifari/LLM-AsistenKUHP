from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARTICLES = ROOT / "data" / "curated" / "articles.jsonl"
DEFAULT_MANIFEST = ROOT / "data" / "source_manifest.json"


@dataclass(frozen=True)
class Article:
    id: str
    law_id: str
    article: str
    topic: str
    text: str
    pdf_pages: tuple[int, ...]
    effective_from: str
    official_url: str
    status: str

    @classmethod
    def from_dict(cls, data: dict) -> "Article":
        required = ("id", "law_id", "article", "topic", "text", "pdf_pages", "effective_from", "official_url", "status")
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(f"Missing article fields: {missing}")
        if data["status"] != "verified":
            raise ValueError(f"Article {data['id']} is not verified")
        if not data["id"].endswith(f":{data['article']}"):
            raise ValueError(f"Article ID and number differ: {data['id']}")
        if not data["text"].strip() or not data["pdf_pages"]:
            raise ValueError(f"Article text/page missing: {data['id']}")
        return cls(
            id=data["id"], law_id=data["law_id"], article=str(data["article"]),
            topic=data["topic"], text=data["text"], pdf_pages=tuple(data["pdf_pages"]),
            effective_from=data["effective_from"], official_url=data["official_url"], status=data["status"],
        )


def load_articles(path: Path = DEFAULT_ARTICLES) -> list[Article]:
    articles = []
    seen = set()
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            article = Article.from_dict(json.loads(line))
            if article.id in seen:
                raise ValueError(f"Duplicate article ID on line {line_number}: {article.id}")
            seen.add(article.id)
            articles.append(article)
    if not articles:
        raise ValueError("No verified articles in corpus")
    return articles


def snapshot_date(path: Path = DEFAULT_MANIFEST) -> str:
    return json.loads(path.read_text(encoding="utf-8"))["snapshot_date"]
