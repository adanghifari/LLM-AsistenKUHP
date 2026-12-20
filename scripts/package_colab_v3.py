"""Prepare the reviewed V3 bundle/notebook without tokenizing or starting training locally."""
import ast
import copy
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from sft_v3_common import ROOT, BENCHMARKS, sha, rows, serialized, digest, check_records, overlap

P2=ROOT/'data/sft/candidate/v3/p2_revision'
PREP=P2.parent/'colab_preparation'
sys.path.insert(0,str(P2))
from candidate import candidate, base

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)

def make_notebook():
    notebook=json.loads((ROOT/'colab/colab_finetune_qwen3_4b.ipynb').read_text(encoding='utf-8'))
    cells=notebook['cells']
    def setcell(i,s):cells[i]['source']=s.splitlines(keepends=True)
    def get(i):return ''.join(cells[i]['source'])
    setcell(0,'# Fine-tuning V3 — Anda yang menjalankan\n\nUnggah `kuhp_colab_v3_bundle.zip` ke MyDrive. Paket berisi 1.506 kandidat train dan 177 validation sebelum filter 3.072 token. 185 test_candidate hanya diagnostik. Model tetap Qwen3-4B base; ini bukan melanjutkan adapter V2.\n\nJalankan sel persiapan dari atas, periksa laporan token/preflight, kemudian jalankan sel training sendiri. `RUN_TRAINING=False` mencegah Run all langsung memulai training. Review AI bukan review hukum independen.\n')
    s=get(1).replace('kuhp_colab_training_bundle.zip','kuhp_colab_v3_bundle.zip').replace("Path('/content/LLM-AsistenKUHP')","Path('/content/LLM-AsistenKUHP-v3')").replace('/content/LLM-AsistenKUHP\n','/content/LLM-AsistenKUHP-v3\n')
    s=s.replace('kuhp-sft-qwen3-4b-colab-v2-behavior','kuhp-sft-qwen3-4b-colab-v3-reviewed').replace('Bundle bukan dataset behavior v2','Bundle bukan dataset V3')
    s=re.sub(r"expected_train_script_sha256 = '[0-9a-f]+'","expected_train_script_sha256 = '"+sha(ROOT/'scripts/train.py')+"'",s);setcell(1,s)
    setcell(5,get(5).replace('/content/LLM-AsistenKUHP/','/content/LLM-AsistenKUHP-v3/'))
    setcell(6,'## Unduh base model yang dipin\n\nUnduhan hanya berlangsung di runtime Colab. Belum ada training di sel ini.\n')
    s=get(7);s=s[:s.index('preflight = subprocess.run')];setcell(7,s)
    gate='''## Validasi V3 dan preflight — jalankan sebelum training

Set `OWNER_ACCEPTS_AI_REVIEW=True` jika Anda menerima dataset eksperimen hasil review AI. Ini tidak menyatakan ada review ahli hukum. Sel ini memvalidasi hash, sumber, kedua validator produksi, overlap benchmark, tokenizer/template pinned dan assistant-only mask; record lebih dari 3.072 token dikeluarkan utuh. Periksa jumlah terpilih dan excluded sebelum lanjut. Tidak ada bobot model yang dimuat untuk training di sel ini.
'''
    code='''V3_PREFLIGHT = None
OWNER_ACCEPTS_AI_REVIEW = False
if not OWNER_ACCEPTS_AI_REVIEW:
    raise RuntimeError('Ubah OWNER_ACCEPTS_AI_REVIEW=True bila menerima review AI untuk eksperimen V3, lalu jalankan ulang sel ini.')
FINAL = ROOT / 'data/sft/final/v3'
RAG_CHUNKS = ROOT / bundle['training_data']['source_chunks']
V3_ARGS = ['--max-length', '3072', '--train', str(FINAL/'train.jsonl'), '--valid', str(FINAL/'valid.jsonl'),
           '--manifest', str(FINAL/'manifest.json'), '--rag-chunks', str(RAG_CHUNKS)]
result = subprocess.run([sys.executable, '-B', 'scripts/prepare_sft_v3_colab.py', '--model', str(MODEL_DIR), '--accept-ai-review'], cwd=str(ROOT), text=True, capture_output=True)
print(result.stdout)
if result.stderr: print(result.stderr)
result.check_returncode()
preflight = subprocess.run([sys.executable, '-B', 'scripts/train.py', '--preflight-only', '--model', str(MODEL_DIR), *V3_ARGS], cwd=str(ROOT), text=True, capture_output=True)
print(preflight.stdout)
if preflight.stderr: print(preflight.stderr)
preflight.check_returncode()
V3_PREFLIGHT = json.loads(preflight.stdout)
assert V3_PREFLIGHT['status']=='PASS' and V3_PREFLIGHT['training_started'] is False
print('Periksa token_ledger/excluded_over_budget dan jumlah train/valid sebelum mengaktifkan sel training.')
'''
    s=get(9).replace('qwen3_4b_behavior_v2','qwen3_4b_v3_reviewed').replace('data/sft/final/v2/manifest.json','data/sft/final/v3/manifest.json')
    needle="'scripts/train.py', '--model', str(MODEL_DIR),"
    assert s.count(needle)==2;s=s.replace(needle,needle+' *V3_ARGS,')
    s="RUN_TRAINING = False\nif not RUN_TRAINING:\n    raise RuntimeError('Periksa laporan/preflight dahulu; ubah RUN_TRAINING=True untuk menjalankan smoke dan full training sendiri.')\nassert V3_PREFLIGHT['status']=='PASS'\n"+s;setcell(9,s)
    setcell(8,get(8).replace('Training penuh memakai dua epoch','Aktifkan `RUN_TRAINING=True` hanya setelah laporan V3 dan preflight lulus. Sel ini menjalankan smoke dua step lalu full run. Training penuh memakai dua epoch'))
    s=get(13);needle="for path in sorted(best_adapter.iterdir()):"
    s=s.replace(needle,"for path in sorted(FINAL.iterdir()):\n    if path.is_file(): archive_files[f'data/sft/final/v3/{path.name}'] = path\n"+needle)
    setcell(13,s)
    cells[8:8]=[dict(cell_type='markdown',metadata={},source=gate.splitlines(keepends=True)),
                dict(cell_type='code',metadata={},execution_count=None,outputs=[],source=code.splitlines(keepends=True))]
    for c in cells:
        if c['cell_type']=='code':c['execution_count']=None;c['outputs']=[]
    return (json.dumps(notebook,ensure_ascii=False,indent=1)+'\n').encode()

