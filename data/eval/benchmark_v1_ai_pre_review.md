# AI pre-review benchmark v1

- Tanggal: 17 Desember 2026
- Draft yang diperiksa: `benchmark_v1_draft.jsonl`
- SHA-256 draft: `a3d6ecc02c0c8774c358014373e1521322f8af105474d0e30fcbab8f884979e1`
AI pre-review: PASS dalam lingkup pemeriksaan yang dicatat di bawah.
Keputusan pemilik: pemilik proyek mendelegasikan keputusan benchmark kepada Codex AI dan meniadakan review manusia per baris pada 17 Desember 2026.
Status salinan beku: 137 kasus berstatus ai_pre_review_pass; manifest mencatat approval_mode owner_delegated_ai.
Status arsip: draft JSONL dan CSV asli tetap marked sebagai jejak asal, bukan blocker.

## Kesimpulan pra-review

Saya melakukan pemeriksaan AI terhadap seluruh 137 kasus dalam batas yang dijelaskan. Berdasarkan delegasi eksplisit pemilik proyek, hasil pemeriksaan ini dipakai untuk membekukan benchmark; ini bukan pemeriksaan manusia dan tidak menjamin bebas dari seluruh kesalahan:

- 95 exact lookup: diperiksa bahwa pertanyaan menyebut pasal dan locator yang cocok dengan metadata gold evidence, semua evidence ID ada, status sumber berlaku pada snapshot, serta pasal tidak masuk daftar pengecualian noise yang diketahui.
- 42 kasus manual: pertanyaan, expected status, gold evidence, source article, dan kriteria dibaca terhadap teks chunk yang dirujuk.
- Satu redaksi pada manual-plain-016 ditemukan berpotensi meminta definisi yang tidak diberikan bukti. Pertanyaan dan kriteria diperjelas pada draft sebelum pemeriksaan final AI.
- Tidak ditemukan masalah lain yang menurut pemeriksaan tercatat perlu memblokir pembekuan. Ini keputusan berbasis pemeriksaan AI yang didelegasikan pemilik; bukan persetujuan atau verifikasi manusia.

## Temuan khusus

### manual-plain-016

Pertanyaan lama dapat dibaca sebagai permintaan definisi istilah “meluas” atau “sistematis”, sedangkan Pasal 599 menyatakan unsur konteks serangan dan pengetahuan pelaku. Pertanyaan kini meminta rumusan konteks serangan dan pengetahuan pelaku. Gold evidence tetap Pasal 599. Periksa redaksi terbaru pada CSV.

### manual-compare-001

Gold evidence Pasal 79 ayat (1), Pasal 80 ayat (1), dan Pasal 80 ayat (2) sesuai dengan tiga bagian perbandingan yang diminta. Diagnosis E5+BM25 top-5 hanya mengambil Pasal 80 ayat (1) dan tidak mengambil dua gold lainnya. Saya menyarankan kasus dipertahankan sebagai uji retrieval sulit; reviewer manusia perlu memutuskan apakah pertanyaan dan ketiga gold evidence-nya tepat untuk benchmark.

## Makna PASS

PASS di sini berarti saya tidak menemukan penghalang benchmark dalam pemeriksaan yang dijalankan dan struktur/sumber terikat dengan benar pada snapshot. PASS tidak berarti jaminan 100% bebas salah ekstraksi, tafsir, atau risiko pada semua jawaban model. Review sumber tetap single-pass dan validasi PDF visual tidak dilakukan ulang untuk setiap satu dari 95 exact lookup.

## Batas pemeriksaan

- Untuk 95 exact lookup, pencocokan dilakukan terhadap snapshot terbundel dan metadata. Ini bukan pemeriksaan visual independen atas setiap halaman PDF.
- Validator snapshot sumber PASS dengan 26 pemeriksaan, tetapi review sumber tetap single-pass.
- Hasil retrieval 32/34 pada 28 kasus positif manual adalah diagnosis eksploratif setelah revisi redaksi. Ini bukan hasil baseline, evaluasi model, atau bukti semua query akan berhasil.
- Qwen tidak dijalankan; tidak ada jawaban model yang dinilai.
- Keputusan pemilik mengizinkan freeze dengan label reviewer AI. Draft dan CSV arsip sengaja mempertahankan marked; status itu tidak menghalangi pemakaian salinan beku.
- Salinan beku bukan sertifikasi hukum atau klaim 100% akurat. Gunakan batas pemeriksaan dan gap retrieval yang dicatat di atas saat menafsirkan hasil benchmark.

## Cara memakai hasil ini

Benchmark aktif yang telah dibekukan ada pada benchmark_v1_frozen.jsonl dengan provenance di benchmark_v1_frozen_manifest.json. Draft JSONL dan CSV review dipertahankan sebagai arsip; label marked pada keduanya mencatat bahwa tidak ada keputusan manusia per baris. Jika tim kelak memilih audit manusia tambahan, gunakan prosedur opsional pada README.md dan jangan menimpa salinan beku ini.
