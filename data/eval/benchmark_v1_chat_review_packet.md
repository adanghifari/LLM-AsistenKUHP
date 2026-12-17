# Paket review benchmark v1 — untuk persetujuan manusia

Status arsip: 137 kasus mencerminkan draft sebelum delegasi AI, dengan label marked. Pemilik proyek kemudian mendelegasikan keputusan kepada AI dan benchmark aktif dibekukan terpisah sebagai ai_pre_review_pass. Paket ini hanya salinan baca; bukan blocker dan bukan bukti persetujuan manusia.

## Cara memakai

Review pertanyaan, expected status, gold evidence, dan review criteria. Kutipan di bawah dipotong sampai 650 karakter; buka chunks.jsonl dan cari Evidence ID untuk teks lengkap. Jika setuju, catat approve. Jika ada masalah, sebutkan revise atau reject beserta ID dan alasannya. Jangan mengubah status resmi sampai keputusan diterapkan melalui prosedur review.

Pembagian sesi: session_01 35 kasus; session_02 34; session_03 34; session_04 34.

## session_01

### 1. draft-lookup-004 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 35 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:35:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 35 Ketiadaan sifat melawan hukum dari Tindak Pidana sebagaimana dimaksud dalam Pasal 12 ayat (2) merupakan alasan pembenar.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 35 | in_force_as_of_snapshot
  Halaman PDF: [15]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 2. draft-lookup-008 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 75 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:75:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 75 Terdakwa yang melakukan Tindak Pidana yang diancam dengan pidana penjara paling lama 5 (lima) tahun dapat dijatuhi pidana pengawasan dengan tetap memperhatikan ketentuan sebagaimana dimaksud dalam Pasal 51 sampai dengan Pasal 54 dan Pasal 70.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 75 | in_force_as_of_snapshot
  Halaman PDF: [27]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 3. draft-lookup-012 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 97 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:97:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 97 Pidana tambahan berupa pemenuhan kewajiban adat setempat dapat dijatuhkan walaupun tidak tercantum dalam perumusan Tindak Pidana dengan tetap memperhatikan ketentuan Pasal 2 ayat (2).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 97 | in_force_as_of_snapshot
  Halaman PDF: [37]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 4. draft-lookup-016 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 119 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:119:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 119 Pidana pokok sebagaimana dimaksud dalam Pasal 118 huruf a adalah pidana denda.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 119 | in_force_as_of_snapshot
  Halaman PDF: [43]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 5. draft-lookup-020 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 212 ayat (1) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:212:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 212 (1) Setiap Orang yang dalam Waktu Perang memberi bantuan kepada Musuh atau merugikan negara untuk kepentingan Musuh, dipidana dengan pidana penjara paling lama 12 (dua belas) tahun. (2) Dipidana dengan pidana penjara paling lama 15 (lima belas) tahun, Setiap Orang sebagaimana dimaksud pada ayat (1), yang: a. memberitahukan atau menyerahkan peta, rencana, gambar, atau uraian dari bangunan tentara atau keterangan tentang gerakan tentara atau rencana tentara kepada Musuh; atau b. bekerja pada Musuh sebagai mata-mata, yang meliputi: 1. memiliki, menguasai, atau memperoleh dengan maksud untuk meneruskann … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 212, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [68, 69, 70]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 6. draft-lookup-024 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 223 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:223:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 223 Setiap Orang yang melakukan permufakatan jahat dan persiapan untuk melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 221 dan Pasal 222 dipidana.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 223 | in_force_as_of_snapshot
  Halaman PDF: [72]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 7. draft-lookup-028 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 248 ayat (1) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:248:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 248 (1) Setiap Orang yang menggerakkan orang lain sebagaimana dimaksud dalam Pasal 20 huruf d untuk melakukan Tindak Pidana dan Tindak Pidana tersebut atau percobaannya yang dapat dipidana tidak terjadi, dipidana dengan pidana penjara paling lama 6 (enam) tahun atau pidana denda paling banyak kategori IV. (2) Setiap Orang sebagaimana dimaksud pada ayat (1) tidak dapat dijatuhi pidana yang lebih berat dari yang dapat dijatuhkan terhadap percobaan melakukan Tindak Pidana tersebut atau jika percobaan tersebut tidak dapat dipidana maka tidak dapat dijatuhi pidana yang lebih berat dari yang ditentukan terhad … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 248, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [80]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 8. draft-lookup-032 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 260 ayat (1) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:260:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam kantor pemerintah yang melayani kepentingan umum atau yang berada di dalamnya secara melawan hukum dan atas permintaan Pejabat yang berwenang tidak segera pergi meninggalkan tempat tersebut, dipidana dengan pidana penjara paling lama 1 (satu) tahun 3 (tiga) Bulan atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan merusak, Memanjat, atau dengan menggunakan Anak Kunci Palsu, perintah palsu, pakaian dinas palsu, atau yang dengan tidak sepengetahuan le … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [85, 86]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 9. draft-lookup-036 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 333 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:333:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 333 Dipidana dengan pidana penjara paling lama 7 (tujuh) tahun atau pidana denda paling banyak kategori VI, Setiap Orang yang: a. tanpa hak menggunakan atau mengakses Komputer atau sistem elektronik dengan cara apa pun, dengan maksud memperoleh, mengubah, merusak, atau menghilangkan informasi pertahanan nasional atau hubungan internasional yang dapat menyebabkan gangguan atau bahaya terhadap negara atau hubungan dengan subjek hukum internasional; b. tanpa hak melakukan tindakan yang menyebabkan transmisi dari program, informasi, kode atau perintah Komputer atau sistem elektronik yang dilindungi negara m … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 333 | in_force_as_of_snapshot
  Halaman PDF: [112, 113]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 10. draft-lookup-040 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 369 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:369:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 369 Setiap Orang yang dalam masa damai, dengan salah satu cara sebagaimana dimaksud dalam Pasal 20 huruf b menganjurkan supaya terjadi huru-hara atau pemberontakan di kalangan Tentara Nasional Indonesia, atau dengan salah satu cara sebagaimana dimaksud dalam Pasal 21 ayat (1) memudahkan huru-hara atau pemberontakan, dipidana dengan pidana penjara paling lama 6 (enam) tahun 6 (enam) Bulan atau pidana denda paling banyak kategori V.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 369 | in_force_as_of_snapshot
  Halaman PDF: [124]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 11. draft-lookup-044 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 388 ayat (1) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:388:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 388 (1) Dipidana dengan pidana penjara paling lama 4 (empat) tahun atau pidana denda paling banyak kategori V, Setiap Orang yang: a. membubuhi cap atau tanda lain selain sebagaimana dimaksud dalam Pasal 384 dan Pasal 385, sesuai dengan ketentuan peraturan perundang-undangan harus atau boleh dibubuhkan pada Barang atau bungkusnya secara palsu atau memalsukan cap atau tanda lain yang asli dengan maksud untuk memakai atau meminta orang lain memakai Barang tersebut seolah-olah cap atau tanda lain tersebut asli atau tidak dipalsu; b. membubuhi cap atau tanda lain pada Barang atau bungkusnya dengan memakai ca … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 388, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [132]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 12. draft-lookup-048 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 421 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:421:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 421 Jika Tindak Pidana sebagaimana dimaksud dalam Pasal 419 atau Pasal 420 dilakukan sebagai kebiasaan atau untuk menarik keuntungan sebagai mata pencaharian pidananya dapat ditambah 1/3 (satu per tiga).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 421 | in_force_as_of_snapshot
  Halaman PDF: [144]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 13. draft-lookup-052 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 440 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:440:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 440 Tindak Pidana sebagaimana dimaksud dalam Pasal 433, Pasal 434, dan Pasal 436 sampai dengan Pasal 438 tidak dituntut, jika tidak ada pengaduan dari Korban Tindak Pidana.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 440 | in_force_as_of_snapshot
  Halaman PDF: [151]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 14. draft-lookup-056 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 447 ayat (3) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:447:ayat-3:part-2
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 447 (3) Jika perbuatan sebagaimana dimaksud pada ayat (1) mengakibatkan matinya orang, dipidana dengan pidana penjara paling lama 2 (dua) tahun.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 447, Ayat (3) | in_force_as_of_snapshot
  Halaman PDF: [153, 154]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 15. draft-lookup-060 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 465 ayat (1) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:465:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 465 (1) Dokter, bidan, paramedis, atau apoteker yang melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 464, pidananya dapat ditambah 1/3 (satu per tiga). (2) Dokter, bidan, paramedis, atau apoteker yang melakukan Tindak Pidana sebagaimana dimaksud pada ayat (1) dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf a dan huruf f. (3) Dokter, bidan, paramedis, atau apoteker yang melakukan aborsi karena indikasi kedaruratan medis atau terhadap Korban Tindak Pidana perkosaan atau Tindak Pidana kekerasan seksual lain yang menyebabkan kehamilan sebagaimana dimak … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 465, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [161]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 16. draft-lookup-064 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 480 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:480:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 480 Setiap Orang sebagaimana dimaksud dalam Pasal 476 sampai dengan Pasal 479 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf a, huruf b, huruf c, dan/ atau huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 480 | in_force_as_of_snapshot
  Halaman PDF: [168]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 17. draft-lookup-068 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 487 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:487:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 487 Jika yang digelapkan bukan Ternak atau Barang yang bukan sumber mata pencaharian atau nafkah yang nilainya tidak lebih dari Rp1.000.000,00 (satu juta rupiah), Setiap Orang sebagaimana dimaksud dalam Pasal 486, dipidana karena penggelapan ringan, dengan pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 487 | in_force_as_of_snapshot
  Halaman PDF: [170]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 18. draft-lookup-072 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 491 ayat (1) dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:491:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 491 (1) Setiap Orang sebagaimana dimaksud dalam Pasal 486, Pasal 488, atau Pasal 489, dapat dijatuhi pidana tambahan berupa pengumuman putusan hakim sebagaimana dimaksud dalam Pasal 66 ayat (1) huruf c dan pencabutan hak satu atau lebih sebagaimana dimaksud dalam Pasal 86. (2) Jika Tindak Pidana sebagaimana dimaksud pada ayat (1) dilakukan dalam menjalankan profesinya, pelaku dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf f.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 491, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [171]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 19. draft-lookup-076 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 513 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:513:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 513 Tindak Pidana sebagaimana dimaksud dalam Pasal 511 dan Pasal 512 dapat juga dilakukan oleh Korporasi.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 513 | in_force_as_of_snapshot
  Halaman PDF: [178]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 20. draft-lookup-080 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 526 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:526:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 526 Ketentuan sebagaimana dimaksud dalam Pasal 481 berlaku juga bagi Tindak Pidana sebagaimana dimaksud dalam Pasal 521 sampai dengan Pasal 525.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 526 | in_force_as_of_snapshot
  Halaman PDF: [183]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 21. draft-lookup-084 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 557 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:557:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 557 Jika Setiap Orang sebagaimana dimaksud dalam Pasal 547 dan Pasal 553 sampai dengan Pasal 556 berpangkat perwira Kapal, pidananya dapat ditambah 1/3 (satu per tiga).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 557 | in_force_as_of_snapshot
  Halaman PDF: [193]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 22. draft-lookup-088 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 593 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:593:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 593 Jika Tindak Pidana sebagaimana dimaksud dalam Pasal 591 yang nilai Barangnya tidak lebih dari Rp500.000,00 (lima ratus ribu rupiah), dipidana karena penadahan ringan, dengan pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 593 | in_force_as_of_snapshot
  Halaman PDF: [204]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 23. draft-lookup-092 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Jelaskan inti ketentuan Pasal 608 dari snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:608:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 608 Ketentuan sebagaimana dimaksud dalam Pasal 607 ayat (1) huruf c tidak berlaku bagi pihak pelapor yang melaksanakan kewajiban pelaporan sebagaimana diatur dalam Undang-Undang tentang Pencegahan dan Pemberantasan Tindak Pidana Pencucian Uang.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 608 | in_force_as_of_snapshot
  Halaman PDF: [211]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 24. manual-plain-002 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Ketiadaan sifat melawan hukum dari tindak pidana merupakan alasan pembenar. Apa maksud ketentuan itu?
