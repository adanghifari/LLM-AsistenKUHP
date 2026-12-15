# Tugas lanjutan: dari ekstraksi ke korpus RAG aktif

> [!NOTE]
> **Arsip repo dataset sumber.** Status dan checklist dokumen ini adalah catatan proses di KUHP_RAG_Dataset pada tanggal penulisannya, bukan status runtime aplikasi LLM saat ini. Snapshot aplikasi sudah dibundel di data/rag/v2/. Lihat README.md di folder ini untuk indeks dokumen aktif dan arsip.

Dokumen ini adalah daftar kerja untuk repo **KUHP_RAG_Dataset**. Ekstraksi awal sudah selesai; status kandidat dalam `data/rag/candidate_chunks.jsonl` masih `needs_review`. Jangan menaikkan status hanya karena jumlah halaman dan judul pasal lengkap. Tugas ini berhenti sebelum fine-tuning.

## Kriteria wajib dataset siap digunakan

Setiap unit teks yang termasuk cakupan KUHP untuk RAG harus berakhir dengan tepat salah satu status verifikasi teks: `machine_agreement` atau `verified_source`. Status akhir `needs_review`, konflik terbuka, atau karantina **tidak diperbolehkan** untuk unit dalam cakupan. Materi di luar cakupan KUHP boleh dikecualikan hanya bila pengecualian dan alasannya tercatat; jangan diam-diam menghilangkan materi.

Untuk menghemat biaya, prioritaskan `machine_agreement`: bandingkan teks layer hasil PyMuPDF (`fitz`) dengan OCR Tesseract bahasa Indonesia (`ind`) atas gambar halaman PDF. Gunakan holdout baru yang belum dipakai untuk tuning, lalu audit sampel agreement yang representatif dan berisiko (terutama angka/ancaman pidana, nominal, nomor ayat/huruf, negasi, rujukan silang, batas halaman, dan perubahan 2026). `machine_agreement` diterima sebagai status verifikasi hanya setelah gate akurasi dan false-agreement yang ditetapkan sebelum evaluasi lulus. Semua konflik, kasus parser/batas, serta hasil audit agreement yang gagal harus diperiksa terhadap PDF dan ditetapkan `verified_source` setelah teksnya dikonfirmasi. Bila temuan audit melewati ambang, hentikan promosi batch terkait, perbaiki pembanding, dan evaluasi ulang dengan holdout yang belum dibuka.

Status verifikasi teks ini terpisah dari status keberlakuan hukum. Unit hanya boleh masuk snapshot/indeks aktif jika status teks terminal, versi/perubahan dapat ditentukan, dan status hukum pada tanggal snapshot telah diperiksa. `machine_agreement` bukan sinonim `verified_source`, tetapi keduanya dapat memenuhi gerbang verifikasi teks sesuai kriteria di atas.

## Kondisi awal yang sudah tersedia

- [x] Dua PDF teridentifikasi dengan SHA-256 dalam `source_manifest.json` dan disertakan dalam `sources/`.
- [x] 345/345 halaman UU 1/2023 dan 260/260 halaman UU 1/2026 tersimpan di `data/pages/`.
- [x] Kandidat Pasal 1–624 UU 1/2023 tersimpan di `data/candidates/kuhp_2023_articles.jsonl`; audit judul menunjukkan tidak ada nomor yang terlewat.
- [x] Bagian perubahan KUHP pada Pasal VII UU 1/2026 dipisah menjadi 55 butir kandidat dalam `data/candidates/uu_2026_kuhp_amendment_items.jsonl`.
- [x] 815 potongan calon RAG disiapkan untuk kurasi; delapan pasal pilot yang pernah dicek visual tersedia terpisah.
- [x] Laporan mesin awal tersimpan dalam `audit/extraction_report.json` dan ringkasannya dalam `audit/QA_REPORT.md`.

## 1. Audit teks PDF dan OCR

