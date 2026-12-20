"""Package the reviewed V4 multi-task/multi-turn SFT bundle and Colab notebook."""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.rag_snapshot import load_snapshot
from prepare_sft_v4_colab import PINNED_TOKENIZER_AND_TEMPLATE, verify_candidate_files, verify_system_prompts
from sft_v4_common import (
    BENCHMARKS,
    V4_LOSS_MASK_MODE,
    V4_MAX_LENGTH,
    read_jsonl,
    runtime_v4_prompts,
    sha256_file,
    validate_v4_records,
    write_bytes_if_changed,
)

CANDIDATE_DIR = ROOT / "data" / "sft" / "candidate" / "v4"
BUNDLE_ZIP = ROOT / "colab" / "kuhp_colab_v4_bundle.zip"
BUNDLE_MANIFEST = ROOT / "colab" / "kuhp_colab_v4_bundle.manifest.json"
NOTEBOOK_PATH = ROOT / "colab" / "colab_finetune_qwen3_4b_v4.ipynb"
BUNDLE_ID = "kuhp-sft-qwen3-4b-colab-v4-multitask"


def _git_source_info() -> dict[str, Any]:
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.strip()
        dirty = bool(
            subprocess.run(
                ["git", "status", "--porcelain"], cwd=ROOT, check=True, capture_output=True, text=True
            ).stdout.strip()
        )
        return {"commit": commit or None, "working_tree_dirty": dirty}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "working_tree_dirty": True}


def _check_notebook_syntax(notebook: dict[str, Any]) -> None:
    for idx, cell in enumerate(notebook["cells"]):
        if cell.get("cell_type") != "code":
            continue
        lines = []
        for raw_line in "".join(cell["source"]).splitlines():
            stripped = raw_line.lstrip()
            if stripped.startswith("%") or stripped.startswith("!"):
                lines.append("pass")
            else:
                lines.append(raw_line)
        ast.parse("\n".join(lines), filename=f"colab_v4_cell_{idx}.py")


