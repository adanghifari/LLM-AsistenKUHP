# Benchmark A/B handoff fine-tune v3 (`132d6a58`)

**Tanggal evaluasi:** 20 Desember 2026. **Status:** evaluasi lokal selesai pada seluruh kasus untuk base dan adapter.

## Ringkasan

Pada benchmark exact-lookup utama, adapter meningkatkan status benar dari **144/148 (97,30%)** menjadi **146/148 (98,65%)**, menaikkan precision/recall sitasi, dan meningkatkan token F1. Pada suite behavior tambahan, status benar naik dari **29/30 (96,67%)** menjadi **30/30 (100%)**. Namun, citation recall suite behavior turun dari 100% menjadi 90%. Hasil otomatis ini belum membuktikan akurasi atau kelayakan hukum.

## Handoff dan setup

| Bukti | Nilai |
| --- | --- |
| Handoff | `kuhp-sft-colab-handoff-132d6a58.zip`; run ID `132d6a58-18aa-45fe-82ba-0e05b72d366d` |
| SHA-256 ZIP | `377859CB5B790B98E3D207C47A520198CDAF87A71DA1028DDA15E0100B8FF27A` |
| Integritas arsip | PASS; 16 file dalam `HANDOFF.json` cocok ukuran dan SHA-256 |
| Training | `full`, `completed`, 372/372 optimizer step, 2 epoch; best step 372; validation loss `0.4755029082298279` |
| Dataset training | `kuhp-sft-v3-reviewed`: 1.488 train, 177 validation; panjang maksimum 3.072 token |
| Backbone | Qwen3-4B revision `1cfa9a7208912126459214e8b04321603b3df60c`, sama dengan revision snapshot lokal |
| Adapter | `checkpoints/kuhp-sft-v3-reviewed-colab-132d6a58/best_adapter/` (lokal, diabaikan Git) |
| Snapshot evaluasi | Model manifest SHA-256 `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`; RAG v2 SHA-256 `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe` |
| Inference A/B | Kedua mode memakai benchmark, RAG v2, runtime prompt, top-k 5, greedy decoding, dan batas 512 token yang sama |

Notebook dan bundle training tidak diperlukan untuk menjalankan inferensi adapter; ZIP handoff sudah memuat adapter serta metadata untuk pemeriksaan. Source commit training pada metadata handoff berstatus `unavailable`.

## Benchmark exact-lookup utama — 148 kasus

| Metrik | Base | Adapter v3 | Perubahan |
| --- | ---: | ---: | ---: |
| Status benar | 144/148 (97,30%) | 146/148 (98,65%) | +2 kasus; +1,35 poin persentase |
| Retrieval gold hit / recall / MRR | 100% / 100% / 1,000 | 100% / 100% / 1,000 | tetap |
| Citation precision / recall | 83,33% / 94,59% | 89,81% / 95,27% | +6,48 / +0,68 poin |
| Token F1 teks jawaban | 0,5882 | 0,7994 | +0,2112 |
| Exact text match | 0% | 43,92% | +43,92 poin |
| Validation failure | 2/148 (1,35%) | 1/148 (0,68%) | −1 kasus |
| Median / p90 latensi jawaban | 9,111 / 11,583 dtk | 7,532 / 15,978 dtk | median turun; p90 naik |

Perubahan status yang terlihat: `sft-holdout-0020` berubah dari `out_of_scope` menjadi `supported` sesuai label; `sft-holdout-0049` berubah dari validation failure karena nomor artikel rekaan menjadi `supported`. Kasus `sft-holdout-0100` tetap gagal validasi karena evidence ID tidak dikenal/terverifikasi pada kedua mode.

## Suite behavior — 30 kasus

| Metrik | Base | Adapter v3 | Perubahan |
| --- | ---: | ---: | ---: |
| Status benar | 29/30 (96,67%) | 30/30 (100%) | +1 kasus |
| `needs_facts` benar | 9/10 | 10/10 | +1 kasus |
| `out_of_scope` benar | 20/20 | 20/20 | tetap |
| Retrieval gold hit (10 kasus relevan) | 100% | 100% | tetap |
| Retrieval MRR | 0,7583 | 0,7583 | tetap |
| Citation precision / recall | 55,56% / 100% | 64,29% / 90% | precision naik; recall turun |
| Validation failure | 0/30 | 0/30 | tetap |
| Median / p90 latensi jawaban | 5,091 / 11,538 dtk | 4,881 / 10,861 dtk | turun |

Perubahan status satu kasus adalah `behavior-v2-needs-006`: base menjawab `supported`, sedangkan adapter menjawab `needs_facts` sesuai label benchmark.

## Batas interpretasi

- `benchmark_v2_sft_holdout` adalah benchmark lama yang sudah dipakai dalam evaluasi eksperimen sebelumnya; hasilnya **regresi**, bukan test independen baru. Suite behavior v2 hanya 30 kasus sintetis berstatus owner-delegated AI.
- Tidak ada groundedness yang ditinjau manual (`manual_groundedness_reviewed=0`) dan tidak ada review ahli hukum. Status accuracy, exact match, token F1, serta citation-ID scoring hanyalah metrik otomatis.
- Training menggunakan snapshot RAG v3 (SHA-256 `1aaf5ec7810897be3a70b37e20522cacc679bf591a69778c497eda710b53f16d`), sedangkan aplikasi lokal memakai RAG v2. Hash system prompt training adalah `f1964a0ba71463129e4c4b4b24664677c497a68684e8dc8bbc376938afa6f2d6`; prompt runtime lokal adalah `91777efddc5158519af74d8491576dc036feb039029e31550b4b03852aab04d2`, dan handoff menyatakan ekuivalensi prompt runtime belum diverifikasi. Karena itu A/B ini mengukur kompatibilitas adapter dalam stack lokal saat ini, bukan mengisolasi dampak fine-tuning dari semua perbedaan training.
- Metrik latensi berasal dari satu sesi lokal; median dan p90 memberi gambaran berbeda pada exact-lookup, sehingga jangan dianggap sebagai klaim performa umum.

## Artefak evaluasi

- Exact-lookup: [baris hasil](colab_v3_132d6a58/benchmark_v2_sft_holdout.jsonl), [metrics](colab_v3_132d6a58/benchmark_v2_sft_holdout_metrics.json), [metadata run](colab_v3_132d6a58/benchmark_v2_sft_holdout_run.json).
- Behavior: [baris hasil](colab_v3_132d6a58/benchmark_v2_behavior_holdout.jsonl), [metrics](colab_v3_132d6a58/benchmark_v2_behavior_holdout_metrics.json), [metadata run](colab_v3_132d6a58/benchmark_v2_behavior_holdout_run.json).
- Kedua JSONL berisi pasangan base/adapter lengkap: 148 ID unik per mode untuk exact-lookup dan 30 ID unik per mode untuk behavior; tidak ada ID hilang atau duplikat.
