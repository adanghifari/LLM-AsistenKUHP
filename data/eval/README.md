# Evaluasi sebelum dan sesudah fine-tuning

Evaluasi dapat berjalan lewat CLI; frontend bukan prasyarat. Fine-tuning belum dijalankan.

## Dua benchmark dengan tujuan berbeda

### Primary A/B: heldout SFT v2 — 148 kasus

`benchmark_v2_sft_holdout.jsonl` berasal dari test split Q&A yang lolos kurasi. Kasusnya adalah exact lookup pasal pada 55 artikel yang tidak muncul di train atau validation. Manifest mencatat hash benchmark, snapshot RAG, dan provenance. Hanya benchmark ini yang menjadi perbandingan utama base vs adapter; test tidak boleh digunakan untuk training atau memilih checkpoint.

### Broad regression v1 — 137 kasus

137 adalah hasil desain cakupan, bukan ukuran sampel yang dipilih lewat rumus statistik:

| Kategori | Kasus |
| --- | ---: |
| Exact article lookup | 95 |
| Pertanyaan bahasa awam | 17 |
| Comparison | 4 |
| Needs facts | 6 |
| Out of scope | 9 |
| Unknown article | 2 |
| Unsupported time | 3 |
| Effective-date boundary | 1 |
| **Total** | **137** |

Jadi jumlahnya 95 lookup pasal + 42 kasus perilaku/batas. Ini suite regresi yang sengaja dibangun untuk skenario tersebut; bukan sampel acak yang mewakili semua pertanyaan pengguna. Beban kategori tidak merata, sehingga baca metrik per kategori bersama metrik total. Beberapa kasus telah dibuka untuk diagnosis prompt dan bukan holdout independen yang belum tersentuh.

## Status dan temuan

- RAG source-only pada heldout v2 menemukan gold evidence di 148/148 kasus; recall@5 dan MRR@5 = 1,0. Ini mengukur retrieval, bukan kebenaran jawaban model.
- Run heldout pertama sebelum koreksi durasi memperoleh status benar 96/148, 48 `validation_failed`, retrieval gold 148/148, median latency 6,263 detik, p90 8,734 detik. Audit seluruh raw output menemukan 47 rejection akibat format angka, misalnya jawaban “10 tahun” dibandingkan persis dengan sumber “10 (sepuluh) tahun”; satu kasus lain tidak memiliki `evidence_ids` dan memang harus ditolak.
- Guard sekarang membandingkan pasangan angka+satuan pada teks model dan evidence; perbedaan nilai atau satuan tetap ditolak. Dua tes regresi memastikan representasi angka-terbilang diterima dan nilai/satuan yang tidak didukung tetap gagal. Suite unit saat perubahan ini berjumlah 25 tes dan lulus.
- Run utama sesudah koreksi selesai: `results/evaluation/benchmark_v2_sft_holdout_base_qwen3_4b_guardfix1.*`. Hasilnya 143/148 status benar (96,62%), retrieval gold 148/148, satu validation failure, empat false abstention, citation precision 82,94%, citation recall 95,27%, token F1 0,5636. Rincian ada di [`benchmark_v2_sft_holdout_baseline_report.md`](../../results/evaluation/benchmark_v2_sft_holdout_baseline_report.md).
- Run broad v1 lama memberi 15/137 status benar (10,95%), 121/137 `validation_failed`, dan retrieval gold recall 127/129 (98,45%). Run tersebut memakai batas 320 token, `model_revision=null`, dan tidak menyimpan raw generation/alasan validator per kasus. Karena itu penyebab seluruh 121 tidak dapat disimpulkan dari run lama; angka itu bukan jumlah baris data hukum yang rusak.
- Rerun broad final guardfix2 selesai pada 137/137 kasus: status benar 129/137 (94,16%), validation failure 7/137 (5,11% kasus), retrieval gold recall 127/129, dan MRR 0,9688. Semua tujuh alasan penolakan tersimpan; rinciannya ada di [`benchmark_v1_broad_regression_baseline_report.md`](../../results/evaluation/benchmark_v1_broad_regression_baseline_report.md). Guardfix1 (8 failures) dipertahankan sebagai iterasi diagnosis.
- Run broad ini memakai pipeline terbaru; run historis memakai max token 320 dan revision model kosong. Karena prompt/validator/config berubah, perbedaan angkanya bukan ablation satu perubahan dan bukan efek fine-tuning. Kedua run broad tetap regresi tambahan, bukan pengganti benchmark utama.

