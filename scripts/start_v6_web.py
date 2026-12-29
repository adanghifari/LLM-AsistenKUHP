"""Verify the existing V6 handoff and launch the local website without copying weights."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from import_colab_handoff import safe_archive_name, sha256_file, verify_local_pinned_model_snapshot


ROOT = Path(__file__).resolve().parents[1]
HANDOFF_DIR = ROOT / "colab/kuhp-sft-v6-colab-handoff-34977143"
MODEL_REVISION = "1cfa9a7208912126459214e8b04321603b3df60c"


def verify_handoff(directory: Path, rag_chunks: Path) -> int:
    handoff = json.loads((directory / "HANDOFF.json").read_text(encoding="utf-8"))
    if handoff["model_revision"] != MODEL_REVISION:
        raise ValueError("Revision model handoff tidak sesuai proyek.")
    inventory = handoff["files"]
    seen: set[str] = set()
    for entry in inventory:
        relative = safe_archive_name(entry["path"])
        if entry["path"] in seen:
            raise ValueError("Path duplikat dalam handoff.")
        seen.add(entry["path"])
        local = directory.joinpath(*relative.parts)
        if not local.resolve().is_relative_to(directory.resolve()):
            raise ValueError("Path handoff keluar dari direktori.")
        if local.stat().st_size != entry["size_bytes"] or sha256_file(local) != entry["sha256"]:
            raise ValueError(f"Ukuran/hash handoff tidak cocok: {entry['path']}")
    required = {
        "best_adapter/adapter_config.json",
        "best_adapter/adapter_model.safetensors",
        "audit/run_config.json",
    }
    if not required.issubset(seen):
        raise ValueError("Handoff tidak memuat adapter dan metadata run yang lengkap.")
    run = json.loads((directory / "audit/run_config.json").read_text(encoding="utf-8"))
    if run["status"] != "completed" or run["run_id"] != handoff["run_id"]:
        raise ValueError("Training belum completed atau run ID tidak cocok.")
    if run["data_and_model"]["model_revision"] != MODEL_REVISION:
        raise ValueError("Revision model run tidak cocok.")
    if run["trainer"]["best_global_step"] != handoff["best_global_step"]:
        raise ValueError("Best step run tidak cocok dengan handoff.")
    expected_weights = run["trainer"]["best_adapter_artifact_sha256"]["adapter_model.safetensors"]
    if sha256_file(directory / "best_adapter/adapter_model.safetensors") != expected_weights:
        raise ValueError("Bobot adapter bukan best adapter yang dicatat run.")
    if sha256_file(rag_chunks) != run["data_and_model"]["rag_chunks_sha256"]:
        raise ValueError("RAG lokal berbeda dari RAG training V6.")
    config = json.loads((directory / "best_adapter/adapter_config.json").read_text(encoding="utf-8"))
    if config["peft_type"] != "LORA" or config["task_type"] != "CAUSAL_LM":
        raise ValueError("Jenis adapter bukan LoRA causal language model.")
    return len(inventory)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Periksa tanpa memuat model/server.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--turn-timeout",
        type=int,
        default=600,
        metavar="SECONDS",
        help="Batas pemrosesan satu pertanyaan (default demo V6: 600 detik).",
    )
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Port harus 1024 sampai 65535.")
    if args.turn_timeout <= 0:
        parser.error("--turn-timeout harus lebih dari 0 detik.")
    try:
        count = verify_handoff(HANDOFF_DIR, ROOT / "data/rag/v2/chunks.jsonl")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    print(f"PASS: {count}/{count} file handoff V6; revision dan RAG cocok.")
    print("INFO: runtime memakai alur chat-v11 yang selaras dengan prompt training V6.")
    reranker_weights = Path(
        os.environ.get("KUHP_RERANK_MODEL", ROOT / ".models/bge-reranker-v2-m3")
    ).expanduser() / "model.safetensors"
    if reranker_weights.is_file():
        print("INFO: bobot reranker lokal ditemukan; reranker dan cek ulang penolakan aktif.")
    else:
        print(
            "INFO: bobot reranker opsional (.models/bge-reranker-v2-m3) belum tersedia; "
            "pencarian memakai hybrid + indeks awam tanpa reranker/cek ulang penolakan."
        )
    requirements = (
        ROOT / ".venv/Scripts/python.exe",
        ROOT / ".models/Qwen3-4B/config.json",
        ROOT / ".models/Qwen3-4B/model.safetensors.index.json",
        ROOT / ".models/multilingual-e5-small/config.json",
        ROOT / "web/dist/index.html",
    )
    missing = [str(path.relative_to(ROOT)) for path in requirements if not path.is_file()]
    if missing:
        print("BLOCKED: prasyarat lokal belum tersedia: " + ", ".join(missing))
        print("Tidak mengunduh, memasang dependensi, memuat model, atau menjalankan server.")
        return 2
    if args.check_only:
        print("PASS: file prasyarat tersedia; dependensi, bobot, dan inferensi belum diuji.")
        return 0
    # Require the existing pinned snapshot check before any actual model launch.
    verify_local_pinned_model_snapshot(ROOT / ".models/Qwen3-4B", MODEL_REVISION)
    # Preserve the existing CLI and keep all runtime configuration in the child process.
    env = os.environ.copy()
    env.setdefault("KUHP_EMBED_DEVICE", "cpu")
    env.update(
        {
            "PYTHONPATH": str(ROOT / "src"),
            "KUHP_CHAT_DB": str(ROOT / "var/demo_v6.sqlite3"),
            "KUHP_RAG_DATASET_DIR": str(ROOT / "data/rag/v2"),
            "KUHP_RAG_INDEX_DIR": str(ROOT / "data/rag/v2/index"),
            "KUHP_EMBED_MODEL": str(ROOT / ".models/multilingual-e5-small"),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    command = [
        str(requirements[0]),
        "-B",
        "-m",
        "kuhp_assistant.web",
        "--model",
        str(ROOT / ".models/Qwen3-4B"),
        "--adapter",
        str(HANDOFF_DIR / "best_adapter"),
        "--port",
        str(args.port),
        "--turn-timeout",
        str(args.turn_timeout),
    ]
    print(f"Menjalankan demo V6 di http://127.0.0.1:{args.port}/; pilih mode finetuned setelah ready.")
    print(f"Batas pemrosesan tiap pertanyaan: {args.turn_timeout} detik.")
    return subprocess.call(command, cwd=ROOT, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
