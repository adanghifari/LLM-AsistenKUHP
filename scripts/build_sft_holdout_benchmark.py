"""Freeze the SFT article-disjoint test split as an exact-lookup A/B benchmark."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/sft/candidate/v2"
AUDIT = ROOT / "audit/sft_curation_v2"
RAG = ROOT / "data/rag/v2"
EVAL_DIR = ROOT / "data/eval"
OUTPUT = EVAL_DIR / "benchmark_v2_sft_holdout.jsonl"
MANIFEST_OUTPUT = EVAL_DIR / "benchmark_v2_sft_holdout_manifest.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise SystemExit(f"Blank JSONL row at {path}:{line_number}")
        row = json.loads(line)
        if not isinstance(row, dict):
            raise SystemExit(f"Expected JSON object at {path}:{line_number}")
        rows.append(row)
    return rows


def main() -> int:
    if OUTPUT.exists() or MANIFEST_OUTPUT.exists():
        raise SystemExit("Refusing to overwrite an existing heldout benchmark.")
    validation = read_json(AUDIT / "validation.json")
    if validation.get("status") != "PASS":
        raise SystemExit("SFT candidate v2 must pass its full validator first.")
    candidate_manifest_path = CANDIDATE / "manifest.json"
    candidate_manifest = read_json(candidate_manifest_path)
    candidate_hash = sha256_file(candidate_manifest_path)
    if validation.get("provenance", {}).get("candidate_manifest_sha256") != candidate_hash:
        raise SystemExit("SFT validation report does not match the current candidate manifest.")
    rag_manifest = read_json(RAG / "manifest.json")
    snapshot_hash = rag_manifest["output_sha256"]["chunks.jsonl"]
    if candidate_manifest.get("provenance", {}).get("snapshot_chunks_sha256") != snapshot_hash:
        raise SystemExit("SFT candidate is not tied to the active RAG snapshot.")

    train_rows = read_jsonl(CANDIDATE / "train.jsonl")
    valid_rows = read_jsonl(CANDIDATE / "valid.jsonl")
    test_rows = read_jsonl(CANDIDATE / "test.jsonl")
    train_valid_articles = {
        str(row["source_article"]).upper() for row in train_rows + valid_rows
    }
    test_articles = {str(row["source_article"]).upper() for row in test_rows}
    if train_valid_articles & test_articles:
        raise SystemExit("SFT test split overlaps train or validation articles.")

    cases = []
    for ordinal, row in enumerate(test_rows, 1):
        if row.get("split") != "test" or row.get("review_status") != "marked":
            raise SystemExit(f"Unexpected review/split metadata in heldout row {row.get('id')}.")
        messages = row.get("messages", [])
        if len(messages) != 3 or messages[-1].get("role") != "assistant":
            raise SystemExit(f"Invalid training messages for heldout row {row.get('id')}.")
        target = json.loads(messages[-1].get("content", ""))
        if target.get("status") != "supported":
            raise SystemExit(f"Expected supported target for heldout row {row.get('id')}.")
        summary = target.get("summary", "")
        if "\n" not in summary:
            raise SystemExit(f"Expected answer title/body separation is missing for {row.get('id')}.")
        reference = summary.split("\n", 1)[1].strip()
        reference_hash = sha256_text(reference)
        if reference_hash != row.get("source_answer_body_sha256"):
            raise SystemExit(f"Heldout answer body hash mismatch for {row.get('id')}.")
        evidence_ids = row.get("evidence_ids")
        if not isinstance(evidence_ids, list) or len(evidence_ids) != 1:
            raise SystemExit(f"Heldout row must cite one verified evidence ID: {row.get('id')}.")
        cases.append(
            {
                "id": f"sft-holdout-{ordinal:04d}",
                "question": row["question"],
                "category": "sft_holdout_exact_lookup",
                "expected_status": "supported",
                "gold_evidence_ids": evidence_ids,
                "expected_answer_text": reference,
                "expected_answer_sha256": reference_hash,
                "review_criteria": [
                    "Status supported untuk pertanyaan bunyi pasal/ayat yang memiliki bukti tepat.",
                    "Summary memuat bunyi ketentuan sesuai teks pada expected_answer_text; token F1 dipakai sebagai kemiripan leksikal, bukan vonis legal.",
                    "Jawaban mencantumkan evidence ID gold dan tidak menambah nomor atau klaim yang tidak didukung.",
                ],
                "review_status": "ai_pre_review_pass",
                "reviewed_by": "owner-delegated-ai",
                "reviewer_type": "ai",
                "owner_accepted_ai_review": True,
                "source_candidate_id": row["id"],
                "source_candidate_split": "test",
                "source_article": str(row["source_article"]),
            }
        )

    if not cases:
        raise SystemExit("The heldout SFT test split is empty.")
    payload = "".join(
        json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n"
        for case in cases
    )
    cases_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    OUTPUT.write_text(payload, encoding="utf-8", newline="\n")
    manifest = {
        "benchmark_id": "kuhp_sft_holdout_v1",
        "version": "v1",
        "status": "frozen",
        "approval_mode": "owner_delegated_ai",
        "owner_accepted_ai_review": True,
        "review_method": "Deterministic conversion of the candidate-v2 article-disjoint test split after all-row source/evidence/schema/tokenizer validation. Owner delegated AI review; this is not a human legal opinion.",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "case_count": len(cases),
        "cases_path": "data/eval/benchmark_v2_sft_holdout.jsonl",
        "cases_sha256": cases_hash,
        "corpus_chunks_sha256": snapshot_hash,
        "snapshot_date": rag_manifest["snapshot_date"],
        "source_qna_sha256": candidate_manifest["provenance"]["source_qna_sha256"],
        "sft_candidate_manifest_sha256": candidate_hash,
        "sft_candidate_test_sha256": sha256_file(CANDIDATE / "test.jsonl"),
        "sft_candidate_test_rows": len(test_rows),
        "sft_test_article_count": len(test_articles),
        "train_validation_test_article_overlap": 0,
        "metric_policy": {
            "routing": "Status accuracy on all cases",
            "retrieval": "Gold evidence hit rate, recall, and MRR at top-k",
            "citation": "Gold evidence precision/recall; citations outside an incomplete gold list require interpretation",
            "answer_text": "Exact match after whitespace/case normalization plus word-level token F1, scored from parsed raw model summary; not a legal correctness judgment",
            "abstention": "Not covered by this exact direct-lookup benchmark; use broad benchmark v1 for supplementary routing diagnostics",
        },
        "limitations": [
            "All cases are supported direct statute-lookup questions derived from the SFT test split.",
            "The test split is excluded from final train and validation files and must never be used for training or checkpoint selection.",
            "This benchmark complements, but does not replace, the broad benchmark v1.",
            "AI/delegated deterministic checks are not a substitute for legal-expert review.",
        ],
    }
    MANIFEST_OUTPUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": manifest["status"],
        "case_count": manifest["case_count"],
        "cases_sha256": cases_hash,
        "snapshot_chunks_sha256": snapshot_hash,
        "test_articles": len(test_articles),
        "train_valid_test_article_overlap": 0,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