def build_v4_notebook(train_script_sha256: str, train_count: int, valid_count: int) -> bytes:
    """Derive the V4 Colab notebook cleanly from the tested V3 notebook structure."""
    notebook = json.loads((ROOT / "colab" / "colab_finetune_qwen3_4b_v3.ipynb").read_text(encoding="utf-8"))
    cells = notebook["cells"]

    def set_cell(idx: int, text: str) -> None:
        cells[idx]["source"] = text.splitlines(keepends=True)

    def get_cell(idx: int) -> str:
        return "".join(cells[idx]["source"])

    # Cell 0: Intro markdown
    set_cell(
        0,
        f"# Fine-tuning V4 (Multi-Task, Multi-Turn, Semi-Formal `chat-v9`) — Anda yang menjalankan\n"
        f"\n"
        f"Unggah `kuhp_colab_v4_bundle.zip` ke `MyDrive/kuhp_colab_v4_bundle.zip`. Paket berisi **{train_count:,} train** dan **{valid_count:,} validation** "
        f"(total **{train_count + valid_count:,} record**, seluruhnya sudah terverifikasi ≤ 3.072 token pada tokenizer Qwen3 `enable_thinking=False`).\n"
        f"\n"
        f"- **Model base:** `Qwen/Qwen3-4B` (revision dipin; mulai dari base model, bukan melanjutkan adapter V3).\n"
        f"- **Konfigurasi LoRA:** Opsi A (`r=8`, `alpha=16`, `dropout=0.05`, `target_modules=[\"q_proj\", \"v_proj\"]`) — menjaga ablasi V1–V4 bersih.\n"
        f"- **Loss masking:** `final_assistant_completion_only` (`completion_only_loss=True`, `enable_thinking=False`), sehingga pada percakapan multi-turn hanya JSON jawaban target akhir yang diberi loss.\n"
        f"- **Data:** Multi-task Stage 1 router (`small_talk`, `assistant_info`, `out_of_scope`, semantic query rewrite `legal`) + Stage 2 legal QA semi-formal (`supported`, `needs_facts`, `near_miss_hard_negative`, `out_of_scope` top-5, multi-turn) yang terikat pada snapshot aktif `data/rag/v2/chunks.jsonl` dengan 0 overlap terhadap 3 benchmark beku.\n"
        f"\n"
        f"Jalankan sel persiapan dari atas, periksa laporan validasi & preflight, lalu aktifkan sel training sendiri (`RUN_TRAINING = False` mencegah *Run all* langsung memulai training). Review AI + sampling 22 contoh oleh pemilik bukan review ahli hukum independen.\n",
    )

    # Cell 1: Mount Drive & verify bundle
    c1 = get_cell(1)
    c1 = c1.replace("kuhp_colab_v3_bundle.zip", "kuhp_colab_v4_bundle.zip")
    c1 = c1.replace("Path('/content/LLM-AsistenKUHP-v3')", "Path('/content/LLM-AsistenKUHP-v4')")
    c1 = c1.replace("%cd /content/LLM-AsistenKUHP-v3", "%cd /content/LLM-AsistenKUHP-v4")
    c1 = c1.replace("kuhp-sft-qwen3-4b-colab-v3-reviewed", BUNDLE_ID)
    c1 = c1.replace("Bundle bukan dataset V3", "Bundle bukan dataset V4")
    c1 = re.sub(
        r"expected_train_script_sha256 = '[0-9a-f]+'",
        f"expected_train_script_sha256 = '{train_script_sha256}'",
        c1,
    )
    set_cell(1, c1)

    # Cell 5: Install pinned trainer dependencies
    set_cell(5, get_cell(5).replace("/content/LLM-AsistenKUHP-v3/", "/content/LLM-AsistenKUHP-v4/"))

    # Cell 8 (markdown) & Cell 9 (code): V4 validation & preflight gate
    set_cell(
        8,
        "## Validasi V4 dan preflight — jalankan sebelum training\n"
        "\n"
        "Set `OWNER_ACCEPTS_AI_REVIEW = True` jika Anda menerima dataset eksperimen V4 hasil kurasi AI (setelah review 22 sampel). Ini tidak menyatakan adanya review ahli hukum independen. "
        "Sel ini memvalidasi hash bundle, kesetaraan prompt `chat-v9` (`router` + `legal_answer`) dengan runtime aktif, seluruh validator produksi, 0 overlap pada 3 benchmark beku, "
        "0 kebocoran pasal train/valid, serta tokenisasi Qwen3 `enable_thinking=False` dengan exact-prefix completion-only mask (≤ 3.072 token). Tidak ada bobot model yang dimuat di sel ini.\n",
    )
    set_cell(
        9,
        "V4_PREFLIGHT = None\n"
        "OWNER_ACCEPTS_AI_REVIEW = False\n"
        "if not OWNER_ACCEPTS_AI_REVIEW:\n"
        "    raise RuntimeError('Ubah OWNER_ACCEPTS_AI_REVIEW=True bila menerima dataset eksperimen V4, lalu jalankan ulang sel ini.')\n"
        "FINAL = ROOT / 'data/sft/final/v4'\n"
        "RAG_CHUNKS = ROOT / bundle['training_data']['source_chunks']\n"
        "V4_ARGS = [\n"
        "    '--max-length', '3072',\n"
        "    '--train', str(FINAL / 'train.jsonl'),\n"
        "    '--valid', str(FINAL / 'valid.jsonl'),\n"
        "    '--manifest', str(FINAL / 'manifest.json'),\n"
        "    '--rag-chunks', str(RAG_CHUNKS),\n"
        "]\n"
        "result = subprocess.run(\n"
        "    [sys.executable, '-B', 'scripts/prepare_sft_v4_colab.py', '--model', str(MODEL_DIR), '--accept-ai-review'],\n"
        "    cwd=str(ROOT), text=True, capture_output=True,\n"
        ")\n"
        "print(result.stdout)\n"
        "if result.stderr:\n"
        "    print(result.stderr)\n"
        "result.check_returncode()\n"
        "preflight = subprocess.run(\n"
        "    [sys.executable, '-B', 'scripts/train.py', '--preflight-only', '--model', str(MODEL_DIR), *V4_ARGS],\n"
        "    cwd=str(ROOT), text=True, capture_output=True,\n"
        ")\n"
        "print(preflight.stdout)\n"
        "if preflight.stderr:\n"
        "    print(preflight.stderr)\n"
        "preflight.check_returncode()\n"
        "V4_PREFLIGHT = json.loads(preflight.stdout)\n"
        "assert V4_PREFLIGHT['status'] == 'PASS'\n"
        "assert V4_PREFLIGHT['training_started'] is False\n"
        "assert V4_PREFLIGHT['loss_mask_mode'] == 'final_assistant_completion_only'\n"
        "print('Preflight V4 PASS. Periksa jumlah train/valid dan excluded_over_budget sebelum mengaktifkan sel training.')\n",
    )

    # Cell 10 (markdown) & Cell 11 (code): Smoke & Full Training
    set_cell(
        10,
        get_cell(10)
        .replace("laporan V3", "laporan V4")
        .replace("Training penuh memakai dua epoch", "Training penuh V4 memakai dua epoch (LoRA Opsi A r=8/alpha=16, completion-only loss, max_length=3.072)"),
    )
    c11 = get_cell(11)
    c11 = c11.replace("assert V3_PREFLIGHT['status']=='PASS'", "assert V4_PREFLIGHT is not None and V4_PREFLIGHT['status'] == 'PASS'")
    c11 = c11.replace("qwen3_4b_v3_reviewed", "qwen3_4b_v4_multitask")
    c11 = c11.replace("data/sft/final/v3/manifest.json", "data/sft/final/v4/manifest.json")
    c11 = c11.replace("*V3_ARGS", "*V4_ARGS")
    set_cell(11, c11)

    # Cell 14 (markdown) & Cell 15 (code): Export handoff ZIP
    c15 = get_cell(15)
    c15 = c15.replace("data/sft/final/v3/{path.name}", "data/sft/final/v4/{path.name}")
    c15 = c15.replace("kuhp-sft-colab-handoff-", "kuhp-sft-v4-colab-handoff-")
    c15 = c15.replace("kuhp-sft-colab-{result['run_id']}", "kuhp-sft-v4-colab-{result['run_id']}")
    set_cell(15, c15)

    for cell in cells:
        if cell.get("cell_type") == "code":
            cell["execution_count"] = None
            cell["outputs"] = []

    _check_notebook_syntax(notebook)
    return (json.dumps(notebook, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def main() -> None:
    candidate_manifest_path = CANDIDATE_DIR / "manifest.json"
    if not candidate_manifest_path.is_file():
        raise SystemExit(f"V4 candidate manifest not found: {candidate_manifest_path}")

    candidate_manifest = json.loads(candidate_manifest_path.read_text(encoding="utf-8"))
    verify_candidate_files(CANDIDATE_DIR, candidate_manifest)

    rag_chunks_rel = candidate_manifest["rag_chunks_path"]
    rag_chunks_path = ROOT / rag_chunks_rel
    if sha256_file(rag_chunks_path) != candidate_manifest["rag_chunks_sha256"]:
        raise AssertionError("Active RAG chunks hash mismatch vs V4 candidate manifest")

    corpus = load_snapshot()
    live_prompts = runtime_v4_prompts(corpus)
    records = [
        row
        for split_name in ("train", "validation")
        for row in read_jsonl(CANDIDATE_DIR / f"{split_name}.jsonl")
    ]
    prompts_by_task = verify_system_prompts(records, candidate_manifest, root=ROOT, runtime_prompts=live_prompts)
    validation = validate_v4_records(records, corpus, prompts_by_task=prompts_by_task)

    split_counts = dict(Counter(row["split"] for row in records))
    task_counts = dict(Counter(row["task_type"] for row in records))

    # Build deterministic file payload for the Colab V4 ZIP bundle.
    content: dict[str, bytes] = {}
    bundled_paths = [
        "requirements-colab.txt",
        "requirements.lock",
        "scripts/train.py",
        "scripts/resume_compatibility.json",
        "scripts/sft_v4_common.py",
        "scripts/prepare_sft_v4_colab.py",
        "data/rag/v2/manifest.json",
        "data/rag/v2/chunks.jsonl",
        "data/rag/v2/legal_effects.jsonl",
        "data/sft/candidate/v4/train.jsonl",
        "data/sft/candidate/v4/validation.jsonl",
        "data/sft/candidate/v4/validation.json",
        "data/sft/candidate/v4/system_prompt_router.txt",
        "data/sft/candidate/v4/system_prompt_legal_answer.txt",
        "data/sft/candidate/v4/manifest.json",
    ]
    bundled_paths += [f"data/eval/{name}" for name in BENCHMARKS]
    bundled_paths += [f"data/eval/{name.replace('.jsonl', '_manifest.json')}" for name in BENCHMARKS]
    bundled_paths += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "src" / "kuhp_assistant").rglob("*.py"))]

    for rel in bundled_paths:
        path = ROOT / rel
        if not path.is_file():
            raise FileNotFoundError(f"Required bundle file missing: {rel}")
        content[rel] = path.read_bytes()

    bundle_manifest: dict[str, Any] = {
        "schema_version": 1,
        "bundle_id": BUNDLE_ID,
        "source": _git_source_info(),
        "model": {
            "repo_id": PINNED_TOKENIZER_AND_TEMPLATE["id"],
            "revision": PINNED_TOKENIZER_AND_TEMPLATE["revision"],
        },
        "training_data": {
            "final_manifest": "data/sft/final/v4/manifest.json",
            "candidate_manifest": "data/sft/candidate/v4/manifest.json",
            "source_chunks": rag_chunks_rel,
            "prompt_version": validation["prompt_version"],
            "loss_mask_mode": V4_LOSS_MASK_MODE,
            "max_length": V4_MAX_LENGTH,
            "counts_before_token_filter": split_counts,
            "task_counts": task_counts,
            "multi_turn_rows": sum(1 for r in records if len(r["messages"]) > 3),
            "system_prompt_sha256_by_task": validation["system_prompt_sha256_by_task"],
            "benchmark_overlap_any": {
                split: counts["any"] for split, counts in validation["benchmark_overlap"]["counts"].items()
            },
            "split_article_leakage": validation["split_article_leakage"],
        },
        "files": [
            {
                "path": rel,
                "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            for rel, data in sorted(content.items())
        ],
    }
    manifest_bytes = (json.dumps(bundle_manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    # Write ZIP only if contents changed.
    unchanged = False
    if BUNDLE_ZIP.exists():
        with zipfile.ZipFile(BUNDLE_ZIP) as archive:
            unchanged = (
                set(archive.namelist()) == set(content) | {"COLAB_BUNDLE.json"}
                and archive.read("COLAB_BUNDLE.json") == manifest_bytes
                and all(archive.read(rel) == data for rel, data in content.items())
            )
    if not unchanged:
        BUNDLE_ZIP.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(BUNDLE_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for rel, data in sorted(content.items()):
                archive.writestr(rel, data)
            archive.writestr("COLAB_BUNDLE.json", manifest_bytes)

    write_bytes_if_changed(BUNDLE_MANIFEST, manifest_bytes)

    train_script_sha = hashlib.sha256(content["scripts/train.py"]).hexdigest()
    notebook_bytes = build_v4_notebook(
        train_script_sha256=train_script_sha,
        train_count=split_counts["train"],
        valid_count=split_counts["validation"],
    )
    write_bytes_if_changed(NOTEBOOK_PATH, notebook_bytes)

    # Self-audit ZIP integrity and every bundled file hash.
    with zipfile.ZipFile(BUNDLE_ZIP) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Corrupted ZIP archive produced")
        parsed_bundle = json.loads(archive.read("COLAB_BUNDLE.json").decode("utf-8"))
        if parsed_bundle != bundle_manifest:
            raise RuntimeError("Bundled COLAB_BUNDLE.json differs from manifest")
        for item in bundle_manifest["files"]:
            actual_hash = hashlib.sha256(archive.read(item["path"])).hexdigest()
            if actual_hash != item["sha256"]:
                raise RuntimeError(f"ZIP member hash mismatch: {item['path']}")

    print(
        json.dumps(
            {
                "status": "PACKAGED_AND_VERIFIED",
                "bundle_zip": BUNDLE_ZIP.relative_to(ROOT).as_posix(),
                "bundle_bytes": BUNDLE_ZIP.stat().st_size,
                "bundle_sha256": sha256_file(BUNDLE_ZIP),
                "bundle_manifest": BUNDLE_MANIFEST.relative_to(ROOT).as_posix(),
                "notebook": NOTEBOOK_PATH.relative_to(ROOT).as_posix(),
                "train_script_sha256": train_script_sha,
                "bundled_file_count": len(bundle_manifest["files"]),
                "split_counts": split_counts,
                "task_counts": task_counts,
                "training_started": False,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
