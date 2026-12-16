"""Read-only loader for the verified KUHP RAG snapshot v2."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SNAPSHOT_DIR = PROJECT_ROOT / "data" / "rag" / "v2"
DEFAULT_INDEX_DIR = DEFAULT_SNAPSHOT_DIR / "index"


def snapshot_dir() -> Path:
    return Path(os.environ.get("KUHP_RAG_DATASET_DIR", DEFAULT_SNAPSHOT_DIR)).expanduser().resolve()


def index_dir() -> Path:
    return Path(os.environ.get("KUHP_RAG_INDEX_DIR", DEFAULT_INDEX_DIR)).expanduser().resolve()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}: {error}") from error
    return rows


@dataclass(frozen=True)
class LegalEffect:
    id: str
    decision_number: str
    legal_effect: str
    text: str
    citation_label: str
    official_urls: tuple[str, ...]


@dataclass(frozen=True)
class Evidence:
    id: str
    record_type: str
    law_id: str
    article: str
    locator: dict[str, Any]
    text: str
    pdf_pages: tuple[int, ...]
    citation_label: str
    official_urls: tuple[str, ...]
    review_status: str
    legal_status: str
    related_effects: tuple[LegalEffect, ...] = ()

    @property
    def official_url(self) -> str:
        return self.official_urls[0] if self.official_urls else ""

    @property
    def locator_label(self) -> str:
        if self.record_type == "statute_explanation":
            label = "Penjelasan"
        elif self.record_type == "repeal_notice":
            label = "Catatan pencabutan"
        elif self.record_type == "constitutional_court_effect":
            label = "Efek putusan"
        else:
            label = "Pasal"
        paragraph = self.locator.get("paragraph")
        letter = self.locator.get("letter")
        if paragraph is not None:
            label += f" Ayat ({paragraph})"
        if letter:
            label += f" Huruf {letter}"
        return label

    def prompt_block(self) -> str:
        block = (
            f"ID bukti: {self.id}\n{self.citation_label}\n"
            f"Status hukum pada snapshot: {self.legal_status}\n{self.text}"
        )
        for effect in self.related_effects:
            block += (
                f"\n\nCatatan efek hukum ({effect.decision_number}, {effect.legal_effect}): "
                f"{effect.text}"
            )
        return block


@dataclass(frozen=True)
class SnapshotCorpus:
    directory: Path
    snapshot_date: str
    chunks_sha256: str
    evidence: tuple[Evidence, ...]
    effective_from: str = "2026-01-02"


def load_snapshot(directory: Path | None = None) -> SnapshotCorpus:
    directory = (directory or snapshot_dir()).resolve()
    manifest_path = directory / "manifest.json"
    chunks_path = directory / "chunks.jsonl"
    effects_path = directory / "legal_effects.jsonl"
    if not manifest_path.is_file() or not chunks_path.is_file() or not effects_path.is_file():
        raise FileNotFoundError(
            f"Korpus RAG v2 tidak ditemukan di {directory}. Set KUHP_RAG_DATASET_DIR ke folder data/rag/v2."
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "rag_ready_snapshot":
        raise ValueError("Manifest korpus tidak menyatakan status rag_ready_snapshot")
    chunks_hash = sha256_file(chunks_path)
    expected_hash = manifest.get("output_sha256", {}).get("chunks.jsonl")
    if not expected_hash or chunks_hash != expected_hash:
        raise ValueError("Hash chunks.jsonl tidak cocok dengan manifest snapshot; bangun ulang snapshot sumber")

    effects: dict[str, LegalEffect] = {}
    for row in read_jsonl(effects_path):
        effect_id = row.get("effect_id")
        if not effect_id or row.get("review_status") != "verified_source":
            raise ValueError("Catatan efek hukum memiliki ID/status verifikasi yang tidak valid")
        sources = row.get("official_sources") or []
        if not sources and row.get("citation_urls"):
            sources = row["citation_urls"]
        effects[effect_id] = LegalEffect(
            id=effect_id,
            decision_number=str(row.get("decision_number", "")),
            legal_effect=str(row.get("legal_effect", "")),
            text=str(row.get("text", "")),
            citation_label=str(row.get("citation_label", effect_id)),
            official_urls=tuple(sources),
        )

    rows = read_jsonl(chunks_path)
    expected_count = manifest.get("counts", {}).get("retrieval_chunks")
    if expected_count != len(rows):
        raise ValueError(f"Jumlah chunk {len(rows)} tidak cocok dengan manifest ({expected_count})")
    seen: set[str] = set()
    evidence: list[Evidence] = []
    for row in rows:
        chunk_id = row.get("chunk_id")
        citation = row.get("citation") or {}
        if not chunk_id or chunk_id in seen:
            raise ValueError(f"ID chunk kosong atau duplikat: {chunk_id}")
        seen.add(chunk_id)
        if row.get("retrieval_eligible") is not True or row.get("review_status") != "verified_source":
            raise ValueError(f"Chunk {chunk_id} tidak memenuhi status retrieval snapshot")
        if not isinstance(row.get("legal_status"), str) or not row["legal_status"].strip():
            raise ValueError(f"Chunk {chunk_id} tidak memiliki status hukum snapshot")
        if not str(row.get("text", "")).strip():
            raise ValueError(f"Teks chunk kosong: {chunk_id}")
        related = []
        for effect_id in row.get("related_legal_effect_ids") or []:
            if effect_id not in effects:
                raise ValueError(f"Chunk {chunk_id} menunjuk efek hukum yang tidak ditemukan: {effect_id}")
            related.append(effects[effect_id])
        urls = citation.get("official_urls") or row.get("official_sources") or row.get("citation_urls") or []
        article = row.get("article")
        if article is None:
            article = row.get("article_ref", "")
        evidence.append(Evidence(
            id=chunk_id,
            record_type=str(row.get("record_type", "statute_article")),
            law_id=str(row.get("law_id", citation.get("source_law_id", ""))),
            article=str(article),
            locator=row.get("locator") or {},
            text=str(row["text"]),
            pdf_pages=tuple(citation.get("pdf_pages") or row.get("source_pdf_pages") or []),
            citation_label=str(citation.get("label") or row.get("citation_label") or chunk_id),
            official_urls=tuple(urls),
            review_status=str(row.get("review_status", "")),
            legal_status=str(row.get("legal_status", "unknown")),
            related_effects=tuple(related),
        ))

    scope = manifest.get("scope") or {}
    effective_from = str(scope.get("effective_from") or "2026-01-02")

    return SnapshotCorpus(
        directory=directory,
        snapshot_date=str(manifest["snapshot_date"]),
        chunks_sha256=chunks_hash,
        evidence=tuple(evidence),
        effective_from=effective_from,
    )
