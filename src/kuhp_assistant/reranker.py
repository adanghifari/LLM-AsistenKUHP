"""Local cross-encoder that orders retrieved chunks by how well they fit the question.

This is a retrieval component. It never writes text and never decides an answer status.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Sequence

from .rag_snapshot import PROJECT_ROOT


DEFAULT_RERANK_MODEL = PROJECT_ROOT / ".models" / "bge-reranker-v2-m3"
MAX_PAIR_TOKENS = 512
# The 4-bit Qwen3-4B needs about 3.2 GB while answering and this model about 1.1 GB.
MIN_SHARED_GPU_BYTES = 5.5 * 1024**3


def rerank_model_path() -> Path:
    return Path(os.environ.get("KUHP_RERANK_MODEL", DEFAULT_RERANK_MODEL)).expanduser().resolve()


class CrossEncoderReranker:
    def __init__(self, model_path: Path, device: str | None = None):
        import torch
        from sentence_transformers import CrossEncoder

        device = device or os.environ.get("KUHP_RERANK_DEVICE", "auto")
        if device == "auto":
            roomy = torch.cuda.is_available() and torch.cuda.get_device_properties(0).total_memory >= MIN_SHARED_GPU_BYTES
            device = "cuda" if roomy else "cpu"
        self.model_id = model_path.name
        self.device = device
        options = {"dtype": torch.float16} if device.startswith("cuda") else {}
        self.model = CrossEncoder(
            str(model_path),
            max_length=MAX_PAIR_TOKENS,
            device=device,
            local_files_only=True,
            activation_fn=torch.nn.Sigmoid(),
            model_kwargs=options,
        )

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        if not passages:
            return []
        scores = self.model.predict(
            [(query, passage) for passage in passages],
            batch_size=16,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return [float(value) for value in scores]


def load_reranker() -> CrossEncoderReranker | None:
    """Return None when the weights are not installed; search then keeps the fused order."""
    path = rerank_model_path()
    if not (path / "model.safetensors").is_file():
        return None
    return CrossEncoderReranker(path)
