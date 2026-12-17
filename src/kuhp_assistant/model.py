"""Lazy Hugging Face generator for base/adapter comparison on one GPU."""

from __future__ import annotations

import hashlib
import json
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


class HFGenerator:
    def __init__(self, model_id: str = "Qwen/Qwen3-4B", adapter: str | Path | None = None, max_new_tokens: int = 320):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        self.torch = torch
        self.max_new_tokens = max_new_tokens
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        if torch.cuda.is_available():
            compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            quantization = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=compute_dtype,
            )
            # Avoid auto-fetching optional remote kernels (e.g. Liger/triton),
            # which are unavailable in this Windows environment. Standard HF ops
            # work with the installed bitsandbytes 4-bit path.
            base = AutoModelForCausalLM.from_pretrained(
                model_id,
                quantization_config=quantization,
                device_map="auto",
                use_kernels=False,
            )
        else:
            # CPU is useful for a functional check, but generation may be slow.
            base = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float32)
        self.has_adapter = bool(adapter)
        if adapter:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(base, str(adapter))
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

    def __call__(self, system: str, user: str, mode: str = "base") -> str:
        if mode not in {"base", "finetuned"}:
            raise ValueError(f"Unknown model mode: {mode}")
        if mode == "finetuned" and not self.has_adapter:
            raise ValueError("No fine-tuned adapter was loaded")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        options = {"tokenize": False, "add_generation_prompt": True}
        if "Qwen3" in str(getattr(self.model.config, "_name_or_path", "")) or "qwen3" in self.tokenizer.__class__.__name__.casefold():
            options["enable_thinking"] = False
        try:
            prompt = self.tokenizer.apply_chat_template(messages, **options)
        except TypeError:
            options.pop("enable_thinking", None)
            prompt = self.tokenizer.apply_chat_template(messages, **options)
        inputs = self.tokenizer(prompt, return_tensors="pt")
        device = next(self.model.parameters()).device
        inputs = {key: value.to(device) for key, value in inputs.items()}
        adapter_context = self.model.disable_adapter() if mode == "base" and self.has_adapter else nullcontext()
        with self.torch.inference_mode(), adapter_context:
            output = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        new_tokens = output[0][inputs["input_ids"].shape[-1]:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
