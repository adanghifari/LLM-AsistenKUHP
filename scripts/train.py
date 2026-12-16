"""Fine-tune Qwen on the reviewed final context-grounded SFT dataset using QLoRA.

The final Q&A dataset has not been prepared; preflight stops before model loading.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FINAL_SFT = ROOT / "data" / "sft" / "final" / "v1"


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
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--train", type=Path, default=FINAL_SFT / "train.jsonl")
    parser.add_argument("--valid", type=Path, default=FINAL_SFT / "valid.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "checkpoints" / "kuhp-sft-final-v1")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--max-steps", type=int, default=-1, help="Use 2 for a quick end-to-end smoke run")
    args = parser.parse_args()

    # Stop before importing or loading a model when final data is absent.
    require_nonempty_jsonl(args.train, "Training")
    require_nonempty_jsonl(args.valid, "Validation")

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
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, quantization_config=quantization, device_map="auto")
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