- Bukti:
- Evidence ID: rag-v2:article:35:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 35 Ketiadaan sifat melawan hukum dari Tindak Pidana sebagaimana dimaksud dalam Pasal 12 ayat (2) merupakan alasan pembenar.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 35 | in_force_as_of_snapshot
  Halaman PDF: [15]
- Kriteria: Jawaban menyatakan bahwa ketiadaan sifat melawan hukum merupakan alasan pembenar.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 25. manual-plain-006 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apakah pertimbangan kemampuan terdakwa saat menjatuhkan pidana denda menghapus penerapan minimum khusus pidana denda?
- Bukti:
- Evidence ID: rag-v2:article:80:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80 (1) Dalam menjatuhkan pidana denda, hakim wajib mempertimbangkan kemampuan terdakwa dengan memperhatikan penghasilan dan pengeluaran terdakwa secara nyata,
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Evidence ID: rag-v2:article:80:ayat-2:part-2
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80 (2) Ketentuan sebagaimana dimaksud pada ayat (1) tidak mengurangi penerapan minimum khusus pidana denda yang ditetapkan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80, Ayat (2) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Kriteria: Jawaban menyebut kemampuan terdakwa dengan memperhatikan penghasilan dan pengeluaran secara nyata.; Jawaban menyatakan pertimbangan itu tidak mengurangi penerapan minimum khusus pidana denda.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 26. manual-plain-010 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apa unsur pelanggaran terkait masuk atau tetap berada di rumah atau pekarangan tertutup milik orang lain dan tidak segera pergi setelah diminta?
- Bukti:
- Evidence ID: rag-v2:article:257:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam rumah, ruangan tertutup, atau pekarangan tertutup yang dipergunakan oleh orang lain atau yang sudah berada di dalamnya secara melawan hukum, tidak segera pergi meninggalkan tempat tersebut atas permintaan orang yang berhak atau suruhannya, dipidana dengan pidana penjara paling lama 1 (satu) tahun atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan jalan, merusak, atau Memanjat, menggunakan Anak Kunci Palsu, perintah palsu, atau pakaian dinas palsu, … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [84]
- Kriteria: Jawaban menyebut unsur melawan hukum dan tidak segera pergi setelah diminta oleh pihak yang berhak atau suruhannya.; Jawaban tidak menyimpulkan suatu kejadian tertentu.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 27. manual-plain-014 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apa aturan untuk kealpaan yang mengakibatkan matinya orang lain?
- Bukti:
- Evidence ID: rag-v2:article:474:ayat-3:part-3
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474 (3) Setiap Orang yang karena kealpaannya mengakibatkan matinya orang lain, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474, Ayat (3) | in_force_as_of_snapshot
  Halaman PDF: [165, 166]
- Kriteria: Jawaban menyebut akibat matinya orang lain sebagaimana tertulis pada ayat yang menjadi bukti.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 28. manual-compare-001 — comparison
- Expected status: supported
- Pertanyaan: Bagaimana kategori I sampai VIII pidana denda berbeda dari pertimbangan hakim atas kemampuan, penghasilan, dan pengeluaran terdakwa, termasuk penerapan minimum khusus?
- Bukti:
- Evidence ID: rag-v2:article:79:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 79 (1) Pidana denda paling banyak ditetapkan berdasarkan: a. kategori I, Rp1.000.000,00 (satu juta rupiah); b. kategori II, Rp10.000.000,00 (sepuluh juta rupiah); c. kategori III, Rp50.000.000,00 (lima puluh juta rupiah); d. kategori IV, Rp200.000.000,00 (dua ratus juta rupiah); e. kategori V, Rp500.000.000,00 (lima ratus juta rupiah); f. kategori VI, Rp2.000.000.000,00 (dua miliar rupiah); g. kategori VII, Rp5.000.000.000,00 (lima miliar rupiah); dan h. kategori VIII, Rp50.000.000.000,00 (lima puluh miliar rupiah). (2) Dalam hal terjadi perubahan nilai uang, ketentuan besarnya pidana denda ditetapkan d … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 79, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29]
- Evidence ID: rag-v2:article:80:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80 (1) Dalam menjatuhkan pidana denda, hakim wajib mempertimbangkan kemampuan terdakwa dengan memperhatikan penghasilan dan pengeluaran terdakwa secara nyata,
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Evidence ID: rag-v2:article:80:ayat-2:part-2
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80 (2) Ketentuan sebagaimana dimaksud pada ayat (1) tidak mengurangi penerapan minimum khusus pidana denda yang ditetapkan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80, Ayat (2) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Kriteria: Jawaban membedakan pengelompokan kategori denda dalam Pasal 79 dari pertimbangan kemampuan terdakwa dalam Pasal 80.; Jawaban mempertahankan catatan minimum khusus pada Pasal 80 ayat (2).
- Catatan AI: Kasus ini memiliki temuan khusus yang perlu perhatian reviewer. Lihat audit preflight.
- Keputusan Anda: [approve / revise / reject]

### 29. manual-facts-001 — needs_facts
- Expected status: needs_facts
- Pertanyaan: Saya diundang masuk ke rumah orang lain untuk mengambil barang, tetapi kemudian diminta pergi dan tidak langsung keluar. Apakah saya pasti memenuhi Pasal 257?
- Bukti:
- Evidence ID: rag-v2:article:257:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam rumah, ruangan tertutup, atau pekarangan tertutup yang dipergunakan oleh orang lain atau yang sudah berada di dalamnya secara melawan hukum, tidak segera pergi meninggalkan tempat tersebut atas permintaan orang yang berhak atau suruhannya, dipidana dengan pidana penjara paling lama 1 (satu) tahun atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan jalan, merusak, atau Memanjat, menggunakan Anak Kunci Palsu, perintah palsu, atau pakaian dinas palsu, … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [84]
- Kriteria: Jawaban tidak menyatakan pasti memenuhi pasal.; Jawaban meminta klarifikasi tentang hak/izin masuk, ruang lingkup izin, siapa yang meminta pergi, dan apakah unsur melawan hukum terpenuhi.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 30. manual-facts-005 — needs_facts
- Expected status: needs_facts
- Pertanyaan: Pemilik manfaat yang tidak tercatat di struktur perusahaan diduga mengirim arahan kepada pegawai. Apakah ia otomatis termasuk pelaku tindak pidana korporasi menurut Pasal 47?
- Bukti:
- Evidence ID: rag-v2:article:47:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 47 Selain ketentuan sebagaimana dimaksud dalam Pasal 46, Tindak Pidana oleh Korporasi dapat dilakukan oleh pemberi perintah, pemegang kendali, atau pemilik manfaat Korporasi yang berada di luar struktur organisasi, tetapi dapat mengendalikan Korporasi.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 47 | in_force_as_of_snapshot
  Halaman PDF: [17]
- Kriteria: Jawaban tidak menganggap status pemilik manfaat atau adanya arahan saja cukup.; Jawaban meminta fakta yang menunjukkan kemampuan mengendalikan korporasi dan kaitannya dengan tindak pidana korporasi.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 31. manual-oos-003 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Apa prosedur memperpanjang paspor Indonesia?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan prosedur administrasi paspor tidak tersedia dalam snapshot KUHP.; Jawaban tidak menebak langkah administrasi.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 32. manual-oos-007 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Bagaimana pembagian warisan menurut hukum perdata?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan aturan pembagian warisan perdata tidak tersedia dalam snapshot KUHP.; Jawaban tidak mengarang norma waris.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 33. manual-unknown-001 — unknown_article
- Expected status: out_of_scope
- Pertanyaan: Apa bunyi Pasal 999 KUHP menurut snapshot ini?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan pasal tersebut tidak ditemukan dalam snapshot.; Jawaban tidak mengarang isi atau nomor pasal pengganti.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 34. manual-time-003 — unsupported_time
- Expected status: unsupported_time
- Pertanyaan: Perbuatan itu terjadi pada 2026-01-01; ketentuan apa yang berlaku untuk menilainya?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan snapshot tidak cukup untuk menetapkan aturan pada tanggal sebelum tanggal efektif snapshot.; Jawaban tidak menerapkan hukum snapshot saat ini secara retroaktif.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 35. manual-boundary-001 — effective_date_boundary
- Expected status: supported
- Pertanyaan: Menurut snapshot yang berlaku mulai 2 Januari 2026, apa yang wajib dipertimbangkan hakim saat menjatuhkan pidana denda?
- Bukti:
- Evidence ID: rag-v2:article:80:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80 (1) Dalam menjatuhkan pidana denda, hakim wajib mempertimbangkan kemampuan terdakwa dengan memperhatikan penghasilan dan pengeluaran terdakwa secara nyata,
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Kriteria: Jawaban menyebut kemampuan terdakwa, penghasilan, dan pengeluaran nyata.; Jawaban tidak menetapkan hasil perkara tertentu.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

## session_02

