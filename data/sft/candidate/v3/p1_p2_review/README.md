# Review P1 dan P2 kandidat SFT V3

**Tanggal:** 19 Desember 2026. **Status:** `static_review_completed_semantic_review_and_revision_pending`, `training_ready=false`. Audit seluruh worklist 1.100 ID (835 P1, 265 P2) + enam record tambahan yang ditemukan karena cacat sumber. Tidak ada revisi Q&A, penghapusan record, perubahan split, perubahan snapshot aktif, atau pembekuan test.

## Metode dan batas

- Input worklist historis `full_revision/semantic_review_worklist.jsonl` (1.431 ID), keluarkan 331 ID P0, dan gunakan kandidat `semantic_revision` + overlay 67 ID `hold_resolution/final_source_patch` secara virtual. Verifikasi checksum seluruh split virtual, 2.000 ID, source hash, citation, prompt/context, dan keselarasan gold-target. Tidak menyalin split 22 MB.
- Untuk tiap 1.100 ID, ledger mencatat ID, hash pertanyaan/target, evidence, flag lama, temuan aktual, kepastian pengamatan dan aksi perbaikan. Aturan statis membedakan fakta terukur (kutipan, kesamaan, pola template) dari **sinyal review** (relevansi, kecukupan, duplikasi semantik, tujuan pedagogis). Tidak menganggap flag sebagai kesalahan hukum; `semantic_review_complete=false` untuk semua baris. Inspeksi isi terarah dan hasil visual ada di bawah; bukan review semantik independen individual 1.100 record.
- Tidak membuka benchmark untuk pemilihan checkpoint; hanya menghitung overlap metadata/pertanyaan persis terhadap benchmark lama. Tidak memuat aplikasi, model, tokenizer, retrieval, embedding, training atau validator runtime.

## Keputusan per prioritas (record unik)

| Prioritas | Blocker sumber / target | Rewrite direkomendasikan | Review semantik/desain | Total |
|---|---:|---:|---:|---:|
| P1 | 7 | 828 | 0 | 835 |
| P2 | 2 | 0 | 263 | 265 |
| Tambahan di luar worklist | 6 | 0 | 0 | 6 |
| **Total** | **15** | **828** | **263** | **1.106** |

Blocker: sembilan target masih mengandung artefak empat koreksi sebelumnya (lima exact lookup tidak cocok dengan sumber draf); enam target menerima tiga heading sumber baru yang terkonfirmasi visual. Hanya sembilan dari 15 blocker berada di worklist 1.100; enam di luar worklist. P0 tidak diubah.

## P1: kualitas Q&A

| Temuan | Jumlah P1 | Interpretasi |
|---|---:|---|
| Target non-lookup menyalin seluruh kutipan (sumber lama/baru) | 616 | Pengamatan pasti; kutipan sendiri boleh valid, tetapi bukan tujuan penjelasan natural. |
| Pertanyaan memuat klausa jawaban/kutipan lengkap | 165 | Pengamatan pasti; kurangi kebocoran jawaban pada prompt. |
| Perbandingan tidak menyatakan hubungan | 106 | Kutipan berjejer/alasan template; butuh relasi spesifik, bukan pemolesan frasa. |
| Hipotetis template | 151 | 110 terkonfirmasi pola teks; 41 sinyal metode, perlu baca kasus individual. |
| Missing facts generik | 85 | Pengamatan pasti satu pertanyaan generik. |
| Pertanyaan kasus kosong | 30 | Bagian dari 85/kelompok terkait, bukan tambahan unik. |
| Prompt withheld-gold memakai petunjuk sumber | 102 | Pengamatan pasti format prompt; ubah jadi pertanyaan wajar tanpa membuat OOS gampang ditebak. |
| Reason berulang setidaknya 20 kali | 718 | Sinyal template, bukan bukti semua jawaban salah. |
| Rujukan antar-ayat belum ada pada gold | 187 | Sinyal; perlu cek apakah ayat dasar menentukan jawaban, tambah gold hanya jika relevan. |
| Tambahan cross-reference historis | 9 | Inspeksi relevansi, jangan otomatis menghapus/mengutip. |

Jumlah temuan tumpang tindih; jangan dijumlahkan sebagai jumlah kesalahan unik. Tidak ada rujukan eksplisit antar-pasal yang terdeteksi hilang pada subset ini oleh regex terbatas; bukan bukti semua hubungan cukup. Sumber kanonis perlu dibaca sebelum rewrite.

## P2: desain dataset

