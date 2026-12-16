# Laporan impor dan audit Q&A KUHP

**Pemeriksaan terakhir:** 16 Desember 2026
**Hasil integritas:** PASS_WITH_WARNINGS
**Status penggunaan:** kandidat sumber kurasi; belum siap untuk training

**Pembaruan status:** laporan ini mendokumentasikan tahap impor dan pemeriksaan sumber. Tahap kurasi berikutnya menghasilkan 1.308 kandidat machine-validated yang masih menunggu review manusia; lihat audit/sft_curation_v1/REPORT.md. Angka pada bagian audit impor di bawah tidak menggambarkan status kandidat SFT terbaru.

## Provenance

- Repo sumber: `KUHP_RAG_Dataset`, branch `main`.
- HEAD dasar saat file Q&A diimpor: `118a561d29f7b640f2e0f6ba317eb3b8efa969dfe`.
- Commit yang menambahkan file Q&A awal: `1c02a89e998581c9c5181d4bf8d84239f1fe1981`.
- File sumber: `data/qna/qna_kuhp_2012.jsonl`.
- Salinan repo ini: `data/sft/source/v1/qna_kuhp_2012.jsonl`.
- Hash sebelum koreksi: `6668fd85c57e12215934455641366b6273de921f4c48f5999dc18c5aa7a9bb7c`.
- Hash setelah koreksi dan pada kedua repo: `b283de67bbe16e6d1f5a1e4de6aefadc92fbc245620b7bfa3726644aa5fafe23`.
- Repo sumber saat ini memiliki perubahan lokal yang belum di-commit; HEAD masih menunjuk commit dasar di atas. Manifest mencatat kondisi ini.
- Snapshot pembanding: 2026-12-15; SHA-256 `data/rag/v2/chunks.jsonl`: `472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a`.
- Nama `2012` pada file sumber sama dengan jumlah baris, bukan tahun hukum.

Lima baris dikoreksi langsung di repo sumber terlebih dahulu, lalu salinan terbaru dipindahkan ke repo ini. Log sumber: [laporan revisi](source_revisions_2026-12-16.md), [nilai sebelum/sesudah dan bukti](source_revisions_2026-12-16.jsonl). Hash kedua salinan cocok.

## Pemeriksaan mesin

| Pemeriksaan | Hasil |
| --- | ---: |
| Baris JSONL | 2.012 |
| JSON rusak / baris kosong | 0 |
| Pertanyaan atau jawaban kosong | 0 |
| Pertanyaan duplikat | 0 |
| Record tepat berisi field `question` dan `answer` | Ya |
| Pertanyaan bunyi seluruh pasal | 621; 621 cocok persis dengan teks pasal snapshot |
| Pertanyaan bunyi ayat/huruf | 1.382; seluruh jawaban ditemukan pada teks pasal induk |
| Jawaban subunit termuat utuh dalam satu chunk | 1.378 dari 1.382 |
| Contoh dengan pemetaan multi-chunk/locator yang perlu ditangani | 4 |
| Pertanyaan status/efek hukum | 9; terpetakan ke catatan `legal_effects` snapshot |
| Error validator struktural/sumber | 0 |

Validator: [hasil mesin](validation.json); jalankan ulang dengan `python scripts/validate_qna_source.py`.

## Koreksi dan temuan yang belum selesai

