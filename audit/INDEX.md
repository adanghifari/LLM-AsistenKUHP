# Indeks artefak audit

Folder ini menyimpan ringkasan audit historis yang memberi konteks atas persiapan dataset. Artefak audit rinci, PDF sumber, dan gambar bukti tidak dibundel di repo LLM; repo dataset sumber tetap menjadi tempat audit dan rebuild utama.

| Lokasi | Isi | Status dan batas |
| --- | --- | --- |
| full_corpus_v1/README.md | Ringkasan diagnostik 1.758 unit pada 403 halaman | Historis; gate diagnostik tidak lulus dan tidak mempromosikan status data |
| full_corpus_v1/agreement_audit/REPORT.md | Ringkasan sampel 30 unit | Sampel single-pass; tidak mewakili akurasi seluruh korpus |
| full_corpus_v1/visual_review_v3/README.md | Ringkasan adjudikasi 13 rentang konflik | Hanya rentang terpilih; bukan verifikasi penuh unit atau korpus |
| full_corpus_v1/visual_review_v3/reviews.jsonl | Catatan temuan visual untuk rentang yang ditinjau | Tidak mengubah ledger atau status; tidak menyertakan gambar bukti |
| scope_expansion/RETRIEVAL_PROBE.md | Probe E5-only: 8 pertanyaan dalam snapshot dan 5 luar cakupan | Diagnostik kecil; bukan benchmark atau threshold produksi |
| qna_import/IMPORT_REPORT.md | Audit impor sumber Q&A 2.012 baris | PASS_WITH_WARNINGS; lima koreksi sumber diterapkan, empat pemetaan multi-chunk masih perlu ditangani; bukan data training final |
| qna_import/source_revisions_2026-12-16.md | Ringkasan koreksi yang diwarisi dari repo dataset | Lima baris dikoreksi di repo sumber; independen review masih diperlukan |
| qna_import/known_mapping_findings_2026-12-16.jsonl | Empat pengecualian pemetaan bukti | Tidak masuk kandidat v1 karena bukti multi-chunk belum dipetakan |
| sft_curation_v1/REPORT.md | Metode, cakupan, hasil, batas, dan langkah review kandidat SFT | 1.308 kandidat PASS mesin, belum disetujui manusia |
| sft_curation_v1/validation.json | Hasil validator kandidat | 1.308/1.308 teks sumber, bukti, runtime, dan tokenizer lolos; bukan persetujuan manusia |
| sft_curation_v1/selection_report.json | Ringkasan seleksi reproducible | Semua kandidat yang lolos filter masuk split; 704 sumber dikecualikan dengan alasan |
| sft_curation_v1/excluded_source_rows.jsonl | Ledger pengecualian tingkat baris | Untuk audit keputusan filter; bukan penolakan manual |
| sft_curation_v1/review_batches/README.md | Panduan review empat sesi | Empat sesi @327 kandidat; belum ditugaskan dan belum direview |

Dataset runtime yang digunakan aplikasi adalah snapshot dan indeks di ../data/rag/v2/. Untuk status aktif proyek, gunakan ../README.md, ../docs/PRD.md, dan ../docs/PRE_FINETUNING_READINESS.md.