- 130 exact lookup, dua mismatch target terhadap draf terkoreksi; 128 lainnya cocok pada perbandingan literal terukur, bukan legal pass. Empat exact lookup memiliki gold rujukan tambahan; klausul utama memang menyebut rujukan terkait, tetapi tujuan permintaan kutipan tidak otomatis membutuhkan setiap rujukan sebagai gold jawaban.
- 139 ID P2 berada dalam cluster gold/kategori sama; 62 plain-language menyebut nomor pasal (boleh jika natural, bukan alasan otomatis menghapus). 67 P2 memiliki overlap benchmark lama dan 72 reason berulang. Angka bertumpang tindih.
- Seluruh kandidat terkoreksi: 107 cluster dengan 215 anggota; 39 pasangan summary ternormalisasi identik, tujuh pasangan pertanyaan memiliki token-sequence similarity >=0,85. Ketujuh pasangan adalah perbandingan urutan A/B dan B/A, bukan variasi substansi baru. Prioritaskan desain ulang salah satu tanpa menghapus cakupan pasal. Tidak menyamakan similarity leksikal dengan semantic embedding.
- Train, validation, test candidate disjoint untuk `source_articles` dan gold evidence ID. Tidak ada pertanyaan persis identik (2.000 kandidat). Tidak ada pertanyaan test/train yang sama persis dengan pertanyaan benchmark lama berdasarkan lower-case dan whitespace. Tetapi 192/200 test berbagi artikel dan 181/200 berbagi gold evidence dengan benchmark historis. Bukan kebocoran antar-split V3, tetapi tidak dapat diklaim sebagai holdout topik independen baru. Jangan jadikan test candidate checkpoint selection.

## Temuan sumber baru (visual)

Tiga render PDF sumber asli telah diperiksa; SHA-256 PDF dan gambar sesuai ledger upstream. `visual_source_findings.jsonl` mencatat hash induk, bukti gambar, lokasi, suffix yang harus dipisahkan, dan dua ID target per chunk. Belum diterapkan.

| Pasal | PDF | Temuan | P1 | Tambahan |
|---|---:|---|---|---|
| 453 ayat (2) | 156 | Judul paragraf berikutnya menempel pada teks | train plain_language-0311 | train exact_article_lookup-0313 |
| 471 ayat (3) | 163 | Judul bagian berikutnya menempel | validation plain_language-0036 | validation exact_article_lookup-0036 |
| 620 | 217 | Judul BAB berikutnya menempel | train plain_language-0256 | train exact_article_lookup-0257 |

Tiga target tambahan ini di luar worklist lama, selain tiga exact lookup dari koreksi sebelumnya. Ini masalah boundary extraction, bukan perubahan substansi UU. Usulkan correction overlay terpisah dan rebase semua target/konteks terkait, bukan edit manual RAG aktif. Ada lima sinyal heading lain pada scan struktur seluruh korpus (393, 406, 450, 462, 602), belum ditinjau visual dalam tahap P1/P2; jangan anggap confirmed.

## Langkah berikut setelah persetujuan

1. Tangani 15 blocker sumber/target, termasuk tiga koreksi boundary baru, lalu audit semua konsumen chunk secara mekanis. Jangan ubah snapshot aktif tanpa pasangan indeks baru dan sinkronisasi upstream.
2. Kerjakan 828 P1 lainnya secara batch 50; prioritaskan kelengkapan 187 ayat rujukan (indikator, bukan pasti perlu), 85 kasus missing facts dan 106 perbandingan. Pertahankan status answerability, split, dan legal source; gunakan skenario sintetis netral. Hindari rewrite kosmetik dan penyalinan bunyi norma untuk tugas plain-language.
3. P2: pertahankan contoh yang memiliki fungsi pembelajaran berbeda; desain ulang mirror pair dan kelompok redundan, cek gold tambahan. Jangan menghapus karena nomor pasal/sama chunk saja. Pisahkan keputusan overlap benchmark dari kualitas Q&A.
4. Validasi ulang review individual, legal independen, token, retrieval, snapshot/index dan desain heldout sebelum training. 569 nonflag historis juga bukan pass kualitas; enam di antaranya kini punya blocker.

## Artefak

- [review_ledger.jsonl](review_ledger.jsonl): tepat 1.100 ID prioritas asli, per ID tindakan dan pengamatan.
- [supplemental_source_review.jsonl](supplemental_source_review.jsonl): enam ID tambahan, bukan penggantian worklist.
- [visual_source_findings.jsonl](visual_source_findings.jsonl): tiga chunk terkonfirmasi visual, belum diperbaiki.
- [same_gold_clusters.jsonl](same_gold_clusters.jsonl): 107 cluster virtual termasuk anggota P0/nonflag untuk perbandingan metadata, tidak direvisi.
- [reference_review.jsonl](reference_review.jsonl): daftar rujukan antar-ayat yang perlu diperiksa, termasuk exact lookup yang tidak otomatis butuh perluasan.
- [INSPECTED_EXAMPLES.md](INSPECTED_EXAMPLES.md): inspeksi isi terarah, contoh keputusan dan rekomendasi.
- [metrics.json](metrics.json) dan [review.py](review.py): statistik, hash, serta reproduksi data-only.

**Kesimpulan:** audit prioritas lengkap secara statis, belum berarti review semantik individual selesai. Seluruh Q&A asli, snapshot aktif, indeks, benchmark dan dataset final dipertahankan. Tidak siap training.
