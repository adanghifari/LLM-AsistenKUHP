"""Replay the individually authored P2 decisions without materializing full splits."""
import copy
import json
import re
from collections import Counter, defaultdict
from candidate import HERE, P1, base, candidate, rows, fp, sha
from finalize_semantic_review import QUALITY

def write(name, value, jsonl=False):
    text=(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in value)
          if jsonl else json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    path=HERE/name
    if not path.exists() or path.read_text(encoding='utf-8')!=text:
        path.write_text(text,encoding='utf-8',newline='\n')

def main():
    original=base(); current=copy.deepcopy(original)
    work=[x for x in rows(P1.parent/'p1_p2_review/review_ledger.jsonl') if x['priority']=='P2']
    assert len(work)==265
    chunks={x['chunk_id']:x for x in rows(P1/'chunks.corrected.jsonl')}
    exclusions=[x for x in rows(HERE/'exclusions.jsonl') if x['stage']=='P1']
    removed={x['id'] for x in exclusions}; reasons={}; plans={}
    for line in (HERE/'plans.psv').read_text(encoding='utf-8').splitlines():
        parts=line.split('|'); index=int(parts.pop(0)); assert index not in plans
        plans[index]=parts
    for i,w in enumerate(work):
        r=original[w['id']]
        bad=[c['evidence_id'] for c in r['context'] if c['evidence_id'] in QUALITY]
        if bad: reasons[r['id']]=['source_quality:'+e+':'+QUALITY[e] for e in bad]
        if i in plans and (plans[i][0]=='DROP' or plans[i][-1]=='DROP'):
            reasons[r['id']]=['incomplete_relevant_exception_context:Pasal_410']
    # Redundancy requires identical requested provision, literal answer AND context.
    groups=defaultdict(list)
    def exact_key(r):
        t=json.loads(r['messages'][-1]['content'])
        return (r['split'],r['evidence_ids'][0],t['summary'],r['context_method'],
                json.dumps(r['context'],ensure_ascii=False,sort_keys=True))
    p2ids={w['id'] for w in work}
    for r in original.values():
        if r['id'] not in removed and r['id'] not in reasons and r['question_type']=='exact_article_lookup':
            groups[exact_key(r)].append(r['id'])
    keepers={}
    for group in groups.values():
        keeper=min(group,key=lambda rid:(rid in p2ids,'pilot' in rid,rid))
        for rid in group:
            if rid!=keeper and rid in p2ids:
                reasons[rid]=['redundant_exact_task_same_literal_and_context'];keepers[rid]=keeper
    patches=[]; ledger=[]
    for i,w in enumerate(work):
        rid=w['id']; old=original[rid]; r=current[rid]; t=json.loads(r['messages'][-1]['content'])
        note='Existing question and target distinguish the requested definition, boundary, hypothetical or clarification from same-source peers.'
        if rid in reasons:
            p=dict(id=rid,stage='P2',reason_codes=reasons[rid],record_sha256=fp(old),action='exclude_from_candidate')
            if rid in keepers: p['retained_equivalent_id']=keepers[rid]
            exclusions.append(p);removed.add(rid)
            ledger.append(dict(index=i,id=rid,decision='excluded',reason_codes=reasons[rid],before_sha256=fp(old),retained_equivalent_id=keepers.get(rid)))
            continue
        roles={}
        if r['question_type']=='exact_article_lookup':
            assert t['summary'].strip()==chunks[r['evidence_ids'][0]]['source_excerpt'].strip()
            note='Literal quote matches primary evidence; context-distinct variants retained.'
            if len(r['evidence_ids'])>1:
                roles={e:'non_gold_candidate_review_required' for e in r['evidence_ids'][1:]}
                r['evidence_ids']=r['evidence_ids'][:1];t['evidence_ids']=r['evidence_ids']
                note+=' Citation narrowed to the quoted chunk; referenced provisions remain context.'
        if i in (104,230):
            q=('Tuliskan kutipan Pasal 258 ayat (1), (2), dan (3) yang tersedia pada snapshot.' if i==104 else
               'Tuliskan kutipan Pasal 292 ayat (1) dan (2) yang tersedia pada snapshot.')
            r['question']=q;note+=' Request scope aligned to all verses in the literal source chunk.'
        if i in plans:
            p=plans[i]; q=p[0]
            if q!='KEEP':r['question']=q
            if p[1].startswith('@'):
                match=re.fullmatch(r'@batch(\d+):(\d+)',p[1]);assert match
                batch,ordinal=map(int,match.groups())
                name=('batch002_change_ledger.jsonl' if batch==2 else 'batch%03d_semantic_ledger.jsonl'%batch)
                source=rows(P1/name)[ordinal]['new_target']
                assert source['evidence_ids']==t['evidence_ids'],(i,source['evidence_ids'],t['evidence_ids'])
                t['summary']=source['summary'];t['reason']=source['reason']
            else:
                t['summary']=p[1];t['reason']=p[2]
                if len(p)>3:
                    assert p[3].startswith('facts=');t['missing_facts']=p[3][6:].split('~')
            note='Individually scoped question and explanation; source elements, qualifications and sanction connectors preserved. '+t['reason']
        if r['question']!=old['question']:
            assert r['messages'][1]['content'].count(old['question'])==1
            r['messages'][1]['content']=r['messages'][1]['content'].replace(old['question'],r['question'],1)
        for c in r['context']:
            if c['evidence_id'] in roles:c['role']=roles[c['evidence_id']]
        if t!=json.loads(old['messages'][-1]['content']):
            r['messages'][-1]['content']=json.dumps(t,ensure_ascii=False,separators=(',',':'))
        changed=r!=old
        entry=dict(index=i,id=rid,decision='revised' if changed else 'retained',rationale=note,
                   before_sha256=fp(old),after_sha256=fp(r),evidence_ids=t['evidence_ids'],
                   question=r['question'],target=t,reviewer_type='owner_delegated_ai',independent_legal_review=False)
        ledger.append(entry)
        if changed:
            patch=dict(id=rid,before_sha256=fp(old),after_sha256=fp(r),target=t)
            if r['question']!=old['question']:patch['question']=r['question']
            if r['evidence_ids']!=old['evidence_ids']:patch['evidence_ids']=r['evidence_ids']
            if roles:patch['context_roles']=roles
            patches.append(patch)
    dependency_exclusions=[]
    for rid,r in original.items():
        if rid in removed:continue
        bad=[c['evidence_id'] for c in r['context'] if c['evidence_id'] in QUALITY]
        if bad:
            p=dict(id=rid,stage='source_dependency',reason_codes=['source_quality:'+e+':'+QUALITY[e] for e in bad],
                   record_sha256=fp(r),action='exclude_from_candidate')
            exclusions.append(p);dependency_exclusions.append(p);removed.add(rid)
    for rid in removed:del current[rid]
    # Content/source checks cover every P2 decision, not merely edited rows.
    for w in work:
        if w['id'] not in current:continue
        r=current[w['id']];t=json.loads(r['messages'][-1]['content']);old=original[r['id']]
        assert r['training_ready'] is False and r['review_status']=='pending_review'
        assert t['status']==json.loads(old['messages'][-1]['content'])['status']
        assert t['evidence_ids']==r['evidence_ids']
        assert set(t['evidence_ids'])<={c['evidence_id'] for c in r['context']}
        assert set(t)=={'status','summary','reason','missing_facts','evidence_ids'}
        assert bool(t['missing_facts'])==(t['status']=='needs_facts')
        for c in r['context']:
            assert c['evidence_id'] not in QUALITY
            assert c['text'] in r['messages'][1]['content']
            assert chunks[c['evidence_id']]['text'].strip() in c['text']
            assert c['source_text_sha256']==chunks[c['evidence_id']]['source_text_sha256']
        for k in old:
            if k not in ('question','messages','evidence_ids','context'):assert r[k]==old[k]
    assert len(current)==len({r['question'].casefold().strip() for r in current.values()})
    for rid,keeper in keepers.items():assert keeper in current and exact_key(original[rid])==exact_key(original[keeper])
    assert all(current[rid]==original[rid] for rid in current if rid not in p2ids)
    ownership=defaultdict(set)
    for r in current.values():
        for article in r['source_articles']:ownership[str(article)].add(r['split'])
    assert all(len(s)==1 for s in ownership.values())
    write('exclusions.jsonl',exclusions,True);write('field_patch.jsonl',patches,True);write('review_ledger.jsonl',ledger,True)
    counts=Counter(x['decision'] for x in ledger)
    summary=dict(p2_reviewed=len(work),p2_decisions=dict(counts),excluded_p1=99,
                 excluded_p2=counts['excluded'],excluded_source_dependencies=len(dependency_exclusions),
                 excluded_total=len(exclusions),candidate_records=len(current),
                 split_counts=dict(Counter(r['split'] for r in current.values())),
                 p2_exclusion_reasons=dict(Counter(x['reason_codes'][0].split(':')[0] for x in ledger if x['decision']=='excluded')),
                 checks=['265 decisions accounted for','patch replay fingerprints','context/source hashes and prompt inclusion',
                         'P2 literal quote match','unique surviving questions','article split isolation',
                 'unchanged non-P2 survivors','equivalent duplicate representatives survive','no known source-quality dependencies remain'],
                 training_ready=False,independent_legal_review=False,
                 pending=['independent legal review','token budget validation','retrieval/runtime evaluation','legacy benchmark overlap resolution'])
    write('summary.json',summary)
    m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
    m.update(status='draft_p1_excluded_p2_review_complete_pending_readiness',excluded_total=len(exclusions),
             excluded_p2=counts['excluded'],excluded_source_dependencies=len(dependency_exclusions),
             candidate_records=len(current),field_patch_apply_order=['field_patch.jsonl'])
    m['files']={name:sha(HERE/name) for name in ['candidate.py','review.py','plans.psv','exclusions.jsonl','field_patch.jsonl','review_ledger.jsonl','summary.json']}
    write('manifest.json',m)
    assert candidate()==current
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