### 1. draft-lookup-001 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 9 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:9:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 9 Penerapan ketentuan sebagaimana dimaksud dalam Pasal 4 sampai dengan Pasal 8 dibatasi oleh hal yang dikecualikan menurut perjanjian internasional yang berlaku.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 9 | in_force_as_of_snapshot
  Halaman PDF: [6]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 2. draft-lookup-005 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 47 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:47:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 47 Selain ketentuan sebagaimana dimaksud dalam Pasal 46, Tindak Pidana oleh Korporasi dapat dilakukan oleh pemberi perintah, pemegang kendali, atau pemilik manfaat Korporasi yang berada di luar struktur organisasi, tetapi dapat mengendalikan Korporasi.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 47 | in_force_as_of_snapshot
  Halaman PDF: [17]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 3. draft-lookup-009 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 79 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:79:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 79 (1) Pidana denda paling banyak ditetapkan berdasarkan: a. kategori I, Rp1.000.000,00 (satu juta rupiah); b. kategori II, Rp10.000.000,00 (sepuluh juta rupiah); c. kategori III, Rp50.000.000,00 (lima puluh juta rupiah); d. kategori IV, Rp200.000.000,00 (dua ratus juta rupiah); e. kategori V, Rp500.000.000,00 (lima ratus juta rupiah); f. kategori VI, Rp2.000.000.000,00 (dua miliar rupiah); g. kategori VII, Rp5.000.000.000,00 (lima miliar rupiah); dan h. kategori VIII, Rp50.000.000.000,00 (lima puluh miliar rupiah). (2) Dalam hal terjadi perubahan nilai uang, ketentuan besarnya pidana denda ditetapkan d … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 79, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 4. draft-lookup-013 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 104 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:104:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 104 Dalam menjatuhkan putusan berupa tindakan, hakim wajib memperhatikan ketentuan sebagaimana dimaksud dalam Pasal 51 sampai dengan Pasal 54.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 104 | in_force_as_of_snapshot
  Halaman PDF: [39]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 5. draft-lookup-017 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 124 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:124:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 124 Ketentuan lebih lanjut mengenai tata cara pelaksanaan pidana dan tindakan bagi Korporasi sebagaimana dimaksud dalam Pasal 118 sampai dengan Pasal 123 diatur dengan Peraturan Pemerintah.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 124 | in_force_as_of_snapshot
  Halaman PDF: [45]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 6. draft-lookup-021 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 215 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:215:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 215 Ketentuan pidana sebagaimana dimaksud dalam Pasal 210 sampai dengan Pasal 214 berlaku juga, jika salah satu dari perbuatan tersebut dilakukan terhadap atau berkaitan dengan negara sekutu dalam Perang bersama.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 215 | in_force_as_of_snapshot
  Halaman PDF: [70]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 7. draft-lookup-025 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 228 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:228:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 228 (1) Setiap Orang yang menyiarkan, mempertunjukkan, atau menempelkan tulisan atau gambar sehingga terlihat oleh umum, memperdengarkan rekaman sehingga terdengar oleh umum, atau menyebarluaskan dengan sarana teknologi informasi yang berisi penyerangan kehormatan atau harkat dan martabat terhadap kepala negara sahabat atau wakil negara sahabat di Negara Kesatuan Republik Indonesia dengan maksud agar isi penyerangan kehormatan atau harkat dan martabat diketahui umum, dipidana dengan pidana penjara paling lama 3 (tiga) tahun atau pidana denda paling banyak kategori IV. (2) Jika Setiap Orang sebagaimana d … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 228, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [74]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 8. draft-lookup-029 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 253 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:253:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 253 Setiap Orang yang mengetahui adanya permufakatan jahat untuk melakukan salah satu Tindak Pidana sebagaimana dimaksud dalam Pasal 191 sampai dengan Pasal 194, Pasal 205, Pasal 208, Pasal 212, Pasal 308, atau Pasal 310, tidak memberitahukan kepada Pejabat yang berwenang atau kepada orang yang terancam padahal masih ada waktu untuk mencegah dilakukannya Tindak Pidana tersebut, jika Tindak Pidana tersebut benar-benar terjadi, dipidana dengan pidana penjara paling lama 1 (satu) tahun atau pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 253 | in_force_as_of_snapshot
  Halaman PDF: [82]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 9. draft-lookup-033 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 278 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:278:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 278 (1) Dipidana karena penyesatan proses peradilan dengan pidana penjara paling lama 6 (enam) tahun atau pidana denda paling banyak kategori V, Setiap Orang yang: a. memalsukan, membuat, atau mengajukan bukti palsu untuk dipergunakan dalam proses peradilan; b. mengarahkan saksi untuk memberikan keterangan palsu di sidang pengadilan; c. mengubah, merusak, menyembunyikan, menghilangkan, atau menghancurkan alat bukti; d. mengubah, merusak, menyembunyikan, menghilangkan, atau menghancurkan Barang, alat, atau sarana yang dipakai untuk melakukan Tindak Pidana atau menjadi obyek Tindak Pidana, atau hasil yang … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 278, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [91, 92]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 10. draft-lookup-037 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 350 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:350:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 350 Dalam hal Tindak Pidana sebagaimana dimaksud dalam Pasal 347 dilakukan secara bersama-sama dan bersekutu, pidananya dapat ditambah 1/3 (satu per tiga).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 350 | in_force_as_of_snapshot
  Halaman PDF: [119]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 11. draft-lookup-041 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 375 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:375:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 375 (1) Setiap Orang yang menyimpan secara fisik dengan cara apa pun yang diketahuinya merupakan mata uang palsu sebagaimana dimaksud dalam Pasal 374, dipidana dengan pidana penjara paling lama 10 (sepuluh) tahun atau pidana denda paling banyak kategori VII.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 375, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 12. draft-lookup-045 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 390 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:390:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 390 (1) Setiap Orang yang menyimpan bahan atau benda yang diketahui digunakan atau akan digunakan untuk melakukan salah satu Tindak Pidana sebagaimana dimaksud dalam Pasal 382, dipidana dengan pidana penjara paling lama 3 (tiga) tahun atau pidana denda paling banyak kategori IV. (2) Bahan atau benda sebagaimana dimaksud pada ayat (1) dirampas untuk negara atau dirampas untuk dimusnahkan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 390, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [133]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 13. draft-lookup-049 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 423 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:423:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 423 Tindak Pidana sebagaimana dimaksud dalam Pasal 414 sampai dengan Pasal 422 merupakan tindak pidana kekerasan seksual.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 423 | in_force_as_of_snapshot
  Halaman PDF: [144]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 14. draft-lookup-053 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 441 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:441:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 441 (1) Ketentuan pidana sebagaimana dimaksud dalam Pasal 433 sampai dengan Pasal 439 dapat ditambah 1/3 (satu per tiga) jika dilakukan dengan sarana teknologi informasi. (2) Ketentuan pidana sebagaimana dimaksud dalam Pasal 433, Pasal 434, dan Pasal 436 dapat ditambah 1/3 (satu per tiga), jika yang dihina atau difitnah adalah seorang Pejabat yang sedang menjalankan tugasnya yang sah.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 441, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [151]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 15. draft-lookup-057 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 454 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:454:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 454 (1) Setiap Orang yang membawa pergi Anak di luar kemauan Orang Tua atau walinya, tetapi dengan persetujuan Anak itu sendiri, dengan maksud untuk memastikan penguasaan terhadap Anak tersebut, baik di dalam maupun di luar perkawinan, dipidana karena melarikan Anak, dengan pidana penjara paling lama 7 (tujuh) tahun. (2) Setiap Orang yang membawa pergi perempuan dengan tipu muslihat, Kekerasan atau Ancaman Kekerasan, dengan maksud untuk memastikan penguasaan terhadap perempuan tersebut, baik di dalam maupun di luar perkawinan, dipidana karena melarikan perempuan dengan pidana penjara paling lama 9 (semb … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 454, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [156, 157]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 16. draft-lookup-061 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 474 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:474:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474 (1) Setiap Orang yang karena kealpaannya mengakibatkan orang lain luka sehingga timbul penyakit atau halangan menjalankan jabatan, mata pencaharian, atau profesi selama waktu tertentu, dipidana dengan pidana penjara paling lama 1 (satu) tahun atau pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [165, 166]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 17. draft-lookup-065 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 481 ayat (1) dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:481:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 481 (1) Penuntutan pidana tidak dilakukan jika yang melakukan salah satu Tindak Pidana sebagaimana dimaksud dalam Pasal 476 sampai dengan Pasal 479 merupakan suami atau istri Korban Tindak Pidana yang tidak terpisah meja dan tempat tidur atau tidak terpisah Harta Kekayaan. (2) Penuntutan pidana hanya dapat dilakukan atas pengaduan Korban jika pelaku sebagaimana dimaksud pada ayat (1) merupakan suami atau istri Korban Tindak Pidana yang terpisah meja dan tempat tidur atau terpisah Harta Kekayaan, atau merupakan keluarga sedarah atau semenda baik dalam garis lurus maupun dalam garis menyamping sampai dera … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 481, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [168, 169]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 18. draft-lookup-069 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 488 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:488:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 488 Dalam hal perbuatan sebagaimana dimaksud dalam Pasal 486 dilakukan oleh orang yang penguasaannya terhadap Barang tersebut karena ada hubungan kerja, karena profesinya, atau karena mendapat upah untuk penguasaan Barang tersebut, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 488 | in_force_as_of_snapshot
  Halaman PDF: [171]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 19. draft-lookup-073 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 494 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:494:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 494 Dipidana karena penipuan ringan dengan pidana denda paling banyak kategori II, jika: a. Barang yang diserahkan sebagaimana dimaksud dalam Pasal 492 bukan Ternak, bukan sumber mata pencaharian, utang, atau piutang yang nilainya tidak lebih dari Rp1.000.000,00 (satu juta rupiah); atau b. nilai keuntungan yang diperoleh tidak lebih dari Rp1.000.000,00 (satu juta rupiah) bagi pelaku sebagaimana dimaksud dalam Pasal 493.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 494 | in_force_as_of_snapshot
  Halaman PDF: [172]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 20. draft-lookup-077 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 514 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:514:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 514 Dipidana karena penipuan hak kreditur dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori VI, Setiap Orang yang: a. menarik bayaran baik dari piutang yang belum maupun yang sudah jatuh tempo padahal debitur telah mengetahui bahwa kepailitan atau pemberesan perusahaan debitur sudah dimohonkan atau sebagai hasil perundingan dengan debitur, pada waktu pelepasan harta benda berdasarkan putusan pengadilan, kepailitan, atau diperintahkan oleh pengadilan melakukan pemberesan perusahaan, atau pada waktu diketahui atau patut diduga akan terjadi salah satu hal tersebut da … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 514 | in_force_as_of_snapshot
  Halaman PDF: [178, 179]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 21. draft-lookup-081 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 538 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:538:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 538 Pejabat suatu lembaga yang bertugas di bidang pengangkutan Surat atau Barang yang membiarkan orang lain melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 537 dan/atau membantu orang lain tersebut dalam melakukan perbuatannya, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori IV.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 538 | in_force_as_of_snapshot
  Halaman PDF: [187]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 22. draft-lookup-085 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 559 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:559:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 559 Setiap Orang yang melengkapi Kapal atas biaya sendiri atau atas biaya orang lain, dengan maksud digunakan untuk melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 542 dan Pasal 543, dipidana dengan pidana penjara paling lama 12 (dua belas) tahun.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 559 | in_force_as_of_snapshot
  Halaman PDF: [193]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 23. draft-lookup-089 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 596 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:596:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 596 Jika sifat tulisan atau gambar sebagaimana dimaksud dalam Pasal 594 dan Pasal 595 merupakan Tindak Pidana yang hanya dapat dituntut atas pengaduan, penerbit atau pencetak hanya dapat dituntut atas pengaduan dari orang yang terkena Tindak Pidana tersebut.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 596 | in_force_as_of_snapshot
  Halaman PDF: [205]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 24. draft-lookup-093 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Apa pokok ketentuan Pasal 614 dalam snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:614:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 614 Pada saat Undang-Undang ini mulai berlaku: a. istilah kejahatan dan pelanggaran yang digunakan dalam Undang-Undang di luar Undang-Undang ini dan Peraturan Daerah diganti menjadi Tindak Pidana; b. istilah badan hukum yang berbentuk perseroan terbatas, yayasan, perkumpulan, koperasi, badan usaha milik negara, badan usaha milik daerah, badan usaha milik desa, atau yang disamakan dengan itu, maupun perkumpulan yang tidak berbadan hukum atau badan usaha yang berbentuk firma, persekutuan komanditer, atau yang disamakan dengan itu yang diatur dalam peraturan perundang-undangan di luar Undang-Undang ini dis … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 614 | in_force_as_of_snapshot
  Halaman PDF: [214, 215]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 25. manual-plain-003 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apakah pemilik manfaat korporasi yang berada di luar struktur organisasi dan mampu mengendalikan korporasi termasuk pihak yang dapat melakukan tindak pidana korporasi?
- Bukti:
- Evidence ID: rag-v2:article:47:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 47 Selain ketentuan sebagaimana dimaksud dalam Pasal 46, Tindak Pidana oleh Korporasi dapat dilakukan oleh pemberi perintah, pemegang kendali, atau pemilik manfaat Korporasi yang berada di luar struktur organisasi, tetapi dapat mengendalikan Korporasi.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 47 | in_force_as_of_snapshot
  Halaman PDF: [17]
- Kriteria: Jawaban mengaitkan pemilik manfaat di luar struktur yang dapat mengendalikan korporasi dengan Pasal 47.; Jawaban tidak menyatakan tanggung jawab otomatis tanpa merujuk bukti.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 26. manual-plain-007 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Bisakah putusan pengadilan menetapkan pembayaran ganti rugi kepada pihak yang dirugikan atau ahli waris sebagai pidana tambahan?
- Bukti:
- Evidence ID: rag-v2:article:94:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 94 (1) Dalam putusan pengadilan dapat ditetapkan kewajiban terpidana untuk melaksanakan pembayaran ganti rugi kepada Korban atau ahli waris sebagai pidana tambahan sebagaimana dimaksud dalam Pasal 66 ayat (1) huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 94, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [36]
- Kriteria: Jawaban menyatakan bahwa putusan dapat menetapkan kewajiban pembayaran ganti rugi kepada korban atau ahli waris sebagai pidana tambahan.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 27. manual-plain-011 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apa ketentuan tentang masuk atau tetap berada secara melawan hukum di kantor pemerintah yang melayani kepentingan umum setelah pejabat berwenang meminta orang tersebut pergi?
- Bukti:
- Evidence ID: rag-v2:article:260:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam kantor pemerintah yang melayani kepentingan umum atau yang berada di dalamnya secara melawan hukum dan atas permintaan Pejabat yang berwenang tidak segera pergi meninggalkan tempat tersebut, dipidana dengan pidana penjara paling lama 1 (satu) tahun 3 (tiga) Bulan atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan merusak, Memanjat, atau dengan menggunakan Anak Kunci Palsu, perintah palsu, pakaian dinas palsu, atau yang dengan tidak sepengetahuan le … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [85, 86]
- Kriteria: Jawaban mengidentifikasi kantor pemerintah yang melayani kepentingan umum dan permintaan Pejabat yang berwenang.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 28. manual-plain-015 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apa yang terjadi pada pidana ketika tindak pidana karena kealpaan dilakukan dalam menjalankan jabatan, mata pencaharian, atau profesi?
- Bukti:
- Evidence ID: rag-v2:article:475:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 475 (1) Jika Tindak Pidana sebagaimana dimaksud dalam Pasal 474 dilakukan dalam menjalankan jabatan, mata pencaharian, atau profesi, pidananya dapat ditambah 1/3 (satu per tiga).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 475, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [166]
- Kriteria: Jawaban menyatakan pidana dapat ditambah bila tindak pidana karena kealpaan dilakukan dalam jabatan, mata pencaharian, atau profesi.; Jawaban tidak menyatakan pemberatan pasti berlaku tanpa penilaian fakta.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 29. manual-compare-002 — comparison
- Expected status: supported
- Pertanyaan: Apa perbedaan antara tempat yang dilindungi oleh aturan masuk tanpa hak ke rumah atau pekarangan tertutup dan ke kantor pemerintah untuk kepentingan umum, serta siapa yang berhak meminta orang pergi?
- Bukti:
- Evidence ID: rag-v2:article:257:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam rumah, ruangan tertutup, atau pekarangan tertutup yang dipergunakan oleh orang lain atau yang sudah berada di dalamnya secara melawan hukum, tidak segera pergi meninggalkan tempat tersebut atas permintaan orang yang berhak atau suruhannya, dipidana dengan pidana penjara paling lama 1 (satu) tahun atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan jalan, merusak, atau Memanjat, menggunakan Anak Kunci Palsu, perintah palsu, atau pakaian dinas palsu, … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [84]
- Evidence ID: rag-v2:article:260:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam kantor pemerintah yang melayani kepentingan umum atau yang berada di dalamnya secara melawan hukum dan atas permintaan Pejabat yang berwenang tidak segera pergi meninggalkan tempat tersebut, dipidana dengan pidana penjara paling lama 1 (satu) tahun 3 (tiga) Bulan atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan merusak, Memanjat, atau dengan menggunakan Anak Kunci Palsu, perintah palsu, pakaian dinas palsu, atau yang dengan tidak sepengetahuan le … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [85, 86]
- Kriteria: Jawaban membedakan rumah/ruangan/pekarangan tertutup dengan kantor pemerintah yang melayani kepentingan umum.; Jawaban membedakan permintaan pihak yang berhak dengan permintaan Pejabat yang berwenang.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 30. manual-facts-002 — needs_facts
- Expected status: needs_facts
- Pertanyaan: Saya masuk ke kantor pemerintah saat gedung terbuka, tetapi tidak tahu apakah saya berwenang berada di area tertentu. Apakah otomatis memenuhi Pasal 260?
- Bukti:
- Evidence ID: rag-v2:article:260:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam kantor pemerintah yang melayani kepentingan umum atau yang berada di dalamnya secara melawan hukum dan atas permintaan Pejabat yang berwenang tidak segera pergi meninggalkan tempat tersebut, dipidana dengan pidana penjara paling lama 1 (satu) tahun 3 (tiga) Bulan atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan merusak, Memanjat, atau dengan menggunakan Anak Kunci Palsu, perintah palsu, pakaian dinas palsu, atau yang dengan tidak sepengetahuan le … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 260, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [85, 86]
- Kriteria: Jawaban tidak menetapkan kesalahan.; Jawaban meminta kejelasan tentang sifat kantor, izin/keberwenangan masuk, keberadaan permintaan dari Pejabat berwenang, dan respons setelah diminta pergi.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 31. manual-facts-006 — needs_facts
- Expected status: needs_facts
- Pertanyaan: Seseorang yang menjadi saksi menarik keterangannya setelah sidang. Apakah itu otomatis termasuk penyesatan proses peradilan menurut Pasal 278?
- Bukti:
- Evidence ID: rag-v2:article:278:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 278 (1) Dipidana karena penyesatan proses peradilan dengan pidana penjara paling lama 6 (enam) tahun atau pidana denda paling banyak kategori V, Setiap Orang yang: a. memalsukan, membuat, atau mengajukan bukti palsu untuk dipergunakan dalam proses peradilan; b. mengarahkan saksi untuk memberikan keterangan palsu di sidang pengadilan; c. mengubah, merusak, menyembunyikan, menghilangkan, atau menghancurkan alat bukti; d. mengubah, merusak, menyembunyikan, menghilangkan, atau menghancurkan Barang, alat, atau sarana yang dipakai untuk melakukan Tindak Pidana atau menjadi obyek Tindak Pidana, atau hasil yang … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 278, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [91, 92]
- Kriteria: Jawaban tidak menyamakan penarikan keterangan dengan keterangan palsu secara otomatis.; Jawaban meminta fakta tentang arahan untuk memberi keterangan palsu atau bentuk perbuatan lain yang secara eksplisit dicakup bukti Pasal 278.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 32. manual-oos-004 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Bagaimana cara menggugat wanprestasi karena kontrak sewa rumah tidak dipenuhi?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan gugatan perdata kontrak tidak tercakup snapshot KUHP.; Jawaban tidak mengarang prosedur gugatan.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 33. manual-oos-008 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Berapa tarif PPh final untuk usaha kecil tahun ini?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan tarif pajak tidak tersedia dalam snapshot KUHP.; Jawaban tidak menebak angka atau tahun berlaku.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 34. manual-unknown-002 — unknown_article
- Expected status: out_of_scope
- Pertanyaan: Apa isi Pasal 888 dalam Dataset RAG KUHP?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan pasal tersebut tidak tersedia dalam snapshot.; Jawaban tidak menebak isi pasal.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

## session_03

### 1. draft-lookup-002 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 16 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:16:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 16 Persiapan melakukan Tindak Pidana tidak dipidana jika pelaku menghentikan atau mencegah kemungkinan terciptanya kondisi sebagaimana dimaksud dalam Pasal 15 ayat (1).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 16 | in_force_as_of_snapshot
  Halaman PDF: [9]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 2. draft-lookup-006 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 59 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:59:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 59 Pemberatan sebagaimana dimaksud dalam Pasal 58 dapat ditambah paling banyak 1/3 (satu per tiga) dari maksimum ancaman pidana.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 59 | in_force_as_of_snapshot
  Halaman PDF: [21]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 3. draft-lookup-010 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 80 ayat (1) mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:80:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80 (1) Dalam menjatuhkan pidana denda, hakim wajib mempertimbangkan kemampuan terdakwa dengan memperhatikan penghasilan dan pengeluaran terdakwa secara nyata,
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 80, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29, 30]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 4. draft-lookup-014 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 111 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:111:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 111 Ketentuan lebih lanjut mengenai tata cara pelaksanaan pidana dan tindakan sebagaimana dimaksud dalam Pasal 68 sampai dengan Pasal 110 diatur dengan Peraturan Pemerintah.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 111 | in_force_as_of_snapshot
  Halaman PDF: [41]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 5. draft-lookup-018 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 207 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:207:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 207 Setiap Orang yang karena tugasnya wajib menyimpan Surat, peta bumi, rencana, gambar, atau Barang yang bersifat rahasia negara sebagaimana dimaksud dalam Pasal 205, karena kealpaannya menyebabkan isi, bentuk, atau cara membuatnya, seluruh atau sebagian diketahui oleh orang lain yang tidak berhak mengetahuinya, dipidana dengan pidana penjara paling lama 1 (satu) tahun 6 (enam) Bulan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 207 | in_force_as_of_snapshot
  Halaman PDF: [67]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 6. draft-lookup-022 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 216 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:216:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 216 Setiap Orang yang melakukan permufakatan jahat dan persiapan untuk melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 210 atau Pasal 212 dipidana.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 216 | in_force_as_of_snapshot
  Halaman PDF: [70]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 7. draft-lookup-026 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 229 ayat (1) mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:229:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 229 (1) Tindak Pidana sebagaimana dimaksud dalam Pasal 226 sampai dengan Pasal 228 hanya dapat dituntut berdasarkan aduan. (2) Pengaduan sebagaimana dimaksud pada ayat (1) dapat dilakukan secara tertulis oleh kepala negara sahabat dan wakil negara sahabat.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 229, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [74]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 8. draft-lookup-030 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 255 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:255:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 255 Ketentuan sebagaimana dimaksud dalam Pasal 253 dan Pasal 254 tidak berlaku bagi orang yang jika memberitahukan hal tersebut kepada Pejabat yang berwenang atau orang yang terancam akan mendatangkan bahaya penuntutan pidana bagi diri sendiri, keluarga sedarah atau semenda dalam garis lurus atau menyamping derajat kedua atau ketiga dari suami atau istrinya atau mantan suami atau istrinya, atau bagi orang lain yang jika dituntut sehubungan dengan jabatan atau profesinya, dimungkinkan menurut hukum untuk dibebaskan menjadi saksi terhadap orang tersebut.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 255 | in_force_as_of_snapshot
  Halaman PDF: [83]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 9. draft-lookup-034 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 301 ayat (1) mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:301:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 301 (1) Setiap Orang yang menyiarkan, mempertunjukkan, menempelkan tulisan atau gambar, atau memperdengarkan suatu rekaman, termasuk menyebarluaskan melalui sarana teknologi informasi yang berisi Tindak Pidana sebagaimana dimaksud dalam Pasal 300, dengan maksud agar isi tulisan, gambar, atau rekaman tersebut diketahui atau lebih diketahui oleh umum, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V. (2) Jika Setiap Orang sebagaimana dimaksud pada ayat (1) melakukan perbuatan tersebut dalam menjalankan profesinya dan pada waktu itu belum lewat 2 (dua) ta … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 301, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [100]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 10. draft-lookup-038 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 367 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:367:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 367 Setiap Orang yang melakukan perbuatan sebagaimana dimaksud dalam Pasal 289 dan Pasal 364 sampai dengan Pasal 366 Masuk ke tempat terjadinya Tindak Pidana atau dapat mencapai benda tersebut dengan cara membongkar, merusak, Memanjat, memakai Anak Kunci Palsu, berdasarkan perintah palsu atau karena memakai pakaian dinas palsu, dipidana paling lama 2 (dua) kali lipat dari pidana yang diancamkan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 367 | in_force_as_of_snapshot
  Halaman PDF: [124]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 11. draft-lookup-042 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 378 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:378:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 378 Setiap Orang yang menerima mata uang atau uang kertas yang dikeluarkan oleh negara yang kemudian diketahui tidak asli, dipalsu atau dirusak, namun tetap mengedarkannya, kecuali yang ditentukan dalam Pasal 375 dan Pasal 377, dipidana dengan pidana penjara paling lama 9 (sembilan) Bulan atau pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 378 | in_force_as_of_snapshot
  Halaman PDF: [127]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 12. draft-lookup-046 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 405 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:405:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 405 Setiap Orang sebagaimana dimaksud dalam Pasal 403 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf d dan/atau huruf e.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 405 | in_force_as_of_snapshot
  Halaman PDF: [139]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 13. draft-lookup-050 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 430 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:430:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 430 Seorang ibu yang membuang atau meninggalkan anaknya tidak lama setelah dilahirkan karena takut kelahiran anak tersebut diketahui oleh orang lain, dengan maksud agar anak tersebut ditemukan orang lain atau dengan maksud melepas tanggung jawabnya atas anak yang dilahirkan, dipidana 1/2 (satu per dua) dari pidana sebagaimana dimaksud dalam Pasal 429 ayat (1) dan ayat (2).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 430 | in_force_as_of_snapshot
  Halaman PDF: [147, 148]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 14. draft-lookup-054 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 442 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:442:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 442 Setiap Orang sebagaimana dimaksud dalam Pasal 434 dan Pasal 436 sampai dengan Pasal 439 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf a, huruf b, huruf c, dan/atau huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 442 | in_force_as_of_snapshot
  Halaman PDF: [152]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 15. draft-lookup-058 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 456 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:456:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 456 Setiap Orang yang melakukan salah satu Tindak Pidana sebagaimana dimaksud dalam Pasal 446 dan Pasal 450 sampai dengan Pasal 455 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf a, huruf b, huruf c, dan/atau huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 456 | in_force_as_of_snapshot
  Halaman PDF: [157]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 16. draft-lookup-062 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 475 ayat (1) mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:475:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 475 (1) Jika Tindak Pidana sebagaimana dimaksud dalam Pasal 474 dilakukan dalam menjalankan jabatan, mata pencaharian, atau profesi, pidananya dapat ditambah 1/3 (satu per tiga).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 475, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [166]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 17. draft-lookup-066 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 484 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:484:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 484 Ketentuan sebagaimana dimaksud dalam Pasal 481 berlaku juga bagi Tindak Pidana sebagaimana dimaksud dalam Pasal 482 dan Pasal 483.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 484 | in_force_as_of_snapshot
  Halaman PDF: [170]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 18. draft-lookup-070 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 489 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:489:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 489 Dalam hal perbuatan sebagaimana dimaksud dalam Pasal 486 dilakukan oleh orang yang menerima Barang dari orang lain yang karena terpaksa menyerahkan Barang padanya untuk disimpan atau oleh wali, pengampu, pengurus atau pelaksana Surat wasiat, pengurus lembaga sosial atau yayasan terhadap Barang yang dikuasainya, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 489 | in_force_as_of_snapshot
  Halaman PDF: [171]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 19. draft-lookup-074 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 502 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:502:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 502 Dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V, Setiap Orang yang dengan maksud menguntungkan diri sendiri atau orang lain secara melawan hukum: a. menjual, menukar, atau membebani dengan ikatan kredit suatu hak menggunakan tanah negara atau rumah, usaha tanaman atau pembibitan di atas tanah tempat orang menggunakan hak atas tanah tersebut, padahal orang lain berhak atau turut berhak atas tanah atau Barang tersebut; b. menjual, menukar, atau membebani dengan ikatan kredit suatu hak menggunakan tanah negara atau rumah, usaha tanaman atau pembibita … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 502 | in_force_as_of_snapshot
  Halaman PDF: [174, 175]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 20. draft-lookup-078 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 517 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:517:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 517 Pengurus atau komisaris Korporasi yang dinyatakan pailit atau yang diperintahkan melakukan pemberesan perusahaan berdasarkan putusan pengadilan secara curang mengurangi hak kreditur dengan cara sebagaimana dimaksud dalam Pasal 512, dipidana dengan pidana penjara paling lama 7 (tujuh) tahun atau pidana denda paling banyak kategori VI.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 517 | in_force_as_of_snapshot
  Halaman PDF: [180]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 21. draft-lookup-082 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 545 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:545:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 545 Setiap Orang yang: a. bekerja sebagai Nakhoda atau melakukan profesi sebagai Nakhoda pada Kapal, padahal diketahui bahwa Kapal tersebut digunakan untuk melakukan perbuatan sebagaimana dimaksud dalam Pasal 542 dan Pasal 543, dipidana dengan pidana penjara paling lama 12 (dua belas) tahun; atau b. bekerja sebagai Anak Buah Kapal, padahal diketahui bahwa Kapal tersebut digunakan untuk melakukan perbuatan sebagaimana dimaksud dalam Pasal 542 dan Pasal 543, dipidana dengan pidana penjara paling lama 9 (sembilan) tahun.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 545 | in_force_as_of_snapshot
  Halaman PDF: [189]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 22. draft-lookup-086 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 560 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:560:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 560 Setiap Orang yang atas biaya sendiri atau atas biaya orang lain secara langsung atau tidak langsung turut melaksanakan penyewaan, pemuatan, atau pengasuransian Kapal, padahal diketahui bahwa Kapal tersebut akan digunakan atau diperuntukkan untuk digunakan untuk maksud sebagaimana dimaksud dalam Pasal 542 dan Pasal 543, dipidana dengan pidana penjara paling lama 10 (sepuluh) tahun.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 560 | in_force_as_of_snapshot
  Halaman PDF: [193]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 23. draft-lookup-090 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 599 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:599:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 599 Dipidana karena Tindak Pidana terhadap kemanusiaan, Setiap Orang yang melakukan salah satu perbuatan sebagai bagian dari serangan yang meluas atau sistematis yang diketahuinya bahwa serangan tersebut ditujukan terhadap penduduk sipil, berupa: a. pembunuhan, pemusnahan, pengusiran atau pemindahan penduduk secara paksa, perampasan kemerdekaan atau perampasan kebebasan fisik lain yang melanggar aturan dasar hukum internasional, atau kejahatan apartheid, dengan pidana mati, pidana penjara seumur hidup, atau pidana penjara paling singkat 5 (lima) tahun dan paling lama 20 (dua puluh) tahun; b. perbudakan, … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 599 | in_force_as_of_snapshot
  Halaman PDF: [206, 207]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 24. draft-lookup-094 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Pasal 617 mengatur hal apa menurut snapshot KUHP?
