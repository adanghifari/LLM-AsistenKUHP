# Indeks artefak audit

Folder ini menyimpan ringkasan audit historis yang memberi konteks atas persiapan dataset. Artefak audit rinci, PDF sumber, dan gambar bukti tidak dibundel di repo LLM; repo dataset sumber tetap menjadi tempat audit dan rebuild utama.

| Lokasi | Isi | Status dan batas |
| --- | --- | --- |
| full_corpus_v1/README.md | Ringkasan diagnostik 1.758 unit pada 403 halaman | Historis; gate diagnostik tidak lulus dan tidak mempromosikan status data |
| full_corpus_v1/agreement_audit/REPORT.md | Ringkasan sampel 30 unit | Sampel single-pass; tidak mewakili akurasi seluruh korpus |
| full_corpus_v1/visual_review_v3/README.md | Ringkasan adjudikasi 13 rentang konflik | Hanya rentang terpilih; bukan verifikasi penuh unit atau korpus |
| full_corpus_v1/visual_review_v3/reviews.jsonl | Catatan temuan visual untuk rentang yang ditinjau | Tidak mengubah ledger atau status; tidak menyertakan gambar bukti |
| scope_expansion/RETRIEVAL_PROBE.md | Probe E5-only: 8 pertanyaan dalam snapshot dan 5 luar cakupan | Diagnostik kecil; bukan benchmark atau threshold produksi |

Dataset runtime yang digunakan aplikasi adalah snapshot dan indeks di ../data/rag/v2/. Untuk status aktif proyek, gunakan ../README.md, ../docs/PRD.md, dan ../docs/PRE_FINETUNING_READINESS.md.