**Metode yang dipilih:** bandingkan ekstraksi PyMuPDF dengan OCR bahasa Indonesia yang membaca gambar halaman secara independen; periksa selisih bermakna dan sampel hasil yang sama. Spesifikasi lengkap, aturan status, serta kriteria selesainya ada di [EXTRACTION_VERIFICATION.md](EXTRACTION_VERIFICATION.md). Pilot terbatas sudah dijalankan; seluruh korpus belum.

**Checkpoint lanjutan 13 Desember 2026:** 624/624 pasal memiliki status; 36 pasal `verified_source`, 588 `needs_review` (494 dengan selisih OCR masuk karantina). OCR independen mencakup 365 halaman sebelumnya dan 42 halaman Pasal VII UU 1/2026 yang baru diperiksa. Dari 51 butir perubahan normatif, satu bunyi butir lengkap terverifikasi visual dan 50 masih memerlukan audit kata demi kata. Empat butir perubahan penjelasan memiliki bunyi unit yang berubah terverifikasi, tetapi teks item lengkap tetap ditahan. Rincian ada di `audit/QA_REPORT.md`.

**Checkpoint pilot Indonesia:** 72 unit unik (46 pasal, 12 butir, 14 penjelasan), 73 halaman; pilihan calibration 200 dpi/PSM 6. Antrean selisih 47 menjadi 40, belum merupakan penghematan waktu manusia. Audit agreement 30 unit (20 bukti lama, 10 baru), tanpa false agreement yang ditemukan; 14 unit pilot dikarantina, termasuk 4 kegagalan batas. Holdout sudah terpakai sebelum perbaikan parser TSV: buat konfirmasi baru yang belum dilihat, ukur durasi review, lalu tinjau hasil sebelum menyetujui pembandingan penuh. Ledger pilot terpisah; angka status korpus utama di atas tetap berlaku. Laporan: `audit/tesseract_ind_pilot/REPORT.md`.

- [x] Jalankan pilot OCR `ind`, empat konfigurasi calibration, pembandingan unit dan audit agreement minimal 30 unit; laporkan hasil dan keterbatasan.
- [ ] Jalankan konfirmasi baru setelah perbaikan parser dan ukur durasi review manusia sebelum mengusulkan perluasan korpus.

- [ ] Bandingkan setiap pasal 2023 dengan OCR independen dari gambar PDF, periksa selisih bermakna secara visual, dan ambil sampel dari hasil yang sama. Prioritaskan angka pidana, kategori denda, nilai rupiah, nomor ayat/huruf, definisi, negasi (`tidak`), dan rujukan antar pasal. Catat status setiap pasal; kesamaan mesin bukan `verified_source`.
- [ ] Terapkan pembandingan yang sama pada 51 butir normatif UU 1/2026; 1/51 sudah diperiksa visual (butir 1), 50/51 menunggu metode baru. Pemetaan operasi terverifikasi pada Task 3, tetapi `text_2026_candidate` lainnya masih OCR dan tidak boleh masuk indeks aktif.
- [x] Tinjau `ignored_heading_candidates` dalam laporan JSON: 72/72 selesai: 69 judul pasal sebenarnya berada di halaman berikutnya (penanda bawah halaman sebelumnya keliru diterima), 3 rujukan silang.
- [x] Tinjau tiga selisih dengan delapan pasal pilot: 487, 494, 495. Perbandingan teks otomatis hanya membantu menemukan selisih; keputusan koreksi harus merujuk PDF.
- [x] Untuk setiap koreksi yang dilakukan, simpan teks sebelum/sesudah, ID unit, halaman PDF, alasan, tanggal, dan pemeriksa dalam `audit/corrections.jsonl`. Jangan memperbaiki angka/huruf berdasarkan tebakan model.
- [x] Unit yang saat ini memiliki selisih OCR belum diputuskan atau pemetaan ambigu masuk `audit/quarantine.jsonl` dengan alasan, bukan masuk indeks aktif.

