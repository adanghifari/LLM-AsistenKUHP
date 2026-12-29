# Quality assessment pilot SFT V3

**Tanggal:** 19 Desember 2026. **Cakupan:** pilot persis SHA-256 `5d18341618aae528e51856b3cd114c99e6a41cf0e0d9991b92c3c2c3138ec229`. Pemilik menyetujui pilot. Assessment ini memakai pembacaan statis dan agregasi PowerShell, tidak menjalankan proyek, model, tokenizer, retrieval, atau validator. Tidak mengubah pilot yang disetujui.

## Hasil

**Layak sebagai proof of design, belum layak dipromosikan/training.** Tidak ada kegagalan pada pengecekan struktur yang dilakukan, tetapi masih ada kelemahan representativitas, kontrak prompt, dan batas token yang harus ditangani sebelum perluasan.

| Aspek | Temuan terukur | Keputusan |
| --- | --- | --- |
| Keragaman bentuk pertanyaan | 80/100 supported tanpa penyebutan nomor pasal, dibanding 0/965 V2; 20/20 plain-language tanpa nomor pasal | Pertahankan, perluas domain substantif |
| Cakupan hukum | 50 kelompok pasal, seluruhnya nomor 10–186, Buku Kesatu | Belum representatif untuk aplikasi KUHP seluruh snapshot |
| Keragaman konsep | Plain-language dan hypothetical berbagi 12/20 kelompok sumber; contoh plain-02 dan hypothetical-02 sama-sama menanyakan dokumen elektronik sebagai surat | Bedakan skenario dan tujuan belajar; overlap artikel bukan otomatis duplikat semantik |
| Comparison | 20 contoh menggunakan 37 kelompok pasal unik; perbandingan dominan definisi/pedoman | Tambah perbandingan norma substantif yang relevan, bukti kedua konsep wajib lengkap |
| Needs facts | 20 kelompok berbeda dari 20 pertanyaan; 14 meminta satu fakta, enam meminta dua | Lebih beragam dari V2 pada tingkat kelompok, tetapi terkonsentrasi pada definisi/keadaan administratif; perlu pola unsur tindak pidana, maksud, akibat, dan hubungan kausal |
| Out of scope | 20 pertanyaan administrasi/aturan lain; satu target JSON identik | Target penolakan standar dapat dipertahankan, tetapi variasikan pertanyaan luar cakupan, hard negative pertanyaan hukum dalam cakupan dengan bukti tidak cukup, dan kandidat mirip tapi tidak mendukung |
| Ragam konteks | 80/120 record legal mempunyai gold di posisi pertama; 40 tidak; 7 record konteks kosong | Pertahankan rotasi posisi; tingkat representativitas retrieval belum terbukti |
| Referensi pasal dalam prosa | 0 referensi nomor pasal yang tidak ada di selected evidence menurut replika statis regex `chat-v8` | Pemeriksaan parsial; bukan eksekusi validator runtime |
| Token budget | Total teks pesan rata-rata 5.746 karakter pada konteks kosong, 6.194 pada satu chunk, 7.741 pada lima chunk; maksimum keseluruhan 8.239; prompt sistem 4.871 karakter | Belum ada token aktual; jangan promosi dengan batas 1.024 sebelum tokenizer menghitung chat template |

## Risiko kontrak prompt

Aturan bersama `SYSTEM_PROMPT` mewajibkan `supported` ketika pertanyaan menyebut pasal dan konteks memuat pasalnya, sedangkan aturan berikutnya mewajibkan `needs_facts` saat penerapan kejadian konkret belum didukung fakta. Pilot needs_facts tidak menyebut nomor pasal, sehingga belum menguji konflik ini. Sebelum final, rancang pasangan kasus yang hanya berbeda pada kelengkapan fakta/maksud, termasuk penyebutan pasal, dan putuskan perbaikan instruksi melalui pemilik kontrak. Tidak ada perubahan prompt runtime di assessment ini. Target exact lookup harus tetap berupa kutipan saat diminta, bukan jawaban yang menambah informasi dari luar bukti.

