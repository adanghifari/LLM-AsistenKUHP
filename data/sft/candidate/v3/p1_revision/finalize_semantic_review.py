"""Consolidate individual review outcomes; never promote or write the main dataset."""
import copy
import json
from collections import Counter
from pathlib import Path
from apply_semantic_batch import H, V, rows, sha, fp, load, write_new

QUALITY = {
 'rag-v2:article:358:ayat-1:part-1': 'exception_wording_requires_primary_verification',
 'rag-v2:article:422:ayat-1:part-3': 'missing_start_of_norm',
 'rag-v2:article:422:ayat-2:part-2': 'incomplete_sentence',
 'rag-v2:article:577:ayat-1:part-3': 'missing_start_of_norm',
 'rag-v2:article:532:ayat-2:part-2': 'foreign_text_in_both_occurrences',
 'rag-v2:article:576:ayat-1:part-1': 'incomplete_causal_wording',
 'rag-v2:article:582:body:part-1': 'ocr_numeral_and_footer_artifacts',
 'rag-v2:article:585:body:part-1': 'ocr_nielakukan',
 'rag-v2:article:514:body:part-1': 'subject_knowledge_wording_and_enumeration_require_verification',
}

def main():
    m = json.loads((H/'manifest.json').read_text(encoding='utf-8'))
    assert all(sha(H/k)==v for k,v in m['files'].items())
    assert m['p1_remaining_rewrite_queue']==0 and len(m['individual_semantic_batches'])==15
    work = rows(H/'remaining_p1_after_batch002.jsonl')
    wanted = {r['id'] for r in work}
    current = load(m)
    before_m = copy.deepcopy(m)
    before_m['field_patch_apply_order'] = []
    baseline = load(before_m)
    ledgers = [r for batch in m['individual_semantic_batches']
               for r in rows(H/('batch%03d_semantic_ledger.jsonl'%batch['batch']))]
    assert len(ledgers)==len(wanted)==728 and {r['id'] for r in ledgers}==wanted
    assert len(current)==len({r['question'].casefold().strip() for r in current.values()})==2000
    assert Counter(r['split'] for r in current.values())==Counter(r['split'] for r in baseline.values())
    assert {rid for rid in current if current[rid]!=baseline[rid]}==wanted
    chunks = {r['chunk_id']:r for r in rows(H/'chunks.corrected.jsonl')}
    results=[]
    for entry in ledgers:
        rid=entry['id']; r=current[rid]; old=baseline[rid]
        assert fp(r)==entry['after_sha256'] and fp(old)==entry['before_sha256']
        assert all(r[k]==old[k] for k in r if k not in ('question','messages'))
        assert r['messages'][0]==old['messages'][0]
        assert r['messages'][1]['content']==old['messages'][1]['content'].replace(old['question'],r['question'],1)
        target=json.loads(r['messages'][-1]['content'])
        assert set(target)=={'status','summary','reason','missing_facts','evidence_ids'}
        assert target['status']==json.loads(old['messages'][-1]['content'])['status']
        assert target['evidence_ids']==r['evidence_ids']
        assert set(target['evidence_ids']) <= {c['evidence_id'] for c in r['context']}
        assert r['training_ready'] is False and r['review_status']=='pending_review'
        for c in r['context']:
            chunk=chunks[c['evidence_id']]
            assert chunk['text'].strip() in c['text'] and c['text'] in r['messages'][1]['content']
            assert c['source_text_sha256']==chunk['source_text_sha256']
        if target['status']=='needs_facts':
            assert 1<=len(target['missing_facts'])<=5 and all(f.endswith('?') for f in target['missing_facts'])
            assert target['missing_facts']!=json.loads(old['messages'][-1]['content'])['missing_facts']
        else:
            assert target['missing_facts']==[]
        for eid in target['evidence_ids']:
            assert chunks[eid]['source_excerpt'].strip() not in target['summary']
            assert chunks[eid]['source_excerpt'].strip().casefold() not in r['question'].casefold()
        flags=list(dict.fromkeys(entry['source_quality_flags']))
        quality_ids=[c['evidence_id'] for c in r['context'] if c['evidence_id'] in QUALITY]
        flags += ['source_dependency:'+eid+':'+QUALITY[eid] for eid in quality_ids]
        design=[f for f in flags if f.startswith('design_')]
        other=[f for f in flags if not f.startswith('design_')]
        types=(['source_or_context'] if other else [])+(['comparison_design'] if design else [])
        results.append(dict(id=rid,batch=entry['batch'],category=r['question_type'],split=r['split'],
                            disposition='hold' if flags else 'revised_in_draft',hold_types=types,
                            hold_reasons=flags,context_scope_review=entry['context_scope_review'],
                            record_sha256=fp(r),target_evidence_ids=target['evidence_ids'],
                            reviewer_type='owner_delegated_ai',independent_legal_review=False,
                            training_ready=False))
    # Context quality holds also apply when a problematic chunk is only a distractor.
    inventory=[]
    for eid,note in QUALITY.items():
        affected=[rid for rid in wanted if any(c['evidence_id']==eid for c in current[rid]['context'])]
        if affected:
            inventory.append(dict(evidence_id=eid,source_excerpt=chunks[eid]['source_excerpt'],
                                  source_text_sha256=chunks[eid]['source_text_sha256'],issue=note,
                                  affected_record_ids=sorted(affected),action='verify_primary_source_then_patch_draft_and_rebase_consumers'))
    holds=[r for r in results if r['hold_types']]
    for name,rs in [('remaining728_semantic_review.jsonl',results),('p1_semantic_holds.jsonl',holds),('p1_source_followup.jsonl',inventory)]:
        data=''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rs).encode()
        write_new(H/name,data);m['files'][name]=sha(H/name)
    changes=[r for r in rows(V/'p1_p2_review/review_ledger.jsonl') if r['id'] in wanted]
    old_benchmark=[r['id'] for r in changes if any(issue['code']=='legacy_benchmark_overlap' for issue in r['issues'])]
    patch_bytes=sum((H/name).stat().st_size for name in m['field_patch_apply_order'])
    semantic_artifact_names=[name for name in m['files'] if '_semantic_plans.psv' in name or '_semantic_ledger.jsonl' in name or '_field_patch.jsonl' in name]
    summary=dict(reviewed=728,revised_in_draft_without_holds=728-len(holds),hold_records=len(holds),
                 hold_source_or_context=sum('source_or_context' in r['hold_types'] for r in holds),
                 hold_comparison_design=sum('comparison_design' in r['hold_types'] for r in holds),
                 hold_type_counts_can_overlap=True,unreviewed=0,batches=15,batch_sizes=[b['reviewed'] for b in m['individual_semantic_batches']],
                 category_counts=dict(Counter(r['category'] for r in results)),
                 total_p1_reviewed_including_first100=828,
                 total_p1_revised_in_draft_without_holds=100+728-len(holds),
                 field_patch_bytes=patch_bytes,semantic_plan_patch_ledger_bytes=sum((H/n).stat().st_size for n in semantic_artifact_names),
                 validated_record_count=2000,unique_questions=2000,
                 base_overlay_record_count=m['overlay_records'],full_overlay_file_count=len(m['overlay_apply_order']),
                 field_patch_file_count=len(m['field_patch_apply_order']),
                 legacy_benchmark_overlap_ids=sorted(old_benchmark),
                 tests=['input_output_hashes','field_patch_replay_fingerprints','728_exact_worklist_ids',
                        'no_nonworklist_record_changes','context_chunk_hash_and_prompt_binding',
                        'schema_status_evidence_missing_facts','unchanged_metadata_and_splits',
                        'no_full_gold_excerpt_in_question_or_summary','2000_unique_questions'],
                 limitations=['AI-authored review, not independent legal approval.',
                              'Source/context/design holds have revised draft targets but MUST NOT enter training.',
                              'Legacy benchmark overlap remains; test_candidate is not a clean independent benchmark.',
                              'Token budget, runtime validation and actual retrieval have not been evaluated.',
                              'Active source snapshot, final dataset and index remain unpromoted.'],
                 training_ready=False)
    name='remaining728_semantic_summary.json'
    write_new(H/name,(json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode());m['files'][name]=sha(H/name)
    m['files'][Path(__file__).name]=sha(Path(__file__))
    m.update(status='draft_all_p1_individually_reviewed_holds_pending',p1_revised_total=summary['total_p1_revised_in_draft_without_holds'],
             p1_reviewed_total=828,p1_remaining_rewrite_queue=0,p1_pending_hold_count=len(holds),
             p1_pending_hold_worklist='p1_semantic_holds.jsonl',p1_semantic_review_summary=name,
             remaining_p1_worklist=None,p1_individual_source_holds=[r['id'] for r in holds if 'source_or_context' in r['hold_types']],
             p1_individual_design_holds=[r['id'] for r in holds if 'comparison_design' in r['hold_types']],
             training_ready=False)
    m['remaining728_processing']['superseded_by_individual_semantic_review']=name
    for b in m['individual_semantic_batches']:
        b['review_holds']=[r['id'] for r in holds if r['batch']==b['batch']]
        b['source_holds']=[r['id'] for r in holds if r['batch']==b['batch'] and 'source_or_context' in r['hold_types']]
        b['design_holds']=[r['id'] for r in holds if r['batch']==b['batch'] and 'comparison_design' in r['hold_types']]
        b['revised_without_source_hold']=sum(r['batch']==b['batch'] and not r['hold_types'] for r in results)
    (H/'manifest.json').write_bytes((json.dumps(m,indent=2)+'\n').encode())
    assert all(sha(H/k)==v for k,v in m['files'].items())
    print(json.dumps({k:summary[k] for k in ['reviewed','revised_in_draft_without_holds','hold_records','hold_source_or_context','hold_comparison_design','unreviewed','field_patch_bytes','semantic_plan_patch_ledger_bytes']}))

if __name__=='__main__':
    main()
