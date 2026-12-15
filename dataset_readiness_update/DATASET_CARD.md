# Kartu dataset

> [!NOTE]
> **Arsip repo dataset sumber.** Status dan checklist dokumen ini adalah catatan proses di KUHP_RAG_Dataset pada tanggal penulisannya, bukan status runtime aplikasi LLM saat ini. Snapshot aplikasi sudah dibundel di data/rag/v2/. Lihat README.md di folder ini untuk indeks dokumen aktif dan arsip.

**Nama:** Dataset RAG KUHP Indonesia, ekstraksi dua UU
**Tanggal snapshot sumber:** 13 Desember 2026
**Bahasa:** Indonesia
**Status saat ini:** kandidat ekstraksi; belum siap menjadi korpus RAG lengkap. **Kriteria rilis:** setiap unit teks dalam cakupan berstatus `machine_agreement` atau `verified_source`, dan seluruh status versi/keberlakuan hukum yang diperlukan sudah diperiksa. `needs_review`, konflik terbuka, atau karantina tidak boleh tersisa pada unit cakupan rilis; pengecualian di luar cakupan harus dinyatakan beserta alasannya. Untuk menghemat biaya, prioritaskan `machine_agreement` dari perbandingan PyMuPDF (`fitz`) dengan OCR Tesseract `ind` pada gambar halaman; promosi kelompok menunggu holdout baru dan audit agreement berisiko. Selisih diperiksa terhadap PDF dan diselesaikan sebagai `verified_source`.

## Asal dan cakupan

- [UU 1/2023, KUHP](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023): 345 halaman PDF, termasuk batang tubuh dan penjelasan.
- [UU 1/2026, Penyesuaian Pidana](https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026): 260 halaman PDF; bagian perubahan KUHP dipisahkan dari materi di luar KUHP.
- SHA-256 dan nama berkas sumber tercatat dalam `source_manifest.json`. Kedua PDF disertakan dalam `sources/` agar data dapat dibangun ulang.

## Isi dan format

| Berkas | Unit | Status |
| --- | ---: | --- |
| `data/pages/UU-1-2023.jsonl` | 345 halaman | arsip mentah |
| `data/pages/UU-1-2026.jsonl` | 260 halaman | arsip mentah |
| `data/candidates/kuhp_2023_articles.jsonl` | 624 pasal | `needs_review` |
| `data/candidates/uu_2026_kuhp_amendment_items.jsonl` | 55 butir | ekstraksi mentah; `needs_review` |
| `data/curated/amendments_2026.jsonl` | 55 butir | pemetaan visual terverifikasi; teks pasal masih `needs_review` |
| `data/curated/explanation_changes_2026.jsonl` | 4 unit | bunyi lama/baru dicocokkan visual |
| `data/rag/candidate_chunks.jsonl` | 815 potongan | `needs_review` |
| `data/rag/verified_pilot_chunks.jsonl` | 8 pasal | pemeriksaan visual pilot terbatas |

Setiap potongan memuat ID sumber, jenis unit, teks, nomor halaman PDF, hash PDF, URL resmi, dan status pemeriksaan. Halaman penjelasan awal tetap diarsipkan sebagai unit halaman. Dataset kurasi terpisah telah memecah penjelasan dan menghasilkan relasi kandidat. Lampiran UU 2026 tetap diarsipkan dalam `data/pages/` meski tidak menjadi potongan KUHP aktif.

## Metode dan pemeriksaan

Teks diambil dari lapisan PDF menggunakan PyMuPDF dengan pengurutan spasial. Nomor judul pasal dengan bentuk OCR seperti `Pasal 4O7`, `Pasa7`, atau `Pasai` dinormalisasi untuk **deteksi struktur saja**. Teks pasal tidak ditulis ulang oleh model dan tidak dianggap benar hanya karena semua nomor ditemukan. Kedelapan pasal pilot dari proyek LLM dipakai sebagai pemeriksaan silang awal; hasilnya tercatat di `audit/extraction_report.json`.

## Penggunaan yang dianjurkan

- Arsip halaman dan kandidat: kurasi, audit, penelitian retrieval, dan pembuatan snapshot hukum berikutnya.
- Delapan pasal pilot: demo RAG terbatas sesuai cakupan pemeriksaan sebelumnya.
- Jangan gunakan 815 kandidat sebagai sumber jawaban hukum final sebelum setiap unit cakupan berstatus `machine_agreement` atau `verified_source`, pemetaan perubahan selesai, serta status hukum snapshot diperiksa.
- Dataset ini bukan dataset Q&A untuk fine-tuning dan tidak memuat data perkara pribadi.

