"""Verify and import a completed Colab run into this repository."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import stat
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(data: bytes, label: str) -> dict[str, object]:
    try:
        value = json.loads(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Invalid JSON in handoff {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit(f"Expected a JSON object in handoff {label}.")
    return value


def safe_archive_name(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or ":" in name
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise SystemExit(f"Unsafe path in handoff archive: {name!r}")
    return path


def verify_local_pinned_model_snapshot(model_path: Path, expected_revision: str) -> dict[str, object]:
    """Verify a local HF snapshot when its cache-manifest serialization differs.

    Hugging Face cache manifests can differ across client/runtime versions even
    when they name the same immutable revision. This fallback does not accept a
    revision mismatch: it checks the cache manifest path, every listed file's
    size, all available LFS SHA-256 values, and every shard referenced by the
    safetensors index. The caller must opt in explicitly.
    """
    cache_manifest = model_path / ".cache" / "huggingface" / "trees" / f"{expected_revision}.json"
    if not cache_manifest.is_file():
        raise SystemExit(f"Pinned model cache manifest is missing: {cache_manifest}")
    manifest = read_json(cache_manifest.read_bytes(), str(cache_manifest))
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise SystemExit("Pinned model cache manifest has no file inventory.")

    resolved_root = model_path.resolve()
    lfs_files = 0
    lfs_bytes = 0
    verified_lfs: set[str] = set()
    for name, metadata in files.items():
        if not isinstance(name, str) or not isinstance(metadata, dict):
            raise SystemExit("Pinned model cache manifest has an invalid file entry.")
        relative = safe_archive_name(name)
        local_file = model_path.joinpath(*relative.parts)
        if not local_file.is_file() or not local_file.resolve().is_relative_to(resolved_root):
            raise SystemExit(f"Pinned model snapshot file is missing or unsafe: {name}")
        expected_size = metadata.get("size")
        if not isinstance(expected_size, int) or local_file.stat().st_size != expected_size:
            raise SystemExit(f"Pinned model snapshot file size mismatch: {name}")
        expected_lfs_hash = metadata.get("lfs_sha256")
        if expected_lfs_hash is not None:
            if not isinstance(expected_lfs_hash, str) or len(expected_lfs_hash) != 64:
                raise SystemExit(f"Pinned model snapshot has an invalid LFS hash: {name}")
            if sha256_file(local_file) != expected_lfs_hash:
                raise SystemExit(f"Pinned model snapshot LFS hash mismatch: {name}")
            verified_lfs.add(name)
            lfs_files += 1
            lfs_bytes += expected_size

    required = {"config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors.index.json"}
    if not required.issubset(files):
        raise SystemExit(f"Pinned model snapshot is missing required files: {sorted(required - files.keys())}")
    if "tokenizer.json" not in verified_lfs:
        raise SystemExit("Pinned model tokenizer has no verifiable LFS SHA-256.")

    index_path = model_path / "model.safetensors.index.json"
    index = read_json(index_path.read_bytes(), str(index_path))
    weight_map = index.get("weight_map")
    if not isinstance(weight_map, dict) or not weight_map:
        raise SystemExit("Pinned model safetensors index has no weight map.")
    shards = set(weight_map.values())
    if not all(isinstance(shard, str) for shard in shards):
        raise SystemExit("Pinned model safetensors index contains an invalid shard path.")
    for shard in shards:
        if shard not in files or shard not in verified_lfs:
            raise SystemExit(f"Pinned model shard is not covered by an LFS hash: {shard}")

    return {
        "method": "pinned_revision_cache_manifest_and_lfs_sha256",
        "revision": expected_revision,
        "manifest_sha256": sha256_file(cache_manifest),
        "manifest_file_count": len(files),
        "verified_lfs_file_count": lfs_files,
        "verified_lfs_bytes": lfs_bytes,
        "verified_model_shards": len(shards),
    }


def verify_archive(archive: zipfile.ZipFile) -> tuple[dict[str, object], dict[str, bytes]]:
    infos = [info for info in archive.infolist() if not info.is_dir()]
    names = [info.filename for info in infos]
    if len(names) != len(set(names)):
        raise SystemExit("Handoff ZIP contains duplicate file paths.")
    for info in infos:
        safe_archive_name(info.filename)
        mode = (info.external_attr >> 16) & 0o170000
        if mode == stat.S_IFLNK:
            raise SystemExit(f"Symlinks are not permitted in handoff ZIP: {info.filename}")
    if "HANDOFF.json" not in names:
        raise SystemExit("HANDOFF.json is missing from the handoff ZIP.")

    handoff = read_json(archive.read("HANDOFF.json"), "HANDOFF.json")
    file_items = handoff.get("files")
    if not isinstance(file_items, list):
        raise SystemExit("HANDOFF.json has no valid files list.")
    expected: dict[str, dict[str, object]] = {}
    for item in file_items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise SystemExit("Invalid file entry in HANDOFF.json.")
        name = str(item["path"])
        safe_archive_name(name)
        if name in expected:
            raise SystemExit(f"Duplicate file entry in HANDOFF.json: {name}")
        expected[name] = item
    if set(names) != set(expected) | {"HANDOFF.json"}:
        raise SystemExit("Handoff ZIP entries differ from HANDOFF.json file inventory.")

    payloads: dict[str, bytes] = {}
    for name, item in expected.items():
        value = archive.read(name)
        if len(value) != item.get("size_bytes") or sha256_bytes(value) != item.get("sha256"):
            raise SystemExit(f"SHA-256 or size mismatch in handoff file: {name}")
        payloads[name] = value
    # HANDOFF.json is intentionally not self-hashed in its own inventory, but
    # it must still be staged with the verified payload for the import receipt.
    payloads["HANDOFF.json"] = archive.read("HANDOFF.json")
    return handoff, payloads


def validate_provenance(
    handoff: dict[str, object],
    payloads: dict[str, bytes],
    *,
    allow_pinned_revision_manifest_mismatch: bool = False,
) -> tuple[dict[str, object], dict[str, object]]:
    required = {"COLAB_BUNDLE.json", "audit/run_config.json", "audit/training_log.json", "best_adapter/adapter_config.json", "best_adapter/adapter_model.safetensors"}
    missing = required - payloads.keys()
    if missing:
        raise SystemExit(f"Handoff is missing required artifacts: {sorted(missing)}")

    run_config = read_json(payloads["audit/run_config.json"], "audit/run_config.json")
    if run_config.get("status") != "completed" or run_config.get("run_kind") != "full":
        raise SystemExit("Only a completed full-training run can be imported.")
    run_id = run_config.get("run_id")
    if not isinstance(run_id, str) or handoff.get("run_id") != run_id:
        raise SystemExit("Handoff/run_config run IDs do not match.")

    trainer = run_config.get("trainer")
    data_and_model = run_config.get("data_and_model")
    source = run_config.get("source")
    training = run_config.get("configuration", {}).get("training") if isinstance(run_config.get("configuration"), dict) else None
    if not isinstance(trainer, dict) or not isinstance(data_and_model, dict) or not isinstance(source, dict) or not isinstance(training, dict):
        raise SystemExit("run_config.json is missing trainer/provenance/training metadata.")
    bundle_bytes = payloads["COLAB_BUNDLE.json"]
    if sha256_bytes(bundle_bytes) != source.get("colab_bundle_manifest_sha256"):
        raise SystemExit("Colab bundle manifest hash differs from run_config.json.")
    bundle = read_json(bundle_bytes, "COLAB_BUNDLE.json")
    bundle_files = bundle.get("files")
    if not isinstance(bundle_files, list):
        raise SystemExit("Colab bundle manifest has no valid file inventory.")
    bundled_script_hash = next(
        (entry.get("sha256") for entry in bundle_files if isinstance(entry, dict) and entry.get("path") == "scripts/train.py"),
        None,
    )
    if bundled_script_hash != source.get("train_script_sha256"):
        raise SystemExit("Training script hash does not match the Colab bundle manifest.")

    training_data = bundle.get("training_data")
    if not isinstance(training_data, dict):
        raise SystemExit("Colab bundle has no training-data manifest paths.")

    def bundled_project_path(key: str) -> Path:
        value = training_data.get(key)
        if not isinstance(value, str):
            raise SystemExit(f"Colab bundle training_data.{key} is missing.")
        relative = PurePosixPath(value)
        if relative.is_absolute() or any(part in {"", ".", ".."} for part in relative.parts):
            raise SystemExit(f"Unsafe Colab bundle training_data.{key}: {value!r}")
        path = ROOT.joinpath(*relative.parts).resolve()
        try:
            path.relative_to(ROOT.resolve())
        except ValueError as exc:
            raise SystemExit(f"Colab bundle training_data.{key} escapes the local project root.") from exc
        if not path.is_file():
            raise SystemExit(f"Local training-data file not found: {path}")
        return path

    final_manifest_path = bundled_project_path("final_manifest")
    train_path = bundled_project_path("train")
    valid_path = bundled_project_path("validation")
    final_manifest = read_json(final_manifest_path.read_bytes(), str(final_manifest_path))
    expected_steps = training.get("estimated_total_steps")
    if not isinstance(expected_steps, int) or expected_steps <= 0 or training.get("checkpoint_save_steps") != 4:
        raise SystemExit("Run configuration has invalid total steps or differs from save-every-4 protocol.")
    if trainer.get("global_step") != expected_steps:
        raise SystemExit(f"Completed run has unexpected global_step: {trainer.get('global_step')} (expected {expected_steps})")
    run_manifest_argument = run_config.get("arguments", {}).get("manifest") if isinstance(run_config.get("arguments"), dict) else None
    if isinstance(run_manifest_argument, str) and PurePosixPath(run_manifest_argument.replace("\\", "/")).as_posix() != training_data["final_manifest"]:
        raise SystemExit("Training run manifest path differs from the bundle's active dataset.")
    if final_manifest.get("files", {}).get(train_path.name, {}).get("record_count") != data_and_model.get("train_records"):
        raise SystemExit("Training run train-record count differs from the active data manifest.")
    if final_manifest.get("files", {}).get(valid_path.name, {}).get("record_count") != data_and_model.get("valid_records"):
        raise SystemExit("Training run validation-record count differs from the active data manifest.")
    comparisons = {
        "final_manifest_sha256": sha256_file(final_manifest_path),
        "train_sha256": sha256_file(train_path),
        "valid_sha256": sha256_file(valid_path),
        "candidate_manifest_sha256": final_manifest.get("provenance", {}).get("candidate_manifest_sha256"),
        "candidate_validation_sha256": final_manifest.get("provenance", {}).get("candidate_validation_sha256"),
        "rag_chunks_sha256": sha256_file(ROOT / "data" / "rag" / "v2" / "chunks.jsonl"),
        "heldout_cases_sha256": sha256_file(ROOT / final_manifest["heldout_test"]["benchmark_path"]),
        "heldout_manifest_sha256": sha256_file(ROOT / final_manifest["heldout_test"]["benchmark_manifest_path"]),
    }
    for key, actual in comparisons.items():
        if data_and_model.get(key) != actual:
            raise SystemExit(f"Local project differs from Colab run provenance: {key}.")
    expected_revision = final_manifest.get("tokenizer_and_template", {}).get("revision")
    if data_and_model.get("model_revision") != expected_revision:
        raise SystemExit("Colab adapter model revision differs from the frozen final SFT manifest.")
    from kuhp_assistant.model import local_huggingface_revision

    local_revision, local_model_manifest_hash = local_huggingface_revision(ROOT / ".models" / "Qwen3-4B")
    if local_revision != expected_revision:
        raise SystemExit(
            "Local Qwen3-4B snapshot does not match the adapter revision; restore/download the pinned base model first."
        )
    expected_model_manifest_hash = data_and_model.get("model_snapshot_manifest_sha256")
    if expected_model_manifest_hash == local_model_manifest_hash:
        model_snapshot_verification: dict[str, object] = {
            "method": "exact_manifest_sha256",
            "revision": local_revision,
            "manifest_sha256": local_model_manifest_hash,
        }
    else:
        if not allow_pinned_revision_manifest_mismatch:
            raise SystemExit(
                "Local Qwen3-4B snapshot file manifest differs from the one recorded by Colab. "
                "Review the pinned revision and local LFS hashes, then use "
                "--allow-pinned-revision-manifest-mismatch only if those checks are acceptable."
            )
        model_snapshot_verification = verify_local_pinned_model_snapshot(
            ROOT / ".models" / "Qwen3-4B", expected_revision
        )
        model_snapshot_verification["colab_manifest_sha256"] = expected_model_manifest_hash
        model_snapshot_verification["manifest_sha256_matches_colab"] = False

    best_hashes = trainer.get("best_adapter_artifact_sha256")
    if not isinstance(best_hashes, dict):
        raise SystemExit("run_config.json has no hashes for the validation-best adapter.")
    archived_adapter_hashes = {
        PurePosixPath(name).name: sha256_bytes(value)
        for name, value in payloads.items()
        if name.startswith("best_adapter/") and PurePosixPath(name).parent == PurePosixPath("best_adapter")
    }
    if archived_adapter_hashes != best_hashes:
        raise SystemExit("Validation-best adapter files differ from hashes in run_config.json.")

    training_log = json.loads(payloads["audit/training_log.json"])
    if not isinstance(training_log, list) or not training_log:
        raise SystemExit("Training log is missing or empty.")
    if not trainer.get("best_adapter_directory") or trainer.get("best_global_step") is None:
        raise SystemExit("Run config does not identify a validation-best adapter and step.")
    if handoff.get("model_revision") != expected_revision:
        raise SystemExit("HANDOFF model revision differs from the final data manifest.")
    return run_config, model_snapshot_verification


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Completed .zip exported by the Colab notebook")
    parser.add_argument("--check-only", action="store_true", help="Validate the archive/provenance without importing")
    parser.add_argument(
        "--allow-pinned-revision-manifest-mismatch",
        action="store_true",
        help=(
            "Explicitly allow different cache-manifest bytes only when the same pinned revision, "
            "all listed file sizes, all available LFS hashes, and model shards verify locally"
        ),
    )
    args = parser.parse_args()

    archive_path = args.archive.expanduser().resolve()
    if not archive_path.is_file():
        raise SystemExit(f"Handoff archive not found: {archive_path}")
    with zipfile.ZipFile(archive_path) as archive:
        handoff, payloads = verify_archive(archive)
    run_config, model_snapshot_verification = validate_provenance(
        handoff,
        payloads,
        allow_pinned_revision_manifest_mismatch=args.allow_pinned_revision_manifest_mismatch,
    )
    archive_hash = sha256_file(archive_path)
    run_id = str(run_config["run_id"])
    short_id = run_id[:8]
    dataset_slug = str(run_config.get("data_and_model", {}).get("dataset_id", "kuhp-sft"))
    dataset_slug = re.sub(r"[^a-zA-Z0-9-]+", "-", dataset_slug).strip("-").lower() or "kuhp-sft"
    checkpoint_root = ROOT / "checkpoints" / f"{dataset_slug}-colab-{short_id}"
    audit_root = ROOT / "audit" / "sft_training_runs" / f"kuhp-sft-colab-{short_id}"
    adapter_target = checkpoint_root / "best_adapter"
    if args.check_only:
        print(json.dumps({
            "status": "PASS",
            "run_id": run_id,
            "model_revision": handoff.get("model_revision"),
            "archive_sha256": archive_hash,
            "model_snapshot_verification": model_snapshot_verification,
        }, indent=2))
        return
    if checkpoint_root.exists() or audit_root.exists():
        raise SystemExit(f"Refusing to overwrite existing import paths: {checkpoint_root} or {audit_root}")

    with tempfile.TemporaryDirectory(prefix=".colab-handoff-import-", dir=ROOT) as temp_name:
        stage = Path(temp_name)
        for name, value in payloads.items():
            relative = safe_archive_name(name)
            destination = stage.joinpath(*relative.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(value)

        staged_checkpoint = stage / "checkpoint_import"
        staged_checkpoint.mkdir()
        shutil.copytree(stage / "best_adapter", staged_checkpoint / "best_adapter")
        staged_audit = stage / "audit_import"
        staged_audit.mkdir()
        for filename in ("run_config.json", "training_log.json"):
            shutil.copy2(stage / "audit" / filename, staged_audit / filename)
        shutil.copy2(stage / "HANDOFF.json", staged_audit / "HANDOFF.json")
        shutil.copy2(stage / "COLAB_BUNDLE.json", staged_audit / "COLAB_BUNDLE.json")
        receipt = {
            "status": "imported_and_verified",
            "imported_at_utc": datetime.now(timezone.utc).isoformat(),
            "handoff_archive": archive_path.name,
            "handoff_archive_sha256": archive_hash,
            "run_id": run_id,
            "model_revision": handoff.get("model_revision"),
            "best_global_step": run_config.get("trainer", {}).get("best_global_step"),
            "best_validation_loss": run_config.get("trainer", {}).get("best_metric"),
            "local_adapter_path": adapter_target.relative_to(ROOT).as_posix(),
            "local_audit_path": audit_root.relative_to(ROOT).as_posix(),
            "verification": (
                "data, source bundle, and every handoff file hash matched; "
                "see model_snapshot_verification for the base-model check details"
            ),
            "model_snapshot_verification": model_snapshot_verification,
        }
        (staged_audit / "IMPORT_RECEIPT.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        checkpoint_root.parent.mkdir(parents=True, exist_ok=True)
        audit_root.parent.mkdir(parents=True, exist_ok=True)
        checkpoint_moved = False
        try:
            staged_checkpoint.rename(checkpoint_root)
            checkpoint_moved = True
            staged_audit.rename(audit_root)
        except OSError:
            if checkpoint_moved and checkpoint_root.is_dir() and not staged_checkpoint.exists():
                checkpoint_root.rename(staged_checkpoint)
            raise
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
