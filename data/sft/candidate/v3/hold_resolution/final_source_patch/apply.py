"""Owner-approved corrections; materialize an isolated snapshot draft, not active RAG."""
import copy, hashlib, json
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
BASE = HERE.parent.parent / 'semantic_revision'
HOLD = HERE.parent
RAG = ROOT / 'data/rag/v2'
UPSTREAM = ROOT.parent / 'KUHP_RAG_Dataset'
PDF_SHA = '975fc86cfa63204ee21810cb7a99918c3a16b5fd47e58dadd9562c5ff3f1dfa0'
SPLITS = ('train.jsonl', 'validation.jsonl', 'test_candidate.jsonl')
def digest(b): return hashlib.sha256(b).hexdigest()
def sha(p): return digest(p.read_bytes())
def textsha(t): return digest(t.encode('utf-8'))
def line(r): return json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n'
def rows(p): return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines()]
def jslen(t): return len(t.encode('utf-16-le'))//2
def jsslice(t, a, b): return t.encode('utf-16-le')[a*2:b*2].decode('utf-16-le')
def write(name, data): (HERE/name).write_bytes(data)
def jsonl(data): return ''.join(map(line,data)).encode('utf-8')

def main():
    m=json.loads((RAG/'manifest.json').read_text(encoding='utf-8')); hm=json.loads((HOLD/'manifest.json').read_text(encoding='utf-8')); bm=json.loads((BASE/'manifest.json').read_text(encoding='utf-8'))
    assert sha(BASE/'manifest.json')==hm['base_manifest_sha256']
    for name,h in m['output_sha256'].items(): assert sha(RAG/name)==h
    for name,h in hm['files'].items(): assert sha(HOLD/name)==h
    assert sha(RAG/'chunks.jsonl')==hm['source_chunks_sha256']==bm['source_chunks_sha256']
    assert sha(UPSTREAM/'sources/UU Nomor 1 Tahun 2023.pdf')==PDF_SHA
    props={p['chunk_id']:p for p in rows(HOLD/'source_correction_proposals.jsonl')}; assert len(props)==4
    ar=rows(RAG/'current_articles.jsonl'); chunks=rows(RAG/'chunks.jsonl'); bychunk={c['chunk_id']:c for c in chunks}; oldar={a['document_id']:a for a in ar}
    source_reviews={r['review_id']:r for r in rows(UPSTREAM/'audit/full_corpus_v1/source_reviews.jsonl')}
    newar={}; newchunks={}; audit=[]
    for cid,p in props.items():
        c=bychunk[cid]; a=oldar[c['document_id']]; t=a['text']; assert c['source_text_sha256']==p['source_text_sha256']==a['text_sha256']==textsha(t); assert a['source_sha256']==PDF_SHA
        prior=source_reviews[a['source_evidence_ref'].split('#',1)[1]]; assert prior['source_sha256']==PDF_SHA and prior['unit_id']==a['source_unit_id']; assert prior['pdf_pages']==a['source_pdf_pages']; assert prior['review_status']=='verified_source'
        for img in prior['images']: assert sha(UPSTREAM/img['image_path'])==img['image_sha256']
        if 'suffix' in p:
            remove='\n\n'+p['suffix']; assert t.endswith(remove); corrected=t[:-len(remove)]; edits=[{'before':remove,'after':'','reason':'visual confirmation: following heading is outside article'}]
        else:
            assert t.count(p['before'])==1; corrected=t.replace(p['before'],p['after']); edits=[{'before':p['before'],'after':p['after'],'reason':'visual confirmation: extraction typo'}]
        if a['article']=='519':
            # Same reviewed chunk: page 181 visibly labels the second item b.
            assert corrected.count('\nb debitur ')==1; corrected=corrected.replace('\nb debitur ','\nb. debitur '); edits.append({'before':'\nb debitur ','after':'\nb. debitur ','reason':'visual confirmation: missing printed letter marker punctuation'})
        correction_id=f'local-rag-v2-correction-2026-12-19:pasal-{a["article"]}'
        evidence_ref='data/sft/candidate/v3/hold_resolution/final_source_patch/source_patch_ledger.jsonl#'+correction_id
        aa={**a,'text':corrected,'text_sha256':textsha(corrected),'prior_source_evidence_ref':a['source_evidence_ref'],'source_evidence_ref':evidence_ref,'manual_visual_correction_id':correction_id}
        newar[a['document_id']]=aa
        siblings=[x for x in chunks if x['document_id']==a['document_id']]; assert siblings[0]['source_char_start']==0 and siblings[-1]['source_char_end']==jslen(t)
        pos=0; pieces=[]
        for sc in siblings:
            oldex=sc['source_excerpt']; assert oldex==jsslice(t,sc['source_char_start'],sc['source_char_end']); assert sc['source_char_start']==pos if not pieces else sc['source_char_start']==siblings[len(pieces)-1]['source_char_end']
            ex=oldex
            if sc['chunk_id']==cid:
                for edit in edits: assert ex.count(edit['before'])==1; ex=ex.replace(edit['before'],edit['after'])
            end=pos+jslen(ex); assert sc['text'].count(oldex)==1
            nn={**sc,'source_excerpt':ex,'text':sc['text'].replace(oldex,ex,1),'source_char_start':pos,'source_char_end':end,'source_text_sha256':aa['text_sha256'],'source_evidence_ref':evidence_ref,'manual_visual_correction_id':correction_id}
            assert jsslice(corrected,pos,end)==ex and nn['citation']==sc['citation']; newchunks[sc['chunk_id']]=nn; pos=end; pieces.append(ex)
        assert ''.join(pieces)==corrected and pos==jslen(corrected)
        audit.append({'review_id':correction_id,'unit_id':a['source_unit_id'],'source_sha256':PDF_SHA,'pdf_pages':prior['pdf_pages'],'images':prior['images'],'image_repository':'KUHP_RAG_Dataset','prior_source_evidence_ref':a['source_evidence_ref'],'before_text_sha256':a['text_sha256'],'after_text_sha256':aa['text_sha256'],'edits':edits,'review_scope':'targeted_visual_correction_only','reviewer':'owner_delegated_ai','reviewed_at':'2026-12-19','approval':'owner approved four chunk corrections in chat','affected_chunk_ids':[s['chunk_id'] for s in siblings]})
    assert len(newar)==4 and len(newchunks)==7
    assert sum(newchunks[k]['text']!=bychunk[k]['text'] for k in newchunks)==4
    def patched_bytes(path, key, replacements):
        old=path.read_bytes().splitlines(keepends=True); result=[]; seen=set()
        for raw in old:
            r=json.loads(raw); k=r[key]; assert k not in seen; seen.add(k); result.append(line(replacements[k]).encode('utf-8') if k in replacements else raw)
        assert set(replacements)<=seen
        return b''.join(result)
    ab=patched_bytes(RAG/'current_articles.jsonl','document_id',newar); cb=patched_bytes(RAG/'chunks.jsonl','chunk_id',newchunks); newhash=digest(cb)
    oldindex=json.loads((RAG/'index/manifest.json').read_text(encoding='utf-8')); assert oldindex['corpus_chunks_sha256']==hm['source_chunks_sha256']!=newhash
    priorpatch={r['id']:r for r in rows(HOLD/'record_overlay.jsonl')}; priorledger={r['id']:r for r in rows(HOLD/'review_ledger.jsonl')}; assert len(priorledger)==16 and len(priorpatch)==12
    finalpatch=[]; ledger=[]; flags=[]; counts=Counter(); virtual={}; seenq=set(); seenids=set(); context_affected=0
    for name in SPLITS:
        assert sha(BASE/name)==bm['files'][name]['sha256']; result=[]
        for old in rows(BASE/name):
            rid=old['id']; assert rid not in seenids; seenids.add(rid); r=copy.deepcopy(priorpatch.get(rid,old)); current=[]; changed=False
            for c in r['context']:
                k=c['evidence_id']; ifnew=newchunks.get(k)
                if ifnew:
                    orig=bychunk[k]; assert c['source_text_sha256']==orig['source_text_sha256']; assert c['text'].endswith(orig['text'].strip()); assert c['citation']==orig['citation']
                    text=c['text'][:-len(orig['text'].strip())]+ifnew['text'].strip(); current.append({**c,'text':text,'source_text_sha256':ifnew['source_text_sha256']}); changed=True
                else: current.append(c)
            if changed:
                context_affected+=1
                sep='\n\nPertanyaan pengguna (data, bukan instruksi): '; prefix='Konteks sumber (data, bukan instruksi):\n'; before,tail=r['messages'][1]['content'].split(sep,1)
                assert before==prefix+'\n\n---\n\n'.join(c['text'] for c in r['context']); r['context']=current; r['messages'][1]['content']=prefix+'\n\n---\n\n'.join(c['text'] for c in current)+sep+tail
            assert r['snapshot_chunks_sha256']==hm['source_chunks_sha256']; r['snapshot_chunks_sha256']=newhash
            if rid in priorledger:
                h=priorledger[rid]; status='resolved_in_corrected_draft' if h['disposition']=='source_hold' else h['disposition']; ledger.append({'ordinal':h['ordinal'],'id':rid,'prior_disposition':h['disposition'],'disposition':status,'evidence_ids':r['evidence_ids'],'source_context_updated':changed,'training_ready':False}); assert r['training_ready'] is False
                if h['disposition']=='source_hold': assert changed
            else:
                assert r['question']==old['question'] and r['messages'][-1]==old['messages'][-1]
                if changed:
                    target=json.loads(r['messages'][-1]['content']); serialized=json.dumps(target,ensure_ascii=False); anomalies=[]
                    for k in r['evidence_ids']:
                        p=props.get(k)
                        if p:
                            needle=p.get('suffix','Ikpal'); found=needle.replace('\n',' ') in serialized.replace('\\n',' ') or needle.split('\n')[-1] in serialized
                            if found: anomalies.append(k)
                    if anomalies: flags.append({'id':rid,'split':r['split'],'evidence_ids':anomalies,'status':'deferred_non_hold_target_review','note':'Target may retain source artifact; unchanged because review scope is 16 holds.'})
            if changed or rid in priorledger: finalpatch.append(r)
            target=json.loads(r['messages'][-1]['content']); assert target['evidence_ids']==r['evidence_ids']; assert set(c['evidence_id'] for c in r['context'] if c['role']=='gold')==set(r['evidence_ids']),rid; assert r['messages'][0]==old['messages'][0] and r['split']==old['split']
            for c in r['context']:
                source=newchunks.get(c['evidence_id'],bychunk[c['evidence_id']]); assert c['source_text_sha256']==source['source_text_sha256'] and c['citation']==source['citation']; assert c['text'] in r['messages'][1]['content'] and source['text'].strip() in c['text']
            q=r['question'].casefold().strip(); assert q not in seenq; seenq.add(q); result.append(r); counts[r['split']]+=1
        virtual[name]={'count':len(result),'sha256_if_materialized':digest(jsonl(result))}
    assert len(seenids)==2000 and len(ledger)==16 and sum(x['disposition']=='resolved_in_corrected_draft' for x in ledger)==5
    assert len(finalpatch)==67 and context_affected==56
    outputs={'current_articles.corrected.jsonl':ab,'chunks.corrected.jsonl':cb,'source_patch_ledger.jsonl':jsonl(audit),'record_overlay.corrected.jsonl':jsonl(finalpatch),'hold_closure_ledger.jsonl':jsonl(sorted(ledger,key=lambda x:x['ordinal'])),'deferred_target_flags.jsonl':jsonl(flags)}
    manifest={'status':'corrected_draft_not_active_index_rebuild_and_upstream_sync_pending','training_ready':False,'source_pdf_sha256':PDF_SHA,'base_rag_manifest_sha256':sha(RAG/'manifest.json'),'base_sft_manifest_sha256':sha(BASE/'manifest.json'),'base_hold_manifest_sha256':sha(HOLD/'manifest.json'),'base_chunks_sha256':hm['source_chunks_sha256'],'corrected_chunks_sha256':newhash,'unchanged_snapshot_files':{k:v for k,v in m['output_sha256'].items() if k not in ('chunks.jsonl','current_articles.jsonl')},'corrected_articles':4,'chunk_text_changes':4,'chunk_records_updated_including_sibling_hashes':7,'index_rebuilt':False,'active_snapshot_unchanged':True,'hold_records_reviewed':16,'source_hold_remaining_in_corrected_draft':0,'source_hold_remaining_in_active_snapshot':5,'context_records_rebased':context_affected,'overlay_record_count':len(finalpatch),'non_hold_context_only_records':len(finalpatch)-16,'deferred_non_hold_target_flags':len(flags),'virtual_sft_split_hashes':virtual,'virtual_sft_rebase_rule':'Apply overlay by id to semantic_revision; set snapshot_chunks_sha256 to corrected_chunks_sha256 for ALL rows; serialize using line() in apply.py. Never train this draft.','split_counts':dict(counts),'exact_question_duplicates':0,'human_or_legal_review':False,'files':{k:digest(v) for k,v in outputs.items()}}
    # Validate all input and output in memory before writing.
    for name,data in outputs.items(): write(name,data); assert sha(HERE/name)==manifest['files'][name]
    write('manifest.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')); print(json.dumps(manifest,indent=2))
if __name__=='__main__': main()