## Batasan penting

OCR PDF diketahui mengandung kesalahan huruf/angka, urutan objek teks dapat berbeda dari urutan baca, dan penanda kelanjutan halaman dapat menyerupai judul pasal. Cakupan 624 judul adalah **cakupan struktur**, bukan bukti semua isi pasal akurat. Butir 2026 sudah dipetakan ke pasal 2023, tetapi sebagian besar bunyi pasal hasil OCR dan status hukum efektifnya belum diverifikasi. Dua PDF saja belum cukup untuk memastikan seluruh pengaruh putusan pengadilan atau perubahan lain pada tanggal penggunaan. Periksa sumber resmi sebelum menaikkan status unit.



## Kurasi Task 1–2 (13 Desember 2026)

- data/curated/normative_units.jsonl: 1.911 unit (624 pasal, 597 anchor ayat, 690 anchor huruf); 36 teks pasal terverifikasi terhadap sumber dan 588 masih perlu review.
- data/curated/explanations.jsonl: 1.103 unit penjelasan; 936 dari UU 1/2023 (898 parent kandidat, 37 ambigu, 1 umum) dan 167 dari UU 1/2026 (142 dalam konteks butir KUHP Pasal VII, 24 di luar KUHP, 1 umum). Tiga teks penjelasan telah dicocokkan visual dengan sumber.
- Seluruh 624 pasal dan 136 halaman penjelasan memiliki crosscheck OCR dari 365 halaman PDF. Sebanyak 42 halaman perubahan Pasal VII UU 1/2026 juga memiliki OCR pembanding; total cakupan 407 halaman. Mesin OCR en-US merupakan alat diagnostik; hasil tidak dipromosikan otomatis.
- 72 judul yang diabaikan dan tiga selisih pilot telah diputuskan secara visual. Terdapat 91 koreksi 2023 dan 1 koreksi butir 2026 berbukti; 494 catatan perbedaan OCR pasal, 54 item 2026 dengan teks lengkap belum terverifikasi, dan 37 relasi penjelasan belum diputuskan berada di karantina.
- verified_source tidak menyatakan teks berlaku saat ini. Tidak ada snapshot hukum efektif, tidak ada indeks aktif baru, dan tidak ada data fine-tuning.

## Audit Task 3 (13 Desember 2026)

Semua 55 target, operasi, subunit, dan batas butir Pasal VII UU 1/2026 dicocokkan dengan citra PDF halaman 9–50. Catatan per butir ada di `audit/amendment_visual_reviews_2026.jsonl`. Empat bunyi penjelasan yang berubah dibandingkan dengan citra kedua PDF. Teks lengkap butir normatif 1 telah dicocokkan visual pada halaman 9–10; 50 butir normatif lain dan 54 pasal lama dalam matriks masih perlu audit teks. Task 4 masih perlu mengecek status hukum. Tidak ada indeks aktif baru yang dibuat.

## Pilot pembanding Indonesia (13 Desember 2026)

Pilot mencakup 72 unit unik dari 73 halaman: 46 pasal 2023, 12 butir 2026 dan 14 penjelasan terpisah. Empat konfigurasi calibration diuji; pilihan 200 dpi/PSM 6, ind/LSTM. Antrean selisih pada ID yang sama turun dari 47 menjadi 40 (14,9%), sebelum biaya audit agreement. Union antrean dan 30 ID audit yang sama mencakup 71 unit pada Windows versus 70 pada ind. Durasi review tidak tercatat; penghematan waktu belum terbukti.

Sampel 30 agreement memakai 20 bukti visual sebelumnya dan 10 review baru; tidak ditemukan false agreement, tetapi tanpa kasus lintas halaman dan bukan sampel representatif seluruh korpus. Ledger pilot memuat 58 unit berbukti visual dan 14 karantina, termasuk 4 kegagalan alignment. Status kurasi utama tidak diubah atau dijumlahkan dengan hasil pilot.

Holdout sudah dibuka sebelum perbaikan parser TSV tanda kutip; hasil yang diperbaiki deskriptif dan memerlukan konfirmasi baru sebelum perluasan. Model float ind diberikan pengguna dan dicatat hash-nya; asal commit upstream belum terautentikasi. Hasil membandingkan pipeline Windows en-US 120 dpi dengan ind 200 dpi, bukan efek bahasa murni. Rincian metode, gold, metrik, batasan dan reproduksi: [laporan pilot](audit/tesseract_ind_pilot/REPORT.md).
