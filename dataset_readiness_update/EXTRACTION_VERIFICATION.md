# Panduan verifikasi hasil ekstraksi PDF KUHP

> [!NOTE]
> **Arsip repo dataset sumber.** Status dan checklist dokumen ini adalah catatan proses di KUHP_RAG_Dataset pada tanggal penulisannya, bukan status runtime aplikasi LLM saat ini. Snapshot aplikasi sudah dibundel di data/rag/v2/. Lihat README.md di folder ini untuk indeks dokumen aktif dan arsip.

Dokumen ini adalah rencana kerja untuk memeriksa teks hasil ekstraksi dua PDF sumber sebelum dipakai sebagai korpus RAG. Metode yang dipilih: **bandingkan teks dari lapisan PDF dengan OCR independen atas gambar halaman; periksa selisih secara visual, lalu ambil sampel dari hasil yang sama**. Ini mengurangi pemeriksaan manual per pasal, tetapi kesamaan dua mesin bukan bukti bahwa teks pasti benar.

**Status dokumen:** spesifikasi proses dengan implementasi pilot terbatas pada 13 Desember 2026. OCR `ind` dan pembandingan sudah dijalankan pada 72 unit/73 halaman; seluruh korpus belum. Bukti pilot dan keputusan ada di [laporan pilot](audit/tesseract_ind_pilot/REPORT.md). Tidak ada promosi otomatis atau perubahan status kurasi utama. Holdout terpapar sebelum perbaikan parser; hasilnya deskriptif dan belum meluluskan perluasan korpus.

## 1. Tujuan dan batas pekerjaan

- Hasil akhir: teks kandidat yang lengkap, dapat dilacak ke PDF/halaman/hash, memiliki status verifikasi yang jujur, dan daftar selisih yang sudah diputuskan atau dikarantina.
- Tahap ini memeriksa **ketepatan bunyi terhadap PDF sumber**, bukan apakah pasal masih berlaku. Penentuan versi hukum efektif dan indeks RAG aktif tetap pekerjaan Task 4–5 dalam `NEXT_TASKS.md`.
- Tidak ada pelatihan model atau fine-tuning dalam proses ini.

| Sumber | Bagian yang menjadi sasaran verifikasi KUHP | Bagian lain |
| --- | --- | --- |
| UU 1/2023, 345 halaman PDF | Batang tubuh Pasal 1–624 dan penjelasannya | Sampul, pengundangan, serta unsur tata letak dicatat sebagai arsip/bukan bunyi pasal. |
| UU 1/2026, 260 halaman PDF | Pasal VII: 55 butir perubahan, terdiri dari 51 butir normatif dan 4 butir perubahan penjelasan; penjelasan terkait | Ketentuan tentang UU lain tetap diarsipkan, tidak otomatis menjadi korpus KUHP. |

Halaman yang tercantum pada berkas kurasi adalah **nomor halaman PDF**, bukan selalu nomor halaman cetak. Cakupan sumber dan SHA-256 wajib mengikuti `source_manifest.json`. Jangan mengganti PDF sumber diam-diam; jika hash berubah, hasil pembanding dan verifikasi harus dievaluasi ulang.

### Kondisi awal yang sudah ada (13 Desember 2026)

- PyMuPDF (`fitz`) sudah dipakai untuk ekstraksi awal text layer. Arsip per halaman ada di `data/pages/`, 624 pasal 2023 di `data/curated/normative_units.jsonl`, dan 55 butir perubahan di `data/curated/amendments_2026.jsonl`.
- 36/624 teks pasal 2023 sudah `verified_source` lewat pemeriksaan visual; 588 masih `needs_review`. Satu dari 51 teks butir normatif 2026 terverifikasi visual; 50 belum.
- Windows OCR **en-US** atas gambar halaman sudah menjadi pembanding diagnostik. Catatan awal menemukan selisih pada 518/624 pasal 2023; setelah mengecualikan pasal yang telah diperiksa visual, 494 catatan selisih masih dikarantina. Pada 42 halaman Pasal VII 2026 terdapat 537 selisih halaman; angka ini mencakup tata letak, kepala/kaki halaman, dan butir yang berbagi halaman. Angka-angka tersebut **bukan jumlah kesalahan hukum yang sudah terbukti**.
- Pemetaan target/operasi seluruh 55 butir 2026 telah diaudit secara struktural. Bunyi yang belum diperiksa dan status hukum efektif belum boleh dianggap terverifikasi.