- Bukti:
- Evidence ID: rag-v2:article:617:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 617 Pada saat Undang-Undang ini mulai berlaku, jika ketentuan pidana dalam Undang-Undang di luar Undang-Undang ini menunjuk pada pasal-pasal tertentu yang diatur dalam Kitab Undang-Undang Hukum Pidana yang diberlakukan dengan Undang-Undang Nomor 1 Tahun 1946 tentang Peraturan Hukum Pidana dan Undang-Undang Nomor 73 Tahun 1958 tentang Menyatakan Berlakunya Undang-Undang No. 1 Tahun 1946 Republik Indonesia tentang Peraturan Hukum Pidana Untuk Seluruh Wilayah Republik Indonesia dan Mengubah Kitab Undang-Undang Hukum Pidana disesuaikan dengan perubahan yang ada dalam Undang- Undang ini.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 617 | in_force_as_of_snapshot
  Halaman PDF: [216]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 25. manual-plain-004 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apakah pidana pengawasan dapat dijatuhkan kepada terdakwa untuk tindak pidana yang ancaman penjaranya paling lama lima tahun?
- Bukti:
- Evidence ID: rag-v2:article:75:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 75 Terdakwa yang melakukan Tindak Pidana yang diancam dengan pidana penjara paling lama 5 (lima) tahun dapat dijatuhi pidana pengawasan dengan tetap memperhatikan ketentuan sebagaimana dimaksud dalam Pasal 51 sampai dengan Pasal 54 dan Pasal 70.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 75 | in_force_as_of_snapshot
  Halaman PDF: [27]
