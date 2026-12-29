# Inspeksi isi terarah P1/P2

Contoh ini diperiksa terhadap pertanyaan, target, dan gold source dari draf terkoreksi. Tidak mengukur akurasi seluruh dataset dan tidak mengganti target. ID singkat di bawah memakai prefix `sft-v3-train-` atau `sft-v3-pilot-` sesuai baris.

| Record | Observasi isi | Rekomendasi spesifik |
|---|---|---|
| train plain_language-0021 | Pertanyaan sudah menyatakan definisi waktu tindak pidana Pasal 10; target mengulang definisi, reason bahkan menyatakan perlu review. | Tanya titik waktu yang dimaksud tanpa memasukkan jawabannya; jelaskan acuan definisi yaitu waktu perbuatan, bukan putusan. |
| train plain_language-0022 | Pasal 103 ayat (5), pertanyaan memasukkan ketentuan lengkap; target kutipan, bukan bahasa awam. | Tanya apakah pidana penjara pengganti mengakhiri kewajiban tindakan; jawab terbatas pada ayat (5). |
| train conceptual_explanation-0030 | Pasal 103 ayat (2) merujuk tindakan pada ayat (1), gold hanya ayat (2); pertanyaan generik syarat/pengecualian. | Fokus pada konsekuensi tidak dilaksanakannya tindakan; tambahkan ayat (1) bila konteks tindakan diperlukan. |
| train hypothetical_scenario-0021 | Instruksi menganggap definisi waktu telah terpenuhi bukan skenario. | Ilustrasi dua tanggal berbeda (perbuatan dan pemeriksaan) untuk menanyakan acuan definisi waktu tanpa menilai kesalahan. |
| train article_comparison-0021 | Pasal 10 dan 143 ayat (1) berisi dua titik waktu berbeda; target menjejerkan kutipan. | Jelaskan perbedaan fungsi waktu perbuatan dan awal perhitungan kedaluwarsa pelaksanaan pidana. |
| train incomplete_facts-0030 | Tidak ada narasi faktual; ayat (1) Pasal 103 berisi jenis tindakan, missing-fact menanyakan perbuatan/unsur secara generik. | Gunakan ilustrasi dokumen keputusan yang belum jelas jenis tindakan yang dikenakan; jangan menanyakan fakta yang tidak diperlukan oleh ayat. |
| train insufficient_evidence-0071 | Pertanyaan menempel definisi Pasal 176 lalu meminta apakah bukti tersedia; status OOS merupakan label karena sumber sengaja ditahan. | Tanyakan definisi secara alami tanpa menempel redaksi; cek distractor dan tetap abstain jika bukti benar tidak ada. |
| pilot comparison-06 | Pasal 176/179: definisi memiliki hubungan eksplisit antara awak kapal dan nakhoda; summary menjelaskan pembeda. | Kandidat pertahankan setelah mengecek pasangan sehingga fungsi pembelajaran tidak redundan. |
| pilot comparison-08 | Pasal 64/118: dua pengelompokan norma beda lingkup dan target menyatakan perbedaan. | Kandidat pertahankan; jangan membuat klaim melebihi dua daftar. |
| pilot concept-01 | Pasal 10 target membedakan acuan waktu pelaksanaan perbuatan; question tidak memberikan jawaban. | Kandidat pertahankan relatif terhadap template berulang; cek cluster terlebih dahulu. |
| pilot plain-01 | Pasal 147 pertanyaan benda berwujud, target memberi contoh data/program. | Kandidat pertahankan jika variasi lain tidak menjawab fungsi sama. |
| pilot plain-02 | Pasal 148 pertanyaan dokumen elektronik, target dan alasan benar-benar menjawab perluasan definisi. | Kandidat pertahankan setelah review cluster. |
| pilot needs-01 | Pasal 149, skenario kerugian belum diketahui sebab; missing facts menanyakan hubungan sebab dengan tindak pidana. | Kandidat pertahankan sebagai pola fakta yang spesifik, bukan klaim legal independen. |
| pilot needs-02 | Pasal 158, akses ruang daring belum diketahui; target menahan penilaian dan menanyakan keteraksesan publik. | Kandidat pertahankan setelah review cluster. |
| pilot hypothetical-01/02 | Pasal 147/148: ada fakta spesifik objek program atau dokumen elektronik, target menjawab definisi terbatas. | Kandidat pertahankan, tidak menganggap semua hipotetis salah karena gold berulang. |

## Tujuh mirror pair (train article_comparison)

Pertanyaan masing-masing berbalik urutan dua ketentuan yang sama, tetap meminta fungsi perbandingan identik; target berbeda secara literal karena urutan kutipan. Rekomendasi: desain ulang salah satu dengan fokus substantif berbeda atau hapus hanya setelah peninjauan cakupan. Pasangan: 0058/0059, 0026/0028, 0044/0046, 0054/0065, 0062/0067, 0068/0074, 0083/0085. Bukti similarity token 0,8571-0,8947 di cluster ledger. Tidak ada penghapusan.

## 13 rujukan tambahan (empat hubungan sumber)

Pemeriksaan teks gold menunjukkan Pasal 135 eksplisit merujuk 134, Pasal 18 ayat (1) eksplisit merujuk 17 ayat (1), Pasal 96 ayat (1) eksplisit merujuk 2 ayat (2), Pasal 258 ayat (1) eksplisit merujuk 31 dan 32. Ini mendukung relevansi awal sumber tambahan, bukan pembenaran bahwa tiap target menggunakan semuanya dengan tepat. P2 empat exact lookup sebaiknya mengutip bagian yang diminta; tambahan dependensi boleh menjadi konteks namun tidak otomatis gold output. Sembilan P1 perlu merumuskan manfaat rujukan bagi penjelasan/skenario/perbandingan, bukan hanya daftar kutipan. Tidak mengubah gold atau label dalam tahap audit.
