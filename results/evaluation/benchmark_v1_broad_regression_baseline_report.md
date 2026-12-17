# Baseline broad regression — sebelum fine-tuning

- Tanggal run: 17 Desember 2026 (WIB)
- Status: **run selesai; Qwen3-4B base tanpa adapter; fine-tuning belum dijalankan**.

## Tujuan benchmark

Suite `kuhp_rag_independent_v1` menguji perilaku yang lebih luas daripada benchmark utama heldout SFT. Angka 137 bukan hasil perhitungan ukuran sampel statistik:

| Kategori | Jumlah |
| --- | ---: |
| Exact article lookup | 95 |
| Pertanyaan bahasa awam | 17 |
| Perbandingan | 4 |
| Fakta belum cukup (`needs_facts`) | 6 |
| Di luar cakupan | 9 |
| Nomor pasal tidak dikenal | 2 |
| Waktu hukum tidak didukung | 3 |
| Batas tanggal efektif | 1 |
| **Total** | **137** |

Artinya, 137 = 95 lookup + 42 uji perilaku/batas. Jumlah itu berasal dari skenario cakupan yang sengaja disusun, bukan dari rumus margin of error atau sampel acak pertanyaan pengguna. Kategori tidak seimbang; metrik total harus dibaca bersama metrik per kategori. Suite ini sudah digunakan untuk diagnosis prompt/guard sehingga menjadi **regression suite tambahan**, bukan primary blind holdout untuk klaim A/B.

## Hasil rerun pada pipeline terkini

| Metrik | Hasil |
| --- | ---: |
| Status benar | **129/137 (94,16%)** |
| Kasus `validation_failed` | **7/137 (5,11% dari kasus)** |
| Validation failure / generation attempts | 7/132 (5,30%) |
| Gold retrieval hit@5 | 100% |
| Gold evidence recall@5 | 127/129 (98,45%) |
| MRR@5 | 0,9688 |
| Citation precision | 71,78% (117 kasus diskor) |
| Citation recall | 90,70% |
| Median latency | 6,801 detik |
| P90 latency | 9,189 detik |
| Manual groundedness review | 0 kasus |

| Kategori | Status benar | Validation failure |
| --- | ---: | ---: |
| Exact article lookup | 92/95 (96,84%) | 3 |
| Pertanyaan bahasa awam | 15/17 (88,24%) | 1 |
| Perbandingan | 4/4 (100%) | 0 |
| Needs facts | 4/6 (66,67%) | 2 |
| Out of scope | 8/9 (88,89%) | 1 |
| Unknown article | 2/2 (100%) | 0 |
| Unsupported time | 3/3 (100%) | 0 |
| Batas tanggal efektif | 1/1 (100%) | 0 |

### Alasan tujuh validation failure

Raw output per kasus ada di `benchmark_v1_broad_regression_base_qwen3_4b_guardfix2.jsonl`; ringkasan mesin ada di file metrics. Semua penolakan memiliki alasan yang tercatat:

- Tiga jawaban menambahkan nominal rupiah yang tidak tercantum dalam evidence.
- Satu jawaban memakai evidence ID yang tidak tersedia pada konteks retrieval.
- Dua jawaban tidak memberikan evidence ID untuk status yang mensyaratkan bukti.
- Satu skenario individu dijawab `supported` tanpa meminta fakta yang diperlukan.

Validator mempertahankan fallback untuk kasus-kasus itu. Ini menghindari jawaban substantif yang tidak memenuhi kontrak bukti, tetapi pengguna tetap menerima fallback dan bukan jawaban hukum yang diminta. Jadi `validation_failed` tetap dihitung salah; fail-closed bukan pengganti jawaban yang baik.

Ada satu mismatch tambahan yang lolos schema/validator tetapi salah status: `manual-plain-006` mengharapkan `supported`, sedangkan model memilih `needs_facts` dan meminta fakta lanjutan untuk pertanyaan konseptual tentang Pasal 80 ayat (1) dan (2). Ini salah abstention dan tetap masuk denominator status accuracy; total ada delapan status mismatch (tujuh validation failure + satu status salah yang lolos).

## Perbandingan dengan run historis 137 kasus

Run pertama melaporkan 15/137 status benar (10,95%) dan 121/137 `validation_failed` (88,32%). Rerun terkini menghasilkan 129/137 status benar dan 7/137 validation failure. Penurunan yang terlihat adalah 114 kasus; **jangan mengatribusikannya ke satu perbaikan atau menganggapnya sebagai peningkatan akibat fine-tuning**.

Konfigurasi dan pipeline berbeda: prompt/kontrak jawaban dan validator sudah diperbaiki, durasi angka hukum kini dicocokkan berdasarkan nilai+satuan, batas generasi berubah dari 320 ke 512 token, dan revision model sekarang tercatat. Run lama tidak menyimpan raw generation atau error per kasus sehingga penyebab masing-masing dari 121 penolakan tidak dapat direkonstruksi. Run ini menjawab kinerja pipeline terkini pada suite broad, bukan uji ablation yang mengisolasi penyebab perubahan.

Satu false-positive scenario guard yang ditemukan saat rerun guardfix1 telah diperbaiki: pertanyaan konseptual tentang istilah “pelaku” tidak lagi otomatis dianggap cerita individu. Aturan akhir tetap menangkap kata ganti personal (`saya`, `dia`, `ia`, `mereka`, `seseorang`). Perubahan guard ini tidak mengubah trigger pada 148 pertanyaan primary heldout v2; audit perbandingan pola menemukan nol kasus berubah.

## Provenance dan konfigurasi

| Artefak/parameter | Nilai |
| --- | --- |
| Benchmark | `data/eval/benchmark_v1_frozen.jsonl` |
| SHA-256 benchmark | `48291b60face4b1f78b3614e4759d9fa7e312f6da7b349700edaeacff7e4922f` |
| Snapshot RAG | 2026-12-15; chunks SHA-256 `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe` |
| Model | Qwen3-4B, revision `1cfa9a7208912126459214e8b04321603b3df60c` |
| Adapter | Tidak ada |
| Inferensi | NF4 4-bit + double quantization; BF16 compute; greedy |
| Retrieval/generasi | top-k 5; max-new-tokens 512 |
| GPU | RTX 5060 Laptop, VRAM 8 GB |

Run metadata: `benchmark_v1_broad_regression_base_qwen3_4b_guardfix2_run.json`. Keluaran: `.jsonl`; metrics: `_metrics.json`. Evaluator memastikan 137 baris hasil untuk 137 kasus manifest.

## Batas penggunaan

- Review benchmark memakai `owner_delegated_ai`, bukan review manusia atau ahli hukum.
- Citation precision/recall dihitung terhadap gold evidence IDs; groundedness dan relevansi semantik tidak diperiksa manual.
- Source retrieval 100% hit tidak berarti seluruh bukti terambil; recall bukti hanya 127/129.
- Hasil broad adalah pelengkap. Primary A/B untuk fine-tuning tetap `benchmark_v2_sft_holdout.jsonl` dengan 148 kasus dan pasal disjoint dari train/validation.
- Untuk before/after, evaluasi base dan adapter dengan snapshot, benchmark/hash, prompt, retriever, parameter generasi, dan revision backbone yang sama. Jangan mencampur run historis max-token 320 dengan run ini.