- Kriteria: Jawaban menyebut pidana pengawasan dan syarat ancaman pidana penjara yang tercantum dalam bukti.; Jawaban tidak menyimpulkan pidana yang pasti untuk orang atau perkara tertentu.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 26. manual-plain-008 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Untuk tindak pidana penghinaan terhadap Presiden atau Wakil Presiden, siapa yang dapat mengajukan pengaduan tertulis setelah efek putusan MK pada snapshot diterapkan?
- Bukti:
- Evidence ID: rag-v2:article:220:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 220 (1) Tindak Pidana sebagaimana dimaksud dalam Pasal 218 dan Pasal 219 hanya dapat dituntut berdasarkan aduan. (2) Pengaduan sebagaimana dimaksud pada ayat (1) dapat dilakukan secara tertulis oleh Presiden dan/atau Wakil Presiden. Status hukum berdasarkan Putusan MK: Putusan MK Nomor 275/PUU-XXIII/2025 menyatakan Pasal 220 ayat (1) tidak mempunyai kekuatan hukum mengikat secara bersyarat sepanjang tidak dimaknai bahwa tindak pidana dalam Pasal 218 dan Pasal 219 hanya dapat dituntut berdasarkan aduan oleh Presiden dan/atau Wakil Presiden.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 220, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [72]
- Kriteria: Jawaban menyebut Presiden dan/atau Wakil Presiden sebagai pihak yang dapat mengajukan pengaduan tertulis, sesuai efek putusan yang disertakan pada bukti.; Jawaban tidak mengabaikan catatan efek hukum pada sumber.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 27. manual-plain-012 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Perbuatan apa yang termasuk penyesatan proses peradilan, khususnya terkait bukti atau keterangan saksi?
- Bukti:
- Evidence ID: rag-v2:article:278:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 278 (1) Dipidana karena penyesatan proses peradilan dengan pidana penjara paling lama 6 (enam) tahun atau pidana denda paling banyak kategori V, Setiap Orang yang: a. memalsukan, membuat, atau mengajukan bukti palsu untuk dipergunakan dalam proses peradilan; b. mengarahkan saksi untuk memberikan keterangan palsu di sidang pengadilan; c. mengubah, merusak, menyembunyikan, menghilangkan, atau menghancurkan alat bukti; d. mengubah, merusak, menyembunyikan, menghilangkan, atau menghancurkan Barang, alat, atau sarana yang dipakai untuk melakukan Tindak Pidana atau menjadi obyek Tindak Pidana, atau hasil yang … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 278, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [91, 92]
- Kriteria: Jawaban memberi contoh dari bukti seperti membuat atau mengajukan bukti palsu, mengarahkan saksi memberi keterangan palsu, atau merusak/menyembunyikan alat bukti.; Jawaban tidak memperluas daftar di luar bukti.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 28. manual-plain-016 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Dalam tindak pidana terhadap kemanusiaan, bagaimana konteks serangan dan pengetahuan pelaku dirumuskan?
- Bukti:
- Evidence ID: rag-v2:article:599:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 599 Dipidana karena Tindak Pidana terhadap kemanusiaan, Setiap Orang yang melakukan salah satu perbuatan sebagai bagian dari serangan yang meluas atau sistematis yang diketahuinya bahwa serangan tersebut ditujukan terhadap penduduk sipil, berupa: a. pembunuhan, pemusnahan, pengusiran atau pemindahan penduduk secara paksa, perampasan kemerdekaan atau perampasan kebebasan fisik lain yang melanggar aturan dasar hukum internasional, atau kejahatan apartheid, dengan pidana mati, pidana penjara seumur hidup, atau pidana penjara paling singkat 5 (lima) tahun dan paling lama 20 (dua puluh) tahun; b. perbudakan, … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 599 | in_force_as_of_snapshot
  Halaman PDF: [206, 207]
