"""Fine-tune Qwen on the final context-grounded SFT dataset using QLoRA."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FINAL_SFT = ROOT / "data" / "sft" / "final" / "v2"
DEFAULT_MANIFEST = FINAL_SFT / "manifest.json"
DEFAULT_MODEL = ROOT / ".models" / "Qwen3-4B"
TRAIN_BATCH_SIZE = 1
EVAL_BATCH_SIZE = 1
GRADIENT_ACCUMULATION_STEPS = 8
LEARNING_RATE = 1e-4
WARMUP_RATIO = 0.05
SEED = 42
LORA_RANK = 8
LORA_ALPHA = 16
LORA_DROPOUT = 0.05
LORA_TARGET_MODULES = ["q_proj", "v_proj"]
PACKAGE_NAMES = ["torch", "transformers", "datasets", "trl", "peft", "accelerate", "bitsandbytes"]
BF16_MIN_COMPUTE_CAPABILITY = (8, 0)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def approved_resume_provenance_migrations(active_script_sha256: str) -> dict[tuple[str, str], dict[str, str]]:
    migration_path = ROOT / "scripts" / "resume_compatibility.json"
    if not migration_path.is_file():
        return {}
    try:
        payload = json.loads(migration_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit("Cannot read scripts/resume_compatibility.json safely.") from exc
    migrations = payload.get("migrations") if isinstance(payload, dict) else None
    if not isinstance(migrations, list):
        raise SystemExit("scripts/resume_compatibility.json has no migrations list.")
    approved = {}
    for migration in migrations:
        if not isinstance(migration, dict) or migration.get("to_train_script_sha256") != active_script_sha256:
            continue
        previous_script = migration.get("from_train_script_sha256")
        previous_bundle = migration.get("from_bundle_manifest_sha256")
        if isinstance(previous_script, str) and isinstance(previous_bundle, str):
            approved[(previous_script, previous_bundle)] = migration
    return approved


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temp_path.replace(path)


def recorded_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def safe_error_message(message: str) -> str:
    home = str(Path.home())
    if home:
        message = message.replace(home, "<user-home>")
        message = message.replace(home.replace("\\", "/"), "<user-home>")
    return message[:2000]


def installed_packages() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in PACKAGE_NAMES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def native_bf16_supported(compute_capability: tuple[int, int], reported_supported: bool) -> bool:
    """Require native Ampere-or-newer BF16 math support, not just BF16 tensors."""
    return tuple(compute_capability) >= BF16_MIN_COMPUTE_CAPABILITY and reported_supported


def git_context() -> dict[str, object]:
    bundle_commit = os.environ.get("KUHP_SOURCE_COMMIT")
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.splitlines()
        return {
            "commit": commit or bundle_commit,
            "commit_source": "git" if commit else "colab_bundle" if bundle_commit else None,
            "working_tree_dirty": bool(status),
            "changed_paths": [line[3:] for line in status],
        }
    except (OSError, subprocess.CalledProcessError):
        return {
            "commit": bundle_commit,
            "commit_source": "colab_bundle" if bundle_commit else None,
            "working_tree_dirty": None,
            "changed_paths": [],
        }


def cuda_memory_snapshot(torch: object) -> dict[str, object] | None:
    if not torch.cuda.is_available():  # type: ignore[attr-defined]
        return None
    device = torch.cuda.current_device()  # type: ignore[attr-defined]
    properties = torch.cuda.get_device_properties(device)  # type: ignore[attr-defined]
    free_bytes, total_bytes = torch.cuda.mem_get_info(device)  # type: ignore[attr-defined]
    return {
        "device_index": device,
        "device_name": properties.name,
        "compute_capability": f"{properties.major}.{properties.minor}",
        "total_bytes": int(total_bytes),
        "free_bytes": int(free_bytes),
        "allocated_bytes": int(torch.cuda.memory_allocated(device)),  # type: ignore[attr-defined]
        "reserved_bytes": int(torch.cuda.memory_reserved(device)),  # type: ignore[attr-defined]
        "peak_allocated_bytes": int(torch.cuda.max_memory_allocated(device)),  # type: ignore[attr-defined]
        "peak_reserved_bytes": int(torch.cuda.max_memory_reserved(device)),  # type: ignore[attr-defined]
        "measurement_scope": "PyTorch allocator; does not include all WDDM/driver allocations",
    }


def top_level_output_hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: sha256_file(path)
        for path in sorted(directory.iterdir())
        if path.is_file() and path.name not in {"run_config.json", "training_log.json"}
    }


def evaluation_losses(log_history: list[dict[str, object]]) -> dict[int, float]:
    """Validation loss per optimizer step. The history is part of every checkpoint, so it survives a resume."""
    return {
        int(entry["step"]): float(entry["eval_loss"])  # type: ignore[arg-type]
        for entry in log_history
        if "eval_loss" in entry and "step" in entry
    }


def evaluations_since_best(losses: dict[int, float]) -> int:
    """How many evaluations have passed since the lowest finite validation loss."""
    ordered = [losses[step] if math.isfinite(losses[step]) else math.inf for step in sorted(losses)]
    return len(ordered) - 1 - ordered.index(min(ordered)) if ordered else 0


def best_steps(losses: dict[int, float], keep: int) -> list[int]:
    finite = [step for step in losses if math.isfinite(losses[step])]
    return sorted(finite, key=lambda step: (losses[step], step))[:keep]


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
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--rag-chunks", type=Path, default=ROOT / "data/rag/v2/chunks.jsonl",
                        help="Read-only source chunks bound by the selected dataset manifest.")
    parser.add_argument("--output", type=Path, default=ROOT / "checkpoints" / "kuhp-sft-behavior-v2")
    parser.add_argument(
        "--audit-dir",
        type=Path,
        help="Audit folder; defaults to audit/sft_training_runs/<output-name>-<UTC timestamp>.",
    )
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--max-length", type=int, default=1024)
    parser.add_argument("--max-steps", type=int, default=-1, help="Use 2 for a quick end-to-end smoke run")
    parser.add_argument("--lora-rank", type=int, default=LORA_RANK, help="LoRA rank r (default 8; 16 for Option B)")
    parser.add_argument("--lora-alpha", type=int, default=LORA_ALPHA, help="LoRA alpha (default 16; 32 for Option B)")
    parser.add_argument(
        "--lora-target-modules",
        type=str,
        default=",".join(LORA_TARGET_MODULES),
        help="Comma-separated LoRA target modules (default q_proj,v_proj)",
    )
    parser.add_argument(
        "--save-steps",
        type=int,
        default=0,
        help="Save resumable checkpoints every N optimizer steps; 0 saves at each epoch for full runs.",
    )
    parser.add_argument(
        "--eval-steps",
        type=int,
        default=0,
        help="Evaluate every N optimizer steps; 0 evaluates at each epoch. Needs --save-steps.",
    )
    parser.add_argument(
        "--early-stopping-patience",
        type=int,
        default=0,
        help="Stop after this many evaluations in a row without a lower validation loss; 0 never stops early.",
    )
    parser.add_argument(
        "--keep-eval-adapters",
        type=int,
        default=0,
        help="Keep the N evaluated adapters with the lowest validation loss as eval_adapter_step_<step>.",
    )
    parser.add_argument(
        "--resume-from-checkpoint",
        type=Path,
        help="Resume an existing full run from a Trainer checkpoint inside --output.",
    )
    parser.add_argument(
        "--preflight-only",
        action="store_true",
        help="Validate final data hashes, records, token limit, and pinned local model; do not load model weights or train.",
    )
    args = parser.parse_args()

    if args.epochs <= 0:
        raise SystemExit("--epochs must be positive.")
    if args.lora_rank <= 0 or args.lora_alpha <= 0:
        raise SystemExit("--lora-rank and --lora-alpha must be positive.")
    lora_target_modules = [m.strip() for m in args.lora_target_modules.split(",") if m.strip()]
    if not lora_target_modules:
        raise SystemExit("--lora-target-modules must specify at least one target module.")
    if args.max_steps == 0 or args.max_steps < -1:
        raise SystemExit("--max-steps must be -1 (all epochs) or a positive step count.")
    if args.save_steps < 0:
        raise SystemExit("--save-steps must be zero (epoch saves) or a positive step count.")
    if args.max_steps > 0 and args.save_steps:
        raise SystemExit("--save-steps is for full runs; smoke runs do not save Trainer checkpoints.")
    if min(args.eval_steps, args.early_stopping_patience, args.keep_eval_adapters) < 0:
        raise SystemExit("--eval-steps, --early-stopping-patience, and --keep-eval-adapters cannot be negative.")
    if args.eval_steps and not args.save_steps:
        raise SystemExit("--eval-steps needs --save-steps so that an interrupted run can resume.")
    if (args.early_stopping_patience or args.keep_eval_adapters) and not args.eval_steps:
        raise SystemExit("--early-stopping-patience and --keep-eval-adapters need --eval-steps.")
    if args.resume_from_checkpoint and args.max_steps > 0:
        raise SystemExit("Smoke runs cannot resume from a Trainer checkpoint.")

    require_nonempty_jsonl(args.train, "Training")
    require_nonempty_jsonl(args.valid, "Validation")
    manifest_path = args.manifest.resolve()
    if not manifest_path.is_file():
        raise SystemExit(f"Final SFT manifest not found: {manifest_path}")
    final_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if final_manifest.get("status") != "ready_for_training" or final_manifest.get("training_ready") is not True:
        raise SystemExit("Final SFT manifest has not passed the data-readiness gate.")
    if final_manifest.get("approval_mode") != "owner_delegated_ai" or final_manifest.get("owner_accepted_ai_review") is not True:
        raise SystemExit("Final SFT manifest is missing the owner-delegated AI review record.")
    if args.max_length != final_manifest.get("token_budget", {}).get("trainer_max_length"):
        raise SystemExit("Trainer max_length differs from the validated final SFT dataset.")
    expected_system_prompt_sha256 = final_manifest.get("provenance", {}).get("system_prompt_sha256")
    system_prompt_hashes_by_task = final_manifest.get("provenance", {}).get("system_prompt_sha256_by_task")
    use_multi_prompt = isinstance(system_prompt_hashes_by_task, dict) and bool(system_prompt_hashes_by_task)
    loss_mask_mode = final_manifest.get("token_budget", {}).get("loss_mask_mode") or "assistant_only_loss"
    if loss_mask_mode not in {"assistant_only_loss", "final_assistant_completion_only"}:
        raise SystemExit(f"Unsupported loss_mask_mode in final manifest: {loss_mask_mode}")
    if not args.rag_chunks.is_file() or sha256_file(args.rag_chunks) != final_manifest.get("provenance", {}).get("rag_chunks_sha256"):
        raise SystemExit("RAG chunks hash differs from final SFT provenance.")
    if not use_multi_prompt and not isinstance(expected_system_prompt_sha256, str):
        raise SystemExit("Final SFT manifest has no system-prompt hash.")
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
            roles = [message.get("role") for message in row.get("messages", [])]
            if loss_mask_mode == "final_assistant_completion_only":
                valid_roles = (
                    len(roles) >= 3
                    and len(roles) % 2 == 1
                    and roles[0] == "system"
                    and all(role == "user" for role in roles[1::2])
                    and all(role == "assistant" for role in roles[2::2])
                )
            else:
                valid_roles = roles == ["system", "user", "assistant"]
            if not valid_roles:
                raise SystemExit(f"{split} JSONL line {line_number} has an invalid chat schema.")
            system_prompt = row["messages"][0].get("content")
            if use_multi_prompt:
                task_type = row.get("task_type")
                expected_hash = system_prompt_hashes_by_task.get(task_type)
                if not isinstance(expected_hash, str):
                    raise SystemExit(f"{split} JSONL line {line_number} has unknown task_type: {task_type}")
            else:
                expected_hash = expected_system_prompt_sha256
            if not isinstance(system_prompt, str) or hashlib.sha256(system_prompt.encode("utf-8")).hexdigest() != expected_hash:
                raise SystemExit(f"{split} JSONL line {line_number} system prompt differs from final manifest.")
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
        "final_manifest_sha256": sha256_file(manifest_path),
        "system_prompt_sha256": expected_system_prompt_sha256,
        "system_prompt_sha256_by_task": system_prompt_hashes_by_task if use_multi_prompt else None,
        "loss_mask_mode": loss_mask_mode,
        "train_records": final_manifest["files"]["train.jsonl"]["record_count"],
        "valid_records": final_manifest["files"]["valid.jsonl"]["record_count"],
        "max_length": args.max_length,
        "lora": {
            "r": args.lora_rank,
            "alpha": args.lora_alpha,
            "dropout": LORA_DROPOUT,
            "target_modules": lora_target_modules,
        },
        "training_started": False,
    }
    if args.preflight_only:
        print(json.dumps(preflight, ensure_ascii=False, indent=2))
        return

    os.environ.setdefault("HF_HOME", str(ROOT / ".hf-cache"))
    os.environ.setdefault("HF_DATASETS_CACHE", str(Path(os.environ["HF_HOME"]) / "datasets"))

    output_dir = args.output.resolve()
    run_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    default_audit_dir = ROOT / "audit" / "sft_training_runs" / f"{output_dir.name}-{run_stamp}"
    audit_dir = (args.audit_dir or default_audit_dir).resolve()
    if output_dir == audit_dir or output_dir.is_relative_to(audit_dir) or audit_dir.is_relative_to(output_dir):
        raise SystemExit("Training output and audit directories must be separate.")

    resume_checkpoint = args.resume_from_checkpoint.resolve() if args.resume_from_checkpoint else None
    if resume_checkpoint is not None:
        if not resume_checkpoint.is_dir() or not (resume_checkpoint / "trainer_state.json").is_file():
            raise SystemExit("--resume-from-checkpoint must point to a complete Trainer checkpoint.")
        try:
            resume_checkpoint.relative_to(output_dir)
        except ValueError as exc:
            raise SystemExit("Resume checkpoint must be inside --output.") from exc
        if not output_dir.is_dir() or not audit_dir.is_dir():
            raise SystemExit("Resuming requires the existing output and audit directories.")
        if (
            not (output_dir / "run_config.json").is_file()
            or not (audit_dir / "run_config.json").is_file()
            or not (audit_dir / "training_log.json").is_file()
        ):
            raise SystemExit("Resuming requires run_config.json and training_log.json in --audit-dir.")
    else:
        for path, label in ((output_dir, "Training output"), (audit_dir, "Audit")):
            if path.exists() and (not path.is_dir() or any(path.iterdir())):
                raise SystemExit(f"{label} directory is not empty: {recorded_path(path)}. Choose a new path.")
    output_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)

    output_log = output_dir / "training_log.json"
    audit_log = audit_dir / "training_log.json"
    log_paths = [output_log, audit_log]
    run_config_path = output_dir / "run_config.json"
    audit_config_path = audit_dir / "run_config.json"
    run_started_at = datetime.now(timezone.utc)
    run_started_clock = time.perf_counter()
    current_session = {
        "session_id": str(uuid.uuid4()),
        "started_at_utc": run_started_at.isoformat(),
        "status": "initializing",
        "resume_checkpoint": recorded_path(resume_checkpoint) if resume_checkpoint else None,
        "script_sha256": sha256_file(Path(__file__).resolve()),
        "git": git_context(),
        "packages": installed_packages(),
    }
    heldout_cases_path = ROOT / final_manifest["heldout_test"]["benchmark_path"]
    heldout_manifest_path = ROOT / final_manifest["heldout_test"]["benchmark_manifest_path"]
    rag_chunks_path = args.rag_chunks.resolve()
    if sha256_file(rag_chunks_path) != final_manifest.get("provenance", {}).get("rag_chunks_sha256"):
        raise SystemExit("Active RAG chunks hash differs from final SFT provenance.")
    run_config: dict[str, object] = {
        "schema_version": 1,
        "run_id": str(uuid.uuid4()),
        "run_kind": "smoke" if args.max_steps > 0 else "full",
        "status": "initializing",
        "training_started": False,
        "started_at_utc": run_started_at.isoformat(),
        "arguments": {
            "model": recorded_path(args.model),
            "train": recorded_path(args.train),
            "valid": recorded_path(args.valid),
            "manifest": recorded_path(manifest_path),
            "rag_chunks": recorded_path(rag_chunks_path),
            "output": recorded_path(output_dir),
            "audit_dir": recorded_path(audit_dir),
            "epochs": args.epochs,
            "max_length": args.max_length,
            "max_steps": args.max_steps,
            "save_steps": args.save_steps,
            "resume_from_checkpoint": recorded_path(resume_checkpoint) if resume_checkpoint else None,
        },
        "source": {
            "git": git_context(),
            "train_script_sha256": sha256_file(Path(__file__).resolve()),
            "requirements_lock_sha256": sha256_file(ROOT / "requirements.lock"),
            "colab_bundle_manifest_sha256": sha256_file(ROOT / "COLAB_BUNDLE.json")
            if (ROOT / "COLAB_BUNDLE.json").is_file()
            else None,
        },
        "data_and_model": {
            "dataset_id": final_manifest.get("dataset_id"),
            "dataset_version": final_manifest.get("version"),
            "final_manifest_sha256": sha256_file(manifest_path),
            "train_sha256": sha256_file(args.train),
            "valid_sha256": sha256_file(args.valid),
            "candidate_manifest_sha256": final_manifest.get("provenance", {}).get("candidate_manifest_sha256"),
            "candidate_validation_sha256": final_manifest.get("provenance", {}).get("candidate_validation_sha256"),
            "rag_chunks_sha256": sha256_file(rag_chunks_path),
            "heldout_cases_sha256": sha256_file(heldout_cases_path),
            "heldout_manifest_sha256": sha256_file(heldout_manifest_path),
            "model_revision": model_revision,
            "model_snapshot_manifest_sha256": model_manifest_hash,
            "training_template_sha256": final_manifest["tokenizer_and_template"]["training_template_sha256"],
            "system_prompt_sha256": final_manifest["provenance"].get("system_prompt_sha256"),
            "system_prompt_sha256_by_task": final_manifest["provenance"].get("system_prompt_sha256_by_task"),
            "loss_mask_mode": loss_mask_mode,
            "train_records": final_manifest["files"]["train.jsonl"]["record_count"],
            "valid_records": final_manifest["files"]["valid.jsonl"]["record_count"],
            "heldout_records": final_manifest["heldout_test"]["record_count"],
        },
        "software": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "packages": installed_packages(),
            "hf_home": recorded_path(Path(os.environ["HF_HOME"])) if os.environ.get("HF_HOME") else None,
            "hf_datasets_cache": recorded_path(Path(os.environ["HF_DATASETS_CACHE"]))
            if os.environ.get("HF_DATASETS_CACHE")
            else None,
        },
        "configuration": {
            "quantization": {
                "load_in_4bit": True,
                "bnb_4bit_quant_type": "nf4",
                "bnb_4bit_use_double_quant": True,
                "model_load_dtype": None,
            },
            "lora": {
                "r": args.lora_rank,
                "alpha": args.lora_alpha,
                "dropout": LORA_DROPOUT,
                "target_modules": lora_target_modules,
                "bias": "none",
                "task_type": "CAUSAL_LM",
            },
            "training": {
                "num_train_epochs": args.epochs,
                "max_steps": args.max_steps,
                "max_length": args.max_length,
                "checkpoint_save_steps": args.save_steps,
                "evaluation_every_steps": args.eval_steps,
                "early_stopping_patience": args.early_stopping_patience,
                "keep_eval_adapters": args.keep_eval_adapters,
                "per_device_train_batch_size": TRAIN_BATCH_SIZE,
                "per_device_eval_batch_size": EVAL_BATCH_SIZE,
                "gradient_accumulation_steps": GRADIENT_ACCUMULATION_STEPS,
                "gradient_checkpointing": True,
                "learning_rate": LEARNING_RATE,
                "warmup_ratio_target": WARMUP_RATIO,
                "warmup_steps": None,
                "logging_steps": 1,
                "seed": SEED,
                "loss_mask_mode": loss_mask_mode,
                "assistant_only_loss": loss_mask_mode == "assistant_only_loss",
                "completion_only_loss": loss_mask_mode == "final_assistant_completion_only",
                "report_to": "none",
            },
        },
        "hardware": {
            "cuda_available": None,
            "gpu_before_model_load": None,
            "gpu_name": None,
            "gpu_compute_capability": None,
            "model_dtype": None,
            "output_head_weight_dtype": None,
            "output_head_weight_dtype_after_kbit_prepare": None,
        },
        "trainer": {"global_step": None, "best_metric": None, "best_model_checkpoint": None, "metrics": None},
        "memory": {"peak_cuda_allocator": None, "after_run": None},
        "output_artifact_sha256": {},
        "failure": None,
        "sessions": [current_session],
    }

    if resume_checkpoint is not None:
        existing_config = json.loads(audit_config_path.read_text(encoding="utf-8"))
        output_existing_config = json.loads(run_config_path.read_text(encoding="utf-8"))
        if output_existing_config.get("run_id") != existing_config.get("run_id"):
            raise SystemExit("Cannot resume: output and audit run_config.json have different run IDs.")
        if output_existing_config.get("data_and_model") != existing_config.get("data_and_model"):
            raise SystemExit("Cannot resume: output and audit data/model provenance differ.")
        existing_training = existing_config.get("configuration", {}).get("training", {})
        existing_data = existing_config.get("data_and_model", {})
        expected_hashes = run_config["data_and_model"]
        for key in (
            "final_manifest_sha256",
            "train_sha256",
            "valid_sha256",
            "candidate_manifest_sha256",
            "candidate_validation_sha256",
            "rag_chunks_sha256",
            "heldout_cases_sha256",
            "heldout_manifest_sha256",
            "model_revision",
            "model_snapshot_manifest_sha256",
            "training_template_sha256",
        ):
            if existing_data.get(key) != expected_hashes.get(key):
                raise SystemExit(f"Cannot resume: {key} differs from the recorded run.")
        existing_source = existing_config.get("source", {})
        expected_source = run_config["source"]
        if existing_source.get("requirements_lock_sha256") != expected_source.get("requirements_lock_sha256"):
            raise SystemExit("Cannot resume: source provenance requirements_lock_sha256 differs from the recorded run.")
        prior_source_pair = (
            existing_source.get("train_script_sha256"),
            existing_source.get("colab_bundle_manifest_sha256"),
        )
        expected_source_pair = (
            expected_source.get("train_script_sha256"),
            expected_source.get("colab_bundle_manifest_sha256"),
        )
        source_migration = None
        if prior_source_pair != expected_source_pair:
            migration = approved_resume_provenance_migrations(expected_source_pair[0]).get(prior_source_pair)
            bundle_manifest_path = ROOT / "COLAB_BUNDLE.json"
            if migration is None:
                raise SystemExit("Cannot resume: source provenance script/bundle hashes differ from the recorded run.")
            if not bundle_manifest_path.is_file() or not expected_source_pair[1]:
                raise SystemExit("Cannot migrate resume provenance: the current Colab bundle manifest is unavailable.")
            current_bundle = json.loads(bundle_manifest_path.read_text(encoding="utf-8"))
            current_bundle_script_hash = next(
                (
                    item.get("sha256")
                    for item in current_bundle.get("files", [])
                    if item.get("path") == "scripts/train.py"
                ),
                None,
            )
            if current_bundle_script_hash != expected_source_pair[0]:
                raise SystemExit("Cannot migrate resume provenance: the current bundle does not match the active training script.")
            source_migration = {
                "migration_id": migration.get("migration_id"),
                "at_utc": run_started_at.isoformat(),
                "reason": migration.get("reason"),
                "from": {
                    "train_script_sha256": prior_source_pair[0],
                    "colab_bundle_manifest_sha256": prior_source_pair[1],
                },
                "to": {
                    "train_script_sha256": expected_source_pair[0],
                    "colab_bundle_manifest_sha256": expected_source_pair[1],
                },
            }
        expected_training = run_config["configuration"]["training"]
        for key in (
            "num_train_epochs",
            "max_length",
            "checkpoint_save_steps",
            "evaluation_every_steps",
            "early_stopping_patience",
            "keep_eval_adapters",
            "per_device_train_batch_size",
            "gradient_accumulation_steps",
            "learning_rate",
            "seed",
        ):
            if existing_training.get(key) != expected_training.get(key):
                raise SystemExit(f"Cannot resume: training setting {key} differs from the recorded run.")
        if existing_config.get("configuration", {}).get("lora") != run_config["configuration"]["lora"]:
            raise SystemExit("Cannot resume: LoRA configuration differs from the recorded run.")
        if existing_config.get("run_kind") != "full" or existing_config.get("status") == "completed":
            raise SystemExit("Only an incomplete full-training run can be resumed.")
        trainer_state = json.loads((resume_checkpoint / "trainer_state.json").read_text(encoding="utf-8"))
        resume_step = trainer_state.get("global_step")
        if not isinstance(resume_step, int) or resume_step <= 0:
            raise SystemExit("Resume checkpoint has no valid completed optimizer step.")
        existing_history = json.loads(audit_log.read_text(encoding="utf-8"))
        if not isinstance(existing_history, list):
            raise SystemExit("Existing training_log.json must contain a JSON list.")
        uncheckpointed_history = [
            entry
            for entry in existing_history
            if isinstance(entry, dict)
            and isinstance(entry.get("step"), int)
            and entry["step"] > resume_step
        ]
        existing_config.setdefault("sessions", [])
        if not existing_config["sessions"]:
            existing_config["sessions"].append(
                {
                    "session_id": existing_config.get("run_id"),
                    "started_at_utc": existing_config.get("started_at_utc"),
                    "status": existing_config.get("status"),
                    "elapsed_seconds": existing_config.get("elapsed_seconds"),
                }
            )
        existing_config["sessions"].append(current_session)
        existing_config.setdefault("resume_events", []).append(
            {
                "at_utc": run_started_at.isoformat(),
                "resume_step": resume_step,
                "checkpoint": recorded_path(resume_checkpoint),
                "superseded_log_entries_after_checkpoint": uncheckpointed_history,
                "source_migration": source_migration,
                "script_sha256": current_session["script_sha256"],
                "git": current_session["git"],
                "packages": current_session["packages"],
            }
        )
        if source_migration is not None:
            existing_config.setdefault("source_migrations", []).append(source_migration)
            existing_source["train_script_sha256"] = expected_source_pair[0]
            existing_source["colab_bundle_manifest_sha256"] = expected_source_pair[1]
        existing_config.setdefault("source", {}).setdefault("resume_script_sha256s", []).append(
            current_session["script_sha256"]
        )
        existing_config["arguments"]["resume_from_checkpoint"] = recorded_path(resume_checkpoint)
        existing_config["status"] = "resuming"
        existing_config["failure"] = None
        existing_config["finished_at_utc"] = None
        existing_config["resume_global_step"] = resume_step
        run_config = existing_config
        current_session["resume_global_step"] = resume_step
    else:
        existing_history = []

    def persist_run_config() -> None:
        write_json(run_config_path, run_config)
        write_json(audit_config_path, run_config)

    def persist_training_log(history: list[dict[str, object]]) -> None:
        for path in log_paths:
            write_json(path, history)

    persist_run_config()
    persist_training_log(existing_history)

    torch = None
    trainer = None
    try:
        import torch as torch_module
        from datasets import load_dataset
        from peft import LoraConfig, prepare_model_for_kbit_training
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TrainerCallback
        from trl import SFTConfig, SFTTrainer

        torch = torch_module
        run_config["software"] = {
            **run_config["software"],
            "torch_cuda_runtime": torch.version.cuda,
            "cuda_is_available": torch.cuda.is_available(),
        }
        run_config["hardware"].update(
            {
                "cuda_available": torch.cuda.is_available(),
                "gpu_before_model_load": cuda_memory_snapshot(torch),
            }
        )
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA GPU is required for the configured 4-bit QLoRA training")

        device = torch.cuda.current_device()
        torch.cuda.reset_peak_memory_stats(device)
        capability = tuple(torch.cuda.get_device_capability(device))
        bf16_reported_supported = bool(torch.cuda.is_bf16_supported())
        # Some PyTorch builds report BF16 tensor support on older GPUs even when
        # their CUDA math kernels cannot execute BF16 GEMMs. Require native
        # Ampere-or-newer hardware support before selecting BF16 for training.
        bf16_native_supported = native_bf16_supported(capability, bf16_reported_supported)
        compute_dtype = torch.bfloat16 if bf16_native_supported else torch.float16
        run_config["software"]["cuda_bf16_supported"] = bf16_reported_supported
        run_config["software"]["cuda_bf16_native_supported"] = bf16_native_supported
        run_config["hardware"].update(
            {
                "gpu_name": torch.cuda.get_device_name(device),
                "gpu_compute_capability": list(capability),
            }
        )
        run_config["configuration"]["quantization"]["compute_dtype"] = str(compute_dtype)
        run_config["configuration"]["quantization"]["model_load_dtype"] = str(compute_dtype)
        run_config["configuration"]["quantization"]["compute_dtype_selection"] = (
            "native_bf16_supported" if bf16_native_supported else "fp16_fallback"
        )
        run_config["configuration"]["training"]["bf16"] = compute_dtype == torch.bfloat16
        run_config["configuration"]["training"]["fp16"] = compute_dtype == torch.float16
        run_config["status"] = "loading_model"
        persist_run_config()

        quantization = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )
        tokenizer = AutoTokenizer.from_pretrained(str(args.model), local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(
            str(args.model),
            # Qwen3-4B's config declares BF16. Override it so unquantized
            # modules and the assistant-only loss head also use the GPU-safe dtype.
            dtype=compute_dtype,
            quantization_config=quantization,
            device_map="auto",
            use_kernels=False,
            local_files_only=True,
        )
        output_embeddings = model.get_output_embeddings()
        output_weight = getattr(output_embeddings, "weight", None)
        output_head_dtype = getattr(output_weight, "dtype", None)
        run_config["hardware"]["model_dtype"] = str(model.dtype)
        run_config["hardware"]["output_head_weight_dtype"] = (
            str(output_head_dtype) if output_head_dtype is not None else None
        )
        persist_run_config()
        if not bf16_native_supported and model.dtype == torch.bfloat16:
            raise RuntimeError(
                "The loaded model still reports BF16 on a GPU without native BF16 GEMM support. "
                "Check whether the model load dtype override was applied."
            )
        model.config.use_cache = False
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
        output_embeddings = model.get_output_embeddings()
        output_weight = getattr(output_embeddings, "weight", None)
        output_head_dtype = getattr(output_weight, "dtype", None)
        run_config["hardware"]["output_head_weight_dtype_after_kbit_prepare"] = (
            str(output_head_dtype) if output_head_dtype is not None else None
        )
        if not bf16_native_supported and output_head_dtype == torch.bfloat16:
            raise RuntimeError(
                "The model output head is still BF16 on a GPU without native BF16 GEMM support. "
                "Check the model load dtype before starting training."
            )
        persist_run_config()
        lora = LoraConfig(
            r=args.lora_rank,
            lora_alpha=args.lora_alpha,
            lora_dropout=LORA_DROPOUT,
            target_modules=lora_target_modules,
            bias="none",
            task_type="CAUSAL_LM",
        )
        dataset = load_dataset("json", data_files={"train": str(args.train), "validation": str(args.valid)})
        use_completion_only = loss_mask_mode == "final_assistant_completion_only"
        if use_completion_only:
            def _to_prompt_completion(example: dict[str, object]) -> dict[str, object]:
                msgs = example["messages"]  # type: ignore[index]
                return {
                    "prompt": msgs[:-1],
                    "completion": msgs[-1:],
                    "chat_template_kwargs": {"enable_thinking": False},
                }

            dataset = dataset.map(
                _to_prompt_completion,
                remove_columns=dataset["train"].column_names,
            )
        is_smoke = args.max_steps > 0
        gradient_accumulation_steps = 1 if is_smoke else GRADIENT_ACCUMULATION_STEPS
        updates_per_epoch = math.ceil(
            len(dataset["train"]) / (TRAIN_BATCH_SIZE * gradient_accumulation_steps)
        )
        estimated_total_steps = (
            args.max_steps if args.max_steps > 0 else math.ceil(updates_per_epoch * args.epochs)
        )
        # The installed TRL SFTConfig accepts warmup_steps, not warmup_ratio.
        # A capped smoke run uses zero warmup so it exercises real optimizer updates.
        warmup_steps = 0 if args.max_steps > 0 else math.ceil(estimated_total_steps * WARMUP_RATIO)
        run_config["configuration"]["training"].update(
            {
                "gradient_accumulation_steps": gradient_accumulation_steps,
                "estimated_updates_per_epoch": updates_per_epoch,
                "estimated_total_steps": estimated_total_steps,
                "warmup_steps": warmup_steps,
                "eval_dataset_used": args.max_steps < 0,
            }
        )
        save_strategy = "no" if is_smoke else "steps" if args.save_steps else "epoch"
        load_best_model_at_end = args.max_steps < 0 and args.save_steps == 0
        config = SFTConfig(
            output_dir=str(output_dir),
            num_train_epochs=args.epochs,
            max_steps=args.max_steps,
            max_length=args.max_length,
            per_device_train_batch_size=TRAIN_BATCH_SIZE,
            per_device_eval_batch_size=EVAL_BATCH_SIZE,
            gradient_accumulation_steps=gradient_accumulation_steps,
            gradient_checkpointing=True,
            learning_rate=LEARNING_RATE,
            warmup_steps=warmup_steps,
            logging_steps=1,
            eval_strategy="no" if is_smoke else "steps" if args.eval_steps else "epoch",
            eval_steps=args.eval_steps or None,
            save_strategy=save_strategy,
            save_steps=args.save_steps if args.save_steps else None,
            save_total_limit=3 if args.save_steps else 2,
            load_best_model_at_end=load_best_model_at_end,
            metric_for_best_model="eval_loss" if load_best_model_at_end else None,
            bf16=compute_dtype == torch.bfloat16,
            fp16=compute_dtype == torch.float16,
            assistant_only_loss=not use_completion_only,
            completion_only_loss=True if use_completion_only else None,
            report_to="none",
            seed=SEED,
        )
        run_config["configuration"]["training"].update(
            {
                "eval_strategy": str(config.eval_strategy),
                "eval_steps": config.eval_steps,
                "save_strategy": str(config.save_strategy),
                "save_steps": config.save_steps,
                "optim": str(config.optim),
                "lr_scheduler_type": str(config.lr_scheduler_type),
            }
        )
        run_config["status"] = "trainer_ready"
        persist_run_config()

        class PersistLogCallback(TrainerCallback):
            def on_log(self, callback_args, state, control, logs=None, **kwargs):
                persist_training_log(list(state.log_history))
                run_config["trainer"]["global_step"] = state.global_step
                run_config["trainer"]["last_logged_metrics"] = logs or {}
                current_session["global_step"] = state.global_step
                current_session["last_logged_metrics"] = logs or {}
                persist_run_config()
                return control

            def on_save(self, callback_args, state, control, **kwargs):
                checkpoint = output_dir / f"checkpoint-{state.global_step}"
                if checkpoint.is_dir() and (checkpoint / "trainer_state.json").is_file():
                    run_config["trainer"]["last_checkpoint"] = recorded_path(checkpoint)
                    run_config["trainer"]["last_checkpoint_step"] = state.global_step
                    current_session["last_checkpoint_step"] = state.global_step
                    persist_run_config()
                return control

            def on_evaluate(self, callback_args, state, control, **kwargs):
                metrics = kwargs.get("metrics") or {}
                eval_loss = metrics.get("eval_loss")
                if args.save_steps and eval_loss is not None and math.isfinite(float(eval_loss)):
                    previous_best = run_config["trainer"].get("best_metric")
                    if previous_best is None or float(eval_loss) < float(previous_best):
                        model_for_save = kwargs.get("model")
                        if model_for_save is None and trainer is not None:
                            model_for_save = trainer.model
                        if model_for_save is None:
                            raise RuntimeError("Evaluation callback did not receive the active model.")
                        best_adapter_dir = output_dir / f"best_adapter_step_{state.global_step}"
                        best_adapter_dir.mkdir(parents=True, exist_ok=True)
                        model_for_save.save_pretrained(str(best_adapter_dir))
                        tokenizer.save_pretrained(str(best_adapter_dir))
                        run_config["trainer"].update(
                            {
                                "best_metric": float(eval_loss),
                                "best_global_step": state.global_step,
                                "best_adapter_directory": recorded_path(best_adapter_dir),
                            }
                        )
                        current_session["best_validation_loss"] = float(eval_loss)
                        current_session["best_global_step"] = state.global_step
                        persist_run_config()
                losses = evaluation_losses(state.log_history)
                if args.keep_eval_adapters:
                    keep_best_eval_adapters(losses, state.global_step, kwargs.get("model") or trainer.model)
                if args.early_stopping_patience and evaluations_since_best(losses) >= args.early_stopping_patience:
                    run_config["trainer"]["stopped_early_at_step"] = state.global_step
                    persist_run_config()
                    control.should_training_stop = True
                return control

        def keep_best_eval_adapters(losses, step, active_model) -> None:
            """Validation loss is only a filter; the dev suite picks one of the kept adapters."""
            wanted = best_steps(losses, args.keep_eval_adapters)
            if step in wanted:
                folder = output_dir / f"eval_adapter_step_{step}"
                active_model.save_pretrained(str(folder))
                tokenizer.save_pretrained(str(folder))
            for folder in output_dir.glob("eval_adapter_step_*"):
                if int(folder.name.rsplit("_", 1)[1]) not in wanted:
                    shutil.rmtree(folder)
            run_config["trainer"]["eval_adapters"] = [
                {"step": kept, "eval_loss": losses[kept], "directory": recorded_path(folder)}
                for kept in wanted
                if (folder := output_dir / f"eval_adapter_step_{kept}").is_dir()
            ]
            persist_run_config()

        trainer = SFTTrainer(
            model=model,
            args=config,
            train_dataset=dataset["train"],
            eval_dataset=None if is_smoke else dataset["validation"],
            peft_config=lora,
            processing_class=tokenizer,
        )
        trainer.add_callback(PersistLogCallback())
        run_config["status"] = "training"
        run_config["training_started"] = True
        current_session["status"] = "training"
        persist_run_config()
        train_result = trainer.train(
            resume_from_checkpoint=str(resume_checkpoint) if resume_checkpoint is not None else None
        )
        run_config["trainer"].update(
            {
                "global_step": trainer.state.global_step,
                "best_metric": (
                    run_config["trainer"].get("best_metric")
                    if args.save_steps
                    else trainer.state.best_metric
                ),
                "best_model_checkpoint": recorded_path(Path(trainer.state.best_model_checkpoint))
                if trainer.state.best_model_checkpoint
                else run_config["trainer"].get("best_model_checkpoint"),
                "metrics": train_result.metrics,
            }
        )
        trainer.save_model(str(output_dir))
        tokenizer.save_pretrained(str(output_dir))
        run_config["output_artifact_sha256"] = top_level_output_hashes(output_dir)
        best_adapter_directory = run_config["trainer"].get("best_adapter_directory")
        if best_adapter_directory:
            best_adapter_path = output_dir / str(best_adapter_directory)
            run_config["trainer"]["best_adapter_artifact_sha256"] = top_level_output_hashes(best_adapter_path)
        run_config["status"] = "completed"
        persist_run_config()
    except BaseException as exc:
        run_config["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed"
        run_config["failure"] = {"type": type(exc).__name__, "message": safe_error_message(str(exc))}
        current_session["status"] = run_config["status"]
        current_session["failure"] = run_config["failure"]
        raise
    finally:
        if trainer is not None:
            persist_training_log(list(trainer.state.log_history))
            run_config["trainer"]["global_step"] = trainer.state.global_step
            if not args.save_steps:
                run_config["trainer"]["best_metric"] = trainer.state.best_metric
        if torch is not None and torch.cuda.is_available():
            device = torch.cuda.current_device()
            try:
                torch.cuda.synchronize(device)
            except Exception:
                pass
            try:
                run_config["memory"]["peak_cuda_allocator"] = cuda_memory_snapshot(torch)
                run_config["memory"]["after_run"] = cuda_memory_snapshot(torch)
            except Exception as memory_error:
                run_config["memory"]["capture_error"] = type(memory_error).__name__
        run_config["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        session_elapsed = round(time.perf_counter() - run_started_clock, 3)
        current_session["elapsed_seconds"] = session_elapsed
        current_session["finished_at_utc"] = run_config["finished_at_utc"]
        if run_config["status"] == "training":
            run_config["status"] = "completed"
        if not current_session.get("status"):
            current_session["status"] = run_config["status"]
        run_config["elapsed_seconds"] = round(
            sum(float(session.get("elapsed_seconds") or 0.0) for session in run_config.get("sessions", [])),
            3,
        )
        persist_training_log(list(trainer.state.log_history) if trainer is not None else existing_history)
        persist_run_config()

    print(
        f"Training run {run_config['status']}; adapter output: {recorded_path(output_dir)}; "
        f"audit record: {recorded_path(audit_dir)}"
    )


if __name__ == "__main__":
    main()
