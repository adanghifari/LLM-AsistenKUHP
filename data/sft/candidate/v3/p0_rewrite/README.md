# Kandidat V3 — rewrite 331 pertanyaan P0

**Tanggal:** 19 Desember 2026. **Status:** `draft_pending_semantic_review`; `training_ready=false`. Ini iterasi kandidat terpisah, bukan promosi ke `final/v3`.

## Cakupan revisi

Input adalah 2.000 record dari [`full_revision`](../full_revision/README.md) dengan sumber terpilih dari snapshot RAG v2. Revisi hanya menyentuh 331 pertanyaan P0 yang berakhir terpotong: 274 train, 37 validation, dan 20 test candidate.

| Kategori P0 | Train | Validation | Test candidate | Total |
| --- | ---: | ---: | ---: | ---: |
| `conceptual_explanation` | 117 | 17 | 10 | 144 |
| `incomplete_facts` | 153 | 20 | 10 | 183 |
| `plain_language` | 4 | 0 | 0 | 4 |
| **Total** | **274** | **37** | **20** | **331** |

Pertanyaan dirumuskan dari `source_excerpt` pada evidence ID terpilih dan menyertakan locator pasal. Pertanyaan konseptual menanyakan konsep, syarat, akibat, perbuatan, atau batas yang tampak pada kutipan. Pertanyaan `incomplete_facts` menyebut fakta spesifik yang masih diperlukan. Untuk 183 record itu, `missing_facts` dan `reason` juga diselaraskan dengan gap fakta tersebut. 148 record lainnya hanya mengalami perubahan pertanyaan (144 konseptual dan 4 bahasa sederhana). `summary`, `status`, `evidence_ids`, konteks, prompt, metadata review, dan target lain dipertahankan.

Ledger [`question_changes.jsonl`](question_changes.jsonl) menyimpan ID, pertanyaan sebelum/sesudah, kategori, evidence ID, kutipan sumber, locator, dan gap fakta. [`rewrite_331_questions.ps1`](rewrite_331_questions.ps1) adalah materializer data-only dengan mode `-PreviewOnly`.

## Pemeriksaan statis

- Ketiga split berisi 1.600/200/200 record; ID dan distribusi tidak berubah.
- 331/331 P0 diganti; tidak ada pertanyaan exact duplikat dalam 2.000 record dan tidak ada pertanyaan baru yang kosong atau tanpa tanda tanya.
- Semua locator pasal dan evidence ID tersedia pada snapshot; kutipan dalam ledger cocok dengan chunk sumber. Ketidakcocokan sumber: 0.
- Record non-P0 yang berubah: 0. Perubahan target di luar `reason`/`missing_facts` untuk 183 `incomplete_facts`: 0. Target pilot berubah: 0.
- Checksum dan ukuran tiga JSONL cocok dengan [`manifest.json`](manifest.json). Hasil pemeriksaan repo: `git diff --check` bersih.

> Pemeriksaan ini memastikan struktur, provenance, cakupan perubahan, dan checksum; ia tidak membuktikan semua pertanyaan/target benar secara semantik atau hukum.

## Batas dan pekerjaan yang belum selesai

- Belum ada review manusia atau ahli hukum. Draft dibuat secara deterministik dari kutipan terpilih; setiap rumusan tetap perlu dibaca dan disahkan.
- Audit awal mencatat 835 P1-only dan 265 P2-only selain 331 P0. P0 selesai dalam iterasi ini, tetapi 1.100 ID non-P0 itu belum ditinjau; 569 record tanpa flag heuristik juga belum berarti siap training.
- `target_token_count` tetap `null`; tokenizer dan batas konteks belum divalidasi. Tidak menjalankan aplikasi, model, tokenizer, retrieval, validator resmi, test proyek, build, instalasi, atau training.
- Konteks candidate diwarisi dari konstruksi simulasi, bukan hasil retrieval aktual. `test_candidate` belum dibekukan dan 192/200 record-nya berbagi artikel dengan benchmark lama menurut audit semantik; jangan pakai untuk memilih checkpoint.
- Lisensi sumber Q&A dan relevansi semantik seluruh dataset belum dibereskan.

## Artefak dan integritas

- [`train.jsonl`](train.jsonl): 1.600 record; SHA-256 `62e5aadfa05a15671d89173d7f693fdc76be74fe4e462b8e4e12225bd702424d`.
- [`validation.jsonl`](validation.jsonl): 200 record; SHA-256 `246a9cf1d4dcf16ebd2d8b4b4148e65a2ac7bfba541bb308ea5dccc3c5613142`.
- [`test_candidate.jsonl`](test_candidate.jsonl): 200 record; SHA-256 `a20206f71b954fe57aac426ca189532ba250475d5d020756494a7402191bce04`.
- Total tiga split: 22.176.634 byte. Manifest kandidat SHA-256 `385ae6f0a96d060335571b7a8b87fb4b8aea1a2a35897f7ad9cbb7cfdfa90539`.
- Hash snapshot chunks sumber: `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`.

**Keputusan:** pertanyaan P0 telah ditulis ulang dan lolos pemeriksaan statis yang disebutkan. Kandidat tetap tertahan untuk review semantik/legal, review P1/P2, token, retrieval, dan pemisahan test; belum `final/v3` dan belum siap training.
