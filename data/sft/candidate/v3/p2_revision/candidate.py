"""Virtual candidate: P1 overlays/patches, P2 field patches, then exclusions."""
import hashlib
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
P1=HERE.parent/'p1_revision'
sys.path.insert(0,str(P1))
from apply_semantic_batch import load, rows, fp, sha

def base():
    m=json.loads((P1/'manifest.json').read_text(encoding='utf-8'))
    assert all(sha(P1/k)==v for k,v in m['files'].items())
    return load(m)

def candidate(rebase_snapshot=False):
    m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
    assert sha(P1/'manifest.json')==m['parent_p1_manifest_sha256']
    assert all(sha(HERE/k)==v for k,v in m['files'].items())
    rr=base()
    for name in m.get('field_patch_apply_order',[]):
        for p in rows(HERE/name):
            r=rr[p['id']]
            assert fp(r)==p['before_sha256']
            if 'question' in p:
                assert r['messages'][1]['content'].count(r['question'])==1
                r['messages'][1]['content']=r['messages'][1]['content'].replace(r['question'],p['question'],1)
                r['question']=p['question']
            r['messages'][-1]['content']=json.dumps(p['target'],ensure_ascii=False,separators=(',',':'))
            if 'evidence_ids' in p:
                r['evidence_ids']=p['evidence_ids']
            for c in r['context']:
                if c['evidence_id'] in p.get('context_roles',{}):
                    c['role']=p['context_roles'][c['evidence_id']]
            assert fp(r)==p['after_sha256']
    for p in rows(HERE/'exclusions.jsonl'):
        assert p['id'] in rr and fp(rr[p['id']])==p['record_sha256']
        del rr[p['id']]
    if rebase_snapshot:
        source_hash=json.loads((P1/'manifest.json').read_text(encoding='utf-8'))['source_chunks_sha256']
        for r in rr.values():
            r['snapshot_chunks_sha256']=source_hash
    return rr

if __name__=='__main__':
    from collections import Counter
    r=candidate()
    print(json.dumps({'records':len(r),'split_counts':dict(Counter(x['split'] for x in r.values()))}))
