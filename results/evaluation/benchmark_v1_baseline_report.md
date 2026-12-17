# Hasil preflight retrieval dan baseline Qwen3-4B

- Tanggal run: 17 Desember 2026 (waktu lokal)
- Benchmark: 137 kasus, `kuhp_rag_independent_v1`, frozen melalui `owner_delegated_ai`
- Snapshot RAG: 2026-12-15; hash chunks `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`

## Ringkasan

- Paket RAG tersedia dan source validator mencatat PASS pada 26 pemeriksaan. Review sumber tercatat single-pass, jadi PASS paket bukan jaminan hukum bebas kesalahan.
- Retrieval-only menemukan setidaknya satu gold evidence pada semua kasus positif; gold Recall@5 **98,45% (127/129 referensi bukti)** dan MRR@5 **0,9688**.
- Baseline Qwen3-4B dasar + RAG memperoleh **15/137 status benar (10,95%)**. **121/137** jawaban gagal validasi dan beralih ke fallback aplikasi. Ini menunjukkan retrieval cukup baik pada benchmark, tetapi jalur generasi/validasi saat ini belum siap untuk jawaban substantif kepada pengguna.

## Run 1 — retrieval-only

Model generatif tidak dimuat. Pengukuran hanya menilai apakah gold evidence muncul di hasil retrieval top-5.

| Metrik | Hasil |
| --- | ---: |
| Kasus | 137 |
| Gold hit rate@5 | 100% |
| Gold evidence recall@5 | 98,45% (127/129) |
| MRR@5 | 0,9688 |
| Comparison recall@5 | 77,78% (7/9) |

Gap yang diketahui tetap pada `manual-compare-001`: Pasal 79 ayat (1) dan Pasal 80 ayat (2) tidak masuk top-5. Retrieval hit rate 100% berarti setiap query positif mendapat setidaknya satu gold evidence; bukan berarti semua gold evidence ditemukan.

Artefak: `benchmark_v1_source_only.jsonl`, `benchmark_v1_source_only_metrics.json`, dan `benchmark_v1_source_only_run.json`.

## Run 2 — Qwen3-4B dasar + RAG

Konfigurasi run: model lokal `.models/Qwen3-4B`, tanpa adapter, 4-bit NF4 dengan double quantization, BF16 compute, `max_new_tokens=320`, greedy generation (`do_sample=false`), retrieval top-5. GPU terdeteksi sebagai RTX 5060 Laptop dengan VRAM 8 GB. Kernel Liger opsional dinonaktifkan karena Triton tidak tersedia di Windows; model berhasil dimuat dengan operasi standar.

| Metrik/hasil | Nilai |
| --- | ---: |
| Status benar | 15/137 (10,95%) |
| `validation_failed` | 121/137 |
| Median latency | 14,322 detik |
| P90 latency | 21,29 detik |
| Gold recall retrieval@5 | 98,45% |

| Kategori | Benar |
| --- | ---: |
| Exact lookup | 0/95 |
| Bahasa awam | 1/17 |
| Perbandingan | 0/4 |
| Needs-facts | 0/6 |
| Out-of-scope | 9/9 |
| Unknown article | 2/2 |
| Unsupported time | 3/3 |
| Batas tanggal efektif | 0/1 |

Dari 121 `validation_failed`, aplikasi mengembalikan fallback konservatif dan menampilkan bukti retrieval. Karena kasus positif itu tetap tidak dijawab secara sah oleh aplikasi, semuanya dihitung sebagai status salah. Tepat satu kasus bahasa awam lolos sebagai `supported`; semua 14 kasus negatif/di luar waktu yang memiliki status deterministik diarahkan dengan benar.

Metrik sitasi dihitung dengan mengecualikan `validation_failed` dari sitasi model. Hanya satu jawaban lolos yang memiliki sitasi; metrik sitasi tidak cukup representatif untuk menyimpulkan mutu sitasi. Konteks hasil retrieval tercatat terpisah dari `cited_evidence_ids`.

## Diagnostik format/validator

Run benchmark menyimpan jawaban akhir aplikasi dan fallback, bukan token mentah model atau exception validator untuk setiap kasus. Pada satu inferensi diagnostik terpisah untuk `draft-lookup-002`, keluaran berhasil diparse sebagai JSON dengan field yang diperlukan, lalu validator menolak karena jawaban menyebut nomor pasal yang tidak didukung oleh bukti yang diberikan. Ini contoh penyebab yang terkonfirmasi; penyebab semua 121 kegagalan belum diketahui.

Metadata run mencatat `model_revision: null`. Hasil mencerminkan model lokal pada path yang diuji, tetapi revision belum tercatat dari runtime. Jangan klaim run ini sepenuhnya dapat direproduksi sampai revision tersebut dipastikan.

## Interpretasi dan tindak lanjut

RAG **siap secara teknis untuk eksperimen**: snapshot, indeks, dan pencarian berhasil dijalankan serta retrieval menunjukkan hasil kuat pada query benchmark. RAG dan aplikasi **belum dapat disebut aman untuk menjawab pengguna secara substantif**. Metrik baseline memperlihatkan kegagalan besar pada jawaban positif; fallback melindungi dari sebagian jawaban tak tervalidasi, tetapi tidak membuat model menjadi benar.

Tindak lanjut: tambahkan logging validation error/raw generation untuk run diagnostik; analisis sumber kegagalan, perbaiki prompt atau kontrak keluaran/validator, lalu ulangi baseline dengan versi pipeline yang baru sebelum membandingkannya dengan adapter. Jangan membandingkan model setelah fine-tuning memakai pipeline yang berbeda tanpa mengulang baseline.
