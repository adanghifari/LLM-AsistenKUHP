"""Package the V6 SFT candidate and its Colab training notebook.

The notebook is derived from the tested V5 notebook. What changes for V6:
- data: data/sft/candidate/v6, made final inside Colab by prepare_sft_v6_colab.py;
- trainer: max length 3,584, checkpoint every 50 steps, validation every 100 steps, stop after 3
  validations without a lower loss, and keep the 3 adapters with the lowest validation loss;
- GPU: A100 or L4 (T4 stops the notebook unless ALLOW_T4 is set);
- export: the result ZIP holds the 3 kept adapters, is written to Drive, and the runtime is released.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
for folder in (SCRIPTS, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from package_colab_v5 import _git_source_info  # noqa: E402
from prepare_sft_v6_colab import PINNED_TOKENIZER_AND_TEMPLATE, verify_candidate  # noqa: E402
from sft_v5_common import BENCHMARKS, read_jsonl, sha256_file, write_bytes_if_changed  # noqa: E402
from sft_v6_common import CANDIDATE_DIR, LOSS_MASK_MODE, V6_MAX_LENGTH  # noqa: E402
from validate_sft_v6 import validate  # noqa: E402

BUNDLE_ZIP = ROOT / "colab" / "kuhp_colab_v6_bundle.zip"
BUNDLE_MANIFEST = ROOT / "colab" / "kuhp_colab_v6_bundle.manifest.json"
NOTEBOOK_PATH = ROOT / "colab" / "colab_finetune_qwen3_4b_v6.ipynb"
BUNDLE_ID = "kuhp-sft-qwen3-4b-colab-v6-lay"
LORA_MODULES = "q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj"
SAVE_STEPS, EVAL_STEPS, PATIENCE, KEEP_ADAPTERS = 50, 100, 3, 3


def check_notebook_syntax(notebook: dict[str, Any]) -> None:
    for index, cell in enumerate(notebook["cells"]):
        if cell.get("cell_type") != "code":
            continue
        lines = ["pass" if line.lstrip().startswith(("%", "!")) else line
                 for line in "".join(cell["source"]).splitlines()]
        ast.parse("\n".join(lines), filename=f"colab_v6_cell_{index}.py")


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise AssertionError(f"Expected one match in the V5 notebook for: {old[:80]}")
    return text.replace(old, new)


GPU_CELL = """!nvidia-smi
import torch
if not torch.cuda.is_available():
    raise RuntimeError('CUDA GPU tidak tersedia. Ubah runtime Colab ke GPU lalu jalankan ulang.')
device = torch.cuda.current_device()
props = torch.cuda.get_device_properties(device)
free_bytes, total_bytes = torch.cuda.mem_get_info(device)
print(f'GPU: {props.name}; total VRAM: {total_bytes / 2**30:.2f} GiB; free: {free_bytes / 2**30:.2f} GiB')
ALLOW_T4 = False  # T4 jauh lebih lambat (perkiraan 8-10 jam); hanya ubah bila A100 dan L4 tidak tersedia.
if 'T4' in props.name and not ALLOW_T4:
    raise RuntimeError('GPU T4 terpilih. Ganti runtime ke A100 (utama) atau L4 (cadangan), lalu jalankan dari atas.')
if total_bytes < 12 * 2**30 or free_bytes < 10 * 2**30:
    raise RuntimeError('VRAM kurang dari ambang 12 GiB total / 10 GiB free. Training belum dijalankan.')
TORCH_VERSION_BEFORE_INSTALL = torch.__version__
print('PyTorch runtime:', TORCH_VERSION_BEFORE_INSTALL, '| CUDA:', torch.version.cuda, '| BF16:', torch.cuda.is_bf16_supported())
"""

PREFLIGHT_CELL = f"""V6_PREFLIGHT = None
OWNER_ACCEPTS_AI_REVIEW = False
if not OWNER_ACCEPTS_AI_REVIEW:
    raise RuntimeError('Pemilik proyek harus menerima data eksperimen V6: ubah OWNER_ACCEPTS_AI_REVIEW=True, lalu jalankan ulang sel ini.')