def main():
    original=candidate();rr=copy.deepcopy(original);prior=base();patches=[]
    restore=['sft-v3-train-exact_article_lookup-'+n for n in ('0044','0074','0103','0283')]
    fix_reason=['sft-v3-train-conceptual_explanation-0160','sft-v3-train-incomplete_facts-0173']
    fixes=restore+fix_reason+['sft-v3-train-incomplete_facts-0211']
    for rid in fixes:
        r=rr[rid];t=json.loads(r['messages'][-1]['content']);roles={}
        if rid in restore:
            r['evidence_ids']=prior[rid]['evidence_ids'];t['evidence_ids']=r['evidence_ids']
            for c in r['context']:
                if c['evidence_id'] in r['evidence_ids']:c['role']='gold';roles[c['evidence_id']]='gold'
            why='Restore cited cross-reference evidence present in context to satisfy production chat validator; literal quote unchanged.'
        elif rid in fix_reason:
            t['reason']='Ayat yang tersedia membatasi jenis sanksi bagi anak di bawah usia tersebut; ketentuan usia lain tidak dijelaskan oleh bukti ini.'
            why='Remove unsupported numeric age from another provision, not supplied in context.'
        else:
            t['summary']='Pasal 521 ayat (2) mengatur ancaman pidana khusus jika perbuatan yang dirujuk mengakibatkan kerugian sebesar Rp500.000,00 atau kurang.'
            why='Keep the sourced loss threshold; separate punctuation from monetary literal for production parser.'
        r['messages'][-1]['content']=json.dumps(t,ensure_ascii=False,separators=(',',':'))
        p=dict(id=rid,before_sha256=digest(original[rid]),after_sha256=digest(r),target=t,rationale=why)
        if roles:p.update(evidence_ids=r['evidence_ids'],context_roles=roles)
        patches.append(p)
    assert {rid for rid in rr if rr[rid]!=original[rid]}==set(fixes)
    chunks_path=P2.parent/'p1_revision/chunks.corrected.jsonl'
    chunks={c['chunk_id']:c for c in rows(chunks_path)}
    checks=check_records(list(rr.values()),chunks);benchmark,routing=overlap(list(rr.values()),chunks)
    for r in rr.values():r['snapshot_chunks_sha256']=sha(chunks_path)
    write(PREP/'field_patch.jsonl',b''.join(serialized(p) for p in patches))
    summary=dict(parent_p2_manifest_sha256=sha(P2/'manifest.json'),records=len(rr),
                 split_counts=dict(Counter(r['split'] for r in rr.values())),runtime_compatibility_fixes=7,
                 production_function_checks=checks,validator_loading='Unmodified production functions executed via AST; full application/model imports not executed.',
                 benchmark_overlap=benchmark,training_started=False,token_validation='pending_in_colab',
                 model_inference='not_executed',independent_legal_review=False,training_ready=False)
    write(PREP/'validation.json',(json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode())
    write(PREP/'diagnostic_routing.jsonl',b''.join(serialized(r) for r in routing))
    prep=dict(status='prepared_for_user_executed_colab_validation',training_ready=False,
              parent_p2_manifest_sha256=sha(P2/'manifest.json'),files={p.name:sha(p) for p in [PREP/'field_patch.jsonl',PREP/'validation.json',PREP/'diagnostic_routing.jsonl']})
    write(PREP/'manifest.json',(json.dumps(prep,ensure_ascii=False,indent=2)+'\n').encode())
    content={}
    names=['requirements-colab.txt','requirements.lock','scripts/train.py','scripts/resume_compatibility.json',
           'scripts/sft_v3_common.py','scripts/prepare_sft_v3_colab.py','data/sft/final/v2/manifest.json']
    names += ['data/eval/'+n for n in BENCHMARKS]+['data/eval/'+n.replace('.jsonl','_manifest.json') for n in BENCHMARKS]
    names += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'src/kuhp_assistant').rglob('*.py'))]
    names += [p.relative_to(ROOT).as_posix() for p in sorted(PREP.glob('*.json*'))]
    for name in names:content[name]=(ROOT/name).read_bytes()
    source_name='data/rag/v3_sft/chunks.jsonl';content[source_name]=chunks_path.read_bytes()
    for split in ('train','validation','test_candidate'):
        content['data/sft/candidate/v3_colab/'+split+'.jsonl']=b''.join(serialized(r) for r in rr.values() if r['split']==split)
    prompts={r['messages'][0]['content'] for r in rr.values()}
    assert len(prompts)==1, 'V3 candidate has inconsistent system prompts'
    prompt_path='data/sft/candidate/v3_colab/system_prompt.txt'
    content[prompt_path]=next(iter(prompts)).encode('utf-8')
    prompt_pin=dict(path=prompt_path,sha256=hashlib.sha256(content[prompt_path]).hexdigest(),
                    scope='Frozen reviewed V3 dataset prompt; runtime prompt equivalence not verified.')
    pinned=json.loads((ROOT/'data/sft/final/v2/manifest.json').read_text())['tokenizer_and_template']
    input_manifest=dict(status='reviewed_draft_token_validation_pending',training_ready=False,
                        parent_p2_manifest_sha256=sha(P2/'manifest.json'),preparation_manifest_sha256=sha(PREP/'manifest.json'),
                        chunks_path=source_name,tokenizer_and_template=pinned,system_prompt=prompt_pin,
                        files={name:dict(sha256=hashlib.sha256(data).hexdigest(),size_bytes=len(data)) for name,data in content.items()})
    content['data/sft/candidate/v3_colab/manifest.json']=(json.dumps(input_manifest,ensure_ascii=False,indent=2)+'\n').encode()
    bundle=dict(schema_version=1,bundle_id='kuhp-sft-qwen3-4b-colab-v3-reviewed',source=dict(commit=None,working_tree_dirty=True),
                model=dict(repo_id='Qwen/Qwen3-4B',revision=pinned['revision']),
                training_data=dict(final_manifest='data/sft/final/v3/manifest.json',source_chunks=source_name,counts_before_token_filter=summary['split_counts']),
                files=[dict(path=name,size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest()) for name,data in sorted(content.items())])
    manifest_data=(json.dumps(bundle,ensure_ascii=False,indent=2)+'\n').encode()
    dest=ROOT/'colab/kuhp_colab_v3_bundle.zip'
    unchanged=False
    if dest.exists():
        with zipfile.ZipFile(dest) as z:
            unchanged=(set(z.namelist())==set(content)|{'COLAB_BUNDLE.json'} and
                       z.read('COLAB_BUNDLE.json')==manifest_data and
                       all(z.read(name)==data for name,data in content.items()))
    if not unchanged:
        with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for name,data in sorted(content.items()):z.writestr(name,data)
            z.writestr('COLAB_BUNDLE.json',manifest_data)
    write(ROOT/'colab/kuhp_colab_v3_bundle.manifest.json',manifest_data)
    write(ROOT/'colab/colab_finetune_qwen3_4b_v3.ipynb',make_notebook())
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for item in bundle['files']:assert hashlib.sha256(z.read(item['path'])).hexdigest()==item['sha256']
    print(json.dumps(dict(bundle=str(dest.relative_to(ROOT)),bytes=dest.stat().st_size,sha256=sha(dest),
                          notebook='colab/colab_finetune_qwen3_4b_v3.ipynb',summary=summary),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
