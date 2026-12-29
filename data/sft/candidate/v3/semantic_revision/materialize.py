"""Materialize the owner-approved P0 revision without importing project code/models."""
import hashlib
import json
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "p0_rewrite"
RAG = HERE.parents[3] / "rag" / "v2" / "chunks.jsonl"
SPLITS = ("train", "validation", "test_candidate")

# These retain the previous record verbatim; do not pretend missing evidence is complete.
HOLD = {
    105: "Redaksi pengecualian ayat (2) perlu pemeriksaan sumber primer.",
    121: "Potongan Pasal 422 ayat (1) tidak memuat awal norma.",
    122: "Ayat (1) yang menjadi dasar pidana sama tidak tersedia di konteks.",
    130: "Ayat (1) yang menjadi dasar pidana sama tidak tersedia di konteks.",
    135: "Isi ayat (1) huruf e, f, g yang ditanyakan tidak tersedia.",
    238: "Potongan Pasal 422 ayat (1) tidak memuat awal norma.",
    239: "Ayat (1) yang dirujuk tidak tersedia dan fakta perkara belum dapat dirancang aman.",
    247: "Ayat (1) yang dirujuk tidak tersedia di konteks.",
    249: "Konteks hanya memuat ayat (1), tanpa ketentuan pengecualian yang relevan bagi penerapan kasus.",
    252: "Isi ayat (1) huruf e, f, g yang diperlukan tidak tersedia.",
    266: "Norma umum tentang kewajiban hakim tidak cukup untuk menilai benar atau salahnya putusan konkret.",
    281: "Ayat (1) yang mendefinisikan perbuatan tidak tersedia di konteks.",
}
# Target is revised, but unrelated section headings remain in canonical chunks.
SOURCE_HOLD = {
    119: "Chunk Pasal 410 ayat (3) memuat judul bagian berikutnya.",
    236: "Chunk Pasal 410 ayat (3) memuat judul bagian berikutnya.",
    261: "Chunk Pasal 519 memuat judul bagian berikutnya.",
    267: "Chunk Pasal 530 memuat judul bagian berikutnya.",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines()]


def cards(name):
    result = {}
    for line in (HERE / name).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        no, *values = line.split("|")
        no = int(no)
        assert no not in result and all(values), (name, no)
        result[no] = values
    return result


def json_line(row):
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"))


