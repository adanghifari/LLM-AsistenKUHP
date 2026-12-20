"""Static P1/P2 review, on the corrected virtual candidate; no mutation or model."""
import hashlib, json, re
from pathlib import Path
from collections import Counter, defaultdict
from difflib import SequenceMatcher

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
V3=HERE.parent
FULL=V3/'full_revision'; BASE=V3/'semantic_revision'; FIX=V3/'hold_resolution/final_source_patch'
SPLITS=('train','validation','test_candidate')
GENERIC={'Perbuatan atau keadaan apa yang benar-benar terjadi, dan syarat mana dalam ketentuan yang masih belum diketahui?','Apa perbuatan yang benar-benar terjadi dan fakta apa yang mendukung setiap syarat pada norma tersebut?','Apa perbuatan, keadaan, dan unsur yang relevan menurut informasi yang dapat dikonfirmasi?'}
BENCH=('benchmark_v1_frozen.jsonl','benchmark_v2_sft_holdout.jsonl','benchmark_v2_behavior_holdout.jsonl')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def rows(p): return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines()]
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def line(x): return json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n'
def norm(s): return re.sub(r'\s+',' ',s.casefold()).strip()
def words(s): return re.findall(r'\w+',norm(s))
def sim(a,b): return round(SequenceMatcher(None,words(a),words(b),autojunk=False).ratio(),4)
def article_refs(text): return set(re.findall(r'(?i)\bpasal\s+(\d+[A-Za-z]?)\b',text))
def dump(name, rs): (HERE/name).write_text(''.join(map(line,rs)),encoding='utf-8',newline='\n')

