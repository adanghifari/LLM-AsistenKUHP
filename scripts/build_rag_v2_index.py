"""Build a local normalized E5 vector matrix for KUHP RAG snapshot v2."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path
import sys

import numpy as np
import sentence_transformers
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kuhp_assistant.rag_snapshot import index_dir, load_snapshot, sha256_file, snapshot_dir


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = ROOT / ".models" / "multilingual-e5-small"


def manifest_path(path: Path) -> str:
    resolved = path.expanduser().resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-dir", type=Path, default=snapshot_dir())
    parser.add_argument("--model-dir", type=Path, default=Path(os.environ.get("KUHP_EMBED_MODEL", DEFAULT_MODEL)))
    parser.add_argument("--index-dir", type=Path, default=index_dir())
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--max-seq-length", type=int, default=512)
    args = parser.parse_args()

    corpus = load_snapshot(args.corpus_dir)
    model_dir = args.model_dir.expanduser().resolve()
    if not (model_dir / "model.safetensors").is_file():
        raise FileNotFoundError(f"Model E5 lokal tidak lengkap di {model_dir}; unduh model sebelum build index")
    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    model = sentence_transformers.SentenceTransformer(
        str(model_dir), device=device, local_files_only=True
    )
    model.max_seq_length = args.max_seq_length
    passages = [f"passage: {item.text}" for item in corpus.evidence]
    vectors = model.encode(
        passages,
        batch_size=args.batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    ).astype(np.float32, copy=False)
    if vectors.ndim != 2 or vectors.shape[0] != len(corpus.evidence):
        raise RuntimeError(f"Dimensi embedding salah: {vectors.shape}")
    if not np.isfinite(vectors).all():
        raise RuntimeError("Embedding berisi nilai non-finite")

    args.index_dir = args.index_dir.expanduser().resolve()
    args.index_dir.mkdir(parents=True, exist_ok=True)
    model_hash = sha256_file(model_dir / "model.safetensors")
    temp_dir = Path(tempfile.mkdtemp(prefix=".rag-v2-index-", dir=args.index_dir.parent))
    try:
        temp_vectors = temp_dir / "vectors.npy"
        with temp_vectors.open("wb") as output:
            np.save(output, vectors, allow_pickle=False)
        manifest = {
            "status": "built",
            "snapshot_date": corpus.snapshot_date,
            "corpus_directory": manifest_path(corpus.directory),
            "corpus_chunks_sha256": corpus.chunks_sha256,
            "chunk_count": len(corpus.evidence),
            "vector_dimension": int(vectors.shape[1]),
            "vectors_sha256": sha256_file(temp_vectors),
            "embedding_model": "intfloat/multilingual-e5-small",
            "model_path": manifest_path(model_dir),
            "model_weights_sha256": model_hash,
            "max_seq_length": args.max_seq_length,
            "passage_prefix": "passage: ",
            "query_prefix": "query: ",
            "normalized": True,
            "device_used": device,
            "batch_size": args.batch_size,
            "sentence_transformers_version": sentence_transformers.__version__,
            "numpy_version": np.__version__,
        }
        (temp_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for filename in ("vectors.npy", "manifest.json"):
            os.replace(str(temp_dir / filename), str(args.index_dir / filename))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    print(json.dumps({
        "status": "BUILT",
        "snapshot_date": corpus.snapshot_date,
        "chunks": len(corpus.evidence),
        "dimension": int(vectors.shape[1]),
        "device": device,
        "index_dir": str(args.index_dir),
        "vectors_sha256": manifest["vectors_sha256"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