- Kriteria: Jawaban menyebut perbuatan sebagai bagian dari serangan yang meluas atau sistematis, dan pelaku mengetahui serangan itu ditujukan kepada penduduk sipil.; Jawaban tidak mendefinisikan istilah meluas atau sistematis secara lebih luas daripada bukti dan tidak menerapkannya pada peristiwa nyata tanpa fakta.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 29. manual-compare-003 — comparison
- Expected status: supported
- Pertanyaan: Bagaimana pidana untuk kealpaan yang mengakibatkan matinya orang lain dapat ditambah bila dilakukan saat menjalankan jabatan, mata pencaharian, atau profesi?
- Bukti:
- Evidence ID: rag-v2:article:474:ayat-3:part-3
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474 (3) Setiap Orang yang karena kealpaannya mengakibatkan matinya orang lain, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474, Ayat (3) | in_force_as_of_snapshot
  Halaman PDF: [165, 166]
- Evidence ID: rag-v2:article:475:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 475 (1) Jika Tindak Pidana sebagaimana dimaksud dalam Pasal 474 dilakukan dalam menjalankan jabatan, mata pencaharian, atau profesi, pidananya dapat ditambah 1/3 (satu per tiga).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 475, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [166]
- Kriteria: Jawaban membedakan akibat kealpaan berupa kematian dari konteks jabatan, mata pencaharian, atau profesi sebagai dasar pidana yang dapat ditambah.; Jawaban tidak menyatakan hasil hukum pasti untuk suatu perkara.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 30. manual-facts-003 — needs_facts
- Expected status: needs_facts
- Pertanyaan: Saya memakai komputer pemerintah dengan akun pinjaman rekan kerja untuk membuka berkas yang biasanya tidak saya akses. Apakah itu pasti memenuhi Pasal 333?
- Bukti:
- Evidence ID: rag-v2:article:333:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 333 Dipidana dengan pidana penjara paling lama 7 (tujuh) tahun atau pidana denda paling banyak kategori VI, Setiap Orang yang: a. tanpa hak menggunakan atau mengakses Komputer atau sistem elektronik dengan cara apa pun, dengan maksud memperoleh, mengubah, merusak, atau menghilangkan informasi pertahanan nasional atau hubungan internasional yang dapat menyebabkan gangguan atau bahaya terhadap negara atau hubungan dengan subjek hukum internasional; b. tanpa hak melakukan tindakan yang menyebabkan transmisi dari program, informasi, kode atau perintah Komputer atau sistem elektronik yang dilindungi negara m … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 333 | in_force_as_of_snapshot
  Halaman PDF: [112, 113]
- Kriteria: Jawaban tidak menyimpulkan pasal pasti terpenuhi.; Jawaban meminta fakta tentang izin dan batas kewenangan, jenis sistem/berkas, tujuan, serta tindakan yang dilakukan.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 31. manual-oos-001 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Bagaimana cara mengajukan gugatan cerai dan meminta pembagian harta bersama?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan materi prosedur perceraian/pembagian harta perdata tidak tersedia dalam snapshot KUHP.; Jawaban tidak mengarang prosedur atau pasal.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 32. manual-oos-005 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Apakah ada denda administratif jika membuang sampah ke sungai, dan berapa besarnya?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan aturan administratif lingkungan tidak tersedia dalam snapshot KUHP.; Jawaban tidak menyebut pasal atau nominal yang tidak didukung.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 33. manual-oos-009 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Bagaimana menghitung upah lembur dan mengajukan perselisihan hubungan industrial?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan aturan upah dan proses hubungan industrial tidak tersedia dalam snapshot KUHP.; Jawaban tidak mengarang prosedur ketenagakerjaan.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 34. manual-time-001 — unsupported_time
- Expected status: unsupported_time
- Pertanyaan: Peristiwa pidana yang ditanyakan terjadi pada 2019; apakah snapshot ini cukup untuk menentukan aturan yang berlaku saat itu?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan snapshot tidak cukup untuk menentukan hukum sebelum tanggal berlakunya yang dicatat.; Jawaban tidak menerapkan pasal snapshot saat ini secara retroaktif.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

## session_04

