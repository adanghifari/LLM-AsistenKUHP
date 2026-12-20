"""Package the reviewed V5 conversational SFT bundle and Colab notebook (LoRA Option B)."""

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
from prepare_sft_v5_colab import PINNED_TOKENIZER_AND_TEMPLATE, verify_candidate_files, verify_system_prompts
from sft_v5_common import (
    BENCHMARKS,
    V5_LOSS_MASK_MODE,
    V5_MAX_LENGTH,
    read_jsonl,
    runtime_v5_prompts,
    sha256_file,
    validate_v5_records,
    write_bytes_if_changed,
)

CANDIDATE_DIR = ROOT / "data" / "sft" / "candidate" / "v5"
BUNDLE_ZIP = ROOT / "colab" / "kuhp_colab_v5_bundle.zip"
BUNDLE_MANIFEST = ROOT / "colab" / "kuhp_colab_v5_bundle.manifest.json"
NOTEBOOK_PATH = ROOT / "colab" / "colab_finetune_qwen3_4b_v5.ipynb"
BUNDLE_ID = "kuhp-sft-qwen3-4b-colab-v5-conversational"
LORA_OPTION_B_MODULES = "q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj"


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
        ast.parse("\n".join(lines), filename=f"colab_v5_cell_{idx}.py")


