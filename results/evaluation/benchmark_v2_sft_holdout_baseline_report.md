# Baseline sebelum fine-tuning — heldout SFT v2

- Tanggal run: 17 Desember 2026 (WIB)
- Status: **run lengkap, base model tanpa adapter; fine-tuning belum dijalankan**.

## Tujuan dan data uji

Run ini mencatat kemampuan Qwen3-4B dasar yang diberi retrieval Dataset RAG KUHP sebelum SFT. Benchmark utama berisi 148 exact-lookup kasus dari test split Q&A, mencakup 55 pasal. Pembagian SFT dibuat per kelompok pasal; pasal-pasal heldout tidak muncul di train maupun validation dan file test tidak dikirim ke trainer.

| Artefak | Nilai |
| --- | --- |
| Benchmark | `data/eval/benchmark_v2_sft_holdout.jsonl` |
| SHA-256 kasus | `636b92ed6bd77b2329f316a941c5d8a7c00627e375b3937ceabc3c7fddeff988` |
| RAG snapshot | 2026-12-15; hash chunk `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe` |
| Model | Qwen3-4B lokal, revision `1cfa9a7208912126459214e8b04321603b3df60c` |
| Adapter | Tidak ada |
| Inferensi | NF4 4-bit + double quantization, BF16 compute, greedy (`do_sample=false`) |
| Retrieval/generasi | Top-k 5; `max_new_tokens=512` |
| GPU saat run | NVIDIA GeForce RTX 5060 Laptop, VRAM 8 GB |

Run metadata lengkap ada di `benchmark_v2_sft_holdout_base_qwen3_4b_guardfix1_run.json`. Keluaran dan metrics ada di file JSONL/JSON bernama sama.

## Hasil

| Metrik | Hasil |
| --- | ---: |
| Status benar | **143/148 (96,62%)** |
| Status salah | 5/148 |
| Validation failure | 1/148 (0,68%) |
| Retrieval gold hit@5 | 148/148 (100%) |
| Gold evidence recall@5 | 148/148 (100%) |
| MRR@5 | 1,000 |
| Citation precision | 82,94% (143 kasus diskor; 170 citation) |
| Citation recall | 95,27% |
| Exact text match | 0% |
| Token F1 jawaban | 0,5636 |
| Median latency | 6,117 detik |
| P90 latency | 8,376 detik |

Karena semua kasus mengharapkan status `supported`, status accuracy di sini terutama mengukur apakah model menjawab sebagai kasus didukung. Gold retrieval 100% hanya berarti ID bukti target masuk top-5; itu tidak membuktikan bahwa model membaca atau menggunakan bukti dengan benar.

### Kegagalan yang tersisa

Raw output mencatat lima mismatch berikut; tidak ada yang dikeluarkan dari denominator:

- Empat pertanyaan exact lookup dijawab `out_of_scope`: Pasal 100 ayat (2), Pasal 100 ayat (5), Pasal 51 huruf c, dan Pasal 51 huruf d.
- Satu pertanyaan, Pasal 51 huruf b, menghasilkan `needs_facts` tanpa `evidence_ids`; validator menolaknya. Guard tetap menolak jawaban non-out-of-scope yang tidak mencantumkan ID evidence.

Kasus-kasus tersebut dipertahankan sebagai hasil baseline. Prompt tidak diubah berdasarkan kegagalan pada heldout ini. Metrik otomatis tidak merupakan penilaian ahli tentang ketepatan substansi hukum.

## Koreksi validator sebelum baseline ini

Run pertama pada heldout sama mendapatkan 96/148 status benar dan 48 `validation_failed`. Raw-output audit menemukan semua 47 pemeriksaan durasi yang ditolak memiliki pasangan angka+satuan yang ada pada evidence, tetapi model menulis format digit tanpa kata dalam kurung (contoh `10 tahun`) sedangkan sumber menulis `10 (sepuluh) tahun`. Satu kasus lain memang tidak memiliki ID evidence.

Guard durasi diperbaiki untuk membandingkan nilai angka dan satuan, sambil tetap menolak angka atau satuan yang tidak terdapat di evidence. Dua tes regresi menguji bentuk angka-terbilang dan penolakan nilai/satuan berbeda. Suite berisi 25 unit test dan lulus. Model, prompt, kasus, dan generation config sama; yang berubah ialah pemeriksaan deterministik format durasi. Run setelah perubahan mencapai 143/148 dan hanya menyisakan satu validation failure yang sesuai dengan output tanpa evidence ID.

Artefak run pertama tetap disimpan sebagai `benchmark_v2_sft_holdout_base_qwen3_4b.*`; run sesudah koreksi guard adalah `benchmark_v2_sft_holdout_base_qwen3_4b_guardfix1.*` dan menjadi angka baseline utama.

## Batas interpretasi

- Benchmark ini satu kategori utama (exact lookup), dikurasi dengan persetujuan `owner_delegated_ai`; tidak mewakili semua pertanyaan KUHP dan bukan estimasi statistik umum.
- `manual_groundedness_reviewed=0`: groundedness dan relevansi hukum tidak dinilai manual. Precision/recall citation adalah pencocokan otomatis terhadap gold evidence IDs; citation tambahan yang relevan tetapi bukan gold dapat dihitung tidak tepat.
- Exact match 0% dan token F1 0,5636 membandingkan bentuk teks jawaban dengan jawaban acuan. Parafrasa membuat exact match gagal; token F1 bukan ukuran kebenaran hukum.
- Corpus RAG tetap single-pass review. Hasil ini tidak mengubah batas tersebut dan tidak menjamin bebas kesalahan hukum.
- Baseline broad v1 adalah suite regresi tambahan. Run historisnya (15/137 status benar; 121 validation failures) memakai max token 320 dan revision model tidak tercatat. Rerun broad v1 dengan pipeline saat ini berada di artefak terpisah dan tidak boleh dicampur dengan hasil historis atau primary A/B.

## Cara memakai sebagai pembanding A/B

Sesudah adapter tersedia, jalankan `scripts/evaluate_snapshot.py` pada benchmark, manifest, hash snapshot, model revision, prompt, retriever/top-k, batas token, dan decoding yang sama. Gunakan run ini sebagai base tanpa adapter dan laporkan metrik yang sama untuk adapter. Jangan latih pada test, gunakan test untuk memilih checkpoint, atau mengubah prompt setelah melihat hasil tanpa menjalankan evaluasi baru yang dipisah.

Belum ada grafik before/after atau kurva loss: grafik perbandingan perlu hasil adapter pada benchmark identik; loss baru ada setelah training.