## 2. Mengapa pembanding harus independen

PyMuPDF mengambil teks yang sudah ada di PDF. `pypdf`, `pdfplumber`, dan pembaca text layer lain berguna untuk memeriksa urutan/batas teks, tetapi **bukan saksi independen atas huruf yang tercetak pada gambar**: kesalahan OCR yang tersimpan di text layer bisa dibaca sama oleh semuanya. Untuk pembanding utama, render halaman PDF menjadi gambar, lalu jalankan OCR baru atas gambar itu.

Pilihan awal: **Tesseract OCR dengan model bahasa Indonesia `ind`**, melalui CLI atau pembungkus Python. Model `ind.traineddata` harus tersedia dan versinya dicatat. OCR Windows en-US yang sudah ada tetap dapat menjadi sinyal ketiga, tidak menggantikan model Indonesia. Dokumentasi resmi: [pypdf tentang PDF hasil OCR](https://pypdf.readthedocs.io/en/stable/user/extract-text.html), [data bahasa Tesseract](https://tesseract-ocr.github.io/tessdoc/Data-Files.html), dan [panduan kualitas gambar Tesseract](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html).

Proses lokal tidak memerlukan API berbayar. Biayanya terutama waktu komputasi, penyimpanan gambar sementara, dan pemeriksaan visual. Jangan mengasumsikan Tesseract otomatis lebih benar; lakukan pilot dan bandingkan dengan pasal yang sudah memiliki transkripsi visual.

## 3. Unit pembandingan dan cakupan

1. **Inventaris sumber.** Periksa hash PDF, jumlah halaman (345 dan 260), jumlah pasal 2023 (1–624 tepat sekali), nomor butir Pasal VII 2026 (1–55 tepat sekali), serta halaman dan ID unit. Simpan daftar halaman kosong/gagal OCR.
2. **OCR gambar.** Render halaman yang relevan, mulai dari pilot. Uji resolusi 200 dan 300 dpi pada sampel; pilih yang memberi hasil lebih baik tanpa menebak. Tesseract merekomendasikan gambar sekitar 300 dpi atau lebih. Proses per halaman/batch agar gambar besar tidak harus disimpan seluruhnya sekaligus. Simpan hash gambar atau parameter render, versi alat, bahasa, dan teks OCR.
3. **Penyelarasan.** Kaitkan teks OCR dengan `law_id`, nomor halaman PDF, dan batas pasal/butir yang sudah tercatat. Butir lintas halaman harus digabung menurut urutan cetak. Kepala halaman, nomor halaman, `SK No`, dan penanda kelanjutan hanya boleh dikeluarkan dengan aturan yang terdokumentasi; simpan teks mentahnya sebagai bukti.
4. **Pembandingan per unit.** Bandingkan Pasal 1–624 dan 55 butir 2026; buat diff token/karakter dengan potongan konteks dan halaman. Jangan hanya membandingkan seluruh halaman, karena satu halaman dapat berisi beberapa pasal. Penjelasan dibandingkan sebagai unit terpisah sesuai Task 2.
5. **Keputusan.** Selisih bermakna diperiksa pada gambar PDF. Hasil sama masuk pemeriksaan sampel. Setiap unit mendapat status, alasan, serta rujukan bukti.

Pada tahap KUHP, OCR baru wajib mencakup seluruh halaman yang menopang unit KUHP tersebut, termasuk bagian penjelasan yang akan dipakai. UU 1/2026 di luar perubahan KUHP tetap terarsip; jangan mengklaim seluruh 260 halamannya telah diverifikasi bila hanya halaman terkait KUHP yang diproses.

## 4. Aturan membandingkan teks

Simpan **tiga bentuk**: teks mentah PyMuPDF, teks mentah OCR independen, dan bentuk normalisasi khusus perbandingan. Normalisasi tidak boleh menimpa arsip sumber.

Normalisasi yang boleh dipakai untuk mengurangi selisih palsu:

- Samakan Unicode yang setara dan spasi berulang; gabungkan baris paragraf yang terpotong tata letak.
- Tangani pemenggalan kata di akhir baris hanya bila aturan dan posisi sumber jelas; simpan bentuk mentah sebelum digabung.
- Pisahkan kepala/kaki halaman dengan aturan posisi/penanda yang teruji, bukan hanya karena sebuah baris terlihat aneh.

**Jangan** menormalkan perbedaan berikut hingga dianggap sama: angka, `Rp`, kategori denda, nomor Pasal/ayat/huruf, `tidak`, `bukan`, `kecuali`, `tanpa`, `dan/atau`, tanda kurung penomoran, atau kata yang berbeda satu huruf. Perbedaan tanda baca yang dapat mengubah makna juga perlu ditampilkan. Selisih spasi saja dapat diberi kelas `format_only`, tetapi teks mentah dan jejak diff tetap disimpan.

Kelas hasil yang diusulkan:

| Kelas | Contoh | Tindakan |
| --- | --- | --- |
| `missing_or_boundary` | Ayat/pasal hilang, teks pasal berikutnya ikut masuk | Periksa visual; tahan unit dan unit tetangga. |
| `critical_text` | Angka, denda, negasi, rujukan, huruf, atau kata substantif berbeda | Periksa visual; jangan pilih salah satu OCR otomatis. |
| `ordinary_text` | Kata/tanda baca lain berbeda | Periksa visual sebelum dikutip sebagai bunyi pasti. |
| `format_only` | Spasi atau pergantian baris tanpa perubahan token penting | Catat aturan dan bukti; tetap masuk sampel pemeriksaan. |
| `machine_agreement` | Hasil sama setelah normalisasi aman | Belum `verified_source`; masuk kerangka sampel dan pemeriksaan struktur. |

Prioritas pemeriksaan: teks pidana/sanksi dan angka, negasi, rujukan silang, batas ayat/huruf, perubahan 2026, artikel panjang/lintas halaman, lalu selisih lain. Satu perubahan 2026 yang mencetak ulang seluruh pasal harus dicek sebagai **butir lengkap**, sementara operasi yang mengubah subunit dicatat terpisah untuk snapshot nanti.

## 5. Sampel dari hasil yang sama

Memeriksa **hanya** hasil yang berbeda dapat melewatkan kesalahan yang disepakati dua mesin. Karena itu ambil sampel visual yang dapat direproduksi dari `machine_agreement`:

- Lakukan pilot pada pasal yang sudah memiliki bukti visual (`audit/visual_findings.jsonl`) dan butir 2026 yang sudah terverifikasi. Ukur apakah pembanding menemukan kesalahan OCR yang telah diketahui, termasuk salah baca angka/huruf dan kontaminasi kaki halaman.
- Setelah pilot, ambil sampel acak dengan *seed* yang dicatat, dibagi menurut sumber (2023/2026), panjang teks, satu/lintas halaman, dan ada/tidaknya angka atau negasi. Mulai dengan **minimal 30 unit yang tampak sama**; tingkatkan sampel jika ada kesalahan bermakna atau jika kelompok penting kurang terwakili. Ukuran akhir dan alasan pemilihannya harus dicatat sebelum melihat isi sampel.
- Jika sampel menemukan satu kesalahan substantif yang lolos dari diff, perbaiki aturan/OCR dan ulangi pembandingan. Jangan menyebut kelompok `machine_agreement` sebagai sudah terbukti bebas kesalahan. Nol kesalahan pada sampel juga bukan jaminan nol kesalahan pada seluruh korpus.
- Laporkan jumlah kandidat, jumlah yang berbeda, jumlah `format_only`, jumlah yang diperiksa visual, ukuran sampel hasil sama, dan kesalahan yang lolos. Penghematan kerja baru dapat dihitung dari jumlah review visual **setelah** selisih palsu disaring.

## 6. Status dan aturan promosi

Implementasi pilot memisahkan **`comparison_class`** (termasuk `machine_agreement` dan `format_only`) dari **`review_status`** (`needs_review`, `verified_source`, `quarantined`). `scripts/validate_tesseract_pilot.py` memeriksa pemisahan dan bukti visualnya. `machine_agreement` bukan nilai `review_status` kurasi utama; skema utama tetap berlaku. Tabel berikut menjelaskan makna konseptual hasil pembandingan/review, bukan daftar satu enum status.

| Status teks | Arti | Boleh diklaim |
| --- | --- | --- |
| `needs_review` | Kandidat belum selesai dibandingkan/diputuskan | Teks kandidat saja. |
| `machine_agreement` | Dua jalur independen setuju setelah normalisasi aman; belum diperiksa visual per unit | Kesepakatan mesin, bukan teks terverifikasi visual. |
| `verified_source` | Teks dan batas unit dicocokkan dengan tampilan PDF; bukti halaman dan pemeriksa ada | Bunyi cocok dengan PDF sumber tersebut. |
| `quarantined` | Selisih/batas gagal diputuskan atau bukti kurang | Tidak boleh digunakan sebagai kutipan hukum aktif. |

Koreksi hanya boleh berasal dari pemeriksaan gambar PDF atau sumber resmi yang jelas, bukan dari pilihan mayoritas mesin/LLM.
### Status akhir yang diminta untuk dataset rilis

Skema pilot saat ini memisahkan `comparison_class` dari `review_status`; pertahankan kedua jejak itu agar audit lama tetap dapat dibaca. Untuk korpus rilis, simpan juga satu field eksplisit `text_verification_status`:

- `machine_agreement`: teks PyMuPDF dan OCR Tesseract `ind` cocok setelah normalisasi aman, dan batch/kelompok cakupannya telah lulus holdout baru serta audit agreement yang ditetapkan sebelumnya. Status ini menghemat review manual per unit; status ini tidak berarti unit tersebut dibaca visual satu per satu.
- `verified_source`: selisih, batas unit, atau sampel yang diperiksa telah dicocokkan dengan citra PDF dan teks finalnya memiliki bukti halaman/hash.

Setiap unit dalam cakupan rilis harus berakhir pada salah satu dari dua nilai tersebut. `needs_review` dan `quarantined` hanya status kerja sementara; tidak boleh tersisa di korpus siap pakai. Jika sampel agreement gagal, batch terkait tidak dinaikkan statusnya sampai aturan pembanding diperbaiki dan dievaluasi lagi pada holdout baru. Status teks tetap terpisah dari penentuan keberlakuan hukum. Simpan `before`, `after`, `unit_id`, `law_id`, `pdf_pages`, SHA-256 PDF, alasan, tanggal, pemeriksa, dan hasil diff. Perubahan tidak boleh menghapus teks kandidat/mentah. Artefak `machine_agreement` juga **belum** menyatakan status hukum efektif; aturan indeks aktif harus diputuskan secara eksplisit pada Task 4–5 dan ditampilkan jujur ke pengguna aplikasi.

## 7. Artefak yang harus ada

| Artefak | Isi/kondisi |
| --- | --- |
| `source_manifest.json`, `data/pages/*.jsonl` | Sudah ada; sumber, halaman, hash, teks mentah. |
| `audit/secondary_ocr_pages.jsonl`, `audit/secondary_ocr_amendment_pages_2026.jsonl` | Sudah ada; OCR Windows en-US untuk diagnosis awal. |
| `audit/visual_findings.jsonl`, `audit/amendment_text_visual_findings_2026.jsonl` | Sudah ada; keputusan visual yang sudah dilakukan. |
| `audit/quarantine.jsonl`, `audit/corrections.jsonl`, `audit/amendment_text_corrections_2026.jsonl` | Sudah ada; karantina dan riwayat koreksi. |
| **OCR Indonesia pilot** | `audit/tesseract_ind_pilot/pages.jsonl`, `extension_pages.jsonl`: halaman/konfigurasi, hash PDF/gambar/model, teks, kata/koordinat, durasi, dan status proses. |
| **Diff per unit pilot** | `audit/tesseract_ind_pilot/{calibration,holdout,extension}_unit_diffs.jsonl`: kedua teks mentah/ternormalisasi, batas koordinat, diff, kelas risiko, dan status awal. |
| **Sampel dan keputusan pilot** | `selection.json`, `extension_selection.json`, `agreement_selection.json`, `agreement_sample.jsonl`, `visual_findings.jsonl`, `adjudications.jsonl`, `corrections.jsonl`, `quarantine.jsonl` di folder audit pilot. Ledger terpisah agar baseline kurasi utama tetap beku. |
| **Laporan pilot** | `audit/tesseract_ind_pilot/REPORT.md`, `metrics.json`, `validation.json`, `reproducibility.json`: hasil aktual dan keterbatasan. |

Skrip pilot tersedia: `scripts/run_tesseract_pilot.py` (persiapan/preflight), `execute_tesseract_pilot.py` (render/OCR), `compare_tesseract_units.py` (alignment/diff), `extend_tesseract_pilot.py` (batch tambahan terbatas), `summarize_tesseract_pilot.py` (metrik/keputusan), dan `validate_tesseract_pilot.py`. Perintah aktual dan prasyarat lokal ada pada laporan pilot. Skrip kurasi utama tetap terpisah.

## 8. Urutan implementasi dan pemeriksaan

1. Bekukan baseline: catat branch/commit, hash PDF, jumlah unit, dan status review saat ini. Kerjakan pada branch terpisah; jangan mengganti berkas `verified_source` lama hanya karena OCR baru berbeda.
2. Pastikan Tesseract dan model `ind` tersedia. Catat versi, lokasi model, parameter render, dan hasil pilot resolusi. Jika model tidak tersedia, hentikan klaim OCR Indonesia; Windows en-US hanya diagnostik sementara.
3. Bangun OCR per halaman dan pencocokan ke batas pasal/butir. Uji pada halaman yang memiliki pasal pendek, pasal panjang/lintas halaman, teks 2026 yang dicetak ulang, penghapusan, dan penjelasan.
4. Jalankan pilot terhadap temuan visual yang sudah ada. Tinjau contoh *false agreement* dan *false difference*; sesuaikan normalisasi sebelum menjalankan seluruh korpus.
5. Jalankan pembandingan penuh untuk unit dalam cakupan. Semua kegagalan OCR, halaman hilang, batas ambigu, dan selisih belum diputuskan masuk karantina. Jangan menebak isi dari konteks hukum.
6. Periksa selisih visual menurut prioritas; lakukan sampel hasil sama. Catat semua keputusan dengan bukti dan bangun ulang berkas kurasi secara deterministik.
7. Jalankan validator dan unit test; audit ulang daftar unit yang naik status. Perbarui `NEXT_TASKS.md`, `README.md`, `DATASET_CARD.md`, dan `audit/QA_REPORT.md` dengan angka aktual, metode, keterbatasan, serta pekerjaan tersisa.

Pemeriksaan: `python scripts/validate_curated.py`, `python scripts/validate_tesseract_pilot.py`, dan `python -m unittest discover -s tests -v` dari root repo. Validator pilot memeriksa hash, cakupan pembandingan, sampel, dan bukti keputusan; semua pemeriksaan tetap bukan pengesahan status hukum atau jaminan akurasi seluruh korpus.

## 9. Kriteria selesai untuk tahap verifikasi ekstraksi

- Semua 624 pasal 2023, 55 butir Pasal VII 2026, dan unit penjelasan dalam cakupan mempunyai rekaman pembandingan. Keluaran rilis memberi setiap unit tepat satu `text_verification_status`: `machine_agreement` (setelah gate kelompok lulus) atau `verified_source`. Tidak ada unit dalam cakupan yang tersisa `needs_review`/`quarantined`, dan tidak ada ID atau halaman sumber hilang tanpa catatan kegagalan.
- Setiap selisih bermakna sudah diputuskan dari gambar PDF atau dikarantina; setiap koreksi memiliki teks sebelum/sesudah dan bukti halaman/hash. Selisih `format_only` tetap tercatat.
- Sampel dari hasil yang sama telah dipilih secara dapat direproduksi dan hasilnya dilaporkan. Jika ditemukan kesalahan yang lolos, aturan diperbaiki dan pembandingan diulang sebelum status dinaikkan.
- `machine_agreement` dan `verified_source` dibedakan dalam data, validator, dokumentasi, dan tampilan aplikasi. Tidak ada promosi otomatis ke `verified_source` hanya karena dua mesin setuju.
- Tidak ada unit karantina masuk indeks aktif. Pembuatan snapshot hukum efektif tetap menunggu pemeriksaan status/versi pada Task 4.

**Catatan keputusan:** pendekatan ini mengurangi *jumlah unit yang perlu dibaca manual* jika pembanding cukup baik dan selisih format tersaring. Besar penghematan belum dapat dijanjikan dari angka pembanding en-US saat ini; ukur melalui pilot OCR bahasa Indonesia terlebih dahulu.
