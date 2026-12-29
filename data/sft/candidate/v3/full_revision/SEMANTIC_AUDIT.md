# Audit semantik mendalam kandidat V3

**Tanggal:** 19 Desember 2026. **Keputusan:** BLOCKED untuk promosi. Audit data-only atas 2.000 record pada `full_revision`, bukan perubahan dataset, bukan review ahli hukum, dan bukan hasil pengujian model.

## Metode dan bukti

- Verifikasi checksum snapshot dan tiga file kandidat terhadap [manifest](manifest.json), baca JSONL dan JSON target, lalu periksa setiap record tanpa menjalankan proyek.
- [audit_semantics.ps1](audit_semantics.ps1) mencatat indikator deterministik/heuristik. [semantic_audit_metrics.json](semantic_audit_metrics.json) memuat hasil hitung, [semantic_review_worklist.jsonl](semantic_review_worklist.jsonl) memuat ID, split, kategori, metode, selected evidence, dan flag. Flag boleh bertumpang tindih; bukan label kesalahan hukum.
- Pemeriksaan isi terarah atas 11 contoh target dan selected evidence untuk memahami akar masalah, bukan sampel acak yang dapat digeneralisasi sebagai tingkat akurasi. Nomor pasal di bawah mengacu pada snapshot lokal, bukan kajian seluruh hukum yang berlaku.
- Tidak mengubah kandidat, snapshot, pilot, final V1/V2, atau benchmark. Tidak menjalankan model, retrieval, tokenizer, validator runtime, training, install, build maupun test proyek.

## 1. Prioritas perbaikan (record unik)

| Split | P0: pertanyaan tidak lengkap | P1: review semantik (tanpa P0) | P2: review tambahan (tanpa P0/P1) | Tanpa flag heuristik | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 274 | 646 | 188 | 492 | 1.600 |
| Validation | 37 | 84 | 10 | 69 | 200 |
| Test candidate | 20 | 105 | 67 | 8 | 200 |
| **Total** | **331** | **835** | **265** | **569** | **2.000** |

1.431 ID masuk worklist. 331 adalah cacat pertanyaan yang dapat dipastikan dengan pola akhir kalimat; 1.100 lainnya memiliki indikator yang memerlukan review, tidak otomatis salah. 569 tanpa flag bukan berarti siap training. Split tidak memiliki pertanyaan exact duplicate sesuai audit sebelumnya. Seluruh 500 target exact lookup cocok dengan kutipan sumber setelah normalisasi whitespace; audit sebelumnya memeriksa kesamaan kutipan persis, bukan kelengkapan norma terkait.

## 2. Temuan utama

| Temuan | Jumlah | Interpretasi |
| --- | ---: | --- |
| Pertanyaan tidak lengkap | 331/2.000 | 328 berakhir titik dua; tiga berakhir `yang`. Cacat nyata; perbaiki dahulu. |
| Non-exact memuat satu kutipan sumber secara penuh | 944/1.312 | Bisa sah untuk bukti hukum, tetapi dominasi salin-tempel tidak memenuhi tujuan penjelasan natural. Penyebut mengecualikan exact lookup dan OOS. |
| Pertanyaan memuat klausa jawaban | 117/182 | Pada metode bounded clause, klausa penuh di summary juga muncul dalam pertanyaan. Indikator tugas mengulang premis, bukan bukti jawaban sahih. |
| Comparison tanpa hubungan yang dikurasi individual | 106/126 | Mayoritas membandingkan dua kutipan, bukan menjelaskan perbedaan atau hubungan substantif. |
| Skenario template tanpa fakta individual | 151/186 | Hipotetis sering sekadar menganggap frasa aturan terpenuhi, bukan kasus pembelajaran konkret. |
| Needs-facts tidak ditulis individual | 268/312 | Termasuk 162 dengan satu pertanyaan missing-fact generik. |
| Withheld-gold menyebut petunjuk sumber dalam pertanyaan | 102/188 OOS | Berguna untuk latihan menahan jawaban berbasis konteks, tetapi sifat sintetis dapat membuat label mudah ditebak. Perlu desain pertanyaan yang wajar dan verifikasi distractor. |
| Kelompok gold yang sama dalam kategori/split | 107 kelompok, 215 anggota | 108 record tambahan di atas satu per kelompok. Kandidat duplikasi semantik, bukan bukti bahwa semua variasi harus dibuang. Seluruhnya di train. |
| Plain language menyebut nomor pasal | 123/438 | Nomor pasal bukan kesalahan; proporsi ini menunjukkan pergeseran ke lookup dibanding bahasa awam. |
| Test candidate berbagi artikel dengan benchmark lama | 192/200 | 181 berbagi setidaknya satu gold evidence ID. Ini bukan kebocoran train/test, tetapi test bukan holdout topik baru yang independen dari benchmark sebelumnya. |
| Penambahan rujukan silang perlu review relevansi | 19 | Nol flag regex belum membuktikan seluruh rujukan relevan atau mencukupi secara semantik. |

