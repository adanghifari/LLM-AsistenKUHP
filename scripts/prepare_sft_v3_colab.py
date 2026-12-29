"""Validate the reviewed V3 export and materialize training files only inside Colab."""
import argparse
import hashlib
import importlib.metadata
import json
from collections import Counter
from pathlib import Path
from sft_v3_common import ROOT, sha, rows, serialized, check_records, overlap

INPUT=ROOT/'data/sft/candidate/v3_colab'
FINAL=ROOT/'data/sft/final/v3'
MAX_LENGTH=3072

def write(path,value,jsonl=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    data=b''.join(serialized(r) for r in value) if jsonl else (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)

def measure(record,tokenizer,template):
    encoded=tokenizer.apply_chat_template(record['messages'],tokenize=True,return_dict=True,
                                        return_assistant_tokens_mask=True,chat_template=template,truncation=False)
    ids=encoded['input_ids'];mask=encoded.get('assistant_masks',[])
    if len(mask)!=len(ids) or not any(mask):raise ValueError('Missing/nonfunctional assistant-only loss mask: '+record['id'])
    return len(ids),sum(mask)

def check_system_prompt(records, manifest):
    pin = manifest['system_prompt']
    path = ROOT / pin['path']
    assert sha(path) == pin['sha256'], 'V3 system prompt hash mismatch'
    system = path.read_text(encoding='utf-8')
    assert records and all(r['messages'][0]['content'] == system for r in records), 'System prompt drift'
    return system

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',type=Path)
    parser.add_argument('--static-only',action='store_true')
    parser.add_argument('--accept-ai-review',action='store_true',help='Owner explicitly accepts AI-reviewed experimental data; never claims expert review.')
    args=parser.parse_args()
    m=json.loads((INPUT/'manifest.json').read_text())
    for name,entry in m['files'].items():assert sha(ROOT/name)==entry['sha256'],name
    chunks={c['chunk_id']:c for c in rows(ROOT/m['chunks_path'])}
    rr=[r for split in ('train','validation','test_candidate') for r in rows(INPUT/(split+'.jsonl'))]
    checks=check_records(rr,chunks)
    benchmark,routing=overlap(rr,chunks)
    system=check_system_prompt(rr,m)
    report=dict(status='STATIC_PASS_TOKEN_PENDING',records=len(rr),production_function_checks=checks,
                runtime_inference_executed=False,hybrid_retrieval_executed=False,
                independent_legal_review=False,overlap=benchmark,training_started=False,
                system_prompt=m['system_prompt'],runtime_prompt_equivalence_verified=False)
    if args.static_only:
        print(json.dumps(report,ensure_ascii=False,indent=2));return
    if not args.model or not args.model.is_dir():raise SystemExit('--model must point to the pinned local Colab download.')
    if not args.accept_ai_review:raise SystemExit('Owner must acknowledge experimental AI review with --accept-ai-review; legal/expert review remains false.')
    pinned=m['tokenizer_and_template']
    for package,key in [('transformers','transformers_version'),('trl','trl_version')]:
        assert importlib.metadata.version(package)==pinned[key],package+' version differs from the project pin'
    for name,key in [('tokenizer.json','tokenizer_json_sha256'),('tokenizer_config.json','tokenizer_config_sha256')]:
        assert sha(args.model/name)==pinned[key],name+' hash mismatch'
    from kuhp_assistant.model import local_huggingface_revision
    assert local_huggingface_revision(args.model)[0]==pinned['revision'],'Model revision mismatch'
    from transformers import AutoTokenizer
    from trl.chat_template_utils import get_training_chat_template, is_chat_template_stop_token_trained
    tokenizer=AutoTokenizer.from_pretrained(args.model,local_files_only=True)
    template=get_training_chat_template(tokenizer,require_prefix_preservation=False)
    assert hashlib.sha256(template.encode()).hexdigest()==pinned['training_template_sha256'],'Training template drift'
    assert is_chat_template_stop_token_trained(tokenizer,chat_template=template),'Assistant stop token is not trained'
    selected={'train':[],'valid':[]};ledger=[];excluded=[]
    for r in rr:
        count,assistant=measure(r,tokenizer,template)
        decision='diagnostic_only' if r['split']=='test_candidate' else ('excluded_over_budget' if count>MAX_LENGTH else 'selected')
        ledger.append(dict(id=r['id'],split=r['split'],total_tokens=count,assistant_tokens=assistant,decision=decision))
        if decision=='excluded_over_budget':excluded.append(ledger[-1]);continue
        if decision=='diagnostic_only':continue
        r['target_token_count']=count
        r['split']='valid' if r['split']=='validation' else 'train'
        r['review_status']='ai_pre_review_pass';r['reviewer_type']='ai';r['reviewed_by']='owner-delegated-ai'
        r['training_ready']=True
        selected[r['split']].append(r)
    assert selected['train'] and selected['valid'],'Empty train/validation after token filtering'
    report.update(status='PASS_TECHNICAL_OWNER_AI_EXPERIMENT',selected_counts={k:len(v) for k,v in selected.items()},
                  excluded_over_budget=len(excluded),tokenized_records=len(rr),max_length=MAX_LENGTH,
                  training_started=False,independent_test_available=False,
                  pending=['independent legal review','model inference/retrieval evaluation','new independent legal test'])
    for split,rs in selected.items():write(FINAL/(split+'.jsonl'),rs,True)
    write(FINAL/'token_ledger.jsonl',ledger,True);write(FINAL/'excluded_over_budget.jsonl',excluded,True)
    write(FINAL/'validation.json',report);write(FINAL/'diagnostic_routing.jsonl',routing,True)
    system_hash=hashlib.sha256(system.encode()).hexdigest()
    final=dict(dataset_id='kuhp-sft-v3-reviewed',version='3',status='ready_for_training',training_ready=True,
               readiness_scope='Technical owner-delegated-AI experiment; not legal approval or independent evaluation.',
               approval_mode='owner_delegated_ai',owner_accepted_ai_review=True,human_review_performed=False,
               legal_expert_review_performed=False,tokenizer_and_template=pinned,
               files={split+'.jsonl':dict(sha256=sha(FINAL/(split+'.jsonl')),record_count=len(rs)) for split,rs in selected.items()},
               token_budget=dict(trainer_max_length=MAX_LENGTH,measurement='Pinned tokenizer/template, untruncated chat, nonzero assistant masks; full records excluded over budget.'),
               provenance=dict(system_prompt_sha256=system_hash,rag_chunks_sha256=sha(ROOT/m['chunks_path']),
                               candidate_manifest_sha256=sha(INPUT/'manifest.json'),candidate_validation_sha256=sha(FINAL/'validation.json'),
                               rag_chunks_path=m['chunks_path']),
               heldout_test=dict(benchmark_path='data/eval/benchmark_v2_sft_holdout.jsonl',
                                 benchmark_manifest_path='data/eval/benchmark_v2_sft_holdout_manifest.json',record_count=148,
                                 use_for_training_or_checkpoint_selection=False,use='legacy regression only; not newly independent'),
               independent_legal_review=False,independent_test_available=False)
    write(FINAL/'manifest.json',final)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
