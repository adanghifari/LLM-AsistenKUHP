"""Create a hash-verifiable, data-only bundle for the Colab SFT notebook."""

from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "colab" / "kuhp_colab_training_bundle.zip"
SIDECAR = ROOT / "colab" / "kuhp_colab_training_bundle.manifest.json"
MODEL_REVISION = "1cfa9a7208912126459214e8b04321603b3df60c"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_context() -> dict[str, object]:
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.strip()
        changed = subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.splitlines()
        return {
            "commit": commit,
            "working_tree_dirty": bool(changed),
            "changed_paths": [line[3:] for line in changed],
        }
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "working_tree_dirty": None, "changed_paths": []}


def bundle_paths() -> list[Path]:
    explicit = [
        "README.md",
        "requirements.lock",
        "requirements-colab.txt",
        "scripts/train.py",
        "scripts/resume_compatibility.json",
        "scripts/build_sft_behavior_v2.py",
        "scripts/validate_sft_behavior_v2.py",
        "scripts/build_behavior_eval_v2.py",
        "data/sft/final/v1/manifest.json",
        "data/sft/final/v1/train.jsonl",
        "data/sft/final/v1/valid.jsonl",
        "data/sft/final/v2/README.md",
        "data/sft/final/v2/manifest.json",
        "data/sft/final/v2/train.jsonl",
        "data/sft/final/v2/valid.jsonl",
        "audit/sft_behavior_v2/build_report.json",
        "audit/sft_behavior_v2/validation.json",
        "audit/sft_behavior_v2/excluded_over_budget.json",
        "data/rag/v2/README.md",
        "data/rag/v2/chunks.jsonl",
        "data/rag/v2/manifest.json",
        "data/eval/benchmark_v1_frozen.jsonl",
        "data/eval/benchmark_v1_frozen_manifest.json",
        "data/eval/benchmark_v1_manual_cases.jsonl",
        "data/eval/benchmark_v2_sft_holdout.jsonl",
        "data/eval/benchmark_v2_sft_holdout_manifest.json",
        "data/eval/benchmark_v2_behavior_holdout.jsonl",
        "data/eval/benchmark_v2_behavior_holdout_manifest.json",
    ]
    paths = [ROOT / name for name in explicit]
    paths.extend(
        path
        for path in sorted((ROOT / "src" / "kuhp_assistant").rglob("*.py"))
        if "__pycache__" not in path.parts
    )
    missing = [path.relative_to(ROOT).as_posix() for path in paths if not path.is_file()]
    if missing:
        raise SystemExit(f"Required Colab bundle files are missing: {missing}")
    return sorted(set(paths), key=lambda path: path.relative_to(ROOT).as_posix())


def main() -> None:
    files = bundle_paths()
    manifest = {
        "schema_version": 1,
        "bundle_id": "kuhp-sft-qwen3-4b-colab-v2-behavior",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": git_context(),
        "model": {"repo_id": "Qwen/Qwen3-4B", "revision": MODEL_REVISION},
        "training_data": {
            "final_manifest": "data/sft/final/v2/manifest.json",
            "train": "data/sft/final/v2/train.jsonl",
            "validation": "data/sft/final/v2/valid.jsonl",
            "heldout": "data/eval/benchmark_v2_sft_holdout.jsonl",
            "heldout_use": "evaluation only; not read by the training command",
        },
        "files": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in files
        ],
        "excluded": [
            "model weights and local Hugging Face cache",
            "local checkpoints and adapters, including the interrupted 3-step run",
            "environment secrets, .env files, virtual environments, and .git",
            "browser/app databases, user conversations, and uploads",
        ],
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("COLAB_BUNDLE.json", manifest_bytes)
    SIDECAR.write_bytes(manifest_bytes)
    print(
        json.dumps(
            {
                "bundle": OUTPUT.relative_to(ROOT).as_posix(),
                "size_bytes": OUTPUT.stat().st_size,
                "sha256": sha256_file(OUTPUT),
                "manifest": SIDECAR.relative_to(ROOT).as_posix(),
                "included_files": len(files),
                "source_commit": manifest["source"]["commit"],
                "working_tree_dirty": manifest["source"]["working_tree_dirty"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