### Root cause P0

PowerShell membolehkan tanda tanya sebagai bagian nama variabel pada interpolasi tertentu. Pada template awal `... $anchor?` dan revisi `... $loc?` / `... $clause?`, variabel yang diacu bukan variabel yang dimaksud, sehingga bagian akhir menjadi kosong. Bukti aktual dari parsing string hasil JSONL, bukan hanya inspeksi script. Distribusi 331: 274 train (117 conceptual, 153 incomplete_facts, 4 plain), 37 validation (17 conceptual, 20 incomplete_facts), 20 test (10 conceptual, 10 incomplete_facts). Gunakan `${anchor}?`, `${loc}?`, `${clause}?` atau format string eksplisit saat revisi. Jangan sekadar menambah tanda tanya; pulihkan maksud dan fakta dari sumber.

### Fokus awal: 230 penggantian kutipan

| Kategori | Record | Keputusan |
| --- | ---: | --- |
| Exact article lookup | 73 | Kutipan sesuai sumber; cek cakupan pertanyaan dan pengulangan gold. |
| Plain language | 60 | Butuh penjelasan bahasa awam. |
| Conceptual explanation | 28 | Butuh konsep, syarat, dan batas yang jelas. |
| Article comparison | 24 | Butuh relasi/perbedaan berdasarkan dua sumber. |
| Hypothetical scenario | 15 | Butuh fakta hipotetis konkret dan jawaban bersyarat. |
| Incomplete facts | 30 | Butuh fakta hilang yang menentukan, bukan daftar pertanyaan generik. |
| **Total** | **230** | **157 non-exact masuk P1**, atau P0 jika pertanyaan terpotong. |

## 3. Inspeksi isi terarah (11 record)

| ID (train kecuali pilot) | Temuan | Saran revisi |
| --- | --- | --- |
| `sft-v3-train-plain_language-0030` | Pertanyaan berhenti setelah titik dua. Target hanya menyalin Pasal 103 ayat (1). | Pulihkan topik tindakan yang dapat menyertai pidana pokok; jelaskan dalam bahasa sederhana tanpa mengubah makna. |
| `sft-v3-train-conceptual_explanation-0021` | Frasa setelah titik dua hilang; alasan generik menyebut pengecualian yang tidak muncul pada kutipan definisi. | Fokus pada pengertian waktu tindak pidana dalam bukti. |
| `sft-v3-train-incomplete_facts-0021` | Pertanyaan terpotong; definisi waktu tidak dihubungkan dengan fakta yang perlu diklarifikasi. | Buat peristiwa ilustratif dengan waktu yang belum diketahui, lalu tanyakan waktu perbuatan. |
| `sft-v3-train-article_comparison-0021` | Dua kutipan tentang waktu dengan titik acuan berbeda, namun jawaban tidak menyatakan perbedaan itu. | Bandingkan fungsi dan titik acuan masing-masing secara eksplisit. |
| `sft-v3-train-article_comparison-0029` | Dua sumber tentang akibat tidak menjalankan ketentuan tertentu; jawaban hanya menjejerkan kutipan. | Jelaskan perbedaan objek dan batas masing-masing ketentuan. |
| `sft-v3-train-hypothetical_scenario-0030` | Tidak ada skenario konkret dalam pertanyaan; respons menyalin daftar. | Buat ilustrasi pembelajaran yang spesifik dengan fakta relevan. |
| `sft-v3-train-plain_language-0084` | Pertanyaan menyebut nomor pasal; summary masih berupa klausa hukum panjang dan alasan generik. | Ringkas unsur yang relevan dalam bahasa awam, tanpa menghilangkan syarat. |
| `sft-v3-train-incomplete_facts-0030` | Tidak ada fakta konkret yang dinarasikan, missing fact terlalu luas. | Tentukan keadaan yang belum diketahui dan pertanyaan fakta spesifik. |
| `sft-v3-train-insufficient_evidence-0071` | Pertanyaan sudah menyertakan definisi yang menjadi petunjuk sumber; label OOS bersyarat konteks. | Uji abstention dengan pertanyaan substantif tanpa menempel petunjuk jawaban. |
| `sft-v3-pilot-needs-01` | Konteks definisi dan fakta penyebab yang ditanyakan konsisten; target menahan kesimpulan. | Pertahankan sebagai contoh pola, bukan klaim legal review. |
| `sft-v3-pilot-plain-01` | Pertanyaan natural dan jawaban langsung didukung definisi benda berwujud/tidak berwujud. | Pertahankan sebagai contoh pola bahasa awam. |