def build_v5_notebook(train_script_sha256: str, train_count: int, valid_count: int) -> bytes:
    """Derive the V5 Colab notebook cleanly from the tested V4 notebook structure (LoRA Option B)."""
    notebook = json.loads((ROOT / "colab" / "colab_finetune_qwen3_4b_v4.ipynb").read_text(encoding="utf-8"))
    cells = notebook["cells"]

    def set_cell(idx: int, text: str) -> None:
        cells[idx]["source"] = text.splitlines(keepends=True)

    def get_cell(idx: int) -> str:
        return "".join(cells[idx]["source"])

    # Cell 0: Intro markdown
    set_cell(
        0,
        f"# Fine-tuning V5 Final (Konversasional Semi-Formal `chat-v10`, LoRA Opsi B) — Anda yang menjalankan\n"
        f"\n"
        f"Unggah `kuhp_colab_v5_bundle.zip` ke `MyDrive/kuhp_colab_v5_bundle.zip`. Paket berisi **{train_count:,} train** dan **{valid_count:,} validation** "
        f"(total **{train_count + valid_count:,} record**, seluruhnya terverifikasi ≤ 3.072 token pada tokenizer Qwen3 `enable_thinking=False`, 0 over-budget, 0 overlap 3 benchmark beku, 0 boilerplate V3).\n"
        f"\n"
        f"- **Model base:** `Qwen/Qwen3-4B` (revision dipin; mulai dari base model, bukan melanjutkan adapter V4).\n"
        f"- **Konfigurasi LoRA:** **Opsi B** (`r=16`, `alpha=32`, `dropout=0.05`, `target_modules=[\"q_proj\",\"k_proj\",\"v_proj\",\"o_proj\",\"gate_proj\",\"up_proj\",\"down_proj\"]`) — kapasitas tinggi untuk gaya ngobrol semi-formal, penyebutan pasal eksplisit di awal jawaban, multi-turn 33,5%, dan abstraksi cerita awam Stage 1 Router.\n"
        f"- **Loss masking:** `final_assistant_completion_only` (`completion_only_loss=True`, `enable_thinking=False`), sehingga pada percakapan multi-turn hanya JSON jawaban target akhir yang diberi loss.\n"
        f"- **Bebas error `rank_bm25`:** `retrieval.py` kini memakai lazy import sehingga seluruh sel berjalan mulus tanpa instalasi manual tambahan.\n"
        f"\n"
        f"Jalankan sel persiapan dari atas, periksa laporan validasi & preflight, lalu aktifkan sel training sendiri (`RUN_TRAINING = False` mencegah *Run all* langsung memulai training). Review AI + audit 10 dimensi & sampling 25 contoh oleh pemilik bukan review ahli hukum independen.\n",
    )

    # Cell 1: Mount Drive & verify bundle
    c1 = get_cell(1)
    c1 = c1.replace("kuhp_colab_v4_bundle.zip", "kuhp_colab_v5_bundle.zip")
    c1 = c1.replace("Path('/content/LLM-AsistenKUHP-v4')", "Path('/content/LLM-AsistenKUHP-v5')")
    c1 = c1.replace("%cd /content/LLM-AsistenKUHP-v4", "%cd /content/LLM-AsistenKUHP-v5")
    c1 = c1.replace("kuhp-sft-qwen3-4b-colab-v4-multitask", BUNDLE_ID)
    c1 = c1.replace("Bundle bukan dataset V4", "Bundle bukan dataset V5")
    c1 = re.sub(
        r"expected_train_script_sha256 = '[0-9a-f]+'",
        f"expected_train_script_sha256 = '{train_script_sha256}'",
        c1,
    )
    set_cell(1, c1)

    # Cell 5: Install pinned trainer dependencies
    set_cell(5, get_cell(5).replace("/content/LLM-AsistenKUHP-v4/", "/content/LLM-AsistenKUHP-v5/"))

    # Cell 8 (markdown) & Cell 9 (code): V5 validation & preflight gate
    set_cell(
        8,
        "## Validasi V5 dan preflight (LoRA Opsi B) — jalankan sebelum training\n"
        "\n"
        "Set `OWNER_ACCEPTS_AI_REVIEW = True` jika Anda menerima dataset eksperimen V5 hasil kurasi AI (setelah review 25 sampel & audit 10 dimensi). Ini tidak menyatakan adanya review ahli hukum independen. "
        "Sel ini memvalidasi hash bundle, kesetaraan prompt `chat-v10` (`router` + `legal_answer`), 0 boilerplate V3, 100% penyebutan pasal di awal, seluruh validator produksi, 0 overlap pada 3 benchmark beku, "
        "0 kebocoran pasal train/valid, serta tokenisasi Qwen3 `enable_thinking=False` dengan exact-prefix completion-only mask (≤ 3.072 token). Tidak ada bobot model yang dimuat di sel ini.\n",
    )
    set_cell(
        9,
        "V5_PREFLIGHT = None\n"
        "OWNER_ACCEPTS_AI_REVIEW = False\n"
        "if not OWNER_ACCEPTS_AI_REVIEW:\n"
        "    raise RuntimeError('Ubah OWNER_ACCEPTS_AI_REVIEW=True bila menerima dataset eksperimen V5, lalu jalankan ulang sel ini.')\n"
        "FINAL = ROOT / 'data/sft/final/v5'\n"
        "RAG_CHUNKS = ROOT / bundle['training_data']['source_chunks']\n"
        "V5_ARGS = [\n"
        "    '--max-length', '3072',\n"
        "    '--lora-rank', '16',\n"
        "    '--lora-alpha', '32',\n"
        f"    '--lora-target-modules', '{LORA_OPTION_B_MODULES}',\n"
        "    '--train', str(FINAL / 'train.jsonl'),\n"
        "    '--valid', str(FINAL / 'valid.jsonl'),\n"
        "    '--manifest', str(FINAL / 'manifest.json'),\n"
        "    '--rag-chunks', str(RAG_CHUNKS),\n"
        "]\n"
        "result = subprocess.run(\n"
        "    [sys.executable, '-B', 'scripts/prepare_sft_v5_colab.py', '--model', str(MODEL_DIR), '--accept-ai-review'],\n"
        "    cwd=str(ROOT), text=True, capture_output=True,\n"
        ")\n"
        "print(result.stdout)\n"
        "if result.stderr:\n"
        "    print(result.stderr)\n"
        "result.check_returncode()\n"
        "preflight = subprocess.run(\n"
        "    [sys.executable, '-B', 'scripts/train.py', '--preflight-only', '--model', str(MODEL_DIR), *V5_ARGS],\n"
        "    cwd=str(ROOT), text=True, capture_output=True,\n"
        ")\n"
        "print(preflight.stdout)\n"
        "if preflight.stderr:\n"
        "    print(preflight.stderr)\n"
        "preflight.check_returncode()\n"
        "V5_PREFLIGHT = json.loads(preflight.stdout)\n"
        "assert V5_PREFLIGHT['status'] == 'PASS'\n"
        "assert V5_PREFLIGHT['training_started'] is False\n"
        "assert V5_PREFLIGHT['loss_mask_mode'] == 'final_assistant_completion_only'\n"
        "assert V5_PREFLIGHT['lora']['r'] == 16 and V5_PREFLIGHT['lora']['alpha'] == 32\n"
        "print('Preflight V5 PASS (LoRA Opsi B r=16/alpha=32). Periksa laporan di atas sebelum mengaktifkan sel training.')\n",
    )

    # Cell 10 (markdown) & Cell 11 (code): Smoke & Full Training
    set_cell(
        10,
        get_cell(10)
        .replace("laporan V4", "laporan V5")
        .replace("Training penuh V4 memakai dua epoch (LoRA Opsi A r=8/alpha=16, completion-only loss, max_length=3.072)", "Training penuh V5 memakai dua epoch (LoRA Opsi B r=16/alpha=32 attention+MLP, completion-only loss, max_length=3.072)"),
    )
    c11 = get_cell(11)
    c11 = c11.replace("V4_PREFLIGHT", "V5_PREFLIGHT")
    c11 = c11.replace("qwen3_4b_v4_multitask", "qwen3_4b_v5_conversational")
    c11 = c11.replace("data/sft/final/v4/manifest.json", "data/sft/final/v5/manifest.json")
    c11 = c11.replace("*V4_ARGS", "*V5_ARGS")
    set_cell(11, c11)

    # Cell 15 (code): Export handoff ZIP
    c15 = get_cell(15)
    c15 = c15.replace("data/sft/final/v4/{path.name}", "data/sft/final/v5/{path.name}")
    c15 = c15.replace("kuhp-sft-v4-colab-handoff-", "kuhp-sft-v5-colab-handoff-")
    c15 = c15.replace("kuhp-sft-v4-colab-{result['run_id']}", "kuhp-sft-v5-colab-{result['run_id']}")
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
        raise SystemExit(f"V5 candidate manifest not found: {candidate_manifest_path}")

    candidate_manifest = json.loads(candidate_manifest_path.read_text(encoding="utf-8"))
    verify_candidate_files(CANDIDATE_DIR, candidate_manifest)

    rag_chunks_rel = candidate_manifest["rag_chunks_path"]
    rag_chunks_path = ROOT / rag_chunks_rel
    if sha256_file(rag_chunks_path) != candidate_manifest["rag_chunks_sha256"]:
        raise AssertionError("Active RAG chunks hash mismatch vs V5 candidate manifest")

    corpus = load_snapshot()
    live_prompts = runtime_v5_prompts(corpus)
    records = [
        row
        for split_name in ("train", "validation")
        for row in read_jsonl(CANDIDATE_DIR / f"{split_name}.jsonl")
    ]
    prompts_by_task = verify_system_prompts(records, candidate_manifest, root=ROOT, runtime_prompts=live_prompts)
    validation = validate_v5_records(records, corpus, prompts_by_task=prompts_by_task)

    split_counts = dict(Counter(row["split"] for row in records))
    task_counts = dict(Counter(row["task_type"] for row in records))

    content: dict[str, bytes] = {}
    bundled_paths = [
        "requirements-colab.txt",
        "requirements.lock",
        "scripts/train.py",
        "scripts/resume_compatibility.json",
        "scripts/sft_v5_common.py",
        "scripts/prepare_sft_v5_colab.py",
        "data/rag/v2/manifest.json",
        "data/rag/v2/chunks.jsonl",
        "data/rag/v2/legal_effects.jsonl",
        "data/sft/candidate/v5/train.jsonl",
        "data/sft/candidate/v5/validation.jsonl",
        "data/sft/candidate/v5/validation.json",
        "data/sft/candidate/v5/system_prompt_router.txt",
        "data/sft/candidate/v5/system_prompt_legal_answer.txt",
        "data/sft/candidate/v5/manifest.json",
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
        "lora": {
            "option": "B",
            "r": 16,
            "alpha": 32,
            "dropout": 0.05,
            "target_modules": LORA_OPTION_B_MODULES.split(","),
        },
        "training_data": {
            "final_manifest": "data/sft/final/v5/manifest.json",
            "candidate_manifest": "data/sft/candidate/v5/manifest.json",
            "source_chunks": rag_chunks_rel,
            "prompt_version": validation["prompt_version"],
            "loss_mask_mode": V5_LOSS_MASK_MODE,
            "max_length": V5_MAX_LENGTH,
            "counts_before_token_filter": split_counts,
            "task_counts": task_counts,
            "style_counts": validation["style_counts"],
            "explicit_article_mention_ratio": validation["explicit_article_mention_ratio"],
            "banned_v3_boilerplate_matches": validation["banned_v3_boilerplate_matches"],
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
    notebook_bytes = build_v5_notebook(
        train_script_sha256=train_script_sha,
        train_count=split_counts["train"],
        valid_count=split_counts["validation"],
    )
    write_bytes_if_changed(NOTEBOOK_PATH, notebook_bytes)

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
                "lora": bundle_manifest["lora"],
                "training_started": False,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