FINAL = ROOT / 'data/sft/final/v6'
RAG_CHUNKS = ROOT / bundle['training_data']['source_chunks']
V6_ARGS = [
    '--max-length', '{V6_MAX_LENGTH}',
    '--lora-rank', '16',
    '--lora-alpha', '32',
    '--lora-target-modules', '{LORA_MODULES}',
    '--train', str(FINAL / 'train.jsonl'),
    '--valid', str(FINAL / 'valid.jsonl'),
    '--manifest', str(FINAL / 'manifest.json'),
    '--rag-chunks', str(RAG_CHUNKS),
]
result = subprocess.run(
    [sys.executable, '-B', 'scripts/prepare_sft_v6_colab.py', '--model', str(MODEL_DIR), '--accept-ai-review'],
    cwd=str(ROOT), text=True, capture_output=True,
)
print(result.stdout[-6000:])
if result.stderr:
    print(result.stderr[-6000:])
result.check_returncode()
preflight = subprocess.run(
    [sys.executable, '-B', 'scripts/train.py', '--preflight-only', '--model', str(MODEL_DIR), *V6_ARGS],
    cwd=str(ROOT), text=True, capture_output=True,
)
print(preflight.stdout)
if preflight.stderr:
    print(preflight.stderr)
preflight.check_returncode()
V6_PREFLIGHT = json.loads(preflight.stdout)
assert V6_PREFLIGHT['status'] == 'PASS'
assert V6_PREFLIGHT['training_started'] is False
assert V6_PREFLIGHT['loss_mask_mode'] == 'final_assistant_completion_only'
assert V6_PREFLIGHT['lora']['r'] == 16 and V6_PREFLIGHT['lora']['alpha'] == 32
print('PASS: data V6 dan preflight lulus. Lanjut ke sel training.')
"""

EXPORT_CELL = """import hashlib, json, shutil, zipfile
from datetime import datetime, timezone
from google.colab import drive, runtime
def sha256_path(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()
if not audit_config.is_file():
    raise RuntimeError('run_config.json belum ada; belum ada hasil training yang dapat diekspor.')
result = json.loads(audit_config.read_text(encoding='utf-8'))
if result.get('status') != 'completed':
    raise RuntimeError(f"Run belum completed (status={result.get('status')}); hasil belum dibuat.")
trainer_result = result.get('trainer', {})
best_adapter = Path(trainer_result.get('best_adapter_directory', ''))
if not best_adapter.is_dir():
    raise FileNotFoundError(f'Adapter validation-terbaik tidak ditemukan: {best_adapter}')
expected_adapter_hashes = trainer_result.get('best_adapter_artifact_sha256')
actual_adapter_hashes = {p.name: sha256_path(p) for p in sorted(best_adapter.iterdir()) if p.is_file()}
if not expected_adapter_hashes or actual_adapter_hashes != expected_adapter_hashes:
    raise RuntimeError('Hash adapter validation-terbaik tidak cocok dengan run_config.json.')
kept = trainer_result.get('eval_adapters') or []
if not kept:
    raise RuntimeError('Tidak ada adapter evaluasi yang disimpan; periksa run_config.json.')
archive_files = {
    'audit/run_config.json': audit_config,
    'audit/training_log.json': AUDIT_DIR / 'training_log.json',
    'COLAB_BUNDLE.json': ROOT / 'COLAB_BUNDLE.json',
}
for path in sorted(FINAL.iterdir()):
    if path.is_file():
        archive_files[f'data/sft/final/v6/{path.name}'] = path
for path in sorted(best_adapter.iterdir()):
    if path.is_file():
        archive_files[f'best_adapter/{path.name}'] = path
for entry in kept:
    folder = Path(entry['directory'])
    if not folder.is_dir():
        raise FileNotFoundError(f'Adapter evaluasi hilang: {folder}')
    for path in sorted(folder.iterdir()):
        if path.is_file():
            archive_files[f"eval_adapters/step_{entry['step']}/{path.name}"] = path
file_entries = [{'path': name, 'size_bytes': path.stat().st_size, 'sha256': sha256_path(path)} for name, path in sorted(archive_files.items())]
handoff_manifest = {
    'schema_version': 1,
    'handoff_id': f"kuhp-sft-v6-colab-{result['run_id']}",
    'created_at_utc': datetime.now(timezone.utc).isoformat(),
    'run_id': result['run_id'],
    'model_revision': result['data_and_model']['model_revision'],
    'best_global_step': trainer_result.get('best_global_step'),
    'best_validation_loss': trainer_result.get('best_metric'),
    'stopped_early_at_step': trainer_result.get('stopped_early_at_step'),
    'eval_adapters': [{'step': e['step'], 'eval_loss': e['eval_loss']} for e in kept],
    'files': file_entries,
}
handoff_bytes = (json.dumps(handoff_manifest, ensure_ascii=False, indent=2) + '\\n').encode('utf-8')
handoff_dir = attempt / 'handoff'
handoff_dir.mkdir(parents=True, exist_ok=True)
handoff_zip = handoff_dir / f"kuhp-sft-v6-colab-handoff-{result['run_id'][:8]}.zip"
if handoff_zip.exists():
    with zipfile.ZipFile(handoff_zip) as existing:
        if existing.testzip() is not None or 'HANDOFF.json' not in existing.namelist():
            raise RuntimeError(f'ZIP hasil lama rusak; tidak ditimpa otomatis: {handoff_zip}')
        if json.loads(existing.read('HANDOFF.json')).get('run_id') != result['run_id']:
            raise RuntimeError('ZIP hasil yang sudah ada berasal dari run berbeda.')
else:
    # Written under a temporary name first, so a write cut short (quota, disconnect) never leaves a
    # broken ZIP under the final name; running this cell again rebuilds it.
    partial_zip = handoff_zip.with_suffix('.zip.tmp')
    partial_zip.unlink(missing_ok=True)
    with zipfile.ZipFile(partial_zip, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, path in sorted(archive_files.items()):
            archive.write(path, name)
        archive.writestr('HANDOFF.json', handoff_bytes)
    with zipfile.ZipFile(partial_zip) as check:
        if check.testzip() is not None:
            raise RuntimeError('ZIP hasil rusak saat ditulis; jalankan sel ini lagi.')
    partial_zip.replace(handoff_zip)
with zipfile.ZipFile(handoff_zip) as check:
    if check.testzip() is not None:
        raise RuntimeError('ZIP hasil rusak setelah ditulis.')
shared_copy = Path('/content/drive/MyDrive') / handoff_zip.name
shutil.copy2(handoff_zip, shared_copy)
if sha256_path(shared_copy) != sha256_path(handoff_zip):
    raise RuntimeError('Salinan ZIP di MyDrive tidak sama dengan aslinya.')
print('ZIP hasil di Drive:', shared_copy)
print('SHA-256:', sha256_path(shared_copy))
print('Kirim file ini ke pemilik proyek. Runtime GPU akan dilepas agar unit Colab tidak terbuang.')
drive.flush_and_unmount()
DISCONNECT_AFTER_EXPORT = True
if DISCONNECT_AFTER_EXPORT:
    runtime.unassign()
"""


def build_notebook(train_script_sha256: str, counts: dict[str, int], team_rows: int) -> bytes:
    notebook = json.loads((ROOT / "colab" / "colab_finetune_qwen3_4b_v5.ipynb").read_text(encoding="utf-8"))
    cells = notebook["cells"]

    def get(index: int) -> str:
        return "".join(cells[index]["source"])

    def put(index: int, text: str) -> None:
        cells[index]["source"] = text.splitlines(keepends=True)

    total = counts["train"] + counts["valid"]
    put(0, (
        "# Fine-tuning V6 (pertanyaan awam, alur `chat-v11`, LoRA r=16)\n"
        "\n"
        "Unggah `kuhp_colab_v6_bundle.zip` ke folder utama Google Drive (`MyDrive/kuhp_colab_v6_bundle.zip`), "
        "pilih runtime **A100** (cadangan: **L4**), lalu jalankan sel dari atas. Panduan lengkap ada di `V6_RUN_GUIDE.md`.\n"
        "\n"
        f"- **Data:** {counts['train']:,} train dan {counts['valid']:,} validation ({total:,} baris), termasuk "
        f"{team_rows:,} baris dari tabel tanya-jawab tim. Semua baris diperiksa dengan validator aplikasi; "
        "tidak ada soal tes awam atau soal benchmark lama di dalamnya.\n"
        "- **Model:** `Qwen/Qwen3-4B` (revision dipatok), mulai dari base model.\n"
        "- **LoRA:** r=16, alpha=32, dropout 0.05, 7 modul; learning rate 1e-4; batch 1 x gradient accumulation 8; "
        f"maksimal 2 epoch; panjang maksimal {V6_MAX_LENGTH:,} token; loss hanya pada jawaban akhir.\n"
        f"- **Simpan & evaluasi:** checkpoint ke Drive tiap {SAVE_STEPS} step, validation tiap {EVAL_STEPS} step, "
        f"berhenti lebih awal setelah {PATIENCE} validation tanpa perbaikan, dan {KEEP_ADAPTERS} adapter terbaik disimpan "
        "agar pemilik proyek memilih satu dengan soal dev.\n"
        "\n"
        "Data V6 dibuat dengan AI dan aturan tetap; ini bukan review ahli hukum. Sel validasi tidak jalan sebelum "
        "pemilik proyek mengubah `OWNER_ACCEPTS_AI_REVIEW = True`, dan sel training tidak jalan sebelum "
        "`RUN_TRAINING = True`.\n"
    ))

    c1 = get(1)
    c1 = c1.replace("kuhp_colab_v5_bundle.zip", "kuhp_colab_v6_bundle.zip")
    c1 = c1.replace("/content/LLM-AsistenKUHP-v5", "/content/LLM-AsistenKUHP-v6")
    c1 = replace_once(c1, "kuhp-sft-qwen3-4b-colab-v5-conversational", BUNDLE_ID)
    c1 = replace_once(c1, "Bundle bukan dataset V5", "Bundle bukan dataset V6")
    c1 = re.sub(r"expected_train_script_sha256 = '[0-9a-f]+'", f"expected_train_script_sha256 = '{train_script_sha256}'", c1)
    put(1, c1)
    put(3, GPU_CELL)
    put(2, "## Periksa runtime GPU\n\nPakai A100 (utama) atau L4 (cadangan). Sel berhenti bila GPU T4 atau memori GPU kurang dari 12 GiB.\n")
    put(5, replace_once(get(5), "/content/LLM-AsistenKUHP-v5/", "/content/LLM-AsistenKUHP-v6/"))
    put(8, (
        "## Validasi data V6 dan preflight — jalankan sebelum training\n"
        "\n"
        "Pemilik proyek mengubah `OWNER_ACCEPTS_AI_REVIEW = True` bila menerima data eksperimen V6 (bukan review ahli hukum). "
        "Sel ini memeriksa hash paket, prompt `chat-v11`, validator aplikasi untuk setiap baris, tidak adanya soal tes dan soal "
        f"benchmark lama, tidak ada pasal yang ada di train dan validation sekaligus, serta panjang token (maksimal {V6_MAX_LENGTH:,}). "
        "Bobot model belum dimuat di sel ini.\n"
    ))
    put(9, PREFLIGHT_CELL)

    put(10, (
        "## Training dengan checkpoint Drive dan resume\n"
        "\n"
        "Run baru menjalankan uji singkat 2 optimizer step lebih dulu, lalu training penuh dari base model. "
        f"Checkpoint disimpan ke Drive tiap {SAVE_STEPS} step dan validation dihitung tiap {EVAL_STEPS} step. "
        f"Training berhenti sendiri setelah {PATIENCE} validation berturut-turut tanpa loss yang lebih rendah. "
        "Jika runtime putus, sambungkan lagi dengan **GPU yang sama**, jalankan sel dari atas, dan sel ini melanjutkan dari checkpoint terakhir. "
        "Biarkan tab tetap terbuka selama training.\n"
    ))
    c11 = get(11)
    c11 = c11.replace("V5_PREFLIGHT", "V6_PREFLIGHT").replace("*V5_ARGS", "*V6_ARGS")
    c11 = replace_once(c11, "qwen3_4b_v5_conversational", "qwen3_4b_v6_lay")
    c11 = replace_once(c11, "data/sft/final/v5/manifest.json", "data/sft/final/v6/manifest.json")
    c11 = replace_once(
        c11,
        "checkpoint tiap 4 step | validation tiap akhir epoch",
        f"checkpoint tiap {SAVE_STEPS} step | validation tiap {EVAL_STEPS} step | berhenti setelah {PATIENCE} validation tanpa perbaikan",
    )
    c11 = replace_once(
        c11,
        "'--epochs', str(epochs), '--save-steps', '4', '--output', str(OUTPUT_DIR),",
        f"'--epochs', str(epochs), '--save-steps', '{SAVE_STEPS}', '--eval-steps', '{EVAL_STEPS}',\n"
        f"        '--early-stopping-patience', '{PATIENCE}', '--keep-eval-adapters', '{KEEP_ADAPTERS}', '--output', str(OUTPUT_DIR),",
    )
    # A checkpoint whose adapter did not reach Drive before a disconnect is skipped, so resume falls back
    # to the newest checkpoint that is whole.
    c11 = replace_once(
        c11,
        "        if has_optimizer and (candidate / 'scheduler.pt').is_file():\n",
        "        adapter = candidate / 'adapter_model.safetensors'\n"
        "        has_adapter = adapter.is_file() and adapter.stat().st_size > 0 and (candidate / 'adapter_config.json').is_file()\n"
        "        if has_optimizer and has_adapter and (candidate / 'scheduler.pt').is_file():\n",
    )
    put(11, c11)
    put(14, (
        "## Ekspor hasil\n"
        "\n"
        f"Setelah training `completed`, sel ini membuat satu ZIP berisi {KEEP_ADAPTERS} adapter dengan validation loss terendah, "
        "adapter terbaik, `run_config.json`, `training_log.json`, dan manifest hash. ZIP disimpan di folder eksperimen dan disalin ke "
        "`MyDrive/` dengan nama `kuhp-sft-v6-colab-handoff-xxxxxxxx.zip`. Setelah itu runtime GPU dilepas otomatis agar unit tidak terbuang. "
        "Kirim ZIP itu ke pemilik proyek. Tidak ada bobot base model atau state optimizer di dalamnya.\n"
    ))
    put(15, EXPORT_CELL)

    for cell in cells:
        if cell.get("cell_type") == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
    text = json.dumps(notebook, ensure_ascii=False)
    for stale in ("V5_PREFLIGHT", "V5_ARGS", "final/v5", "colab-v5", "LLM-AsistenKUHP-v5"):
        if stale in text:
            raise AssertionError(f"V5 reference left in the V6 notebook: {stale}")
    check_notebook_syntax(notebook)
    return (json.dumps(notebook, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    verify_candidate(CANDIDATE_DIR)
    records = [row for split in ("train", "valid") for row in read_jsonl(CANDIDATE_DIR / f"{split}.jsonl")]
    report, _ = validate(records, None)
    counts = dict(Counter(row["split"] for row in records))
    paths = [
        "requirements-colab.txt",
        "requirements.lock",
        "scripts/train.py",
        "scripts/resume_compatibility.json",
        "scripts/lay_eval_common.py",
        "scripts/sft_v5_common.py",
        "scripts/sft_v6_common.py",
        "scripts/validate_sft_v6.py",
        "scripts/prepare_sft_v5_colab.py",
        "scripts/prepare_sft_v6_colab.py",
        "data/rag/v2/manifest.json",
        "data/rag/v2/chunks.jsonl",
        "data/rag/v2/legal_effects.jsonl",
        "data/eval/lay_dev_v1.jsonl",
        "data/eval/lay_final_v1.jsonl",
        *(f"data/sft/candidate/v6/{name}" for name in
          ("train.jsonl", "valid.jsonl", "validation.json", "build_report.json", "manifest.json")),
        *(f"data/eval/{name}" for name in BENCHMARKS),
        *(f"data/eval/{name.replace('.jsonl', '_manifest.json')}" for name in BENCHMARKS),
        *(p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "src" / "kuhp_assistant").rglob("*.py"))),
    ]
    content = {rel: (ROOT / rel).read_bytes() for rel in paths}
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "bundle_id": BUNDLE_ID,
        "source": _git_source_info(),
        "model": {"repo_id": PINNED_TOKENIZER_AND_TEMPLATE["id"], "revision": PINNED_TOKENIZER_AND_TEMPLATE["revision"]},
        "lora": {"option": "B", "r": 16, "alpha": 32, "dropout": 0.05, "target_modules": LORA_MODULES.split(",")},
        "training": {"save_steps": SAVE_STEPS, "eval_steps": EVAL_STEPS, "early_stopping_patience": PATIENCE,
                     "keep_eval_adapters": KEEP_ADAPTERS, "epochs": 2, "batch_size": 1, "gradient_accumulation": 8,
                     "learning_rate": 1e-4},
        "training_data": {
            "final_manifest": "data/sft/final/v6/manifest.json",
            "candidate_manifest": "data/sft/candidate/v6/manifest.json",
            "source_chunks": "data/rag/v2/chunks.jsonl",
            "prompt_version": report["prompt_version"],
            "loss_mask_mode": LOSS_MASK_MODE,
            "max_length": V6_MAX_LENGTH,
            "counts": counts,
            "rows": report["rows"],
            "rows_by_source": report["rows_by_source"],
            "old_benchmark": {k: v for k, v in report["old_benchmark"].items() if k != "benchmark_hashes"},
            "lay_tests": report["lay_tests"],
            "train_valid_article_overlap": report["train_valid_article_overlap"],
        },
        "files": [{"path": rel, "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for rel, data in sorted(content.items())],
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    unchanged = False
    if BUNDLE_ZIP.exists():
        with zipfile.ZipFile(BUNDLE_ZIP) as archive:
            unchanged = (
                set(archive.namelist()) == set(content) | {"COLAB_BUNDLE.json"}
                and archive.read("COLAB_BUNDLE.json") == manifest_bytes
                and all(archive.read(rel) == data for rel, data in content.items())
            )
    if not unchanged:
        with zipfile.ZipFile(BUNDLE_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for rel, data in sorted(content.items()):
                archive.writestr(rel, data)
            archive.writestr("COLAB_BUNDLE.json", manifest_bytes)
    write_bytes_if_changed(BUNDLE_MANIFEST, manifest_bytes)
    train_sha = hashlib.sha256(content["scripts/train.py"]).hexdigest()
    team_rows = report["rows_by_source"].get("team_table_lay_qa_v1", 0)
    write_bytes_if_changed(NOTEBOOK_PATH, build_notebook(train_sha, counts, team_rows))
    with zipfile.ZipFile(BUNDLE_ZIP) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Corrupted ZIP archive produced")
        for item in manifest["files"]:
            if hashlib.sha256(archive.read(item["path"])).hexdigest() != item["sha256"]:
                raise RuntimeError(f"ZIP member hash mismatch: {item['path']}")
    print(json.dumps({
        "status": "PACKAGED_AND_VERIFIED",
        "bundle_zip": BUNDLE_ZIP.relative_to(ROOT).as_posix(),
        "bundle_bytes": BUNDLE_ZIP.stat().st_size,
        "bundle_sha256": sha256_file(BUNDLE_ZIP),
        "notebook": NOTEBOOK_PATH.relative_to(ROOT).as_posix(),
        "train_script_sha256": train_sha,
        "files": len(manifest["files"]),
        "counts": counts,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