## Koreksi dan verifikasi split

Pemeriksaan pembentukan sebelumnya mencoba membaca `expected_evidence_ids`, tetapi benchmark input sebenarnya menggunakan `gold_evidence_ids` dan metadata `source_article_ids`/`source_article`. Pemeriksaan ulang menggunakan field yang benar membuktikan **nol overlap kelompok pasal pada semua blok konteks pilot** dengan benchmark broad v1 (95 kelompok), exact lookup v2 (55), dan behavior v2 (10; bagian dari union benchmark). Union benchmark mencakup 150 kelompok. Tidak ada pilot yang perlu diubah karena koreksi ini.

| Inventaris kelompok sumber (metadata) | Jumlah |
| --- | ---: |
| Kelompok statute_article verified, eligible, in-force | 621 |
| Kelompok `source_article` tercatat di train/validation V1/V2 | 470 |
| Union kelompok pada tiga benchmark input | 150 |
| Kelompok aktif di luar kedua himpunan tersebut | 1 |

Dengan demikian target 200 test pada kelompok pasal yang seluruhnya belum muncul pada eksperimen lama tidak realistis. Ini penghitungan metadata, bukan bukti mengenai paparan saat pretraining LLM. Rancangan split V3 yang disarankan:

1. Pertahankan benchmark lama tanpa perubahan untuk regression checks. Jangan menggunakan prompt, target, atau kegagalan spesifik test sebagai contoh training.
2. Cadangkan kelompok dari himpunan benchmark 150 untuk test skenario/pertanyaan baru; jangan masukkan kelompok ini ke train atau validation V3, termasuk sebagai distractor. Test baru adalah independen pada pertanyaan/skenario yang dibekukan sebelum training; kelompok hukumnya sudah pernah dievaluasi, jadi tidak dapat diklaim seluruh topik belum pernah dilihat.
3. Tentukan kelompok train/validation V3 dari pool lainnya sebelum membuat perbandingan; seluruh gold dan konteks sumber dalam suatu record harus berada pada split yang benar. Hindari penggabungan kelompok secara transitive yang membuat split tidak layak.
4. Bedakan evaluasi *regression* historis, test baru, dan validation checkpoint. Gunakan base/V1/V2/V3 dengan protokol yang setara bila kelak disetujui; catat keterbatasan benchmark lama dan perbedaan konfigurasi.

## Perluasan yang direkomendasikan

Pertahankan komposisi target awal 1.600 train/200 validation/200 test sebagai anggaran, bukan kuota wajib. Tentukan cakupan Buku Kedua dari kelompok yang diizinkan sebelum menulis Q&A, tanpa menggunakan isi benchmark untuk tuning. Prioritaskan pertanyaan awam dan konseptual yang menguji unsur atau perbedaan yang nyata, kasus umum bersyarat, skenario dengan fakta yang belum lengkap, serta OOS dengan konteks menyesatkan. Untuk 250 needs_facts, target sekurang-kurangnya 125 skenario dasar dengan variasi maksud/perbuatan/akibat/status dan keterkaitan faktor. Tetapkan rubrik review per target dan verifikasi semantik, bukan sekadar format.

**Gerbang berikutnya:** pemilik meninjau temuan desain dan menyetujui perluasan kandidat; reviewer manusia/ahli hukum, review sumber/citation, pengukuran tokenizer, validasi V3 dan evaluasi independen tetap diperlukan sebelum menyatakan ready_for_training. Karena batas SSD, lakukan preflight tokenizer dan validasi runtime di environment yang disetujui (preferensi Colab); tidak dilakukan di assessment ini. Lisensi sumber juga belum diselesaikan. Tidak ada hasil skor kebenaran hukum yang diklaim.
