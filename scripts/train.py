"""Fine-tune Qwen on the final context-grounded SFT dataset using QLoRA."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FINAL_SFT = ROOT / "data" / "sft" / "final" / "v1"
FINAL_MANIFEST = FINAL_SFT / "manifest.json"
DEFAULT_MODEL = ROOT / ".models" / "Qwen3-4B"


def require_nonempty_jsonl(path: Path, label: str) -> None:
    if not path.is_file():
        raise SystemExit(
            f"{label} file not found: {path}. Final SFT data is intentionally empty; prepare and review it first."
        )
    with path.open("r", encoding="utf-8") as handle:
        if not any(line.strip() for line in handle):
            raise SystemExit(f"{label} file is empty. No model was loaded.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--train", type=Path, default=FINAL_SFT / "train.jsonl")
    parser.add_argument("--valid", type=Path, default=FINAL_SFT / "valid.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "checkpoints" / "kuhp-sft-final-v1")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--max-steps", type=int, default=-1, help="Use 2 for a quick end-to-end smoke run")
    parser.add_argument(
        "--preflight-only",
        action="store_true",
        help="Validate final data hashes, records, token limit, and pinned local model; do not load model weights or train.",
    )
    args = parser.parse_args()

    require_nonempty_jsonl(args.train, "Training")
    require_nonempty_jsonl(args.valid, "Validation")
    if not FINAL_MANIFEST.is_file():
        raise SystemExit(f"Final SFT manifest not found: {FINAL_MANIFEST}")
    final_manifest = json.loads(FINAL_MANIFEST.read_text(encoding="utf-8"))
    if final_manifest.get("status") != "ready_for_training" or final_manifest.get("training_ready") is not True:
        raise SystemExit("Final SFT manifest has not passed the data-readiness gate.")
    if final_manifest.get("approval_mode") != "owner_delegated_ai" or final_manifest.get("owner_accepted_ai_review") is not True:
        raise SystemExit("Final SFT manifest is missing the owner-delegated AI review record.")
    if args.max_length != final_manifest.get("token_budget", {}).get("trainer_max_length"):
        raise SystemExit("Trainer max_length differs from the validated final SFT dataset.")
    for split, path in (("train", args.train), ("valid", args.valid)):
        split_meta = final_manifest.get("files", {}).get(path.name, {})
        if split_meta.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest():
            raise SystemExit(f"{split} data hash differs from final manifest.")
        rows = []
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                raise SystemExit(f"Blank {split} JSONL line: {line_number}")
            row = json.loads(line)
            if not isinstance(row, dict):
                raise SystemExit(f"{split} JSONL line {line_number} is not an object.")
            if row.get("split") != split or row.get("review_status") != "ai_pre_review_pass":
                raise SystemExit(f"{split} JSONL line {line_number} has invalid split/review metadata.")
            if row.get("target_token_count", args.max_length + 1) > args.max_length:
                raise SystemExit(f"{split} JSONL line {line_number} exceeds max_length.")
            if [message.get("role") for message in row.get("messages", [])] != ["system", "user", "assistant"]:
                raise SystemExit(f"{split} JSONL line {line_number} has an invalid chat schema.")
            rows.append(row)
        if len(rows) != split_meta.get("record_count"):
            raise SystemExit(f"{split} row count differs from final manifest.")
    from kuhp_assistant.model import local_huggingface_revision
    model_revision, model_manifest_hash = local_huggingface_revision(args.model)
    expected_revision = final_manifest.get("tokenizer_and_template", {}).get("revision")
    if model_revision != expected_revision:
        raise SystemExit(
            f"Local model revision mismatch: expected {expected_revision}, found {model_revision}."
        )
    preflight = {
        "status": "PASS",
        "training_ready_data": True,
        "model_revision": model_revision,
        "model_snapshot_manifest_sha256": model_manifest_hash,
        "train_records": final_manifest["files"]["train.jsonl"]["record_count"],
        "valid_records": final_manifest["files"]["valid.jsonl"]["record_count"],
        "max_length": args.max_length,
        "training_started": False,
    }
    if args.preflight_only:
        print(json.dumps(preflight, ensure_ascii=False, indent=2))
        return

    import torch
    from datasets import load_dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTConfig, SFTTrainer

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU is required for the configured 4-bit QLoRA training")
    compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quantization = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    tokenizer = AutoTokenizer.from_pretrained(str(args.model), local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(str(args.model), quantization_config=quantization, device_map="auto", use_kernels=False, local_files_only=True)
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    lora = LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        target_modules=["q_proj", "v_proj"],
        bias="none",
        task_type="CAUSAL_LM",
    )
    dataset = load_dataset("json", data_files={"train": str(args.train), "validation": str(args.valid)})
    config = SFTConfig(
        output_dir=str(args.output),
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        max_length=args.max_length,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=8,
        gradient_checkpointing=True,
        learning_rate=1e-4,
        warmup_ratio=0.05,
        logging_steps=1,
        eval_strategy="epoch" if args.max_steps < 0 else "steps",
        eval_steps=1 if args.max_steps > 0 else None,
        save_strategy="epoch" if args.max_steps < 0 else "steps",
        save_steps=1 if args.max_steps > 0 else None,
        save_total_limit=2,
        load_best_model_at_end=args.max_steps < 0,
        metric_for_best_model="eval_loss" if args.max_steps < 0 else None,
        bf16=compute_dtype == torch.bfloat16,
        fp16=compute_dtype == torch.float16,
        assistant_only_loss=True,
        report_to="none",
        seed=42,
    )
    trainer = SFTTrainer(
        model=model,
        args=config,
        train_dataset=dataset["train"],
        eval_dataset=dataset["validation"],
        peft_config=lora,
        processing_class=tokenizer,
    )
    trainer.train()
    trainer.save_model(str(args.output))
    tokenizer.save_pretrained(str(args.output))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "training_log.json").write_text(
        json.dumps(trainer.state.log_history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.output / "run_config.json").write_text(
        json.dumps(vars(args), ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(f"Adapter saved to {args.output}")


if __name__ == "__main__":
    main()
