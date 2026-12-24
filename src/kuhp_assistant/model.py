"""Lazy Hugging Face generator for base/adapter comparison on one GPU."""

from __future__ import annotations

import hashlib
import json
import threading
import time
from contextlib import nullcontext
from pathlib import Path


def local_huggingface_revision(model_path: Path) -> tuple[str | None, str | None]:
    trees = model_path / ".cache" / "huggingface" / "trees"
    if not trees.is_dir():
        return None, None
    for manifest_path in sorted(trees.glob("*.json")):
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            files = manifest["files"]
            if not files or any(
                not (model_path / name).is_file()
                or (model_path / name).stat().st_size != details["size"]
                for name, details in files.items()
            ):
                continue
            tokenizer_entry = files.get("tokenizer.json", {})
            expected_hash = tokenizer_entry.get("lfs_sha256")
            if expected_hash:
                digest = hashlib.sha256((model_path / "tokenizer.json").read_bytes()).hexdigest()
                if digest != expected_hash:
                    continue
            manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
            return manifest_path.stem, manifest_hash
        except (KeyError, OSError, json.JSONDecodeError):
            continue
    return None, None


class GenerationCancelledError(RuntimeError):
    """Raised when active model generation is aborted by shutdown or cancellation."""


class GenerationTimeoutError(TimeoutError):
    """Raised when active model generation exceeds its turn deadline."""


def _safe_model_label(raw: str | Path) -> str:
    text = str(raw)
    path = Path(text)
    if path.is_absolute() or "\\" in text or path.exists():
        return path.name or "local-model"
    return text


def _build_stopping_criteria(
    cancel_event: threading.Event | None,
    deadline: float | None,
):
    if cancel_event is None and deadline is None:
        return None
    from transformers import StoppingCriteria, StoppingCriteriaList

    class _AbortStoppingCriteria(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs) -> bool:  # type: ignore[override]
            if deadline is not None and time.monotonic() >= deadline:
                return True
            if cancel_event is not None and cancel_event.is_set():
                return True
            return False

    return StoppingCriteriaList([_AbortStoppingCriteria()])


