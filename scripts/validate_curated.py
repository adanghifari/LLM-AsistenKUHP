"""Validate Task 1–2 structural invariants, not effective legal status."""
import hashlib
import json
from collections import Counter
from curation_common import *

def require(condition,message):
    if not condition:
        raise ValueError(message)

def validate():
    sources=check_source()
    pages={(p["law_id"],p["pdf_page"]):p for law in sources for p in read_jsonl(f"data/pages/{law}.jsonl")}
    normative=read_jsonl("data/curated/normative_units.jsonl")
    explanation=read_jsonl("data/curated/explanations.jsonl")
    amendments=read_jsonl("data/candidates/uu_2026_kuhp_amendment_items.jsonl")
    reviews=read_jsonl("audit/reviews.jsonl")
    corrections=read_jsonl("audit/corrections.jsonl")
    quarantine=read_jsonl("audit/quarantine.jsonl")
    findings=read_jsonl("audit/visual_findings.jsonl")
    crosschecks=read_jsonl("audit/ocr_crosscheck.jsonl")
    source_review_path=ROOT/"audit/full_corpus_v1/source_reviews.jsonl"
    source_reviews=read_jsonl("audit/full_corpus_v1/source_reviews.jsonl") if source_review_path.exists() else []
    source_reviews_by_unit={r["unit_id"]:r for r in source_reviews if r.get("unit_kind")=="explanation"}
    require(len(source_reviews_by_unit)==sum(r.get("unit_kind")=="explanation" for r in source_reviews),"Duplicate explanation source-review record")
    all_units=normative+explanation+amendments
    by_id={u["unit_id"]:u for u in all_units}
    require(len(by_id)==len(all_units),"Duplicate unit ID")
    for u in normative+explanation:
        uid=u["unit_id"]; law=u["law_id"]; source=sources[law]
        require(u["review_status"] in STATUSES, f"Unknown review status: {uid}")
        require(u["source_sha256"]==source["sha256"] and u["source_version"]==law,f"Provenance mismatch: {uid}")
        require(bool(u["text"].strip()) and bool(u["pdf_pages"]),f"Missing text/page: {uid}")
        require(all((law,p) in pages for p in u["pdf_pages"]),f"Page outside source: {uid}")
        for span in u["source_spans"]:
            require(span["pdf_page"] in u["pdf_pages"],f"Span not in stated pages: {uid}")
            require(1<=span["line_start"]<=span["line_end"]<=len(pages[law,span["pdf_page"]]["raw_text"].splitlines()),f"Invalid line span: {uid}")
        if u.get("parent_id"):
            require(u["parent_id"] in by_id,f"Missing parent: {uid}")
        if u.get("candidate_target_id"):
            require(u["candidate_target_id"] in by_id, f"Invalid candidate target: {uid}")
        visited={uid}
        link=u.get("parent_id")
        while link:
            require(link not in visited,f"Cyclic parent relationship {uid}")
            visited.add(link);link=by_id[link].get("parent_id")
    articles=[u for u in normative if u["unit_type"]=="pasal"]
    require(sorted(u["article"] for u in articles)==list(range(1,625)),"Article coverage")
    require(len({r["review_id"] for r in reviews})==len(reviews),"Duplicate review ID")
    ar=[r for r in reviews if r["review_type"]=="article"]
    require({u["unit_id"] for u in articles}=={r["unit_id"] for r in ar},"Article review coverage")
    manual={x["article"]:x for x in findings if x["review_type"]=="article"}
    for u in articles:
        if u["review_status"]=="verified_source":
            require(u["article"] in manual and u["text"]==manual[u["article"]]["text"],"Unsubstantiated verified flag")
    heading=[r for r in reviews if r["review_type"]=="ignored_heading"]
    require(len(heading)==72 and {r["review_id"] for r in heading}=={f"heading:{n:03}" for n in range(1,73)},"Heading review coverage")
    pilot=[r for r in reviews if r["review_type"]=="pilot_comparison"]
    require(len(pilot)==8 and all(r["review_status"]=="verified_source" for r in pilot if r["review_id"] in {"pilot:487","pilot:494","pilot:495"}),"Pilot comparison coverage")
    correction_ids=[c["correction_id"] for c in corrections]
    require(len(set(correction_ids))==len(correction_ids),"Duplicate correction ID")
    for c in corrections:
        require(all(c.get(k) is not None for k in ["before","after","reason","reviewed_at","reviewer","source_sha256","pdf_pages"]),"Missing correction evidence")
    ep=[r for r in reviews if r["review_type"]=="explanation_page"]
    ep_expected={("UU-1-2023",p) for p in range(230,346)}|{("UU-1-2026",p) for p in range(52,72)}
    require(len(ep)==136 and {(r["law_id"],r["pdf_pages"][0]) for r in ep}==ep_expected,"Explanation page coverage")
    occupied=set()
    extraction_accounting=set()
    for e in explanation:
        require(e["unit_type"]=="penjelasan","Normative/explanation mixing")
        if e["review_status"]=="verified_source":
            proof=next((x for x in findings if x["review_type"]=="explanation" and x["unit_id"]==e["unit_id"]),None)
            require(proof and proof["text"]==e["text"] and proof["source_sha256"]==e["source_sha256"],"Unsubstantiated explanation verification")
        status=e["mapping_status"]
        require((e["parent_id"] is not None)==(status in {"candidate_mapped","amendment_context_only"}),"Invalid mapping state")
        if status=="candidate_mapped": require(e["parent_id"]==e["target_ref"],"Parent/target mismatch")
        if status=="amendment_context_only": require(e["context"].get("roman")=="VII" and by_id[e["parent_id"]]["unit_type"]=="amendment_item","Wrong amendment context")
        source_lines=[]
        for span in e["source_spans"]:
            p=span["pdf_page"]; raw=pages[e["law_id"],p]["raw_text"].splitlines()
            for i in range(span["line_start"],span["line_end"]+1):
                key=(e["law_id"],p,i)
                require(key not in occupied,f"Explanation lines duplicated: {key}")
                occupied.add(key);source_lines.append(raw[i-1])
        raw_span_text="\n".join(source_lines).strip()
        source_review=source_reviews_by_unit.get(e["unit_id"])
        if source_review:
            # Visual corrections may differ from the PDF text layer. Require an
            # immutable source-review record that ties the correction to both
            # the exact prior extraction and the verified image-backed text.
            require(e["review_status"]=="verified_source",f"Source-review record without verified status: {e['unit_id']}")
            require(source_review.get("review_status")=="verified_source",f"Invalid source-review status: {e['unit_id']}")
            require(source_review.get("law_id")==e["law_id"] and source_review.get("source_sha256")==e["source_sha256"],f"Source-review provenance mismatch: {e['unit_id']}")
            require(source_review.get("pdf_pages")==e["pdf_pages"],f"Source-review page mismatch: {e['unit_id']}")
            require(source_review.get("verified_source_spans")==e["source_spans"],f"Verified source spans mismatch: {e['unit_id']}")
            require(source_review.get("verified_text")==e["text"],f"Verified source text mismatch: {e['unit_id']}")
            require(source_review.get("verified_text_sha256")==hashlib.sha256(e["text"].encode("utf-8")).hexdigest(),f"Verified source text hash mismatch: {e['unit_id']}")
            before_spans=source_review.get("before_source_spans",[])
            before_lines=[]
            for span in before_spans:
                prior_scope_pages=source_review.get("scope_pdf_pages",e["pdf_pages"])
                require(span["pdf_page"] in prior_scope_pages,f"Prior source span outside original scope pages: {e['unit_id']}")
                source_page=pages[e["law_id"],span["pdf_page"]]["raw_text"].splitlines()
                require(1<=span["line_start"]<=span["line_end"]<=len(source_page),f"Invalid prior source span: {e['unit_id']}")
                before_lines.extend(source_page[span["line_start"]-1:span["line_end"]])
            previous_text="\n".join(before_lines).strip()
            require(previous_text==source_review.get("previous_text"),f"Prior extracted text does not reproduce source spans: {e['unit_id']}")
            require(source_review.get("before_text_sha256")==hashlib.sha256(previous_text.encode("utf-8")).hexdigest(),f"Prior extracted text hash mismatch: {e['unit_id']}")
            accounting_spans=before_spans
        else:
            # Rows without a correction record must remain exact reproductions
            # of their cited PyMuPDF page spans.
            require(raw_span_text==e["text"],f"Explanation text does not reproduce source spans: {e['unit_id']}")
            accounting_spans=e["source_spans"]
        # Page accounting describes the original extraction. Keep it separate
        # from the verified locator so a visually narrowed boundary does not
        # make the source-page line inventory appear incomplete.
        for span in accounting_spans:
            raw=pages[e["law_id"],span["pdf_page"]]["raw_text"].splitlines()
            for i in range(span["line_start"],span["line_end"]+1):
                key=(e["law_id"],span["pdf_page"],i)
                require(key not in extraction_accounting,f"Original explanation lines duplicated: {key}")
                extraction_accounting.add(key)
    for row in ep:
        law=row["law_id"];p=row["pdf_pages"][0]
        require(sum(row["line_dispositions"].values())==row["nonempty_lines"],"Explanation accounting mismatch")
        require(sum(k[0]==law and k[1]==p for k in extraction_accounting)==row["line_dispositions"].get("content",0),"Unassigned explanation content")
    require({e["context"].get("article") for e in explanation if e["law_id"]=="UU-1-2023" and e["context"].get("article")}==set(map(str,range(1,625))),"Explanation article coverage")
    require({e["context"].get("item") for e in explanation if e["law_id"]=="UU-1-2026" and e["context"].get("roman")=="VII"}==set(range(1,56)),"Explanation amendment item coverage")
    require(len(crosschecks)==760 and len({r["review_id"] for r in crosschecks})==760,"Independent OCR comparison coverage")
    require({r["unit_id"] for r in crosschecks[:624]}=={u["unit_id"] for u in articles},"Independent OCR article coverage")
    require(all(q["review_status"]=="quarantined" and q.get("reason") for q in quarantine),"Invalid quarantine record")
    candidates=read_jsonl("data/rag/candidate_chunks.jsonl")
    require(len(candidates)==815 and all(x["review_status"]=="needs_review" for x in candidates),"Candidate RAG was promoted")
    require(not (ROOT/"data/rag/active_chunks.jsonl").exists(),"Unexpected active index")
    stats={
        "article_review_status":dict(Counter(u["review_status"] for u in articles)),
        "normative_unit_types":dict(Counter(u["unit_type"] for u in normative)),
        "heading_dispositions":dict(Counter(r["disposition"] for r in heading)),
        "explanations":{law:dict(Counter(e["mapping_status"] for e in explanation if e["law_id"]==law)) for law in sources},
        "explanation_units":len(explanation),"explanation_review_status":dict(Counter(e["review_status"] for e in explanation)), "explanation_source_reviews":len(source_reviews_by_unit), "corrections":len(corrections),
        "quarantine":dict(Counter(r["review_type"] for r in quarantine)),
        "crosscheck_records":len(crosschecks),
        "article_differences":sum(r.get("difference_count",0)>0 for r in crosschecks[:624]),
        "source_verified":len(manual),"result":"PASS: structural validation only; not active legal corpus"
    }
    return stats

if __name__=="__main__":
    stats=validate()
    # Keep the frozen audit bytes identical across Windows and Unix reruns.
    (ROOT/"audit/curation_validation.json").write_bytes((json.dumps(stats,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(json.dumps(stats,ensure_ascii=False,indent=2))
