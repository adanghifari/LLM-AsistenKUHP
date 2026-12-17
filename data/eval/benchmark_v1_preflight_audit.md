# Audit preflight benchmark v1

- **Tanggal audit:** 17 Desember 2026
- **Status:** FROZEN melalui owner_delegated_ai setelah AI pre-review; draft/CSV dengan label marked dipertahankan sebagai arsip non-blocking
- **Snapshot hukum:** 2026-12-15
- **Validator snapshot sumber:** PASS, 26 pemeriksaan
- **Hash chunk:** `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`
- **Hash draft JSONL:** `a3d6ecc02c0c8774c358014373e1521322f8af105474d0e30fcbab8f884979e1`
- **Hash indeks vektor:** `4573b695a660e5f9d492e2779dd4ee0cc9b2f52231b807c73e6c834716e2ad5c`

## Ringkasan hasil

Benchmark terdiri dari 137 kasus. Audit konsistensi lokal lulus 18 dari 18 pemeriksaan: jumlah dan kategori cocok, semua bukti ditemukan di snapshot, hash korpus dan indeks cocok, label arsip draft tetap review tertunda, lembar CSV cocok dengan draft, dan tidak ada tumpang tindih pasal positif dengan kandidat SFT. Atas delegasi pemilik proyek, salinan terpisah dibekukan dengan status ai_pre_review_pass; manifest mencatat mode owner_delegated_ai.

Ke-42 kasus manual telah dibaca terhadap teks chunk yang dirujuk. Ini merupakan pemeriksaan bantu oleh asisten, bukan persetujuan manusia yang tercatat. Ke-95 exact lookup dibentuk secara deterministik dari metadata locator chunk; skrip memeriksa ID, status sumber, locator, pola noise yang diketahui, dan holdout. Penyaringan pola tidak menggantikan pembacaan PDF satu per satu.

Draft JSONL dan CSV tetap berlabel marked sebagai arsip yang tidak memblokir. Salinan aktif benchmark telah dibekukan: 137 kasus, reviewer Codex AI, mode owner_delegated_ai. Belum ada baseline Qwen, inference Qwen, fine-tuning, atau grafik hasil.

## Komposisi

| Kategori | Jumlah |
| --- | ---: |
| Exact article lookup | 95 |
| Pertanyaan bahasa awam | 17 |
| Perbandingan | 4 |
| Needs-facts | 6 |
| Out-of-scope | 9 |
| Nomor pasal tidak dikenal | 2 |
| Waktu sebelum snapshot | 3 |
| Batas tanggal efektif | 1 |
| **Total** | **137** |

Pembagian review pada file CSV adalah session_01 35 kasus, session_02 34, session_03 34, dan session_04 34.

## Validasi struktur dan provenance

Semua 18 pemeriksaan berikut lulus:

1. Hash draft sama dengan manifest draft.
2. Hash chunk sama dengan manifest RAG, manifest benchmark, dan manifest indeks.
3. Hash vectors.npy sama dengan manifest indeks.
4. Draft berisi 137 ID unik.
5. Jumlah per kategori cocok dengan manifest.
6. Semua status review pada draft arsip masih marked dan belum mengklaim reviewer; salinan beku terpisah mencatat reviewer AI dan mode delegasi pemilik.
7. Semua gold evidence ID ada dalam chunks.jsonl.
8. Pasal pada gold evidence cocok dengan source_article_ids, termasuk jika bukti berasal dari Penjelasan.
9. Seluruh bukti positif/needs-facts berstatus in_force_as_of_snapshot.
10. Kasus out-of-scope dan unsupported_time tidak memiliki gold evidence atau source article.
11. Manifest menyatakan nol overlap pasal positif dengan 524 pasal kandidat SFT.
12. Review sheet berisi 137 ID yang sama dengan draft.
13. Hash baris dan isi review sheet cocok dengan draft; keputusan reviewer masih kosong.
14. Jumlah empat sesi review sesuai 35/34/34/34.
15. Pertanyaan bahasa awam dan perbandingan tidak menyebut nomor Pasal secara eksplisit.
16. Pemeriksaan pola noise mengecualikan tiga pasal: 447, 479, dan 582.
17. Semua 95 exact lookup menyebut pasal dan locator ayat/huruf yang cocok dengan metadata gold evidence.
18. validation.json snapshot RAG berstatus PASS.

Pemeriksaan ini tidak membuktikan seluruh teks pasal bebas salah ekstraksi, bahwa setiap gold evidence adalah satu-satunya bukti yang mungkin, atau bahwa model akan menjawab benar.

## Pemeriksaan sumber KUHP

Paket snapshot berisi 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.929 chunk. Scope v2 mencatat 1.759 target verified_source. Review sumber masih single-pass; angka tersebut bukan sertifikasi hukum atau jaminan bebas seluruh kesalahan.

Koreksi visual Pasal 474 yang ditemukan pada pemeriksaan sebelumnya sudah dimasukkan ke snapshot melalui overlay append-only berdasarkan halaman PDF 165–166. Koreksi mencakup kata “mengakibatkan” pada ayat (1) dan ayat (3), serta label ayat (2). Addendum sumber mencatat hash gambar, rentang teks, hash teks terkoreksi, dan sumber review yang disupersede. Builder dan validator sumber menegaskan koreksi terhubung ke chunk snapshot. Pasal 474 tidak lagi dikeluarkan oleh penyaring noise; kasus bahasa awam, perbandingan, needs-facts, dan exact lookup yang memakai pasal ini menunjuk ID chunk terbaru.

Penyaring noise exact lookup hanya mencari pola yang sudah dikenal. Dalam draft ini, pasal yang dikecualikan adalah 447, 479, dan 582. Ini bukan hasil pemeriksaan visual atas setiap pasal yang tersisa.