**Selesai bila:** seluruh unit teks KUHP yang masuk cakupan—624 pasal, 55 butir perubahan normatif, serta unit penjelasan yang ditetapkan dalam inventaris—berstatus terminal `machine_agreement` atau `verified_source`; tidak ada konflik terbuka atau unit dalam cakupan yang tersisa di karantina. Setiap unit mempunyai halaman PDF dan hash sumber. Audit holdout baru dan audit agreement melaporkan tingkat false-agreement serta lulus ambang yang dipraregistrasikan. `machine_agreement` tetap dibedakan dari verifikasi visual; kelulusan teks tidak dengan sendirinya menetapkan keberlakuan hukum.

## 2. Pisahkan dan hubungkan penjelasan

**Checkpoint 13 Desember 2026:** 1.103 unit dari 136/136 halaman, 624/624 judul penjelasan 2023 dan 55/55 Angka Pasal VII 2026. 898 unit 2023 memiliki parent kandidat; 37 relasi ambigu dikarantina. 142 unit 2026 terhubung konteks butir, 24 di luar KUHP, dan dua unit umum. Tiga teks penjelasan telah diverifikasi visual; sisanya belum.

Pilot Indonesia memproses 14 unit penjelasan terpisah di luar 12 butir perubahan. Bukti visual tambahan dicatat pada ledger pilot; belum digabungkan ke kurasi utama atau dipakai menyatakan seluruh relasi penjelasan selesai.

- [x] Pecah 116 halaman penjelasan UU 1/2023 menjadi penjelasan umum dan penjelasan per pasal/ayat. Pertahankan teks mentah per halaman sebagai arsip.
- [x] Pecah 20 halaman penjelasan UU 1/2026 dan hubungkan bagian yang mengubah penjelasan KUHP. Jangan menganggap judul `Pasal X` di bagian penjelasan sebagai norma baru.
- [x] Simpan `unit_type` (`pasal`, `ayat`, `penjelasan`, dan sebagainya), `parent_id`, halaman, dan versi sumber. Rujukan silang yang belum jelas masuk daftar review.
- [ ] Selesaikan review visual teks dan relasi penjelasan; status candidate_mapped bukan pemetaan terverifikasi.

**Selesai bila:** setiap unit penjelasan dalam cakupan mempunyai status teks terminal `machine_agreement` atau `verified_source`, dan relasi ke unit normatif telah diverifikasi atau unit dijelaskan dengan benar sebagai penjelasan umum. Tidak ada unit aktif dengan parent ambigu.

## 3. Petakan perubahan UU 1/2026

**Audit pemetaan selesai 13 Desember 2026:** seluruh 55 butir Pasal VII mempunyai target, operasi, subunit, dan batas awal/akhir yang dicocokkan dengan citra PDF halaman 9–50. Jejak per butir ada di `audit/amendment_visual_reviews_2026.jsonl`; matriks ada di `data/curated/amendments_2026.jsonl`. Empat perubahan penjelasan memiliki perbandingan bunyi lama/baru yang dicocokkan visual dalam `data/curated/explanation_changes_2026.jsonl`. Ini pengesahan **pemetaan**, bukan pengesahan semua teks OCR atau status hukum efektif.

- [x] Baca seluruh 55 butir Pasal VII terhadap PDF; identifikasi pasal UU 1/2023 yang diubah, ditambah, dihapus, atau hanya penjelasannya yang berubah.
- [x] Simpan tabel `data/curated/amendments_2026.jsonl`: nomor butir, target pasal/ayat, jenis operasi, teks 2023, teks 2026, halaman kedua PDF, dan status pemeriksaan. Teks yang belum diverifikasi diberi `needs_review`.
- [x] Periksa bahwa setiap butir 1–55 terpetakan atau masuk karantina dengan alasan. Semua 55 terpetakan; batas butir lintas halaman 20, 44, dan 55 diperiksa. Item 55 berakhir sebelum BAB IV pada halaman 50.
- [x] Arsipkan bagian UU 1/2026 yang mengatur UU lain dalam `data/pages/`; jangan memasukkannya otomatis sebagai pasal KUHP.

**Selesai bila:** matriks perubahan memiliki satu jejak untuk setiap butir, tanpa menimpa teks awal atau menebak target yang ambigu. **Terpenuhi untuk pemetaan struktural.** Audit isi pasal 2023/2026 yang masih berstatus `needs_review` berada pada Task 1; penentuan bunyi efektif dan status hukum berada pada Task 4. Tidak ada promosi ke indeks RAG aktif.