def main():
    base_manifest = json.loads((BASE / "manifest.json").read_text(encoding="utf-8-sig"))
    assert sha(RAG) == base_manifest["source_chunks_sha256"]
    old_ledger = BASE / "question_changes.jsonl"
    assert sha(old_ledger) == base_manifest["change_ledger_sha256"]
    ledger = rows(old_ledger)
    assert len(ledger) == 331
    assert len({x["id"] for x in ledger}) == 331
    by_id = {x["id"]: i for i, x in enumerate(ledger, 1)}
    concepts = cards("concepts.psv")
    extra = cards("additional_rules.psv")
    cases = cards("cases.psv")
    questions = cards("questions.psv")
    assert all(len(x) == 2 for x in (*concepts.values(), *extra.values()))
    assert all(len(x) == 1 for x in questions.values())
    assert {i for i, x in enumerate(ledger, 1) if x["category"] == "incomplete_facts"} == set(cases)
    assert all(2 <= len(x) <= 6 and all(f.endswith("?") for f in x[1:]) for x in cases.values())
    gold_concepts = {tuple(ledger[i - 1]["evidence_ids"]): rule for i, rule in concepts.items() if ledger[i - 1]["category"] == "conceptual_explanation"}
    chunks = {c["chunk_id"]: c for c in rows(RAG)}
    change_log = []
    outputs = {}
    seen_ids, seen_questions = set(), set()
    category_counts, status_counts = Counter(), Counter()
    split_counts = {}
    for split in SPLITS:
        name = split + ".jsonl"
        path = BASE / name
        assert sha(path) == base_manifest["files"][name]["sha256"]
        # Keep unchanged records byte-for-byte apart from the JSONL newline convention.
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        out = []
        for line in lines:
            record = json.loads(line)
            rid = record["id"]
            assert rid not in seen_ids and record["split"] == split
            seen_ids.add(rid)
            n = by_id.get(rid)
            revised = record
            if n is not None:
                entry = ledger[n - 1]
                category = entry["category"]
                category_counts[category] += 1
                assert entry["split"] == split and record["question"] == entry["new_question"]
                assert record["question_type"] == category
                old_target = json.loads(record["messages"][-1]["content"])
                assert record["evidence_ids"] == entry["evidence_ids"] == old_target["evidence_ids"]
                assert old_target["status"] == ("needs_facts" if category == "incomplete_facts" else "supported")
                for eid, excerpt in zip(entry["evidence_ids"], entry["source_excerpts"], strict=True):
                    chunk = chunks[eid]
                    assert chunk["source_excerpt"].strip() == excerpt.strip()
                    assert chunk["review_status"] == "verified_source" and chunk["legal_status"] == "in_force_as_of_snapshot"
                    ctx = [c for c in record["context"] if c["evidence_id"] == eid]
                    assert len(ctx) == 1 and chunk["text"].strip() in ctx[0]["text"]
                old_q = record["question"]
                new_q, target = old_q, old_target.copy()
                if n in HOLD:
                    disposition, note = "hold_unchanged", HOLD[n]
                else:
                    if category == "incomplete_facts":
                        scenario, *missing = cases[n]
                        loc = entry["source_locators"]
                        endings = (
                            f"Bagaimana {loc} berlaku pada perkara ini?",
                            f"Bagaimana menilai keadaan ini berdasarkan {loc}?",
                            f"Apakah ketentuan {loc} relevan dengan situasi ini?",
                        )
                        new_q = scenario + " " + endings[n % len(endings)]
                        rule = extra.get(n) or gold_concepts[tuple(entry["evidence_ids"])]
                        target["missing_facts"] = missing
                    else:
                        rule = concepts[n]
                        new_q = questions.get(n, [old_q])[0]
                        target["missing_facts"] = []
                    target["summary"], target["reason"] = rule
                    # A yes/no answer to a general definition is not a conclusion
                    # about the incomplete case using the same evidence.
                    if category == "incomplete_facts":
                        for prefix in ("Ya, ", "Tidak, "):
                            if target["summary"].startswith(prefix):
                                text = target["summary"][len(prefix):]
                                target["summary"] = text[0].upper() + text[1:]
                    assert new_q.endswith("?") and "Pasal " in new_q and len(new_q) <= 420
                    assert record["messages"][1]["content"].count(old_q) == 1
                    record["question"] = new_q
                    record["messages"][1]["content"] = record["messages"][1]["content"].replace(old_q, new_q, 1)
                    record["messages"][-1]["content"] = json_line(target)
                    disposition = "revised_source_hold" if n in SOURCE_HOLD else "revised_pending_review"
                    note = SOURCE_HOLD.get(n, "AI-authored revision; legal/semantic approval pending.")
                    line = json_line(record)
                status_counts[disposition] += 1
                change_log.append({"ordinal": n, "id": rid, "split": split, "category": category,
                                   "disposition": disposition, "note": note, "evidence_ids": entry["evidence_ids"],
                                   "old_question": old_q, "new_question": new_q,
                                   "old_target": old_target, "new_target": target})
            q = revised["question"].strip().casefold()
            assert q not in seen_questions, (n, rid, revised["question"])
            seen_questions.add(q)
            out.append(line)
        assert len(out) == base_manifest["files"][name]["count"]
        outputs[name] = out
        split_counts[split] = len(out)
    assert len(change_log) == 331 and len(seen_ids) == 2000
    assert category_counts == {"conceptual_explanation": 144, "incomplete_facts": 183, "plain_language": 4}
    assert status_counts == {"revised_pending_review": 315, "hold_unchanged": 12, "revised_source_hold": 4}
    change_log.sort(key=lambda x: x["ordinal"])
    # All integrity checks above execute before the first dataset write.
    files = {}
    for name, data in outputs.items():
        path = HERE / name
        path.write_text("\n".join(data) + "\n", encoding="utf-8", newline="\n")
        assert path.read_text(encoding="utf-8").splitlines() == data
        files[name] = {"sha256": sha(path), "count": len(data), "bytes": path.stat().st_size}
    change_path = HERE / "semantic_changes.jsonl"
    change_path.write_text("\n".join(map(json_line, change_log)) + "\n", encoding="utf-8", newline="\n")
    holds = [x for x in change_log if x["disposition"] != "revised_pending_review"]
    (HERE / "hold_worklist.jsonl").write_text("\n".join(map(json_line, holds)) + "\n", encoding="utf-8", newline="\n")
    manifest = {
        "dataset_id": "kuhp_sft_v3_p0_semantic_revision",
        "status": "draft_blocked_pending_semantic_and_source_review",
        "training_ready": False,
        "count": len(seen_ids),
        "source_manifest_sha256": sha(BASE / "manifest.json"),
        "source_chunks_sha256": sha(RAG),
        "source_change_ledger_sha256": sha(old_ledger),
        "category_counts": dict(category_counts),
        "dispositions": dict(status_counts),
        "revised_records": 319,
        "hold_records": len(holds),
        "non_p0_records_changed": 0,
        "exact_question_duplicates": 0,
        "token_validation": False,
        "runtime_validator_executed": False,
        "human_or_legal_review": False,
        "split_counts": split_counts,
        "files": files,
        "semantic_changes_sha256": sha(change_path),
        "hold_worklist_sha256": sha(HERE / "hold_worklist.jsonl"),
        "notes": ["Only P0 ledger IDs are considered. 12 unchanged holds remain in draft splits; four revised targets retain source holds. Never train on these draft files.",
                  "All existing evidence, context, prompts, metadata, status labels, split membership and IDs remain unchanged except for the intended question and assistant target fields.",
                  "Test candidate remains unfrozen; do not use for checkpoint selection. No tokenizer or model used."],
    }
    (HERE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