def main():
    bm=read(BASE/'manifest.json'); fm=read(FIX/'manifest.json'); origm=read(FULL/'manifest.json'); auditm=read(FULL/'semantic_audit_metrics.json'); assert sha(FULL/'manifest.json')==auditm['dataset_manifest_sha256']; assert sha(BASE/'manifest.json')==fm['base_sft_manifest_sha256']
    for k,v in fm['files'].items(): assert sha(FIX/k)==v
    for s in SPLITS: assert sha(FULL/(s+'.jsonl'))==origm['files'][s+'.jsonl']['sha256']
    assert sha(FIX/'chunks.corrected.jsonl')==fm['corrected_chunks_sha256']; assert sha(ROOT/'data/rag/v2/chunks.jsonl')==fm['base_chunks_sha256']
    cv={r['id']:r for r in rows(FIX/'record_overlay.corrected.jsonl')}; allr={}; orig={}; chunks={c['chunk_id']:c for c in rows(FIX/'chunks.corrected.jsonl')}; prior_chunks={c['chunk_id']:c for c in rows(ROOT/'data/rag/v2/chunks.jsonl')}; assert len(chunks)==1929
    for s in SPLITS:
        filename=s+'.jsonl'; p=BASE/filename; assert sha(p)==bm['files'][filename]['sha256']; buf=[]
        for r in rows(p):
            rid=r['id']; assert rid not in allr; orig[rid]=r; r={**cv.get(rid,r),'snapshot_chunks_sha256':fm['corrected_chunks_sha256']}; allr[rid]=r; buf.append(line(r))
            for c in r['context']:
                x=chunks[c['evidence_id']]; assert c['source_text_sha256']==x['source_text_sha256'] and x['text'].strip() in c['text'] and c['text'] in r['messages'][1]['content']
            assert json.loads(r['messages'][-1]['content'])['evidence_ids']==r['evidence_ids']; assert set(r['evidence_ids'])=={c['evidence_id'] for c in r['context'] if c['role']=='gold'}
        assert digest(''.join(buf))==fm['virtual_sft_split_hashes'][filename]['sha256_if_materialized']
    assert len(allr)==2000
    targets={rid:json.loads(r['messages'][-1]['content']) for rid,r in allr.items()}
    work=rows(FULL/'semantic_review_worklist.jsonl'); assert len(work)==1431 and len({x['id'] for x in work})==1431
    p0={x['id'] for x in work if any(f.startswith('P0_') for f in x['flags'])}; assert len(p0)==331
    sel={x['id']:x for x in work if x['id'] not in p0}; assert len(sel)==1100
    supplemental={x['id']:x for x in rows(FIX/'deferred_target_flags.jsonl')}; assert len(supplemental)==9 and not set(supplemental)&p0
    by_priority={rid:('P1' if any(f.startswith('P1_') for f in w['flags']) else 'P2') for rid,w in sel.items()}; assert Counter(by_priority.values())=={'P1':835,'P2':265}
    # Three page images were visually inspected in this review; do not infer visual results for other chunks.
    visual_ids={'rag-v2:article:453:ayat-2:part-2':156,'rag-v2:article:471:ayat-3:part-3':163,'rag-v2:article:620:body:part-1':217}
    upstream=ROOT.parent/'KUHP_RAG_Dataset'; assert sha(upstream/'sources/UU Nomor 1 Tahun 2023.pdf')==fm['source_pdf_sha256']
    source_proofs={r['review_id']:r for r in rows(upstream/'audit/full_corpus_v1/source_reviews.jsonl')}; visual_findings=[]; visual_by_record=defaultdict(list)
    for e,page in visual_ids.items():
        c=chunks[e]; proof=source_proofs[c['source_evidence_ref'].split('#')[-1]]; assert proof['source_sha256']==fm['source_pdf_sha256']; image=next(i for i in proof['images'] if i['pdf_page']==page); assert sha(upstream/image['image_path'])==image['image_sha256']
        suffix=c['source_excerpt'].split('\n\n')[-1]; affected=[]
        for rid, r in allr.items():
            if e in r['evidence_ids'] and norm(suffix) in norm(targets[rid]['summary']):
                affected.append(rid); visual_by_record[rid].append(e)
        assert len(affected)==2
        visual_findings.append({'chunk_id':e,'source_text_sha256':c['source_text_sha256'],'pdf_page':page,'source_pdf_sha256':fm['source_pdf_sha256'],'source_evidence_ref':c['source_evidence_ref'],'image':image,'finding':'Following heading visually confirmed outside provision; target also contains the imported heading.','suffix':suffix,'affected_target_ids':affected,'status':'confirmed_not_applied'})
    visual_extra=set(visual_by_record)-set(sel); assert len(visual_extra)==3 and not visual_extra&p0 and not visual_extra&set(supplemental)
    # All cluster members are considered for comparison, even if outside P1/P2.
    groups=defaultdict(list); whyfreq=Counter(); questionfreq=Counter(); benchid=defaultdict(set); bencharticle=defaultdict(set); benchq=defaultdict(set); bh={}; splitarticles=defaultdict(set); splitgold=defaultdict(set)
    for rid,r in allr.items():
        t=targets[rid]; whyfreq[norm(t['reason'])]+=1; questionfreq[norm(r['question'])]+=1; splitarticles[r['split']].update(map(str,r['source_articles'])); splitgold[r['split']].update(r['evidence_ids'])
        if r['evidence_ids']: groups[(r['split'],r['question_type'],tuple(sorted(r['evidence_ids'])))].append(rid)
    assert max(questionfreq.values())==1
    for f in BENCH:
        path=ROOT/'data/eval'/f; bh[f]=sha(path)
        for b in rows(path):
            for eid in b['gold_evidence_ids']:
                benchid[eid].add(b['id']);
                if eid in chunks: bencharticle[str(chunks[eid]['article'])].add(b['id'])
            benchq[norm(b['question'])].add(b['id'])
    clusters=[]; clusterinfo={}
    for (split,cat,gold), ids in groups.items():
        if len(ids)<2: continue
        gid='same-gold-'+digest('|'.join([split,cat,*gold]))[:12]; pairs=[]
        for i,a in enumerate(ids):
            for b in ids[i+1:]:
                t,u=targets[a],targets[b]; same=norm(t['summary'])==norm(u['summary']); overlap=sim(allr[a]['question'],allr[b]['question']); exact_target=(t==u); pair={'id_a':a,'id_b':b,'question_token_sequence_similarity':overlap,'normalized_summary_equal':same,'target_equal':exact_target,'requires_semantic_review':True}; pairs.append(pair)
        for rid in ids: clusterinfo[rid]={'cluster_id':gid,'peer_ids':[x for x in ids if x!=rid],'max_question_similarity':max(p['question_token_sequence_similarity'] for p in pairs if rid in (p['id_a'],p['id_b'])),'same_summary_peer':any(p['normalized_summary_equal'] for p in pairs if rid in (p['id_a'],p['id_b']))}
        clusters.append({'cluster_id':gid,'split':split,'category':cat,'gold_ids':gold,'members':ids,'pairs':pairs,'action':'compare actual learning objective; keep distinct question/answer functions; do not deduplicate by evidence alone'})
    generic_norm={norm(x) for x in GENERIC}; ledger=[]; additions=[]; metrics=Counter(); confirmed=Counter(); action_counts=Counter(); cat_counts=Counter(); split_counts=Counter(); exact_mismatches=[]; crossref_flags=[]
    for rid in list(sel)+sorted((set(supplemental)|visual_extra)-set(sel)):
        r=allr[rid]; t=targets[rid]; cat=r['question_type']; priority=by_priority.get(rid,'supplemental'); q=r['question']; summary=t['summary']; gold=r['evidence_ids']; ctx=[c['evidence_id'] for c in r['context']]; texts=[chunks[e]['source_excerpt'] for e in gold]; qnorm=norm(q); snorm=norm(summary); origflags=sel.get(rid,{}).get('flags',[]); issues=[]; actions=[]; signals={}; concrete=[]
        def issue(code,action,certainty='review_signal'):
            issues.append({'code':code,'certainty':certainty}); actions.append(action)
            if certainty=='confirmed': concrete.append(code)
        assert not any(x.startswith('P0_') for x in origflags)
        exact=cat=='exact_article_lookup'; literal=[eid for eid,x in zip(gold,texts) if norm(x) and norm(x) in snorm]; previous_literal=[eid for eid in gold if norm(prior_chunks[eid]['source_excerpt']) and norm(prior_chunks[eid]['source_excerpt']) in snorm]
        signals['literal_gold_ids']=literal; signals['previous_literal_gold_ids']=previous_literal; signals['reason_repetition_count']=whyfreq[norm(t['reason'])]
        if exact and gold and snorm!=norm(texts[0]):
            issue('exact_quote_mismatch_after_source_patch','Replace exact quotation with corrected cited excerpt; keep question scope and citation.', 'confirmed'); exact_mismatches.append(rid)
        if rid in supplemental:
            affected=supplemental[rid]['evidence_ids']; source_artifacts=[]
            for eid in affected:
                old=prior_chunks[eid]['source_excerpt']; new=chunks[eid]['source_excerpt']; assert norm(old)!=norm(new)
                artifact= ('Ikpal' if ':562:' in eid else old.split('\n\n')[-1]);
                if norm(artifact) in norm(summary+' '+t['reason']): source_artifacts.append(eid)
            signals['stale_source_artifact_ids']=source_artifacts
            if source_artifacts: issue('stale_target_source_artifact','Reconcile target to corrected source; no stale heading/typo in generated summary.', 'confirmed')
        if not exact and (literal or previous_literal):
            issue('verbatim_nonlookup_target','Write a concise answer in own words and explain limiting elements; preserve verified numbers, conditions and exceptions.', 'confirmed')
        # Premise repetition: direct quote or substantial copied answer fragment in question.
        clause= re.sub(r'^ketentuan mengatur\s+','',snorm).rstrip('.')
        clause_in_q=len(words(clause))>=4 and clause in qnorm
        qcopied=[e for e,x in zip(gold,texts) if len(words(x))>=5 and norm(x) in qnorm]
        # Historical bounded-clause rule detects shorter text too; do not call it a legal error.
        signals['answer_clause_in_question']=clause_in_q; signals['full_gold_excerpt_in_question_ids']=qcopied
        if clause_in_q or qcopied: issue('question_contains_answer','Rewrite question without supplying its answer or the complete norm as a premise.', 'confirmed')
        if cat=='plain_language' and re.search(r'(?i)\bpasal\s+\d',q): issue('explicit_article_in_plain_language','Retain article only if natural; otherwise ask by everyday concept, not number.')
        if cat=='conceptual_explanation' and ('apa cakupan ketentuan' in qnorm or 'syarat dan pengecualian jika ada' in qnorm): issue('generic_concept_prompt','Ask about a specific definition, condition or exception actually present; avoid broad generic coverage.', 'confirmed')
        if cat=='hypothetical_scenario' and ('anggap keadaan yang dimaksud' in qnorm or 'P1_scenario_template_no_individual_facts' in origflags):
            template='anggap keadaan yang dimaksud' in qnorm or 'frasa berikut' in qnorm
            issue('hypothetical_without_individual_facts','Use a neutral fictional fact pattern with explicit legal-relevant variables and bounded conclusion.', 'confirmed' if template else 'review_signal')
        if cat=='incomplete_facts':
            facts=t['missing_facts']; signals['missing_fact_count']=len(facts); generic=len(facts)==1 and norm(facts[0]) in generic_norm
            if generic: issue('generic_missing_fact','Ask the missing fact(s) tied to the cited rule, separated by element; retain needs_facts.', 'confirmed')
            if 'namun belum ada uraian faktanya' in qnorm: issue('empty_case_template','Add neutral case facts but leave the decisive fact unknown.', 'confirmed')
        if cat=='article_comparison' and any(f=='P1_comparison_without_curated_relation' for f in origflags):
            juxtaposition=len(literal)>=2 or ('kedua sumber perlu dinilai secara terpisah' in norm(t['reason']))
            issue('comparison_relation_not_explained','State common subject and material difference or explicitly say sources do not support a relationship; avoid manufactured comparison.', 'confirmed' if juxtaposition else 'review_signal')
        if cat=='insufficient_evidence':
            article_match=[e for e in ctx if str(chunks[e]['article']) in set(map(str,r['source_articles']))]; signals['same_article_context_ids']=article_match; signals['context_count']=len(ctx)
            hint='bagian berikut:' in qnorm and 'apakah bukti' in qnorm
            if hint or 'P1_withheld_gold_question_contains_source_hint' in origflags: issue('withheld_gold_prompt_hint','Remove quoted source clue; ask natural substantive question while preserving unavailable-evidence setup.', 'confirmed' if hint else 'review_signal')
            if article_match: issue('abstention_context_may_be_relevant','Inspect supplied same-article distractors; OOS target must not withhold an answer that context supports.')
        if signals['reason_repetition_count']>=20 and cat not in ('exact_article_lookup','insufficient_evidence'): issue('repeated_generic_reason','Replace boilerplate reason with content-specific reasoning; repetition alone does not prove error.')
        if 'P1_reselected_non_exact_quote' in origflags and not (literal or previous_literal): issue('reselected_nonexact_manual_review','Read question against new selected evidence and paraphrase if necessary.')
        # Check references in the actually cited source, separately from the question.
        gold_articles={str(chunks[e]['article']) for e in gold}; referenced=set().union(*(article_refs(x) for x in texts)) if texts else set(); missing=sorted(referenced-gold_articles)
        signals['cross_article_refs_not_in_gold']=missing; q_missing=sorted(article_refs(q)-gold_articles) if gold else []; signals['question_article_refs_not_in_gold']=q_missing
        if q_missing: issue('question_reference_not_in_gold','Check whether explicit article reference is material to the question; add verified same-split evidence if needed.')
        if missing and cat not in ('exact_article_lookup','insufficient_evidence'): issue('cross_reference_coverage','Inspect whether cited cross-reference is required for the requested answer; not all mentions need expansion.')
        if 'P2_added_reference_needs_relevance_review' in origflags: issue('added_reference_relevance','Check causal/definitional relation between added gold and the actual question; do not cite unrelated provisions.')
        # Same-article ayat references can lack the referenced normative paragraph.
        ayat_missing=[]; heading_candidates=[]
        for e in gold:
            ch=chunks[e]; art=str(ch['article']); source=ch['source_excerpt']; paragraphs={str(chunks[g]['locator'].get('paragraph')) for g in gold if str(chunks[g]['article'])==art}
            if ch['record_type']=='statute_article':
                for ay in set(re.findall(r'(?i)dimaksud\s+(?:pada|dalam)\s+ayat\s*\((\d+)\)',source)) - paragraphs:
                    # Multi-ayat chunk can already contain the reference; check printed start markers.
                    if re.search(r'(?m)^\s*\('+re.escape(ay)+r'\)\s',source): continue
                    candidates=[k for k,v in chunks.items() if v['document_id']==ch['document_id'] and str(v['locator'].get('paragraph'))==ay]
                    ayat_missing.append({'from':e,'referenced_ayat':ay,'candidate_ids':candidates})
                if re.search(r'(?m)\n\s*\n(?:Bagian\s+\w+|Paragraf\s+\d+|BAB\s+[IVXLCDM]+)\s*\n[^\n]+(?:\n[^\n]+){0,3}\s*$',source): heading_candidates.append(e)
        signals['same_article_ayat_refs_not_in_gold']=ayat_missing; signals['possible_trailing_heading_gold_ids']=heading_candidates
        if ayat_missing and not exact: issue('same_article_ayat_reference_coverage','Inspect cited ayat dependencies; add verified same-split paragraph when necessary to answer the actual question.')
        if rid in visual_by_record: issue('confirmed_source_boundary_artifact','Correct source via approved append-only patch; reconcile all related targets and hashes. Do not auto-trim active RAG.', 'confirmed')
        elif heading_candidates: issue('possible_trailing_heading','Check original PDF boundary before treating trailing structural heading as part of the norm; do not auto-trim.')
        if missing or q_missing or ayat_missing: crossref_flags.append({'id':rid,'priority':priority,'gold_ids':gold,'source_refs_not_in_gold':missing,'question_refs_not_in_gold':q_missing,'same_article_ayat_refs_not_in_gold':ayat_missing})
        if rid in clusterinfo: signals['same_gold_cluster']=clusterinfo[rid]; issue('same_gold_category_cluster','Compare members and retain only pedagogically distinct variants; no automatic removal.')
        overlap_arts=sorted(set(map(str,r['source_articles']))&set(bencharticle)); overlap_gold=sorted(set(gold)&set(benchid)); overlap_q=sorted(benchq.get(qnorm,set()))
        if r['split']=='test_candidate' or overlap_q:
            signals['benchmark_article_overlap']=overlap_arts; signals['benchmark_gold_overlap']=overlap_gold; signals['benchmark_exact_question_ids']=overlap_q
            if overlap_arts or overlap_gold: issue('legacy_benchmark_overlap','Keep test candidate unfrozen and report prior-topic overlap; do not use for checkpoint selection or call fully independent.')
            if overlap_q: issue('legacy_benchmark_exact_question','Investigate benchmark exact question overlap; do not use overlapping training/test item as independent evaluation.', 'confirmed')
        if priority=='P1' and not issues: issue('prior_p1_flag_manual_check','Manually reevaluate historical P1 flag against corrected evidence.')
        if priority=='P2' and not issues: issue('prior_p2_flag_manual_check','Manually verify historical indicator; no automatic pass.')
        codes={i['code'] for i in issues}; urgent=bool(codes&{'exact_quote_mismatch_after_source_patch','stale_target_source_artifact','legacy_benchmark_exact_question','confirmed_source_boundary_artifact'})
        objective=bool(set(concrete)&{'verbatim_nonlookup_target','question_contains_answer','generic_concept_prompt','hypothetical_without_individual_facts','generic_missing_fact','empty_case_template','comparison_relation_not_explained','withheld_gold_prompt_hint'})
        disposition='blocking_source_or_exact_overlap' if urgent else ('rewrite_recommended' if objective else 'manual_semantic_or_design_review')
        # Neither static indicators nor source equality prove semantic/legal quality.
        item={'id':rid,'priority':priority,'split':r['split'],'category':cat,'historical_flags':origflags,'evidence_ids':gold,'source_articles':r['source_articles'],'question_sha256':digest(q),'target_sha256':digest(r['messages'][-1]['content']),'disposition':disposition,'issues':issues,'signals':signals,'actions':list(dict.fromkeys(actions)),'semantic_review_complete':False}
        (ledger if priority!='supplemental' else additions).append(item); cat_counts[(priority,cat)]+=1; split_counts[(priority,r['split'])]+=1; action_counts[(priority,disposition)]+=1
        for i in issues: metrics[(priority,i['code'])]+=1; confirmed[(priority,i['code'])]+=i['certainty']=='confirmed'
    assert len(ledger)==1100 and len(additions)==6
    def tally(c): return [{'priority':p,'name':k,'count':v} for (p,k),v in sorted(c.items())]
    test=[r for r in allr.values() if r['split']=='test_candidate']; bench_overlap={'all_200_test_candidate_article':sum(bool(set(map(str,r['source_articles']))&set(bencharticle)) for r in test),'all_200_test_candidate_gold':sum(bool(set(r['evidence_ids'])&set(benchid)) for r in test),'all_200_test_candidate_exact_question':sum(norm(r['question']) in benchq for r in test),'all_train_exact_legacy_question':sum(norm(r['question']) in benchq for r in allr.values() if r['split']=='train')}
    split_overlap=[{'a':a,'b':b,'source_article_overlap':len(splitarticles[a]&splitarticles[b]),'gold_overlap':len(splitgold[a]&splitgold[b])} for i,a in enumerate(SPLITS) for b in SPLITS[i+1:]]
    dump('review_ledger.jsonl',ledger); dump('supplemental_source_review.jsonl',additions); dump('same_gold_clusters.jsonl',clusters); dump('reference_review.jsonl',crossref_flags); dump('visual_source_findings.jsonl',visual_findings)
    report={'status':'static_review_completed_semantic_review_and_revision_pending','training_ready':False,'worklist_records':1100,'supplemental_records':6,'p0_excluded':331,'priorities':dict(Counter(by_priority.values())),'disposition_counts':tally(action_counts),'category_counts':tally(cat_counts),'split_counts':tally(split_counts),'issue_counts':tally(metrics),'confirmed_observation_counts':tally(confirmed),'exact_quote_mismatches':exact_mismatches,'cluster_count':len(clusters),'cluster_members':sum(len(x['members']) for x in clusters),'cluster_same_summary_pairs':sum(p['normalized_summary_equal'] for x in clusters for p in x['pairs']),'cluster_high_similarity_pairs_ge_085':sum(p['question_token_sequence_similarity']>=.85 for x in clusters for p in x['pairs']), 'possible_heading_chunk_ids':sorted({e for row in ledger for e in row['signals']['possible_trailing_heading_gold_ids']}),'benchmark_overlap':bench_overlap,'split_overlap':split_overlap,'benchmark_sha256':bh,'source_manifest_sha256':sha(FIX/'manifest.json'),'worklist_sha256':sha(FULL/'semantic_review_worklist.jsonl'),'original_audit_metrics_sha256':sha(FULL/'semantic_audit_metrics.json'),'exact_duplicate_questions':0,'all_2000_candidate_virtual_hashes_verified':True,'runtime_validator_executed':False,'human_or_legal_review':False,'files':{k:sha(HERE/k) for k in ('review_ledger.jsonl','supplemental_source_review.jsonl','same_gold_clusters.jsonl','reference_review.jsonl','visual_source_findings.jsonl')}}
    (HERE/'metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps({k:v for k,v in report.items() if k not in ('issue_counts','confirmed_observation_counts','category_counts','files','benchmark_sha256')},indent=2))
if __name__=='__main__': main()