## 4. Periksa status dan buat snapshot KUHP

- [ ] Periksa halaman status [UU 1/2023](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023) dan [UU 1/2026](https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026) pada tanggal pembekuan data. Catat perubahan dan putusan relevan yang tercantum.
- [ ] Jangan menganggap dua PDF otomatis mencakup seluruh pengaruh putusan atau aturan lain. Unit yang statusnya belum jelas diberi `needs_status_review` dan ditahan.
- [ ] Bangun `data/curated/kuhp_snapshot.jsonl` dengan teks efektif per unit, tanggal snapshot, status, rujukan versi 2023/2026, hash PDF, dan halaman sumber.
- [ ] Hanya unit berstatus teks terminal (`machine_agreement` atau `verified_source`), dengan versi jelas dan status keberlakuan hukum terperiksa, masuk `data/rag/active_chunks.jsonl`. Jangan biarkan unit dalam cakupan berstatus `needs_review`/karantina pada rilis siap pakai; selesaikan dahulu atau dokumentasikan sebagai pengecualian di luar cakupan.

**Selesai bila:** setiap unit dalam cakupan korpus rilis memiliki status teks terminal `machine_agreement` atau `verified_source`; setiap potongan aktif dapat dilacak ke halaman sumber, hash PDF, versi, dan operasi perubahan yang relevan. Tidak ada unit dalam cakupan yang tertinggal di `needs_review`, konflik terbuka, atau karantina. Unit tanpa kepastian versi/keberlakuan hukum tidak dimasukkan sebagai sumber jawaban aktif.

## 5. Uji dataset sebagai sumber RAG

- [ ] Validasi JSONL: ID unik, seluruh `parent_id` dan rujukan versi valid, halaman dalam rentang PDF, sumber dan hash wajib ada, tidak ada teks kosong.
- [ ] Buat pertanyaan evaluasi baru untuk pencarian pasal langsung, bahasa awam, kasus ambigu, rujukan silang, perubahan 2026, dan pertanyaan di luar cakupan. Simpan label pasal yang dibuat dengan membaca sumber, bukan dari keluaran retriever.
- [ ] Ukur recall sumber dan false positive; simpan pertanyaan yang gagal beserta penyebabnya. Uji bahwa unit `needs_review` tidak muncul pada mode jawaban aktif.
- [ ] Perbarui `DATASET_CARD.md`, `README.md`, dan `audit/QA_REPORT.md` dengan jumlah **aktual**, tanggal pemeriksaan, keterbatasan, dan perintah membangun ulang.

**Selesai bila:** laporan audit dan evaluasi dapat direproduksi; tidak ada sitasi ke unit yang belum diverifikasi dalam indeks aktif. Jumlah pertanyaan dan target akurasi ditentukan serta dilaporkan sebelum menyetel retriever pada set uji akhir.

## Batas tahap

Dataset Q&A untuk fine-tuning adalah pekerjaan **setelah** korpus aktif lulus. Jangan mencampur teks PDF mentah, potongan RAG, dan contoh Q&A dalam satu split latihan. Jangan menjalankan training atau mengklaim seluruh KUHP sudah diverifikasi sebelum daftar di atas selesai.

## Checkpoint otomatisasi V2

Arah kerja: diagnosis pola dan perbaikan sistematis sebelum review residual. Target hasil akhir adalah nol konflik terbuka/karantina melalui penyelesaian berbukti; karantina tetap keadaan sementara selama pengembangan. Cakupan inventaris V2 1.758 unit tidak berarti seluruh isi sudah diproses.

Persiapan, pengelompokan 40 konflik, empat perbaikan batas berbukti dan 22 test telah dijalankan. Integrasi PyMuPDF langsung tertahan dependensi; holdout baru dan gate efisiensi belum dievaluasi. Perincian: audit/automation_v2/REPORT.md. Full-corpus processing tetap menunggu kelulusan dan persetujuan terpisah.
