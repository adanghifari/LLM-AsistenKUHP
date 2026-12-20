"""Read-only V3 source and production-validator checks; no model or retrieval imports."""
import ast
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from kuhp_assistant.rag_snapshot import Evidence

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8-sig').splitlines() if line.strip()]

def serialized(value):
    return (json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n').encode()

def validators():
    # Compile unmodified production functions, avoiding unrelated eager BM25/model imports.
    ns={'re':re,'json':json,'Article':Evidence,'Evidence':Evidence,'Any':Any}
    for file,name in [('engine.py','validate_model_output'),('chat_engine.py','validate_chat_model_output')]:
        path=ROOT/'src/kuhp_assistant'/file
        tree=ast.parse(path.read_text(encoding='utf-8'))
        fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name)
        exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),ns)
    return ns

def evidence(context):
    return [Evidence(c['evidence_id'],'statute_article','UU-1-2023',str(c['article']),{},
                     c['text'],(),'',(),'verified_source','in_force_as_of_snapshot') for c in context]

def check_records(records, chunks):
    ns=validators(); ids=set(); questions=set(); article_splits=defaultdict(set); checks=Counter()
    for r in records:
        assert r['id'] not in ids;ids.add(r['id'])
        q=re.sub(r'\s+',' ',r['question']).strip().casefold();assert q not in questions;questions.add(q)
        assert [m['role'] for m in r['messages']]==['system','user','assistant']
        t=json.loads(r['messages'][-1]['content'])
        assert set(t)=={'status','summary','reason','missing_facts','evidence_ids'}
        assert t['status']==r['answerability'] and t['evidence_ids']==r['evidence_ids']
        for c in r['context']:
            source=chunks[c['evidence_id']]
            assert c['source_text_sha256']==source['source_text_sha256']
            assert source['text'].strip() in c['text'] and c['text'] in r['messages'][1]['content']
        assert set(r['evidence_ids'])=={c['evidence_id'] for c in r['context'] if c['role']=='gold'}
        es=evidence(r['context'])
        for fn in ('validate_model_output','validate_chat_model_output'):
            ns[fn](t,es,*([r['question']] if fn=='validate_chat_model_output' else []));checks[fn]+=1
        for article in r['source_articles']:article_splits[str(article)].add(r['split'])
    assert all(len(s)==1 for s in article_splits.values())
    # Confirm rejection still works; no monkey-patched validators or weakened guards.
    try:
        ns['validate_model_output'](dict(status='supported',summary='Test',reason='',missing_facts=[],evidence_ids=['invented']),[])
    except ValueError:checks['invented_evidence_negative_control']=1
    else:raise AssertionError('Validator accepted invented evidence')
    return dict(checks)

BENCHMARKS=('benchmark_v1_frozen.jsonl','benchmark_v2_sft_holdout.jsonl','benchmark_v2_behavior_holdout.jsonl')

def overlap(records,chunks):
    articles=set();gold=set();questions=set();hashes={}
    for name in BENCHMARKS:
        path=ROOT/'data/eval'/name;hashes[name]=sha(path)
        for b in rows(path):
            gold.update(b['gold_evidence_ids']);articles.update(map(str,b.get('source_article_ids',[])))
            articles.update(str(chunks[e]['article']) for e in b['gold_evidence_ids'] if e in chunks)
            questions.add(re.sub(r'\s+',' ',b['question']).strip().casefold())
    report=defaultdict(Counter);routing=[]
    for r in records:
        a=bool(set(map(str,r['source_articles']))&articles)
        g=bool(set(r['evidence_ids'])&gold)
        q=re.sub(r'\s+',' ',r['question']).strip().casefold() in questions
        c=any(x['evidence_id'] in gold or str(chunks[x['evidence_id']]['article']) in articles for x in r['context'])
        count=report[r['split']];count['records']+=1
        for label,value in [('article',a),('gold',g),('question',q),('context',c),('any',a or g or q or c)]:count[label]+=int(value)
        if r['split'] in ('train','validation'):assert not (a or g or q or c),r['id']
        else:routing.append(dict(id=r['id'],article_overlap=a,gold_overlap=g,question_overlap=q,context_overlap=c,
                                 use='diagnostic_only',use_for_training_or_checkpoint_selection=False))
    return dict(counts={k:dict(v) for k,v in report.items()},benchmark_hashes=hashes,
                policy='All test_candidate rows diagnostic only; no independent legal test claimed.'),routing