## 4. OOS dan desain test

OOS 188: konteks 0/1/2/3/4/5 chunk berjumlah 38/0/30/40/40/40. Perbaikan keragaman terhadap V2 tetap terlihat, tetapi 40 contoh top-5 belum membuktikan relevansi distractor retrieval aktual. Pisahkan pertanyaan benar-benar di luar domain dan pertanyaan dalam domain yang bukti relevannya tidak tersedia; label target mengikuti kontrak runtime, tanpa memberikan citation pada OOS. Jangan mengganti label semata-mata untuk menyeimbangkan jumlah.

Test candidate perlu dibekukan setelah review instruksi dan semantik, sebelum eksperimen. Karena 192 ID memiliki anchor artikel benchmark lama, laporkan hasil sebagai **benchmark tambahan pada topik historis yang ditahan dari training V3**, bukan independensi penuh; cek juga kedekatan pertanyaan dengan data train dan benchmark terdahulu. Angka overlap adalah pemeriksaan artikel/ID, bukan pengukuran similarity embedding.

## 5. Gerbang revisi berikutnya (memerlukan persetujuan)

1. P0: tulis ulang **331 pertanyaan** yang tidak lengkap; cek keselarasan question, target, evidence, dan user message. Jangan mempromosikan hanya karena regex lolos.
2. P1: prioritaskan 157 non-exact penggantian kutipan, 268 needs-facts template, 151 skenario template, 106 perbandingan template, serta 117 klausa tautologis dan 102 withheld-gold. Set ini bertumpang tindih dengan P0 dan satu sama lain; gunakan ID worklist, bukan penjumlahan mentah. Tulis ulang dengan fakta/konsep spesifik, bukan mengganti frasa kosmetik. Review sumber dan jangan mengubah teks resmi.
3. P2: tinjau 107 cluster gold, variasi bahasa, 19 rujukan tambahan dan validitas heldout. Jika perlu mengganti record, pertahankan assignment split atau dokumentasikan desain baru; jangan membuka test untuk pemilihan checkpoint.
4. Audit ulang indikator dan lakukan review isi per record/sampel yang benar-benar dibaca; pertahankan baseline dengan checksum. Review legal independen, token budget 1.024, prompt/runtime validator, dan lisensi masih menjadi gerbang terpisah. Token dan runtime hanya di lingkungan Colab yang disetujui pemilik, bukan dijalankan lokal.

**Keputusan:** jangan promosikan ke `final/v3`. Angka 266/266 dari revisi sebelumnya tetap bermakna lulus pemeriksaan rujukan cross-reference, tetapi audit ini menemukan masalah pertanyaan yang tidak dicakup oleh pemeriksaan tersebut. Tidak ada Q&A yang diubah dalam tahap audit ini.