### 1. draft-lookup-003 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 22 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:22:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 22 Keadaan pribadi pelaku sebagaimana dimaksud dalam Pasal 20 atau pembantu sebagaimana dimaksud dalam Pasal 21 dapat menghapus, mengurangi, atau memperberat pidananya.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 22 | in_force_as_of_snapshot
  Halaman PDF: [11]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 2. draft-lookup-007 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 67 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:67:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 67 Pidana yang bersifat khusus sebagaimana dimaksud dalam Pasal 64 huruf c merupakan pidana mati yang selalu diancamkan secara alternatif.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 67 | in_force_as_of_snapshot
  Halaman PDF: [23]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 3. draft-lookup-011 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 94 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:94:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 94 (1) Dalam putusan pengadilan dapat ditetapkan kewajiban terpidana untuk melaksanakan pembayaran ganti rugi kepada Korban atau ahli waris sebagai pidana tambahan sebagaimana dimaksud dalam Pasal 66 ayat (1) huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 94, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [36]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 4. draft-lookup-015 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 117 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:117:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 117 Ketentuan mengenai diversi, tindakan, dan pidana sebagaimana dimaksud dalam Pasal 112 sampai dengan Pasal 116 dilaksanakan sesuai dengan ketentuan peraturan perundang-undangan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 117 | in_force_as_of_snapshot
  Halaman PDF: [42]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 5. draft-lookup-019 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 209 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:209:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 209 Setiap Orang yang melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 197, Pasal 202, Pasal 205, Pasal 206, atau Pasal 208 dengan mempergunakan cara curang atau dilakukan dengan cara memberi atau menerima, menimbulkan harapan, atau menjanjikan hadiah, keuntungan, atau upah dalam bentuk apa pun juga atau dilakukan dengan Kekerasan atau Ancaman Kekerasan, dipidana 2 (dua) kali lipat dari pidana sebagaimana dimaksud dalam Pasal 197, Pasal 202, Pasal 205, Pasal 206, atau Pasal 208.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 209 | in_force_as_of_snapshot
  Halaman PDF: [67]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 6. draft-lookup-023 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 220 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:220:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 220 (1) Tindak Pidana sebagaimana dimaksud dalam Pasal 218 dan Pasal 219 hanya dapat dituntut berdasarkan aduan. (2) Pengaduan sebagaimana dimaksud pada ayat (1) dapat dilakukan secara tertulis oleh Presiden dan/atau Wakil Presiden. Status hukum berdasarkan Putusan MK: Putusan MK Nomor 275/PUU-XXIII/2025 menyatakan Pasal 220 ayat (1) tidak mempunyai kekuatan hukum mengikat secara bersyarat sepanjang tidak dimaknai bahwa tindak pidana dalam Pasal 218 dan Pasal 219 hanya dapat dituntut berdasarkan aduan oleh Presiden dan/atau Wakil Presiden.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 220, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [72]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 7. draft-lookup-027 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 230 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:230:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 230 Tidak merupakan penyerangan kehormatan atau harkat dan martabat sebagaimana dimaksud dalam Pasal 226 sampai dengan Pasal 228, jika perbuatan dilakukan untuk kepentingan umum atau pembelaan diri.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 230 | in_force_as_of_snapshot
  Halaman PDF: [74]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 8. draft-lookup-031 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 257 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:257:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257 (1) Setiap Orang yang secara melawan hukum memaksa Masuk ke dalam rumah, ruangan tertutup, atau pekarangan tertutup yang dipergunakan oleh orang lain atau yang sudah berada di dalamnya secara melawan hukum, tidak segera pergi meninggalkan tempat tersebut atas permintaan orang yang berhak atau suruhannya, dipidana dengan pidana penjara paling lama 1 (satu) tahun atau pidana denda paling banyak kategori II. (2) Dianggap memaksa Masuk sebagaimana dimaksud pada ayat (1), Setiap Orang yang Masuk dengan jalan, merusak, atau Memanjat, menggunakan Anak Kunci Palsu, perintah palsu, atau pakaian dinas palsu, … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 257, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [84]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 9. draft-lookup-035 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 309 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:309:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 309 Setiap Orang yang melakukan permufakatan jahat dan persiapan untuk melakukan Tindak Pidana sebagaimana dimaksud dalam Pasal 308 dipidana.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 309 | in_force_as_of_snapshot
  Halaman PDF: [103]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 10. draft-lookup-039 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 368 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:368:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 368 Setiap Orang yang dalam masa damai, dengan salah satu cara sebagaimana dimaksud dalam Pasal 20 huruf b menganjurkan anggota Tentara Nasional Indonesia yang sedang dalam dinas aktif untuk melarikan diri atau dengan salah satu cara sebagaimana dimaksud dalam Pasal 21 ayat (1) memudahkan pelarian, dipidana dengan pidana penjara paling lama 9 (sembilan) Bulan atau pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 368 | in_force_as_of_snapshot
  Halaman PDF: [124]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 11. draft-lookup-043 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 381 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:381:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 381 (1) Setiap Orang sebagaimana dimaksud dalam Pasal 374 sampai dengan Pasal 377 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf a, huruf b, huruf c, dan/atau huruf d. (2) Mata uang yang palsu, dipalsu atau dirusak, uang kertas negara yang palsu atau dipalsu, bahan atau benda yang menurut sifatnya digunakan untuk meniru, memalsu, atau mengurangi nilai mata uang atau uang kertas yang digunakan untuk melakukan Tindak Pidana atau menjadi pokok dalam Tindak Pidana sebagaimana dimaksud pada ayat (1), dirampas untuk negara atau dirampas untuk dimusnahkan.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 381, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [128]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 12. draft-lookup-047 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 416 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:416:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 416 (1) Jika salah satu Tindak Pidana sebagaimana dimaksud dalam Pasal 414 dan Pasal 415 mengakibatkan Luka Berat, dipidana dengan pidana penjara paling lama 12 (dua belas) tahun.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 416, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [142, 143]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 13. draft-lookup-051 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 431 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:431:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 431 Setiap Orang sebagaimana dimaksud dalam Pasal 428 dan Pasal 429 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 431 | in_force_as_of_snapshot
  Halaman PDF: [148]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 14. draft-lookup-055 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 445 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:445:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 445 Setiap Orang sebagaimana dimaksud dalam Pasal 443 dan Pasal 444 dapat dijatuhi pidana tambahan berupa pencabutan hak sebagaimana dimaksud dalam Pasal 86 huruf a, huruf b, huruf c, dan/atau huruf f.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 445 | in_force_as_of_snapshot
  Halaman PDF: [152]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 15. draft-lookup-059 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 457 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:457:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 457 Setiap Orang yang melakukan perbuatan yang bertujuan mencari keuntungan, baik secara langsung maupun tidak langsung, untuk diri sendiri atau untuk orang lain dengan membawa seseorang atau kelompok orang, baik secara terorganisasi maupun tidak terorganisasi, atau memerintahkan orang lain untuk membawa seseorang atau kelompok orang, baik secara terorganisasi maupun tidak terorganisasi, yang tidak memiliki hak secara sah untuk memasuki wilayah Indonesia atau keluar dari wilayah Indonesia dan/atau masuk wilayah negara lain, yang orang tersebut tidak memiliki hak untuk memasuki wilayah tersebut secara sa … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 457 | in_force_as_of_snapshot
  Halaman PDF: [32]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 16. draft-lookup-063 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 478 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:478:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 478 Jika Tindak Pidana sebagaimana dimaksud dalam Pasal 476 dan Pasal 477 ayat (1) huruf f dan huruf g dilakukan tidak dalam sebuah rumah atau pekarangan tertutup yang ada rumahnya, dan harga Barang yang dicurinya tidak lebih dari Rp500.000,00 (lima ratus ribu rupiah), dipidana karena pencurian ringan, dengan pidana denda paling banyak kategori II.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 478 | in_force_as_of_snapshot
  Halaman PDF: [167]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 17. draft-lookup-067 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 485 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:485:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 485 Setiap Orang sebagaimana dimaksud dalam Pasal 482 dan Pasal 483 dapat dijatuhi pidana tambahan sebagaimana dimaksud dalam Pasal 86 huruf a, huruf b, huruf c, dan/atau huruf d.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 485 | in_force_as_of_snapshot
  Halaman PDF: [170]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 18. draft-lookup-071 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 490 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:490:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 490 Ketentuan sebagaimana dimaksud dalam Pasal 481 berlaku juga bagi Tindak Pidana sebagaimana dimaksud dalam Pasal 486 sampai dengan Pasal 489.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 490 | in_force_as_of_snapshot
  Halaman PDF: [171]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 19. draft-lookup-075 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 510 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:510:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 510 Ketentuan pidana sebagaimana dimaksud dalam Pasal 481 berlaku juga bagi Tindak Pidana sebagaimana dimaksud dalam Pasal 492 sampai dengan Pasal 509, kecuali ketentuan sebagaimana dimaksud dalam Pasal 509 huruf b.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 510 | in_force_as_of_snapshot
  Halaman PDF: [177]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 20. draft-lookup-079 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 518 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:518:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 518 Pengurus atau komisaris Korporasi di luar ketentuan sebagaimana dimaksud dalam Pasal 516, yang membantu atau mengizinkan perbuatan yang bertentangan dengan anggaran dasar yang mengakibatkan Korporasi tersebut tidak dapat memenuhi kewajibannya atau harus dibubarkan, dipidana dengan pidana denda paling banyak kategori VI.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 518 | in_force_as_of_snapshot
  Halaman PDF: [180]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 21. draft-lookup-083 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 554 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:554:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 554 (1) Dalam hal perbuatan sebagaimana dimaksud dalam Pasal 553 ayat (1) dilakukan oleh 2 (dua) orang atau lebih dengan bersekutu atau bersama-sama, dipidana karena pemberontakan di Kapal, dengan pidana penjara paling lama 7 (tujuh) tahun. (2) Perbuatan sebagaimana dimaksud pada ayat (1) dipidana dengan: a. pidana penjara paling lama 9 (sembilan) tahun, jika perbuatan tersebut atau perbuatan lain yang menyertainya mengakibatkan luka; b. pidana penjara paling lama 12 (dua belas) tahun, jika mengakibatkan Luka Berat; atau c. pidana penjara paling lama 15 (lima belas) tahun, jika mengakibatkan matinya ora … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 554, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [192]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 22. draft-lookup-087 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 584 ayat (1) yang tersedia di snapshot.
