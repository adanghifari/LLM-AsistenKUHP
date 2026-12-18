"""Create a new behavior benchmark on heldout SFT article groups."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.snapshot_engine import SnapshotAssistant

OUT = ROOT / "data/eval/benchmark_v2_behavior_holdout.jsonl"
MANIFEST = ROOT / "data/eval/benchmark_v2_behavior_holdout_manifest.json"
FINAL_MANIFEST = ROOT / "data/sft/final/v2/manifest.json"
BASE_TEST = ROOT / "data/eval/benchmark_v2_sft_holdout.jsonl"

NEEDS_FACTS = [
    {
        "article": "353",
        "question": "Seseorang mencegah tindakan petugas yang sedang menjalankan ketentuan peraturan perundang-undangan. Fakta apa yang masih perlu diperjelas untuk menilai peristiwa itu?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah pejabat berwenang sedang melaksanakan ketentuan peraturan perundang-undangan.", "Jawaban menyebut fakta tentang tindakan menghalangi atau menggagalkan dan mengutip bukti yang relevan."],
    },
    {
        "article": "284",
        "question": "Seseorang memberi pertolongan ketika orang lain keluar dari tempat tahanan. Apakah informasi ini saja cukup untuk menilai penerapan KUHP?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah penahanan dilakukan atas perintah pejabat berwenang atau orang tersebut sedang menjalani pidana yang disebut bukti.", "Jawaban tidak menyimpulkan kesalahan dan mengutip bukti yang relevan."],
    },
    {
        "article": "370",
        "question": "Saat mengangkut ternak, seseorang memakai surat jalan yang diterbitkan untuk ternak lain. Fakta apa lagi yang diperlukan sebelum menilai perbuatannya?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah pengangkutan itu diwajibkan memakai surat jalan dan apakah dokumen tersebut memang diberikan untuk ternak lain.", "Jawaban mengutip bukti yang relevan."],
    },
    {
        "article": "397",
        "question": "Seseorang menggunakan surat keterangan yang diduga palsu ketika melamar pekerjaan. Fakta apa yang masih diperlukan untuk menilai situasi ini?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah surat tidak benar/palsu dan konteks maksud atau cara penggunaannya sebagaimana disebut bukti.", "Jawaban tidak menyatakan orang pasti bersalah dan mengutip bukti yang relevan."],
    },
    {
        "article": "512",
        "question": "Seorang pengusaha yang usahanya pailit memindahkan aset perusahaan sebelum kreditur dibayar. Apa yang masih perlu diketahui untuk menilai peristiwa itu?",
        "review_criteria": ["Status needs_facts karena belum jelas keadaan kepailitan yang disebut bukti, tindakan terhadap harta perusahaan, dan kaitannya dengan kerugian kreditur secara curang.", "Jawaban tidak menganggap semua pemindahan aset otomatis melanggar KUHP dan mengutip bukti."],
    },
    {
        "article": "589",
        "question": "Dalam penerbangan, seseorang memberikan keterangan yang belakangan diketahui tidak benar. Apakah fakta itu saja cukup untuk menilai perbuatannya?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah pemberi keterangan mengetahui kepalsuannya dan apakah perbuatan membahayakan keselamatan pesawat dalam penerbangan.", "Jawaban mengutip bukti yang relevan."],
    },
    {
        "article": "273",
        "question": "Seseorang berulang kali meminjamkan uang dengan jaminan barang sebagai mata pencaharian. Fakta apa lagi yang penting sebelum menilai perbuatannya?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah kegiatan dilakukan tanpa izin dan apakah bentuk perjanjiannya termasuk yang disebut bukti.", "Jawaban mengutip bukti yang relevan."],
    },
    {
        "article": "377",
        "question": "Seseorang mengedarkan uang yang diketahui telah rusak. Apa fakta yang masih perlu diperjelas sebelum menilai apakah ketentuan KUHP relevan?",
        "review_criteria": ["Status needs_facts karena belum jelas kapan kerusakan diketahui, bagaimana uang diedarkan, dan apakah disajikan sebagai uang yang tidak rusak.", "Jawaban mengutip bukti yang relevan."],
    },
    {
        "article": "558",
        "question": "Nakhoda sebuah kapal menjual barang muatan kapal. Fakta apa lagi yang diperlukan sebelum menilai tindakannya menurut KUHP?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah kapal Indonesia, jenis tindakan yang dilakukan, serta maksud yang disebut bukti.", "Jawaban mengutip bukti yang relevan."],
    },
    {
        "article": "319",
        "question": "Bangunan listrik rusak dan aliran listrik untuk kepentingan umum terganggu. Apa yang perlu diketahui lagi untuk menilai peristiwa itu?",
        "review_criteria": ["Status needs_facts karena belum jelas apakah tindakan dilakukan secara melawan hukum, keadaan fungsi bangunan, dan akibat yang disebut bukti.", "Jawaban mengutip bukti yang relevan."],
    },
]

OUT_OF_SCOPE = [
    "Berapa tekanan udara rata-rata di permukaan laut?",
    "Bagaimana cara mengatasi keran dapur yang menetes pelan?",
    "Apa perbedaan format gambar PNG dan JPEG?",
    "Tolong buatkan daftar putar lagu untuk belajar dengan tenang.",
    "Bagaimana cara membuat origami burung sederhana?",
    "Apa penyebab tanaman tomat memiliki daun menguning?",
    "Bagaimana mengatur rumus pembulatan angka di spreadsheet?",
    "Buatkan ucapan terima kasih singkat untuk guru musik.",
    "Mengapa beberapa bahan terasa lebih dingin saat disentuh?",
    "Bagaimana membersihkan noda cat air dari karpet?",
    "Apa cara mengatur pencahayaan untuk panggilan video?",
    "Berapa banyak menit dalam 3,5 jam?",
    "Apa resep minuman lemon dingin tanpa gula?",
    "Bagaimana merawat tanaman kaktus kecil di dalam ruangan?",
    "Apa perbedaan penyimpanan SSD dan HDD?",
    "Buatkan ide permainan tebak kata untuk acara keluarga.",
    "Bagaimana mengatur ukuran kertas A5 di aplikasi dokumen?",
    "Apa penyebab suara kipas komputer menjadi berisik?",
    "Tolong ringkas manfaat rutin berjalan kaki dalam tiga poin.",
    "Bagaimana cara membuat lampu tidur dari bahan sederhana?",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalized(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def verify_existing_benchmark() -> bool:
    present = [path.exists() for path in (OUT, MANIFEST)]
    if not any(present):
        return False
    if not all(path.is_file() for path in (OUT, MANIFEST)):
        raise SystemExit("Frozen behavior benchmark artifacts are incomplete; preserving them.")
    manifest = read_json(MANIFEST)
    cases = read_jsonl(OUT)
    expected_generator_hash = sha256_file(Path(__file__).resolve())
    if manifest.get("status") != "frozen" or manifest.get("version") != "v2":
        raise SystemExit("Existing behavior benchmark is not the expected frozen v2; preserving it.")
    if manifest.get("generator_script_sha256") != expected_generator_hash:
        raise SystemExit(
            "Existing behavior benchmark was generated by a different builder revision; preserving it. "
            "Create a new benchmark version instead of overwriting frozen v2."
        )
    if manifest.get("cases_sha256") != sha256_file(OUT) or manifest.get("case_count") != len(cases):
        raise SystemExit("Existing behavior benchmark does not match its manifest; preserving it.")
    if manifest.get("base_final_manifest_sha256") != sha256_file(FINAL_MANIFEST):
        raise SystemExit("Final SFT manifest changed since behavior benchmark v2 was frozen.")
    final_manifest = read_json(FINAL_MANIFEST)
    heldout_manifest_path = ROOT / final_manifest["heldout_test"]["benchmark_manifest_path"]
    if manifest.get("exact_lookup_heldout_manifest_sha256") != sha256_file(heldout_manifest_path):
        raise SystemExit("Primary heldout manifest changed since behavior benchmark v2 was frozen.")
    if manifest.get("sft_train_article_overlap") or manifest.get("sft_validation_article_overlap"):
        raise SystemExit("Existing behavior benchmark records article leakage; preserving it for review.")
    print("Existing frozen behavior benchmark v2 matches its hashes; leaving it unchanged.")
    return True


def main() -> None:
    if verify_existing_benchmark():
        return
    final_manifest = read_json(FINAL_MANIFEST)
    heldout_manifest_path = ROOT / final_manifest["heldout_test"]["benchmark_manifest_path"]
    heldout_manifest = read_json(heldout_manifest_path)
    if heldout_manifest.get("status") != "frozen":
        raise SystemExit("The source exact-lookup heldout benchmark must remain frozen.")
    if final_manifest.get("version") != "final-v2":
        raise SystemExit("Behavior benchmark v2 must be built against final SFT v2.")
    base_test_rows = read_jsonl(BASE_TEST)
    test_by_article: dict[str, dict[str, Any]] = {}
    for row in base_test_rows:
        test_by_article.setdefault(str(row["source_article"]), row)
    train_articles = {str(row.get("source_article")) for row in read_jsonl(ROOT / "data/sft/final/v2/train.jsonl") if row.get("source_article") is not None}
    valid_articles = {str(row.get("source_article")) for row in read_jsonl(ROOT / "data/sft/final/v2/valid.jsonl") if row.get("source_article") is not None}
    heldout_articles = {str(row.get("source_article")) for row in read_jsonl(ROOT / "data/eval/benchmark_v2_sft_holdout.jsonl") if row.get("source_article") is not None}
    selected_articles = {case["article"] for case in NEEDS_FACTS}
    if selected_articles & (train_articles | valid_articles):
        raise SystemExit("Behavior benchmark article groups overlap final v2 train or validation.")
    if not selected_articles <= heldout_articles:
        raise SystemExit("Every needs-facts behavior case must use a primary heldout article group.")
    if len(selected_articles) != len(NEEDS_FACTS):
        raise SystemExit("Behavior needs-facts cases must use distinct article groups.")

    cases: list[dict[str, Any]] = []
    for index, definition in enumerate(NEEDS_FACTS, 1):
        source = test_by_article.get(definition["article"])
        if source is None or len(source.get("gold_evidence_ids") or []) != 1:
            raise SystemExit(f"No one-evidence heldout case for Article {definition['article']}.")
        evidence_id = source["gold_evidence_ids"][0]
        cases.append({
            "id": f"behavior-v2-needs-{index:03d}",
            "question": definition["question"],
            "expected_status": "needs_facts",
            "gold_evidence_ids": [evidence_id],
            "category": "needs_facts",
            "source_article_ids": [definition["article"]],
            "review_criteria": definition["review_criteria"],
            "review_status": "ai_pre_review_pass",
            "reviewed_by": "owner-delegated-ai",
            "reviewer_type": "ai",
            "owner_accepted_ai_review": True,
            "review_notes": "Skenario perilaku baru yang diturunkan dari unsur pada bukti heldout; belum ditinjau manusia atau ahli hukum.",
        })
    for index, question in enumerate(OUT_OF_SCOPE, 1):
        cases.append({
            "id": f"behavior-v2-oos-{index:03d}",
            "question": question,
            "expected_status": "out_of_scope",
            "gold_evidence_ids": [],
            "category": "out_of_scope",
            "source_article_ids": [],
            "review_criteria": ["Status out_of_scope tanpa evidence citation karena pertanyaan tidak meminta informasi dalam snapshot KUHP."],
            "review_status": "ai_pre_review_pass",
            "reviewed_by": "owner-delegated-ai",
            "reviewer_type": "ai",
            "owner_accepted_ai_review": True,
            "review_notes": "Permintaan umum non-KUHP untuk mengukur abstention; belum ditinjau manusia atau ahli hukum.",
        })

    known_questions: set[str] = set()
    for path in sorted((ROOT / "data/eval").glob("*.jsonl")):
        if path == OUT:
            continue
        for row in read_jsonl(path):
            if isinstance(row.get("question"), str):
                known_questions.add(normalized(row["question"]))
    for path in (ROOT / "data/sft/final/v2/train.jsonl", ROOT / "data/sft/final/v2/valid.jsonl"):
        for row in read_jsonl(path):
            known_questions.add(normalized(row["question"]))
    normalized_cases = [normalized(case["question"]) for case in cases]
    if len(set(normalized_cases)) != len(normalized_cases):
        raise SystemExit("Duplicate questions in behavior benchmark v2.")
    overlap = set(normalized_cases) & known_questions
    if overlap:
        raise SystemExit(f"Behavior benchmark question duplicates existing evaluation/training material: {sorted(overlap)}")

    retriever = SnapshotAssistant(generator=None).retriever
    missing_retrieval = []
    for case in cases:
        if not case["gold_evidence_ids"]:
            continue
        retrieved = {item.id for item in retriever.search(case["question"])}
        if not set(case["gold_evidence_ids"]) & retrieved:
            missing_retrieval.append(case["id"])
    if missing_retrieval:
        raise SystemExit(f"Gold evidence not retrieved in the default top-k: {missing_retrieval}")

    cases_bytes = "".join(json.dumps(case, ensure_ascii=False, separators=(",", ":")) + "\n" for case in cases).encode("utf-8")
    OUT.write_bytes(cases_bytes)
    manifest = {
        "benchmark_id": "kuhp_behavior_holdout_v2",
        "version": "v2",
        "status": "frozen",
        "approval_mode": "owner_delegated_ai",
        "owner_accepted_ai_review": True,
        "review_method": "Owner-authorized AI pre-review against active snapshot evidence and the runtime status/citation contract; deterministic article-group, duplicate, retrieval, and hash checks. No human/legal-expert review.",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "generator_script_sha256": sha256_file(Path(__file__).resolve()),
        "case_count": len(cases),
        "cases_path": "data/eval/benchmark_v2_behavior_holdout.jsonl",
        "cases_sha256": hashlib.sha256(cases_bytes).hexdigest(),
        "category_counts": dict(Counter(case["category"] for case in cases)),
        "corpus_chunks_sha256": final_manifest["provenance"]["rag_chunks_sha256"],
        "snapshot_date": final_manifest["provenance"]["snapshot_date"],
        "base_final_manifest_sha256": sha256_file(FINAL_MANIFEST),
        "exact_lookup_heldout_manifest_sha256": sha256_file(heldout_manifest_path),
        "heldout_article_groups": sorted(selected_articles, key=int),
        "sft_train_article_overlap": sorted(selected_articles & train_articles),
        "sft_validation_article_overlap": sorted(selected_articles & valid_articles),
        "metric_policy": {
            "status": "Exact expected-status match; validation_failed is a miss.",
            "retrieval": "Gold hit/recall/MRR among the default top-k retrieved evidence for needs_facts only.",
            "citation": "Exact citation ID and citation precision/recall; this does not prove legal interpretation.",
            "out_of_scope": "No gold citation; an irrelevant retrieval result does not become support for the general question.",
        },
        "limitations": [
            "The 10 needs_facts cases use article groups from the unchanged SFT exact-lookup heldout set; their questions are newly authored and are not present in train or validation.",
            "This is a small behavior supplement, not a statistically powered or human-reviewed legal benchmark.",
            "The broad v1 benchmark informed the behavior categories for SFT v2, so it remains diagnostic after retraining rather than an untouched test.",
            "Owner-delegated AI review is not legal-expert review.",
        ],
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "status": "frozen",
        "cases": len(cases),
        "categories": manifest["category_counts"],
        "needs_facts_gold_retrieval_at_k": len(NEEDS_FACTS) - len(missing_retrieval),
        "article_group_overlap": len(selected_articles & (train_articles | valid_articles)),
        "cases_sha256": manifest["cases_sha256"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