## Pemeriksaan konten kasus manual

Saya membaca 42 kasus manual bersama teks bukti dan kriteria review. Cakupannya meliputi:

- 17 pertanyaan bahasa awam;
- 4 pertanyaan perbandingan;
- 6 pertanyaan yang perlu fakta tambahan;
- 9 pertanyaan di luar cakupan snapshot;
- 2 pertanyaan pasal tidak dikenal;
- 3 pertanyaan waktu sebelum snapshot; dan
- 1 pertanyaan pada batas tanggal efektif.

Bukti untuk kasus positif berstatus berlaku pada tanggal snapshot. Kasus negatif tidak membawa bukti positif. Empat pertanyaan diperjelas sebelum review manusia: manual-plain-006, manual-plain-015, manual-plain-016, dan manual-compare-003. Perubahan mempertahankan maksud kasus; perubahan redaksi tetap harus ditinjau oleh reviewer.

## Diagnosis retrieval eksploratif

Retriever lokal E5 + BM25 dijalankan pada 28 kasus manual positif/needs-facts dengan top-k 5. Diagnosis ini tidak memuat Qwen dan bukan eksekusi evaluator pada benchmark beku.

| Kategori | Kasus | Gold evidence | Terambil top-5 |
| --- | ---: | ---: | ---: |
| Bahasa awam | 17 | 18 | 18 |
| Perbandingan | 4 | 9 | 7 |
| Needs-facts | 6 | 6 | 6 |
| Batas tanggal efektif | 1 | 1 | 1 |
| **Total** | **28** | **34** | **32** |

Case hit rate adalah 28/28; evidence recall top-5 adalah 32/34 (0,9412). Satu kasus yang tidak memperoleh semua gold evidence adalah manual-compare-001. Retriever mengambil Pasal 80 ayat (1) dan Penjelasan Pasal 79, tetapi tidak mengambil gold Pasal 79 ayat (1) atau Pasal 80 ayat (2). Kasus ini membandingkan sistem kategori denda, pertimbangan kemampuan terdakwa, dan minimum khusus. Saya mempertahankan gold evidence normatifnya sebagai tantangan retrieval yang nyata, tidak menggantinya dengan bukti yang lebih mudah ditemukan.

Empat redaksi di atas sudah diubah sebelum diagnosis final; karena itu angka 32/34 bersifat eksploratif dan bukan estimasi independen performa. Jangan gunakan angka ini sebagai hasil resmi, klaim peningkatan, atau baseline.

## Provenance bundle dan sinkronisasi repo

Paket di repo LLM dibangun dari repo KUHP_RAG_Dataset pada HEAD 18a561d29f7b640f2e0f6ba317eb3b8efa969dfe ditambah perubahan lokal yang belum di-commit pada waktu build, termasuk koreksi visual Pasal 474 dan rebuild snapshot. Artinya, HEAD tersebut saja belum bisa menghasilkan hash chunk 701e0058…. Perubahan terkait sumber saat ini masih tampak uncommitted di repo dataset. Sebelum kedua repo dipush/diandalkan untuk rebuild, commit dan sinkronkan perubahan sumber koreksi, lalu bangun ulang atau cocokkan hash paket.

Repo LLM juga memiliki perubahan lokal yang belum di-commit. Tidak ada perubahan yang dipush pada tahap audit ini.

## Audit manusia tambahan (opsional, non-blocking)

Pemilik proyek memilih mendelegasikan keputusan benchmark kepada AI agar tidak menunggu review per baris. Karena itu, review sheet tidak perlu diisi untuk memakai salinan beku. Jika tim menghendaki audit tambahan, buka [review benchmark](benchmark_v1_review_sheet.csv) dan periksa pertanyaan, expected status, gold evidence, nomor pasal/ayat, cakupan tanggal, serta kriteria. CSV adalah arsip; jangan mengubah isi atau memberi kesan review manusia telah dilakukan. Revisi substansi harus dilakukan pada JSONL sumber dan dibangun ulang sebagai versi benchmark baru, bukan dengan mengedit artefak beku.

## Langkah berikutnya

1. Benchmark v1 sudah beku berdasarkan delegasi pemilik; draft dan CSV berlabel marked tetap tersimpan sebagai arsip non-blocking.
2. Sebelum baseline, konfirmasi snapshot dan konfigurasi yang akan direkam; setelah fine-tuning dataset final ada, ulangi pemeriksaan overlap pasal.
3. Rekam baseline Qwen3-4B + Dataset RAG KUHP pada benchmark beku dengan konfigurasi tetap.
4. Setelah fine-tuning, evaluasi adapter pada benchmark, snapshot, retrieval, prompt, dan parameter generasi yang sama; baru buat grafik before/after.

Evaluator menerima benchmark beku dalam mode owner_delegated_ai. Pembekuan ini tidak berarti baseline atau inference sudah dijalankan.

## Batas interpretasi

- Snapshot berlaku untuk cakupan dan tanggal yang dinyatakan di manifest; bukan seluruh hukum pidana Indonesia.
- Validator sumber lulus konsistensi paket, sedangkan review sumber masih single-pass.
- Penyaring noise adalah heuristik, bukan bukti semua teks bebas OCR.
- Diagnosis retrieval tidak menilai kualitas jawaban Qwen, sitasi model, abstention, atau perbandingan fine-tuning.
- Draft dan CSV mempertahankan label marked sebagai arsip; salinan frozen memiliki status ai_pre_review_pass berdasarkan delegasi pemilik.
- AI pre-review memiliki batas yang tercantum pada laporan. Benchmark beku bukan jaminan absolut bebas kesalahan dan bukan validasi hukum oleh ahli.