Review benchmark berstatus `owner_delegated_ai`; ini bukan review manusia atau ahli hukum. Metrik otomatis tidak membuktikan kebenaran hukum/groundedness. `manual_groundedness_reviewed=0` berarti tidak ada label groundedness manual. Precision/recall sitasi harus dibaca bersama jumlah kasus yang masuk skor; kasus fallback tidak dianggap sebagai sitasi model.

## Artefak

- `benchmark_v1_frozen.jsonl`, `benchmark_v1_frozen_manifest.json`: broad regression suite dengan hash/provenance beku.
- `benchmark_v2_sft_holdout.jsonl`, `benchmark_v2_sft_holdout_manifest.json`: primary A/B heldout.
- `benchmark_v1_source_only.*`: retrieval-only broad v1.
- `benchmark_v2_sft_holdout_source_only.*`: retrieval-only heldout v2.
- `benchmark_v1_base_qwen3_4b.*`: run historis broad v1; hasilnya tidak boleh disebut baseline utama A/B.
- `benchmark_v2_sft_holdout_base_qwen3_4b.*`: heldout pertama sebelum guard durasi diperbaiki; disimpan untuk audit.
- `benchmark_v2_sft_holdout_base_qwen3_4b_guardfix1.*`: baseline heldout terbaru yang menjadi pembanding base.
- `benchmark_v1_broad_regression_base_qwen3_4b_guardfix1.*`: rerun broad sebelum false-positive scenario guard diperbaiki.
- `benchmark_v1_broad_regression_base_qwen3_4b_guardfix2.*`: rerun broad final dengan kedua guard terbaru.
- `benchmark_v1_draft.jsonl`, `benchmark_v1_manual_cases.jsonl`, CSV dan review packets: sumber/arsip; jangan dipakai sebagai input evaluator jika tidak cocok manifest frozen.

Hasil run tersimpan di `results/evaluation/`. JSONL terbaru memuat raw model output dan alasan validasi untuk audit. File run/metrics mencatat konfigurasi; cek field revision, max token, prompt/version, hash kasus dan hash snapshot sebelum membandingkan dua run.

## Konfigurasi perbandingan

Model lokal: Qwen3-4B, revision `1cfa9a7208912126459214e8b04321603b3df60c`, base tanpa adapter untuk baseline; 4-bit NF4 dan double quantization, BF16 compute, greedy decoding (`do_sample=false`), retrieval top-5. Run corrected memakai batas generasi evaluator 512 token. Periksa file run aktual untuk nilai final; run historis memakai 320 token dan revision tidak tercatat.

Perbandingan base/adapter harus mempertahankan benchmark/hash, snapshot/hash, prompt, retriever, top-k, batas token, chat template, model backbone/revision, dan decoding. Laporkan setidaknya:

- akurasi status dan hasil per kategori;
- validation failure rate beserta alasan per kasus;
- retrieval gold hit, recall@k, dan MRR@k;
- citation precision/recall beserta jumlah kasus terskor;
- exact match/token F1 pada heldout sebagai ukuran kesamaan teks, bukan vonis kualitas hukum;
- latency median/p90 dan konfigurasi hardware;
- hasil failure/abstain apa adanya, tanpa menyingkirkan kasus yang salah.

Grafik perbandingan base vs adapter baru bermakna setelah kedua run tersedia pada benchmark utama yang sama. Kurva loss baru tersedia sesudah training. RAG/sumber snapshot masih berstatus single-pass; benchmark tidak menghapus keterbatasan itu.
