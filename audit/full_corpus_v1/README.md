# Diagnostik full-corpus v1

## Status

Run diagnostik selesai pada 14 Desember 2026. Cakupan target 1.758 unit pada 403 halaman PDF; OCR Tesseract bahasa Indonesia berjalan tanpa kegagalan halaman. Hasil dipakai untuk memetakan antrean verifikasi dan **tidak** mengubah status kurasi.

**Korpus belum siap dipakai sebagai sumber RAG aktif.** Gate penerimaan tetap `NOT_PASSED`: queue reduction hanya 0,86%, di bawah ambang 25% yang dipraregistrasikan. Kelas `machine_agreement` dalam artefak ini adalah hasil pembandingan diagnostik; bukan status verifikasi terminal.

## Identitas run dan sumber

- Run ID: `2026-12-14_full-corpus-diagnostic-v1`
- Commit saat preflight: `a5aeca2e5232f8724960880562369d09e0244366`
- Konfigurasi OCR: Tesseract `ind`, 200 dpi, OEM 1, PSM 6
- UU 1/2023 PDF SHA-256: `975fc86cfa63204ee21810cb7a99918c3a16b5fd47e58dadd9562c5ff3f1dfa0`
- UU 1/2026 PDF SHA-256: `30093fb70627df6a22327bb58a959502634d4efc110cd931291dd135b6eef389`
- Durasi tercatat: 401,08 detik
- Baseline status kurasi sebelum run: 39 `verified_source`, 1.719 `needs_review`, 0 `machine_agreement`

## Hasil pembandingan

| Mode | Unit | `machine_agreement` | `ordinary_text` | `critical_text` | `missing_or_boundary` | Antrean review |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 1.758 | 831 | 393 | 418 | 116 | 927 |
| Candidate | 1.758 | 839 | 397 | 423 | 99 | 919 |

Perubahan antrean adalah 8 unit, atau 0,86%. `machine_agreement` candidate terbagi 181 artikel, 9 butir perubahan, dan 649 penjelasan. Dari 839 itu, 22 telah berstatus `verified_source` pada ledger sebelumnya; 817 masih `needs_review`. Kelas pembandingan tidak menaikkan status ledger.

## Artefak dan batas arsip lokal

Repo LLM ini hanya membundel ringkasan laporan ini dan laporan sampel pada agreement_audit/REPORT.md. Artefak run terperinci (run_manifest.json, ekstraksi per halaman, hasil perbandingan, dan metrik) berada di repo KUHP_RAG_Dataset, bukan di clone ini. PDF dan gambar pemeriksaan juga tidak dibundel. Gunakan repo dataset sumber untuk audit rinci atau reproduksi.
## Cara membaca hasil

`comparison_class` menjawab “apa yang perlu ditinjau berikutnya”, bukan “teks ini sudah terverifikasi”. Kelas konflik dan boundary harus ditelusuri ke PDF. `machine_agreement` baru boleh dipakai sebagai `text_verification_status` setelah acceptance gate dan audit independen yang ditetapkan protokol lulus. Run ini tidak lulus gate dan tidak menghasilkan indeks aktif atau snapshot hukum efektif.

## Reproduksi

Run historis ini dijalankan pada repo KUHP_RAG_Dataset. Kode dan seluruh input pendukungnya berada di repo tersebut; tidak tersedia sebagai pipeline yang dapat dijalankan dari clone LLM ini. Jangan gunakan perintah reproduksi di sini. Dataset runtime aplikasi sudah dibekukan terpisah di data/rag/v2/.
## Pekerjaan tersisa

1. Analisis dan selesaikan konflik teks/batas dengan bukti PDF; jangan mengubah `needs_review` berdasarkan kelas mesin saja.
2. Perbaiki candidate pada data development. V4 dan full-corpus v1 yang telah dibuka hanya data diagnostik, bukan holdout penerimaan baru.
3. Pilih holdout baru, bekukan transkripsi sumber sebelum OCR, jalankan gate yang sudah dipraregistrasikan, dan catat semua kegagalan.
4. Audit ulang per unit dan rekonsiliasi status. Target rilis tetap 1.758 unit cakupan terminal (`machine_agreement` atau `verified_source`), tanpa konflik/karantina terbuka.
5. Setelah status teks lengkap, periksa keberlakuan versi hukum dan bangun snapshot/indeks aktif secara terpisah.