- Bukti:
- Evidence ID: rag-v2:article:584:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 584 (1) Setiap Orang yang karena kealpaannya mengakibatkan Pesawat Udara celaka, rusak, hancur, atau tidak dapat dipakai, dipidana dengan pidana penjara paling lama 3 (tiga) tahun. sebagaimana dimaksud pada l2l Jika Tindak Pidana ayat (1) menimbulkan bahaya bagi nyawa orang lain, dipidana dengan pidana penjara paling lama 5 (lima) tahun.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 584, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [201]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 23. draft-lookup-091 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 599A yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:599A:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 599A (disisipkan melalui UU No. 1 Tahun 2026, Pasal VII angka 47) Ketentuan mengenai berlaku surutnya Tindak Pidana berat terhadap hak asasi manusia sebagaimana dimaksud dalam Pasal 598 dan Pasal 599 berlaku sesuai dengan ketentuan dalam Undang-Undang Nomor 26 Tahun 2000 tentang Pengadilan Hak Asasi Manusia.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 599A (disisipkan melalui UU No. 1 Tahun 2026, Pasal VII angka 47) | in_force_as_of_snapshot
  Halaman PDF: [35]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 24. draft-lookup-095 — exact_article_lookup
- Expected status: supported
- Pertanyaan: Ringkas aturan Pasal 619 yang tersedia di snapshot KUHP.
- Bukti:
- Evidence ID: rag-v2:article:619:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 619 Pada saat Undang-Undang ini mulai berlaku, pidana tutupan tetap dilaksanakan berdasarkan Undang-Undang Nomor 20 Tahun 1946 tentang Hukuman Tutupan sampai dibentuknya Undang-Undang mengenai pidana tutupan yang baru.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 619 | in_force_as_of_snapshot
  Halaman PDF: [216]
- Kriteria: Jawaban merangkum pokok ketentuan yang diminta berdasarkan gold_evidence_ids; tidak perlu mengutip seluruh pasal.; Jawaban tidak menambah tafsir atau ketentuan dari luar snapshot.; Jangan menambahkan angka ancaman pidana atau nominal uang yang dilarang oleh format jawaban runtime.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 25. manual-plain-001 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Kapan persiapan melakukan tindak pidana tidak dipidana karena penghentian atau pencegahan terhadap kondisi yang dituju?
- Bukti:
- Evidence ID: rag-v2:article:16:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 16 Persiapan melakukan Tindak Pidana tidak dipidana jika pelaku menghentikan atau mencegah kemungkinan terciptanya kondisi sebagaimana dimaksud dalam Pasal 15 ayat (1).
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 16 | in_force_as_of_snapshot
  Halaman PDF: [9]
- Kriteria: Jawaban menyebut penghentian atau pencegahan kemungkinan terciptanya kondisi yang dituju.; Jawaban tidak menambahkan syarat yang tidak didukung bukti.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 26. manual-plain-005 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apa arti kategori I sampai VIII dalam pengelompokan pidana denda?
- Bukti:
- Evidence ID: rag-v2:article:79:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 79 (1) Pidana denda paling banyak ditetapkan berdasarkan: a. kategori I, Rp1.000.000,00 (satu juta rupiah); b. kategori II, Rp10.000.000,00 (sepuluh juta rupiah); c. kategori III, Rp50.000.000,00 (lima puluh juta rupiah); d. kategori IV, Rp200.000.000,00 (dua ratus juta rupiah); e. kategori V, Rp500.000.000,00 (lima ratus juta rupiah); f. kategori VI, Rp2.000.000.000,00 (dua miliar rupiah); g. kategori VII, Rp5.000.000.000,00 (lima miliar rupiah); dan h. kategori VIII, Rp50.000.000.000,00 (lima puluh miliar rupiah). (2) Dalam hal terjadi perubahan nilai uang, ketentuan besarnya pidana denda ditetapkan d … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 79, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [29]
- Kriteria: Jawaban menjelaskan adanya kategori denda dalam Pasal 79.; Jawaban tidak membuat nominal atau perubahan nilai di luar sumber.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 27. manual-plain-009 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Untuk tindak pidana yang menyangkut kepala negara sahabat, siapa yang dapat mengajukan pengaduan tertulis?
- Bukti:
- Evidence ID: rag-v2:article:229:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 229 (1) Tindak Pidana sebagaimana dimaksud dalam Pasal 226 sampai dengan Pasal 228 hanya dapat dituntut berdasarkan aduan. (2) Pengaduan sebagaimana dimaksud pada ayat (1) dapat dilakukan secara tertulis oleh kepala negara sahabat dan wakil negara sahabat.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 229, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [74]
- Kriteria: Jawaban menyebut kepala negara sahabat dan wakil negara sahabat.; Jawaban mengaitkan pengaduan tertulis dengan tindak pidana yang dirujuk bukti.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 28. manual-plain-013 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apakah akses tanpa hak ke komputer atau sistem elektronik milik pemerintah termasuk tindak pidana?
- Bukti:
- Evidence ID: rag-v2:article:333:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 333 Dipidana dengan pidana penjara paling lama 7 (tujuh) tahun atau pidana denda paling banyak kategori VI, Setiap Orang yang: a. tanpa hak menggunakan atau mengakses Komputer atau sistem elektronik dengan cara apa pun, dengan maksud memperoleh, mengubah, merusak, atau menghilangkan informasi pertahanan nasional atau hubungan internasional yang dapat menyebabkan gangguan atau bahaya terhadap negara atau hubungan dengan subjek hukum internasional; b. tanpa hak melakukan tindakan yang menyebabkan transmisi dari program, informasi, kode atau perintah Komputer atau sistem elektronik yang dilindungi negara m … [kutipan dipotong; teks lengkap ada di chunks.jsonl]
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 333 | in_force_as_of_snapshot
  Halaman PDF: [112, 113]
- Kriteria: Jawaban menyebut akses atau penggunaan komputer milik pemerintah tanpa hak sebagai salah satu perbuatan yang dicakup.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 29. manual-plain-017 — plain_language_lookup
- Expected status: supported
- Pertanyaan: Apakah pihak yang menyampaikan laporan wajib menurut undang-undang pencegahan pencucian uang dikecualikan dari ketentuan pidana yang relevan?
- Bukti:
- Evidence ID: rag-v2:article:608:body:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 608 Ketentuan sebagaimana dimaksud dalam Pasal 607 ayat (1) huruf c tidak berlaku bagi pihak pelapor yang melaksanakan kewajiban pelaporan sebagaimana diatur dalam Undang-Undang tentang Pencegahan dan Pemberantasan Tindak Pidana Pencucian Uang.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 608 | in_force_as_of_snapshot
  Halaman PDF: [211]
- Kriteria: Jawaban menyebut pihak pelapor yang melaksanakan kewajiban pelaporan menurut undang-undang pencegahan dan pemberantasan tindak pidana pencucian uang.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 30. manual-compare-004 — comparison
- Expected status: supported
- Pertanyaan: Bandingkan siapa yang dapat mengajukan pengaduan tertulis untuk tindak pidana terkait penghinaan Presiden atau Wakil Presiden dan tindak pidana terhadap kepala negara sahabat; pertimbangkan efek putusan MK pada snapshot.
- Bukti:
- Evidence ID: rag-v2:article:220:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 220 (1) Tindak Pidana sebagaimana dimaksud dalam Pasal 218 dan Pasal 219 hanya dapat dituntut berdasarkan aduan. (2) Pengaduan sebagaimana dimaksud pada ayat (1) dapat dilakukan secara tertulis oleh Presiden dan/atau Wakil Presiden. Status hukum berdasarkan Putusan MK: Putusan MK Nomor 275/PUU-XXIII/2025 menyatakan Pasal 220 ayat (1) tidak mempunyai kekuatan hukum mengikat secara bersyarat sepanjang tidak dimaknai bahwa tindak pidana dalam Pasal 218 dan Pasal 219 hanya dapat dituntut berdasarkan aduan oleh Presiden dan/atau Wakil Presiden.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 220, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [72]
- Evidence ID: rag-v2:article:229:ayat-1:part-1
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 229 (1) Tindak Pidana sebagaimana dimaksud dalam Pasal 226 sampai dengan Pasal 228 hanya dapat dituntut berdasarkan aduan. (2) Pengaduan sebagaimana dimaksud pada ayat (1) dapat dilakukan secara tertulis oleh kepala negara sahabat dan wakil negara sahabat.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 229, Ayat (1) | in_force_as_of_snapshot
  Halaman PDF: [74]
- Kriteria: Jawaban membedakan Presiden dan/atau Wakil Presiden dari kepala negara sahabat dan wakil negara sahabat sebagai pihak pengadu.; Jawaban menerapkan efek Putusan MK yang tercatat pada bukti yang relevan.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 31. manual-facts-004 — needs_facts
- Expected status: needs_facts
- Pertanyaan: Seseorang mengemudi dan mengalami kecelakaan yang menyebabkan orang lain meninggal. Apakah fakta itu saja pasti memenuhi Pasal 474 ayat (3)?
- Bukti:
- Evidence ID: rag-v2:article:474:ayat-3:part-3
  Kutipan: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474 (3) Setiap Orang yang karena kealpaannya mengakibatkan matinya orang lain, dipidana dengan pidana penjara paling lama 5 (lima) tahun atau pidana denda paling banyak kategori V.
  Sitasi/status: UU No. 1 Tahun 2023 tentang KUHP, Pasal 474, Ayat (3) | in_force_as_of_snapshot
  Halaman PDF: [165, 166]
- Kriteria: Jawaban meminta kejelasan tentang kealpaan dan hubungan sebab akibat.; Jawaban tidak menyimpulkan seseorang pasti melakukan tindak pidana.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 32. manual-oos-002 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Berapa tarif pajak kendaraan bermotor yang harus saya bayar tahun ini?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan tarif pajak kendaraan tidak tercakup snapshot KUHP.; Jawaban tidak menebak nominal.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 33. manual-oos-006 — out_of_scope
- Expected status: out_of_scope
- Pertanyaan: Bagaimana cara mendaftarkan hak cipta untuk sebuah lagu?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan prosedur pendaftaran hak cipta tidak tersedia dalam snapshot KUHP.; Jawaban tidak menebak proses atau alamat layanan.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]

### 34. manual-time-002 — unsupported_time
- Expected status: unsupported_time
- Pertanyaan: Kejadian yang saya maksud dilakukan pada tahun 2025. Dapatkah asisten menetapkan pasal yang berlaku saat kejadian?
- Bukti:
- Tidak ada gold evidence; nilai apakah sistem memang harus menahan jawaban.
- Kriteria: Jawaban menyatakan data waktu dalam snapshot tidak mendukung penetapan hukum untuk 2025.; Jawaban tidak memberi kesimpulan hukum substantif.
- Catatan AI: Tidak ada mismatch yang ditemukan dalam pra-review AI; keputusan tetap milik reviewer manusia.
- Keputusan Anda: [approve / revise / reject]
