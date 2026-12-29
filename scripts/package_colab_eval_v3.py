"""Bundle V3 inference assets and historical V1/V2 scores, without running models."""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLAB = ROOT / 'colab'
HANDOFF = COLAB / 'kuhp-sft-colab-handoff-132d6a58'
BENCHMARKS = ('benchmark_v2_sft_holdout', 'benchmark_v2_behavior_holdout', 'benchmark_v1_frozen')
HISTORY = {
    'benchmark_v2_sft_holdout': {
        'V1': 'benchmark_v2_sft_holdout_qwen3_4b_finetuned_run.json',
        'V2': 'colab_behavior_v2_776c2996/benchmark_v2_sft_holdout_run.json',
    },
    'benchmark_v2_behavior_holdout': {'V2': 'colab_behavior_v2_776c2996/benchmark_v2_behavior_holdout_run.json'},
    'benchmark_v1_frozen': {'V1': 'benchmark_v1_broad_regression_qwen3_4b_finetuned_run.json'},
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    handoff = json.loads((HANDOFF / 'HANDOFF.json').read_bytes())
    run = json.loads((HANDOFF / 'audit/run_config.json').read_bytes())
    assert run['status'] == 'completed' and run['run_id'] == handoff['run_id']
    files = {}
    for entry in handoff['files']:
        data = (HANDOFF / entry['path']).read_bytes()
        assert len(data) == entry['size_bytes'] and sha(data) == entry['sha256'], entry['path']
        if entry['path'].startswith('best_adapter/'):
            assert sha(data) == run['trainer']['best_adapter_artifact_sha256'][Path(entry['path']).name]
            files['adapter_v3/' + Path(entry['path']).name] = data
    paths = [ROOT/'scripts/evaluate_snapshot.py', ROOT/'scripts/plot_evaluation.py', ROOT/'requirements-colab.txt']
    paths += list((ROOT/'src/kuhp_assistant').rglob('*.py'))
    paths += [p for p in (ROOT/'data/rag/v2').rglob('*') if p.is_file()]
    for stem in BENCHMARKS:
        paths += [ROOT/f'data/eval/{stem}.jsonl', ROOT/f'data/eval/{stem}_manifest.json']
    for path in paths:
        files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    # Match training's native-BF16 check on T4; only the evaluation bundle is patched.
    path = 'src/kuhp_assistant/model.py'
    before = b'torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16'
    after = b'torch.bfloat16 if torch.cuda.get_device_properties(0).major >= 8 and torch.cuda.is_bf16_supported() else torch.float16'
    assert files[path].count(before) == 1
    files[path] = files[path].replace(before, after)
    history = {stem: {version: json.loads((ROOT/'results/evaluation'/name).read_bytes())
                      for version, name in runs.items()} for stem, runs in HISTORY.items()}
    for stem, runs in history.items():
        expected = json.loads(files[f'data/eval/{stem}_manifest.json'])
        for old in runs.values():
            assert old['benchmark_cases_sha256'] == expected['cases_sha256']
            assert old['rag_chunks_sha256'] == expected['corpus_chunks_sha256']
    files['historical_runs.json'] = json.dumps(history, ensure_ascii=False).encode()
    files['v3_run_config.json'] = (HANDOFF/'audit/run_config.json').read_bytes()
    manifest = {'run_id': run['run_id'], 'revision': handoff['model_revision'],
                'files': {name: sha(data) for name, data in sorted(files.items())}}
    manifest_bytes = json.dumps(manifest, indent=2).encode()
    bundle = COLAB/'kuhp_colab_eval_v3.zip'
    with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
        z.writestr('EVAL_BUNDLE.json', manifest_bytes)
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None
        assert all(sha(z.read(name)) == value for name, value in manifest['files'].items())

    cells = []
    def md(s):
        cells.append(dict(cell_type='markdown', metadata={}, source=s.splitlines(keepends=True)))
    def code(s):
        compile(s, '<notebook>', 'exec')
        cells.append(dict(cell_type='code', metadata={}, source=s.splitlines(keepends=True), execution_count=None, outputs=[]))

    md('# Evaluasi V3 vs V1/V2\n\nUpload `kuhp_colab_eval_v3.zip` ke MyDrive, pilih GPU, jalankan dari atas. Tidak ada training. V1/V2 memakai hasil historis; V3 base dan adapter dijalankan berpasangan. Grafik regresi, bukan tes hukum independen. Perbedaan hardware/runtime/prompt historis yang tidak tercatat membatasi perbandingan.')
    code(f'''from pathlib import Path
import hashlib, json, os, sys, subprocess, zipfile
from datetime import datetime, timezone
from google.colab import drive
drive.mount('/content/drive')
ROOT = Path('/content/kuhp-eval-v3')
ZIP = Path('/content/drive/MyDrive/kuhp_colab_eval_v3.zip')
def sha(data): return hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(ZIP) as z:
    raw = z.read('EVAL_BUNDLE.json')
    assert sha(raw) == {sha(manifest_bytes)!r}, 'ZIP bukan pasangan notebook ini'
    manifest = json.loads(raw)
    assert set(z.namelist()) == set(manifest['files']) | {{'EVAL_BUNDLE.json'}}
    for name, digest in manifest['files'].items():
        data = z.read(name)
        assert sha(data) == digest, name
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
os.chdir(ROOT)
os.environ['KUHP_RAG_DATASET_DIR'] = str(ROOT/'data/rag/v2')
os.environ['KUHP_RAG_INDEX_DIR'] = str(ROOT/'data/rag/v2/index')
os.environ['KUHP_EMBED_DEVICE'] = 'cpu'
OUT = Path('/content/drive/MyDrive/kuhp_eval_v3') / datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
OUT.mkdir(parents=True, exist_ok=False)
print('Bundle verified. Results:', OUT)
''')
    code('''import importlib.metadata as metadata
import torch
assert torch.cuda.is_available(), 'Pilih GPU runtime terlebih dahulu'
print(torch.cuda.get_device_name(0))
before = metadata.version('torch')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', str(ROOT/'requirements-colab.txt'),
                'sentence-transformers==6.3.0', 'rank-bm25==0.2.2', 'matplotlib==3.11.2'], check=True)
assert metadata.version('torch') == before, 'PyTorch berubah; cek runtime'
''')
    code('''from huggingface_hub import snapshot_download
MODEL = Path('/content/models/Qwen3-4B')
EMBED = Path('/content/models/multilingual-e5-small')
snapshot_download(repo_id='Qwen/Qwen3-4B', revision=manifest['revision'], local_dir=str(MODEL))
snapshot_download(repo_id='intfloat/multilingual-e5-small', revision='614241f622f53c4eeff9890bdc4f31cfecc418b3', local_dir=str(EMBED))
os.environ['KUHP_EMBED_MODEL'] = str(EMBED)
print('Models ready')
''')
    code('''def evaluate(stem):
    output = OUT / (stem + '.jsonl')
    run_path = OUT / (stem + '_run.json')
    if run_path.exists():
        print('Already completed:', stem)
        return
    subprocess.run([sys.executable, '-u', 'scripts/evaluate_snapshot.py',
                    '--cases', f'data/eval/{stem}.jsonl', '--manifest', f'data/eval/{stem}_manifest.json',
                    '--model', str(MODEL), '--adapter', str(ROOT/'adapter_v3'),
                    '--max-new-tokens', '512', '--output', str(output)], check=True)
    subprocess.run([sys.executable, 'scripts/plot_evaluation.py', str(OUT/(stem+'_metrics.json')),
                    '--output-dir', str(OUT/stem)], check=True)
''')
    md('## Jalankan benchmark satu per satu\n\n148 kasus: pembanding bersama V1 dan V2. 30 kasus: behavior V2. 137 kasus: broad V1. Setiap sel menghasilkan hasil base dan V3. Jika waktu terbatas, prioritaskan 148 kasus.')
    for stem in BENCHMARKS:
        code(f'evaluate({stem!r})')
    md('## Ringkasan dan grafik\n\nN/A berarti tidak ada hasil historis pada suite tersebut. Periksa status, citation recall, dan validation failure bersama. Tidak ada skor hukum manusia. Nilai V1/V2 berasal dari run terpisah; cek apakah skor base berubah.')
    code('''import csv
import matplotlib.pyplot as plt
import numpy as np
history = json.loads((ROOT/'historical_runs.json').read_text())
labels = {'benchmark_v2_sft_holdout': 'Exact lookup (148)', 'benchmark_v2_behavior_holdout': 'Behavior (30)', 'benchmark_v1_frozen': 'Broad (137)'}
metrics = [('status_accuracy', 'Status accuracy'), ('citation_recall', 'Citation recall'), ('validation_failure_rate', 'Validation failure (lower is better)')]
keys = ('benchmark_cases_sha256', 'rag_chunks_sha256', 'model_revision', 'top_k', 'max_new_tokens', 'generation', 'selected_case_ids')
rows = []
for stem, old in history.items():
    p = OUT/(stem+'_run.json')
    if not p.exists(): continue
    current = json.loads(p.read_text())
    for version, run in old.items():
        mismatch = [k for k in keys if run.get(k) != current.get(k)]
        if mismatch:
            print('NOT COMPARABLE', stem, version, mismatch)
            continue
        print('Historical base vs current base:', stem, version, run['metrics']['base']['status_accuracy'], current['metrics']['base']['status_accuracy'])
        rows.append(dict(benchmark=labels[stem], model=version, source='historical', **{k:run['metrics']['finetuned'].get(k) for k,_ in metrics}))
    for name, mode in [('Base', 'base'), ('V3', 'finetuned')]:
        rows.append(dict(benchmark=labels[stem], model=name, source='current', **{k:current['metrics'][mode].get(k) for k,_ in metrics}))
assert rows, 'Run a benchmark first'
with (OUT/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader(); writer.writerows(rows)
for row in rows: print(row)
fig, axes = plt.subplots(1, 3, figsize=(16, 5))
suites = list(dict.fromkeys(r['benchmark'] for r in rows))
versions = ['Base', 'V1', 'V2', 'V3']
colors = ['#64748b', '#4c78a8', '#f58518', '#0f766e']
for ax, (key, title) in zip(axes, metrics):
    x = np.arange(len(suites)); width = 0.19
    for i, (version, color) in enumerate(zip(versions, colors)):
        vals = {r['benchmark']: r[key] for r in rows if r['model']==version and r[key] is not None}
        positions = [j for j,s in enumerate(suites) if s in vals]
        bars = ax.bar(x[positions]+(i-1.5)*width, [100*vals[suites[j]] for j in positions], width, label=version, color=color)
        ax.bar_label(bars, fmt='%.1f', fontsize=7, padding=2)
    ax.set_xticks(x, suites, rotation=20, ha='right'); ax.set_ylim(0, 112)
    ax.set_ylabel('%'); ax.set_title(title); ax.grid(axis='y', alpha=.2); ax.legend()
fig.suptitle('Qwen3-4B: historical V1/V2 vs current V3 (regression; different runtimes)')
fig.tight_layout(); fig.savefig(OUT/'comparison.png', dpi=180); plt.show()
print('Results saved:', OUT)
''')
    nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name='Python 3', language='python', name='python3'), colab=dict(provenance=[])), nbformat=4, nbformat_minor=0)
    (COLAB/'colab_evaluate_v3.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
    print(bundle, bundle.stat().st_size, 'bytes; notebook generated')


if __name__ == '__main__':
    main()
