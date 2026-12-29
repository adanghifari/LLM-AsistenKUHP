"""Check all remaining P1 records and reuse only evidence-identical draft targets.

This is a static pass, not a replacement for individual semantic review.
It intentionally keeps unresolved work in the queue.
"""
import copy
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
V = H.parent

def rows(path):
    with path.open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def fingerprint(record):
    return hashlib.sha256(json.dumps(record, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def target(record):
    return json.loads(record['messages'][-1]['content'])

def gold_signature(record, chunks):
    return tuple((eid, chunks[eid]['source_text_sha256'], chunks[eid]['source_excerpt'])
                 for eid in record['evidence_ids'])

def run():
    manifest_path = H / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    assert manifest['p1_remaining_rewrite_queue'] == 728
    assert all(sha(H / name) == value for name, value in manifest['files'].items())
    source = V / 'hold_resolution/final_source_patch'
    assert sha(source / 'manifest.json') == manifest['base_source_manifest_sha256']
    sm = json.loads((source / 'manifest.json').read_text())
    b = V / 'semantic_revision'
    assert sha(b / 'manifest.json') == sm['base_sft_manifest_sha256']
    bm = json.loads((b / 'manifest.json').read_text())
    assert all(sha(b / name) == value['sha256'] for name, value in bm['files'].items())
    records = {r['id']: r for split in ('train', 'validation', 'test_candidate')
               for r in rows(b / (split + '.jsonl'))}
    assert sha(source / 'record_overlay.corrected.jsonl') == sm['files']['record_overlay.corrected.jsonl']
    for path in [source / 'record_overlay.corrected.jsonl'] + [H / name for name in manifest['overlay_apply_order']]:
        for record in rows(path):
            assert record['id'] in records
            records[record['id']] = record
    before_splits = Counter(r['split'] for r in records.values())
    chunks = {c['chunk_id']: c for c in rows(H / 'chunks.corrected.jsonl')}
    # Candidates for reuse are explicitly authored P0 concepts and Batch 002 targets.
    concept_ids = {r['id'] for r in rows(b / 'semantic_changes.jsonl')
                   if r['category'] == 'conceptual_explanation' and r['disposition'] == 'revised_pending_review'}
    concept_ids.update(r['id'] for r in rows(H / 'batch002_change_ledger.jsonl'))
    cache = {}
    for rid in sorted(concept_ids):
        r = records[rid]
        t = target(r)
        if t['status'] == 'supported' and t['evidence_ids'] == r['evidence_ids']:
            cache[gold_signature(r, chunks)] = r
    work = rows(H / manifest['remaining_p1_worklist'])
    assert len(work) == len({w['id'] for w in work}) == 728
    out = []
    overlays = [[] for _ in range(15)]
    for i, item in enumerate(work):
        rid = item['id']
        old = records[rid]
        r = copy.deepcopy(old)
        t = target(r)
        checks = []
        for context in r['context']:
            chunk = chunks[context['evidence_id']]
            assert chunk['text'].strip() in context['text']
            assert chunk['source_text_sha256'] == context['source_text_sha256']
            assert context['text'] in r['messages'][1]['content']
            checks.append({'evidence_id': context['evidence_id'],
                           'source_match': True,
                           'role': 'target_evidence' if context['evidence_id'] in t['evidence_ids'] else 'candidate_semantic_relevance_pending'})
        assert set(t['evidence_ids']) <= {c['evidence_id'] for c in r['context']}
        assert r['question'] in r['messages'][1]['content']
        reused = cache.get(gold_signature(r, chunks)) if r['evidence_ids'] else None
        changes = []
        # Reuse only the normative target, preserving category, evidence and scenario facts.
        if reused and r['question_type'] != 'article_comparison':
            ct = target(reused)
            if t['summary'] != ct['summary']:
                t['summary'] = ct['summary']
                changes.append('summary_from_evidence_identical_authored_draft')
            if t['status'] == 'supported' and t['reason'] != ct['reason']:
                t['reason'] = ct['reason']
                changes.append('reason_from_evidence_identical_authored_draft')
        if changes:
            r['messages'][-1]['content'] = json.dumps(t, ensure_ascii=False, separators=(',', ':'))
            assert r['context'] == old['context'] and r['evidence_ids'] == old['evidence_ids']
            assert t['status'] == target(old)['status'] and t['missing_facts'] == target(old)['missing_facts']
            assert r['question'] == old['question'] and r['messages'][:-1] == old['messages'][:-1]
            assert r['training_ready'] is False and r['review_status'] == 'pending_review'
            overlays[i // 50].append(r)
            records[rid] = r
        remaining = [issue['code'] for issue in item['issues']]
        # Reuse fixes verbatim targets only; no false closure of question/scenario flags.
        if reused and changes:
            remaining = [code for code in remaining if code != 'verbatim_nonlookup_target']
        out.append(dict(id=rid, batch=i // 50 + 3, category=r['question_type'],
                        original_worklist_issues=[issue['code'] for issue in item['issues']],
                        static_context_checks=checks,
                        context_semantic_review_complete=False,
                        individual_semantic_review_complete=False,
                        old_record_sha256=fingerprint(old), new_record_sha256=fingerprint(r),
                        target_changed=bool(changes), changes=changes,
                        reused_from_id=reused['id'] if reused and changes else None,
                        old_target=target(old) if changes else None,
                        new_target=t if changes else None,
                        pending_issues=remaining,
                        disposition='partial_target_revision_pending_individual_review' if changes else 'pending_individual_revision',
                        reviewer_type='static_check_with_authored_draft_reuse', independent_legal_review=False))
    assert len(records) == len({r['question'].casefold().strip() for r in records.values()}) == 2000
    assert Counter(r['split'] for r in records.values()) == before_splits
    files = {'remaining728_processing_ledger.jsonl': out}
    for index, rs in enumerate(overlays, 3):
        if rs:
            files[f'batch{index:03d}_partial_target_overlay.jsonl'] = rs
    assert all(not (H / name).exists() for name in files)
    bytes_written = 0
    for name, rs in files.items():
        data = ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rs).encode()
        with (H / name).open('xb') as stream:
            stream.write(data)
        manifest['files'][name] = hashlib.sha256(data).hexdigest()
        bytes_written += len(data)
        if name.endswith('_overlay.jsonl'):
            manifest['overlay_apply_order'].append(name)
    report = {'requested': 728, 'statically_checked': 728,
              'partial_target_revisions': sum(r['target_changed'] for r in out),
              'completed_individual_semantic_revisions': 0,
              'remaining_individual_revisions': 728,
              'batch_sizes': [min(50, 728-i) for i in range(0,728,50)],
              'category_counts': dict(Counter(r['category'] for r in out)),
              'artifact_bytes_written': bytes_written,
              'checks': ['manifest_and_source_hashes', 'context_chunk_prompt_binding', 'target_evidence_membership',
                         'unchanged_status_missing_facts_context_split', '2000_unique_questions'],
              'limitations': ['All 728 still need individual question/target/context semantic review.',
                              'No new legal paraphrase is generated for sources without an authored draft.',
                              'Question leakage, hypothetical facts, comparisons and missing facts are not resolved by target reuse.',
                              'Earlier AI-reviewed drafts reused here are not independently legally approved.'],
              'training_ready': False}
    path = H / 'remaining728_processing_summary.json'
    path.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    manifest['files'][path.name] = sha(path)
    manifest['files'][Path(__file__).name] = sha(Path(__file__))
    manifest['remaining728_processing'] = report
    manifest['status'] = 'draft_remaining728_static_pass_partial_target_revisions_individual_review_pending'
    # The queue deliberately stays at 728; processing is not semantic completion.
    manifest_path.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    assert all(sha(H/name) == digest for name, digest in manifest['files'].items())
    print(json.dumps(report, ensure_ascii=True))

if __name__ == '__main__':
    run()