class HFGenerator:
    def __init__(
        self,
        model_id: str | Path = "Qwen/Qwen3-4B",
        adapter: str | Path | None = None,
        max_new_tokens: int = 320,
        local_files_only: bool = False,
        prefill_chunk_size: int | None = None,
    ):
        """`prefill_chunk_size` reads long prompts in pieces so that a 6 GB card also fits the reranker.

        It changes rounding, so greedy answers can differ slightly. The frozen benchmarks leave it off.
        """
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        self.torch = torch
        self.max_new_tokens = max_new_tokens
        self.prefill_chunk_size = prefill_chunk_size
        model_ref = str(model_id)
        self.model_revision = _safe_model_label(model_id)
        self.adapter_id = _safe_model_label(adapter) if adapter else None
        self.tokenizer = AutoTokenizer.from_pretrained(model_ref, local_files_only=local_files_only)
        try:
            if torch.cuda.is_available():
                compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
                quantization = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_use_double_quant=True,
                    bnb_4bit_compute_dtype=compute_dtype,
                )
                base = AutoModelForCausalLM.from_pretrained(
                    model_ref,
                    quantization_config=quantization,
                    device_map="auto",
                    local_files_only=local_files_only,
                    use_kernels=False,
                )
            else:
                # CPU is useful for a functional check, but generation may be slow.
                base = AutoModelForCausalLM.from_pretrained(
                    model_ref,
                    dtype=torch.float32,
                    local_files_only=local_files_only,
                    use_kernels=False,
                )
            self.has_adapter = bool(adapter)
            if adapter:
                from peft import PeftModel

                self.model = PeftModel.from_pretrained(
                    base, str(adapter), local_files_only=local_files_only
                )
            else:
                self.model = base
            self.model.eval()
            tokenizer_revision = getattr(self.tokenizer, "init_kwargs", {}).get("_commit_hash")
            self.model_revision = (
                getattr(self.model.config, "_commit_hash", None)
                or tokenizer_revision
            )
            self.model_revision_source = "Transformers runtime metadata" if self.model_revision else None
            self.model_snapshot_manifest_sha256 = None
            local_revision, local_manifest_hash = local_huggingface_revision(Path(model_id))
            if not self.model_revision and local_revision:
                self.model_revision = local_revision
                self.model_revision_source = "matched local Hugging Face snapshot file sizes and tokenizer SHA-256"
            self.model_snapshot_manifest_sha256 = local_manifest_hash
        except Exception:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            raise

    @property
    def max_context_tokens(self) -> int:
        candidates = [
            getattr(self.model.config, "max_position_embeddings", None),
            getattr(self.tokenizer, "model_max_length", None),
        ]
        valid = [int(c) for c in candidates if isinstance(c, int) and 0 < c < 1_000_000]
        return min(valid) if valid else 4096

    def memory_stats(self) -> dict[str, float | str]:
        if not self.torch.cuda.is_available():
            return {"device": "cpu"}
        return {
            "device": str(next(self.model.parameters()).device),
            "allocated_mb": round(self.torch.cuda.memory_allocated(0) / (1024**2), 2),
            "reserved_mb": round(self.torch.cuda.memory_reserved(0) / (1024**2), 2),
            "max_allocated_mb": round(self.torch.cuda.max_memory_allocated(0) / (1024**2), 2),
        }

    def format_messages(self, messages: list[dict[str, str]]) -> str:
        options = {"tokenize": False, "add_generation_prompt": True}
        if (
            "Qwen3" in str(getattr(self.model.config, "_name_or_path", ""))
            or "qwen3" in self.tokenizer.__class__.__name__.casefold()
        ):
            options["enable_thinking"] = False
        try:
            return self.tokenizer.apply_chat_template(messages, **options)
        except TypeError:
            options.pop("enable_thinking", None)
            return self.tokenizer.apply_chat_template(messages, **options)

    def count_chat_tokens(self, messages: list[dict[str, str]]) -> int:
        prompt = self.format_messages(messages)
        encoded = self.tokenizer(prompt, add_special_tokens=False)
        return len(encoded["input_ids"])

    def generate_messages(
        self,
        messages: list[dict[str, str]],
        mode: str = "base",
        *,
        cancel_event: threading.Event | None = None,
        deadline: float | None = None,
    ) -> str:
        if mode not in {"base", "finetuned"}:
            raise ValueError(f"Unknown model mode: {mode}")
        if mode == "finetuned" and not self.has_adapter:
            raise ValueError("No fine-tuned adapter was loaded")
        if deadline is not None and time.monotonic() >= deadline:
            raise GenerationTimeoutError("Pemrosesan model melebihi batas waktu.")
        if cancel_event is not None and cancel_event.is_set():
            raise GenerationCancelledError("Generasi model dibatalkan.")

        prompt = self.format_messages(messages)
        inputs = self.tokenizer(prompt, return_tensors="pt")
        device = next(self.model.parameters()).device
        inputs = {key: value.to(device) for key, value in inputs.items()}
        stopping_criteria = _build_stopping_criteria(cancel_event, deadline)
        adapter_context = (
            self.model.disable_adapter() if mode == "base" and self.has_adapter else nullcontext()
        )
        generate_kwargs: dict[str, object] = {
            **inputs,
            "max_new_tokens": self.max_new_tokens,
            "do_sample": False,
            "pad_token_id": self.tokenizer.eos_token_id,
        }
        if self.prefill_chunk_size is not None:
            generate_kwargs["prefill_chunk_size"] = self.prefill_chunk_size
        if stopping_criteria is not None:
            generate_kwargs["stopping_criteria"] = stopping_criteria

        try:
            with self.torch.inference_mode(), adapter_context:
                output = self.model.generate(**generate_kwargs)
        except self.torch.cuda.OutOfMemoryError:
            if self.torch.cuda.is_available():
                self.torch.cuda.empty_cache()
            raise

        if deadline is not None and time.monotonic() >= deadline:
            raise GenerationTimeoutError("Pemrosesan model melebihi batas waktu.")
        if cancel_event is not None and cancel_event.is_set():
            raise GenerationCancelledError("Generasi model dibatalkan.")

        new_tokens = output[0][inputs["input_ids"].shape[-1] :]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

    def __call__(self, system: str, user: str, mode: str = "base") -> str:
        return self.generate_messages(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            mode=mode,
        )