- **Baris 1682–1685 — Pasal 479:** pertanyaan untuk huruf a–d diperbaiki dari ayat (1) menjadi ayat (2), sesuai halaman tercetak 168 PDF UU 1/2023. Jawaban tiap baris dibatasi pada huruf yang ditanya; baris 1685 juga dibersihkan dari teks ayat (3) dan (4). Catatan koreksi menyimpan hash PDF dan bukti per baris.
- **Baris 1954 — Pasal 622:** jawaban huruf z dipangkas; huruf aa, bb, dan cc dihapus. Teks huruf z cocok dengan chunk `rag-v2:article:622:ayat-1-huruf-z:part-27` pada snapshot.
- Kedua perubahan sudah diterapkan pada file kandidat sumber. Keduanya masih memerlukan persetujuan reviewer manusia independen sebelum masuk dataset SFT final.
- Empat temuan tersisa bukan alasan mengubah teks Q&A karena jawaban cocok dengan teks pasal induk, tetapi bukti satu-chunk belum tersedia: Pasal 422 ayat (2) (baris 1540), Pasal 577 ayat (2) dan ayat (3) (baris 1796–1797), serta Pasal 622 ayat (1) lengkap (baris 1908; 30 chunk). Untuk ayat 422/577, snapshot membagi teks di tengah ayat dan locator fragmen lanjutan tertulis sebagai ayat (1). Untuk Pasal 622, isi ayat memang terbagi menjadi preamble dan huruf a–cc. Jangan membuat evidence ID tunggal sebelum pemetaan tersebut ditangani.
- Detail pemetaan: [temuan multi-chunk](known_mapping_findings_2026-12-16.jsonl). Ini adalah masalah pembentukan konteks/evidence, bukan koreksi otomatis terhadap teks Q&A.

Sembilan pertanyaan efek/status mencakup Pasal 240 dan 241, penghapusan Pasal 615 dan 616, serta putusan MK 275/PUU-XXIII/2025, 27/PUU-XXIV/2026, dan 282/PUU-XXIII/2025. Pemetaan record per efek ada di `validation.json`.

## Batas penggunaan

File berisi pertanyaan dan jawaban saja. Belum ada konteks retrieval, ID bukti, label answerability, reviewer, koreksi terstruktur per record, atau split. Mayoritas contoh meminta bunyi pasal/ayat; tidak mencakup kebutuhan fakta pengguna, pertanyaan di luar snapshot, ataupun perilaku abstain. URL sumber pada jawaban mentah juga tidak boleh menjadi teks keluaran model; sitasi runtime harus dibangun dari metadata backend.

Karena itu file ini **tidak boleh langsung diberikan ke skrip training** dan bukan dataset SFT final. Runtime meminta keluaran terstruktur dengan status, ringkasan, alasan, fakta yang kurang, dan ID evidence. Jawaban panjang juga dapat melampaui konteks yang tersedia.

`PASS_WITH_WARNINGS` hanya menyatakan hasil pemeriksaan struktur dan pencocokan teks yang tercantum di laporan. Ini bukan review manusia menyeluruh, pengesahan tafsir hukum, atau jaminan semua pertanyaan memiliki konteks yang tepat. Lisensi dataset sumber belum ditetapkan; cek lisensi sebelum distribusi publik.

## Langkah lanjutan dari status impor

1. Review manusia independen tetap perlu mengonfirmasi lima koreksi dan seluruh record yang akan dipakai.
2. Empat temuan multi-chunk tidak dimasukkan ke kandidat v1; pemetaan masih dapat diperbaiki sebagai pekerjaan lanjutan.
3. Konversi ke messages, konteks evidence, ID bukti, dan pemeriksaan runtime sudah dilakukan untuk 1.308 kandidat; hasilnya ada di audit/sft_curation_v1/.
4. Delapan draf needs_facts/out_of_scope disediakan terpisah dan masih menunggu review.
5. Empat worklist review mencakup semua kandidat: audit/sft_curation_v1/review_batches/.
6. Dataset final tetap belum dipromosikan. Setelah review dan revisi selesai, jalankan validator final lalu baru promosikan contoh yang disetujui ke data/sft/final/v1/.

## Artefak

- [Kandidat Q&A sumber](../../data/sft/source/v1/qna_kuhp_2012.jsonl)
- [Manifest impor](../../data/sft/source/v1/manifest.json)
- [Validator mesin](../../scripts/validate_qna_source.py)
- [Hasil validator](validation.json)
- [Koreksi yang diwarisi dari repo sumber](source_revisions_2026-12-16.md)
- [Temuan pemetaan multi-chunk](known_mapping_findings_2026-12-16.jsonl)
- [Daftar spot-check dan keputusan](manual_findings.json)
