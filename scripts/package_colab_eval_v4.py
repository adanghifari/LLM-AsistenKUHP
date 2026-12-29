"""Bundle V4 inference assets, chat-v9 live eval, and historical V1/V2/V3 scores for Colab evaluation."""

from __future__ import annotations

import ast
import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
COLAB = ROOT / "colab"
HANDOFF = COLAB / "kuhp-sft-v4-colab-handoff-b4daf81b"
BENCHMARKS = ("benchmark_v2_sft_holdout", "benchmark_v2_behavior_holdout", "benchmark_v1_frozen")
HISTORY = {
    "benchmark_v2_sft_holdout": {
        "V1": "benchmark_v2_sft_holdout_qwen3_4b_finetuned_run.json",
        "V2": "colab_behavior_v2_776c2996/benchmark_v2_sft_holdout_run.json",
        "V3": "colab_v3_132d6a58/benchmark_v2_sft_holdout_run.json",
    },
    "benchmark_v2_behavior_holdout": {
        "V2": "colab_behavior_v2_776c2996/benchmark_v2_behavior_holdout_run.json",
        "V3": "colab_v3_132d6a58/benchmark_v2_behavior_holdout_run.json",
    },
    "benchmark_v1_frozen": {
        "V1": "benchmark_v1_broad_regression_qwen3_4b_finetuned_run.json",
        "V3": "colab_v3_132d6a58/benchmark_v1_frozen_run.json",
    },
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    handoff = json.loads((HANDOFF / "HANDOFF.json").read_bytes())
    run = json.loads((HANDOFF / "audit" / "run_config.json").read_bytes())
    assert run["status"] == "completed" and run["run_id"] == handoff["run_id"], "V4 handoff run is not completed"

    files: dict[str, bytes] = {}
    for entry in handoff["files"]:
        data = (HANDOFF / entry["path"]).read_bytes()
        assert len(data) == entry["size_bytes"] and sha(data) == entry["sha256"], f"Handoff mismatch: {entry['path']}"
        if entry["path"].startswith("best_adapter/"):
            fname = Path(entry["path"]).name
            assert sha(data) == run["trainer"]["best_adapter_artifact_sha256"][fname], f"Adapter hash mismatch: {fname}"
            files[f"adapter_v4/{fname}"] = data

    paths = [
        ROOT / "scripts" / "evaluate_snapshot.py",
        ROOT / "scripts" / "evaluate_chat_v9.py",
        ROOT / "scripts" / "plot_evaluation.py",
        ROOT / "requirements-colab.txt",
        ROOT / "data" / "eval" / "chat_v9_live_eval.jsonl",
    ]
    paths += sorted((ROOT / "src" / "kuhp_assistant").rglob("*.py"))
    paths += sorted(p for p in (ROOT / "data" / "rag" / "v2").rglob("*") if p.is_file())
    for stem in BENCHMARKS:
        paths += [ROOT / f"data/eval/{stem}.jsonl", ROOT / f"data/eval/{stem}_manifest.json"]
    for path in paths:
        files[path.relative_to(ROOT).as_posix()] = path.read_bytes()

    # Match training's native-BF16 check on T4; only the Colab evaluation bundle copy is patched.
    model_key = "src/kuhp_assistant/model.py"
    before = b"torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16"
    after = b"torch.bfloat16 if torch.cuda.get_device_properties(0).major >= 8 and torch.cuda.is_bf16_supported() else torch.float16"
    assert files[model_key].count(before) == 1, "Unexpected model.py compute_dtype line"
    files[model_key] = files[model_key].replace(before, after)

    history: dict[str, dict[str, Any]] = {
        stem: {
            version: json.loads((ROOT / "results" / "evaluation" / rel).read_bytes())
            for version, rel in runs.items()
        }
        for stem, runs in HISTORY.items()
    }
    for stem, runs in history.items():
        expected = json.loads(files[f"data/eval/{stem}_manifest.json"])
        for ver, old in runs.items():
            assert old["benchmark_cases_sha256"] == expected["cases_sha256"], f"Historical cases hash mismatch: {stem} {ver}"
            assert old["rag_chunks_sha256"] == expected["corpus_chunks_sha256"], f"Historical RAG hash mismatch: {stem} {ver}"

    files["historical_runs.json"] = json.dumps(history, ensure_ascii=False).encode("utf-8")
    files["v4_run_config.json"] = (HANDOFF / "audit" / "run_config.json").read_bytes()

    manifest = {
        "schema_version": 1,
        "bundle_id": "kuhp-eval-qwen3-4b-colab-v4-multitask",
        "run_id": run["run_id"],
        "revision": handoff["model_revision"],
        "files": {name: sha(data) for name, data in sorted(files.items())},
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    bundle = COLAB / "kuhp_colab_eval_v4.zip"
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for name, data in sorted(files.items()):
            zf.writestr(name, data)
        zf.writestr("EVAL_BUNDLE.json", manifest_bytes)

    manifest_path = COLAB / "kuhp_colab_eval_v4.manifest.json"
    manifest_path.write_bytes(manifest_bytes)

    with zipfile.ZipFile(bundle) as zf:
        assert zf.testzip() is None
        assert all(sha(zf.read(name)) == digest for name, digest in manifest["files"].items())

    cells: list[dict[str, Any]] = []

    def md(text: str) -> None:
        cells.append({"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)})

    def code(src: str) -> None:
        ast.parse(src, filename="<colab_eval_v4>")
        cells.append(
            {
                "cell_type": "code",
                "metadata": {},
                "source": src.splitlines(keepends=True),
                "execution_count": None,
                "outputs": [],
            }
        )

    md(
        "# Evaluasi Benchmark V4 vs Base / V1 / V2 / V3\n\n"
        "Unggah `kuhp_colab_eval_v4.zip` ke `MyDrive/kuhp_colab_eval_v4.zip`, pilih runtime GPU (**A100** ~10–15 menit atau **L4/T4**), lalu jalankan sel dari atas ke bawah. **Tidak ada training** di notebook ini.\n\n"
        "- **3 Benchmark beku (315 kasus × 2 mode Base & V4):** Exact lookup (148), Behavior (30), dan Broad (137) menggunakan protokol `evaluate_snapshot.py` yang sama dengan V1–V3 (plus perbaikan RRF zero-score), menghasilkan `comparison.csv`, **`comparison.png` (Base vs V1 vs V2 vs V3 vs V4)**, serta grafik per-benchmark.\n"
        "- **Suite Live Multi-Turn `chat-v9` (10 skenario / 12 turn × 2 mode Base & V4):** mengukur jalur chat website sesungguhnya (router, sapaan/identitas, pencurian HP → Pasal 476, follow-up pencurian ringan → Pasal 478, Pasal 492, OOS) dan menghasilkan **`chat_v9_base_vs_v4.png`**.\n"
        "- **Sel terakhir** mengemas seluruh hasil & grafik menjadi satu ZIP yang langsung diunduh ke komputer lokal Anda.\n\n"
        "Catatan metodologi: V1/V2/V3 memakai hasil historis terarsip; `Base` dan `V4` dijalankan berpasangan pada runtime identik. Metrik otomatis bukan review ahli hukum independen.\n"
    )

    code(
        f"""from pathlib import Path
import hashlib, json, os, sys, subprocess, zipfile
from datetime import datetime, timezone
from google.colab import drive

drive.mount('/content/drive')
ROOT = Path('/content/kuhp-eval-v4')
ZIP = Path('/content/drive/MyDrive/kuhp_colab_eval_v4.zip')
if not ZIP.is_file():
    raise FileNotFoundError(f'Unggah bundle evaluasi terlebih dahulu ke: {{ZIP}}')

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

with zipfile.ZipFile(ZIP) as z:
    raw = z.read('EVAL_BUNDLE.json')
    assert sha(raw) == {sha(manifest_bytes)!r}, 'ZIP bukan pasangan notebook evaluasi V4 ini.'
    manifest = json.loads(raw)
    assert set(z.namelist()) == set(manifest['files']) | {{'EVAL_BUNDLE.json'}}
    for name, digest in manifest['files'].items():
        data = z.read(name)
        assert sha(data) == digest, f'Hash mismatch: {{name}}'
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

os.chdir(ROOT)
os.environ['KUHP_RAG_DATASET_DIR'] = str(ROOT / 'data/rag/v2')
os.environ['KUHP_RAG_INDEX_DIR'] = str(ROOT / 'data/rag/v2/index')
os.environ['KUHP_EMBED_DEVICE'] = 'cpu'
RUN_STAMP = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
OUT = Path('/content/drive/MyDrive/kuhp_eval_v4') / RUN_STAMP
OUT.mkdir(parents=True, exist_ok=False)
print('Bundle V4 eval terverifikasi:', len(manifest['files']), 'file')
print('Folder output Drive:', OUT)
"""
    )

    code(
        """import importlib.metadata as metadata
import torch

assert torch.cuda.is_available(), 'Pilih runtime GPU (A100/L4/T4) terlebih dahulu.'
print('GPU:', torch.cuda.get_device_name(0), '| CC:', torch.cuda.get_device_capability(0))
before = metadata.version('torch')
subprocess.run(
    [
        sys.executable, '-m', 'pip', 'install', '-r', str(ROOT / 'requirements-colab.txt'),
        'sentence-transformers==6.3.0', 'rank-bm25==0.2.2', 'matplotlib==3.11.2',
    ],
    check=True,
)
assert metadata.version('torch') == before, 'Versi PyTorch berubah; periksa runtime.'
print('Dependensi evaluasi siap.')
"""
    )

    code(
        """from huggingface_hub import snapshot_download

MODEL = Path('/content/models/Qwen3-4B')
EMBED = Path('/content/models/multilingual-e5-small')
snapshot_download(repo_id='Qwen/Qwen3-4B', revision=manifest['revision'], local_dir=str(MODEL))
snapshot_download(repo_id='intfloat/multilingual-e5-small', revision='614241f622f53c4eeff9890bdc4f31cfecc418b3', local_dir=str(EMBED))
os.environ['KUHP_EMBED_MODEL'] = str(EMBED)
print('Base model Qwen3-4B dan embedding E5 siap.')
"""
    )

    code(
        """def evaluate(stem: str) -> None:
    output = OUT / f'{stem}.jsonl'
    run_path = OUT / f'{stem}_run.json'
    if run_path.exists():
        print('Sudah selesai sebelumnya:', stem)
        return
    subprocess.run(
        [
            sys.executable, '-u', 'scripts/evaluate_snapshot.py',
            '--cases', f'data/eval/{stem}.jsonl',
            '--manifest', f'data/eval/{stem}_manifest.json',
            '--model', str(MODEL),
            '--adapter', str(ROOT / 'adapter_v4'),
            '--max-new-tokens', '512',
            '--output', str(output),
        ],
        check=True,
    )
    subprocess.run(
        [
            sys.executable, 'scripts/plot_evaluation.py',
            str(OUT / f'{stem}_metrics.json'),
            '--output-dir', str(OUT / stem),
        ],
        check=True,
    )
"""
    )

    md(
        "## Jalankan 3 benchmark beku (Base vs V4)\n\n"
        "- **148 kasus (`benchmark_v2_sft_holdout`)**: Exact lookup (pembanding bersama Base, V1, V2, V3, V4).\n"
        "- **30 kasus (`benchmark_v2_behavior_holdout`)**: Behavior `needs_facts` & `out_of_scope` (Base, V2, V3, V4).\n"
        "- **137 kasus (`benchmark_v1_frozen`)**: Broad regression (Base, V1, V3, V4).\n"
    )
    for stem in BENCHMARKS:
        code(f"evaluate({stem!r})")

    md(
        "## Jalankan evaluasi live multi-turn `chat-v9` (Base vs V4)\n\n"
        "Menguji jalur `ChatEngine` website sesungguhnya (Stage 1 Router + Retrieval + Stage 2 semi-formal, 10 skenario / 12 turn) pada **Base** dan **V4** secara berpasangan."
    )
    code(
        """chat_v9_base = OUT / 'chat_v9_base.json'
chat_v9_v4 = OUT / 'chat_v9_v4.json'
if not chat_v9_base.exists():
    subprocess.run(
        [
            sys.executable, '-u', 'scripts/evaluate_chat_v9.py',
            '--cases', 'data/eval/chat_v9_live_eval.jsonl',
            '--model', str(MODEL), '--base-only', '--max-new-tokens', '512',
            '--output', str(chat_v9_base),
        ],
        check=True,
    )
if not chat_v9_v4.exists():
    subprocess.run(
        [
            sys.executable, '-u', 'scripts/evaluate_chat_v9.py',
            '--cases', 'data/eval/chat_v9_live_eval.jsonl',
            '--model', str(MODEL), '--adapter', str(ROOT / 'adapter_v4'), '--max-new-tokens', '512',
            '--output', str(chat_v9_v4),
        ],
        check=True,
    )
base_rep = json.loads(chat_v9_base.read_text(encoding='utf-8'))
v4_rep = json.loads(chat_v9_v4.read_text(encoding='utf-8'))
print(f"chat-v9 Base: cases={base_rep['passed_cases']}/{base_rep['case_count']}, turns={base_rep['passed_turns']}/{base_rep['turn_count']}")
print(f"chat-v9 V4  : cases={v4_rep['passed_cases']}/{v4_rep['case_count']}, turns={v4_rep['passed_turns']}/{v4_rep['turn_count']}")
"""
    )

    md(
        "## Ringkasan dan Grafik Perbandingan (Base vs V1 vs V2 vs V3 vs V4)\n\n"
        "Menghasilkan `comparison.csv`, **`comparison.png`** (3 benchmark beku lintas Base–V4), dan **`chat_v9_base_vs_v4.png`** (perbandingan langsung jalur chat website)."
    )
    code(
        """import csv
import matplotlib.pyplot as plt
import numpy as np

history = json.loads((ROOT / 'historical_runs.json').read_text(encoding='utf-8'))
labels = {
    'benchmark_v2_sft_holdout': 'Exact lookup (148)',
    'benchmark_v2_behavior_holdout': 'Behavior (30)',
    'benchmark_v1_frozen': 'Broad (137)',
}
metrics = [
    ('status_accuracy', 'Status accuracy (%)'),
    ('citation_recall', 'Citation recall (%)'),
    ('validation_failure_rate', 'Validation failure (%, lower is better)'),
]
keys = ('benchmark_cases_sha256', 'rag_chunks_sha256', 'model_revision', 'top_k', 'max_new_tokens', 'generation', 'selected_case_ids')

rows = []
for stem, old in history.items():
    p = OUT / f'{stem}_run.json'
    if not p.exists():
        continue
    current = json.loads(p.read_text(encoding='utf-8'))
    for version, run in old.items():
        mismatch = [k for k in keys if run.get(k) != current.get(k)]
        if mismatch:
            print('NOT COMPARABLE', stem, version, mismatch)
            continue
        rows.append(
            dict(
                benchmark=labels[stem],
                model=version,
                source='historical',
                **{k: run['metrics']['finetuned'].get(k) for k, _ in metrics},
            )
        )
    for name, mode in [('Base', 'base'), ('V4', 'finetuned')]:
        rows.append(
            dict(
                benchmark=labels[stem],
                model=name,
                source='current',
                **{k: current['metrics'][mode].get(k) for k, _ in metrics},
            )
        )

assert rows, 'Jalankan minimal satu benchmark terlebih dahulu.'
with (OUT / 'comparison.csv').open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

print('=== Ringkasan comparison.csv ===')
for row in rows:
    print(row)

fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))
suites = list(dict.fromkeys(r['benchmark'] for r in rows))
versions = ['Base', 'V1', 'V2', 'V3', 'V4']
colors = ['#64748b', '#4c78a8', '#f58518', '#0f766e', '#7c3aed']
width = 0.155
for ax, (key, title) in zip(axes, metrics):
    x = np.arange(len(suites))
    for i, (version, color) in enumerate(zip(versions, colors)):
        vals = {r['benchmark']: r[key] for r in rows if r['model'] == version and r[key] is not None}
        positions = [j for j, s in enumerate(suites) if s in vals]
        if not positions:
            continue
        bars = ax.bar(
            x[positions] + (i - 2.0) * width,
            [100.0 * vals[suites[j]] for j in positions],
            width,
            label=version,
            color=color,
        )
        ax.bar_label(bars, fmt='%.1f', fontsize=6.5, padding=2)
    ax.set_xticks(x, suites, rotation=18, ha='right')
    ax.set_ylim(0, 114)
    ax.set_ylabel('%')
    ax.set_title(title)
    ax.grid(axis='y', alpha=0.2)
    ax.legend(fontsize=8)
fig.suptitle('Qwen3-4B: Base vs Historical V1/V2/V3 vs Current V4 (3 Frozen Benchmarks)')
fig.tight_layout()
fig.savefig(OUT / 'comparison.png', dpi=180)
plt.show()

if (OUT / 'chat_v9_base.json').exists() and (OUT / 'chat_v9_v4.json').exists():
    b = json.loads((OUT / 'chat_v9_base.json').read_text(encoding='utf-8'))
    v = json.loads((OUT / 'chat_v9_v4.json').read_text(encoding='utf-8'))
    def _val_fail_rate(rep):
        turns = [t for c in rep['cases'] for t in c['turns']]
        return 100.0 * sum(1 for t in turns if t['status'] == 'validation_failed') / max(len(turns), 1)
    cat_labels = ['Case pass (%)', 'Turn pass (%)', 'Validation failure\\n(%, lower better)']
    b_vals = [100.0 * b['passed_cases'] / b['case_count'], 100.0 * b['passed_turns'] / b['turn_count'], _val_fail_rate(b)]
    v_vals = [100.0 * v['passed_cases'] / v['case_count'], 100.0 * v['passed_turns'] / v['turn_count'], _val_fail_rate(v)]
    fig2, ax2 = plt.subplots(figsize=(8.5, 4.8))
    x2 = np.arange(len(cat_labels))
    w2 = 0.34
    bars_b = ax2.bar(x2 - w2 / 2, b_vals, w2, label='Base (chat-v9)', color='#64748b')
    bars_v = ax2.bar(x2 + w2 / 2, v_vals, w2, label='V4 (chat-v9)', color='#7c3aed')
    ax2.bar_label(bars_b, fmt='%.1f', padding=3, fontsize=9)
    ax2.bar_label(bars_v, fmt='%.1f', padding=3, fontsize=9)
    ax2.set_xticks(x2, cat_labels)
    ax2.set_ylim(0, 114)
    ax2.set_ylabel('%')
    ax2.set_title('Live Multi-Turn Website Chat (chat-v9): Base vs V4')
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend()
    fig2.tight_layout()
    fig2.savefig(OUT / 'chat_v9_base_vs_v4.png', dpi=180)
    plt.show()
print('Grafik tersimpan di:', OUT)
"""
    )

    md("## Ekspor seluruh hasil & grafik ke komputer lokal")
    code(
        """from google.colab import files

archive_path = OUT.parent / f'kuhp-eval-v4-{RUN_STAMP}.zip'
with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to(OUT).as_posix())
print('Arsip evaluasi siap:', archive_path, '|', archive_path.stat().st_size, 'bytes')
files.download(str(archive_path))
"""
    )

    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "colab": {"provenance": []},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path = COLAB / "colab_evaluate_v4.ipynb"
    nb_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "EVAL_PACKAGED_AND_VERIFIED",
                "bundle_zip": bundle.relative_to(ROOT).as_posix(),
                "bundle_bytes": bundle.stat().st_size,
                "bundle_sha256": sha(bundle.read_bytes()),
                "bundle_manifest": manifest_path.relative_to(ROOT).as_posix(),
                "notebook": nb_path.relative_to(ROOT).as_posix(),
                "bundled_file_count": len(files),
                "historical_versions_included": {stem: sorted(runs) for stem, runs in history.items()},
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
