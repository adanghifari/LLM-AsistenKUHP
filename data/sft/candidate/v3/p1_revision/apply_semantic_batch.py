"""Apply individually authored plans as compact field patches, without dataset rewrites."""
import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
V = H.parent
def rows(p):
    with p.open(encoding='utf-8-sig') as f:
        return [json.loads(l) for l in f if l.strip()]
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def fp(r):
    return hashlib.sha256(json.dumps(r, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
def write_new(p, data):
    with p.open('xb') as f:
        f.write(data)

def load(m):
    rr = {r['id']: r for s in ('train', 'validation', 'test_candidate')
          for r in rows(V/'semantic_revision'/(s+'.jsonl'))}
    for path in [V/'hold_resolution/final_source_patch/record_overlay.corrected.jsonl'] + [H/n for n in m['overlay_apply_order']]:
        for r in rows(path):
            rr[r['id']] = r
    for name in m.get('field_patch_apply_order', []):
        for patch in rows(H/name):
            r = rr[patch['id']]
            assert fp(r) == patch['before_sha256']
            q = r['question']
            assert r['messages'][1]['content'].count(q) == 1
            r['messages'][1]['content'] = r['messages'][1]['content'].replace(q, patch['question'], 1)
            r['question'] = patch['question']
            r['messages'][-1]['content'] = json.dumps(patch['target'], ensure_ascii=False, separators=(',', ':'))
            assert fp(r) == patch['after_sha256']
    return rr

def main():
    number = int(sys.argv[1])
    plan_name = f'batch{number:03d}_semantic_plans.psv'
    m = json.loads((H/'manifest.json').read_text(encoding='utf-8'))
    assert all(sha(H/k) == v for k,v in m['files'].items() if k != Path(__file__).name)
    rr = load(m)
    chunks = {r['chunk_id']: r for r in rows(H/'chunks.corrected.jsonl')}
    work = rows(H/'remaining_p1_after_batch002.jsonl')
    done = {rid for b in m.get('individual_semantic_batches', []) for rid in b['reviewed_ids']}
    selection = [w for w in work if w['id'] not in done][:50]
    plans = [line.split('|') for line in (H/plan_name).read_text(encoding='utf-8').splitlines() if line.strip()]
    assert len(selection) == len(plans) and 0 < len(plans) <= 50
    before_splits = Counter(r['split'] for r in rr.values())
    patches, ledger = [], []
    def previous_entry(reference):
        name, ordinal = reference.lstrip('@').split(':')
        return (ledger if name == f'batch{number:03d}' else rows(H/(name+('_change_ledger.jsonl' if name == 'batch002' else '_semantic_ledger.jsonl'))))[int(ordinal)]
    for w, plan in zip(selection, plans):
        if len(plan) >= 3 and plan[1].startswith('@') and '+' in plan[1]:
            q, refs, reason, *explicit_flags = plan
            entries = [previous_entry(ref) for ref in refs.split('+')]
            assert set(e for entry in entries for e in entry.get('target_evidence_ids',entry.get('supporting_evidence_ids'))) == set(rr[w['id']]['evidence_ids'])
            summary = ' '.join(entry['new_target']['summary'] for entry in entries)
            explicit_flags += [f for entry in entries for f in entry.get('source_quality_flags',[])]
        elif len(plan) >= 2 and plan[1].startswith('@'):
            name, ordinal = plan[1][1:].split(':')
            previous = (ledger if name == f'batch{number:03d}' else rows(H/(name+('_change_ledger.jsonl' if name == 'batch002' else '_semantic_ledger.jsonl'))))[int(ordinal)]
            assert previous.get('target_evidence_ids', previous.get('supporting_evidence_ids')) == rr[w['id']]['evidence_ids']
            q = plan[0]
            summary = previous['new_target']['summary']
            reason = previous['new_target']['reason']
            explicit_flags = previous.get('source_quality_flags', []) + plan[2:]
        else:
            q, summary, reason, *explicit_flags = plan
        old = copy.deepcopy(rr[w['id']]); r = rr[w['id']]
        t = json.loads(r['messages'][-1]['content']); oldt = copy.deepcopy(t)
        assert w['category'] == r['question_type']
        expected = 'needs_facts' if r['question_type'] == 'incomplete_facts' else 'out_of_scope' if r['question_type'] == 'insufficient_evidence' else 'supported'
        assert t['status'] == expected and t['evidence_ids'] == r['evidence_ids']
        assert all(e in {c['evidence_id'] for c in r['context']} for e in t['evidence_ids'])
        for c in r['context']:
            ch = chunks[c['evidence_id']]
            assert ch['text'].strip() in c['text'] and c['source_text_sha256'] == ch['source_text_sha256']
            assert c['text'] in r['messages'][1]['content']
        assert r['messages'][1]['content'].count(r['question']) == 1
        r['messages'][1]['content'] = r['messages'][1]['content'].replace(r['question'], q, 1)
        r['question'] = q
        t.update(summary=summary, reason=reason)
        fact_specs = [s[6:] for s in explicit_flags if s.startswith('facts=')]
        explicit_flags = [s for s in explicit_flags if not s.startswith('facts=')]
        if r['question_type'] == 'incomplete_facts':
            assert len(fact_specs) == 1
            t['missing_facts'] = fact_specs[0].split('~')
            assert 1 <= len(t['missing_facts']) <= 5 and all(s.endswith('?') for s in t['missing_facts'])
        else:
            assert not fact_specs
        r['messages'][-1]['content'] = json.dumps(t, ensure_ascii=False, separators=(',', ':'))
        assert all(chunks[e]['source_excerpt'].strip() not in summary for e in t['evidence_ids'])
        assert all(chunks[e]['source_excerpt'].strip().casefold() not in q.casefold() for e in t['evidence_ids'])
        assert r['context'] == old['context'] and r['evidence_ids'] == old['evidence_ids']
        assert r['split'] == old['split']
        if r['question_type'] != 'incomplete_facts':
            assert t['missing_facts'] == oldt['missing_facts']
        assert r['review_status'] == 'pending_review' and r['training_ready'] is False
        quality_flags = list(explicit_flags)
        if any(c['evidence_id']=='rag-v2:article:582:body:part-1' for c in r['context']):
            quality_flags.append('distractor_582_contains_ocr_footer_artifacts_not_corrected')
        if r['id'].endswith('plain_language-0145'):
            quality_flags.append('source_358_ayat2_exception_wording_requires_primary_verification')
        disposition = 'revised_source_hold' if quality_flags else 'revised_in_draft_pending_independent_review'
        patch = dict(id=r['id'], before_sha256=fp(old), after_sha256=fp(r), question=q, target=t)
        patches.append(patch)
        ledger.append(dict(id=r['id'], batch=number, disposition=disposition,
                           old_question=old['question'],new_question=q,old_target=oldt,new_target=t,
                           before_sha256=fp(old),after_sha256=fp(r),
                           context_evidence_ids=[c['evidence_id'] for c in r['context']],
                           target_evidence_ids=t['evidence_ids'],context_scope_review=reason,
                           source_quality_flags=quality_flags,semantic_review='owner_delegated_ai',
                           independent_legal_review=False,training_ready=False))
    assert len(rr) == len({r['question'].strip().casefold() for r in rr.values()}) == 2000
    assert Counter(r['split'] for r in rr.values()) == before_splits
    names = {}
    for suffix, rs in [('field_patch',patches),('semantic_ledger',ledger)]:
        name = f'batch{number:03d}_{suffix}.jsonl'
        data = ''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rs).encode()
        assert not (H/name).exists()
        names[name] = data
    for name,data in names.items():
        write_new(H/name,data)
        m['files'][name] = hashlib.sha256(data).hexdigest()
    m['files'][plan_name] = sha(H/plan_name)
    m['files'][Path(__file__).name] = sha(Path(__file__))
    m.setdefault('field_patch_apply_order',[]).append(f'batch{number:03d}_field_patch.jsonl')
    m['field_patch_rule']='After all full overlays, apply field_patch_apply_order by ID; verify before_sha256, replace question in user prompt once, set question and serialize target as compact UTF-8 JSON; verify after_sha256. Then globally rebase snapshot_chunks_sha256.'
    entry = dict(batch=number,reviewed_ids=[r['id'] for r in ledger], reviewed=len(ledger),
                 source_holds=[r['id'] for r in ledger if r['source_quality_flags']],
                 revised_without_source_hold=sum(not r['source_quality_flags'] for r in ledger))
    m.setdefault('individual_semantic_batches',[]).append(entry)
    processed = sum(b['reviewed'] for b in m['individual_semantic_batches'])
    m['p1_remaining_rewrite_queue']=728-processed
    m['p1_individual_source_holds'] = [rid for b in m['individual_semantic_batches'] for rid in b['source_holds']]
    m['p1_revised_total']=100+sum(b['revised_without_source_hold'] for b in m['individual_semantic_batches'])
    m['status']='draft_individual_semantic_revision_in_progress'
    (H/'manifest.json').write_bytes((json.dumps(m,indent=2)+'\n').encode())
    assert all(sha(H/k)==v for k,v in m['files'].items())
    replay = load(m)
    assert all(fp(replay[rid]) == fp(rr[rid]) for rid in entry['reviewed_ids'])
    print(json.dumps(dict(batch=number,reviewed=entry['reviewed'],source_holds=entry['source_holds'],remaining=m['p1_remaining_rewrite_queue'],artifact_bytes=sum(map(len,names.values())))))

if __name__=='__main__':
    main()
