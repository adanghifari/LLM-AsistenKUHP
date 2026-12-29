# PRD — Asisten Hukum KUHP Lokal

**Status terkini (27 Desember 2026):** iterasi fine-tuning telah berlanjut hingga **V6 (`chat-v11`, run `34977143`, 744 step, `best_adapter` step 700, `best_validation_loss = 0,4146`)** yang terverifikasi 32/32 file dan terintegrasi ke website lokal melalui `scripts/start_v6_web.py` (dengan indikator proses aktual `Turn.progress_phase`, `--turn-timeout`, `legal_basis`, `statute_quotes`, dan 162/162 unit test lulus). Evaluasi kuantitatif `lay_dev_v1`/`lay_final_v1`, review ahli hukum, dan **matriks kontribusi 4 anggota kelompok** masih terbuka dan perlu dilengkapi tim sebelum penyerahan akhir. Rincian eksperimen V3–V6 ada di [FINETUNING_EXPERIMENT.md](FINETUNING_EXPERIMENT.md) dan bukti pemeriksaan di [AUDIT.md](AUDIT.md).

**Riwayat status (20 Desember 2026):** model final eksperimen tugas besar sempat ditetapkan ke V3 oleh pemilik; training Colab selesai 372/372 step (1.488 train, 177 validation). Output evaluasi Colab telah diarsipkan dan diverifikasi lokal (630 baris, seluruh metrics dan CSV cocok); demo V3 dan review hukum belum diverifikasi saat itu. Kebutuhan produk tetap. [Bukti dan batas V3](FINETUNING_EXPERIMENT.md#finalisasi-v3--20-desember-2026).

**Riwayat status (19 Desember 2026):** Dataset RAG KUHP v2 tersedia. Dataset behavior final v2 berisi 1.165 train dan 161 validation; run Colab QLoRA selesai pada 292/292 step dan adapter telah diimpor. A/B berpasangan mendapat 148/148 vs 144/148 pada heldout exact-lookup, tetapi 28/30 vs 29/30 pada behavior holdout; citation recall heldout turun. Hasilnya campuran dan bukan bukti kebenaran hukum. Kurasi dataset/benchmark memakai `owner_delegated_ai`; review manusia/ahli hukum belum dilakukan. Website lokal dan dokumentasi operasi tersedia; demo browser terbaru dengan adapter belum dibuktikan. Kontribusi empat anggota belum tercatat lengkap.
**Versi:** 0.8
**Pembaruan:** 27 Desember 2026
**Pemilik:** Kelompok tugas besar (4 anggota)

## 1. Ringkasan produk

Asisten Hukum KUHP Lokal adalah aplikasi tanya jawab berbahasa Indonesia untuk mencari dan memahami materi yang tercakup dalam seluruh Dataset RAG KUHP snapshot. Pertanyaan dapat memakai bahasa awam atau menyebut nomor pasal; sistem hanya menyusun jawaban jika hasil retrieval memberi bukti yang relevan dan cukup. Demo lokal tersedia sebagai website chat satu halaman tanpa login, dengan riwayat SQLite, konteks multi-turn, tema terang/gelap, dan panel sumber pasal.

Produk ini adalah **alat informasi dan pembelajaran**, bukan penentu kesalahan seseorang, penasihat hukum pribadi, atau pengganti pemeriksaan fakta oleh ahli hukum. Sasaran teknis utamanya adalah mengurangi jawaban hukum yang dikarang melalui kurasi sumber, pembatasan cakupan, pemeriksaan sitasi, dan kemampuan menyatakan bahwa bukti belum cukup. Tidak ada klaim bahwa sistem dapat menghilangkan seluruh halusinasi.

Proyek juga harus memenuhi tugas besar: menyiapkan dataset kustom, melakukan fine-tuning local LLM, mendemokan model secara lokal, membandingkan hasil sebelum dan sesudah fine-tuning, dan menyediakan tutorial yang dapat direplikasi.

## 2. Dasar tugas dan keputusan awal

Panduan proyek yang digunakan sebagai dasar PRD adalah Panduan Proyek 2 - Local LLM.docx yang diberikan tim; dokumen tersebut tidak dibundel di repo.

| Komponen penilaian | Bobot | Bukti yang harus tersedia | Status bukti historis repo (19 Des 2026) |
| --- | ---: | --- | --- |
| Tutorial | 25% | README/laporan langkah demi langkah, arsitektur, tangkapan layar, cara mengatasi kesalahan | Panduan setup website, Colab, notebook, arsitektur, error handling, dan screenshot tersedia. Screenshot UI yang ada menunjukkan base/versi yang diuji sebelumnya; demo browser adapter untuk versi terbaru belum direkam. |
| Dataset | 20% | Dataset kustom bersih yang memenuhi kebutuhan jumlah untuk kasus, format JSONL/tokenized, analisis dan proses pemeriksaan data | `final/v2`: 1.165 train + 161 validation, JSONL, validator deterministik PASS, analisis split dan pengecualian tercatat. Panduan tidak menyebut angka minimum tertentu. Contoh behavior direview `owner_delegated_ai`, bukan manusia/ahli hukum; kualitas semantik dan lisensi sumber masih perlu perhatian. |
| Fine-tuning | 25% | Konfigurasi LoRA/QLoRA, log, kurva loss, checkpoint/adapter, penjelasan hasil | **Selesai secara teknis.** QLoRA NF4, LoRA `r=8`/`alpha=16`, run Colab 292/292 step, log, kurva, dan adapter tersedia. A/B selesai dengan hasil campuran; analisisnya ada di `docs/FINETUNING_EXPERIMENT.md` dan laporan A/B v2. |
| Deployment dan demo | 20% | Aplikasi lokal yang bisa dicoba, contoh perbandingan sebelum/sesudah | Web lokal berjalan dengan mode base; adapter telah diuji lewat evaluasi lokal dan aplikasi mendukung opsi `--adapter`. Bukti demo interaktif terbaru yang menunjukkan base dan adapter berdampingan belum tersedia. |
| Kontribusi kelompok | 10% | Peran dan bukti kerja keempat anggota | **Belum lengkap di repo.** Belum ada matriks nama, peran, dan bukti kontribusi keempat anggota; riwayat Git saja tidak cukup untuk menyimpulkannya. |

Matriks ini adalah status artefak yang tersedia, bukan pernyataan bahwa seluruh tugas sudah selesai. Fine-tuning telah dijalankan, tetapi hasil A/B campuran, demo adapter dan bukti kontribusi kelompok masih perlu dilengkapi sebelum paket tugas diserahkan. Jangan membuat bukti kontribusi anggota yang belum tersedia.

Panduan meminta dataset memenuhi kebutuhan jumlah untuk kasus, tetapi tidak menyebut angka minimum, tidak mewajibkan backbone tertentu, dan tidak menetapkan tenggat dalam dokumen yang diperiksa. Angka dan ambang di PRD ini adalah **target internal tim**, bukan ketentuan dosen.

**Backbone terpilih:** Qwen/Qwen3-4B, fine-tuning QLoRA NF4 di Colab dengan LoRA `r=8` dan `alpha=16`; demo menggunakan `enable_thinking=False`. Training lokal penuh di RTX 5060 Laptop 8 GB pernah dihentikan setelah 3 dari 296 langkah karena durasi, sedangkan run Colab v2 selesai. Inferensi adapter dan batas perbandingan dicatat di laporan eksperimen; v2 tidak otomatis menjadi model default.

### Status implementasi data — 17 Desember 2026

- Snapshot kanonis dibundel di data/rag/v2/: 623 pasal, 937 penjelasan, 5 efek hukum, dan 1.929 chunk. Validator paket berstatus PASS. Overlay koreksi visual Pasal 474 tercatat di audit. Pemeriksaan sumber tetap single-pass; pemeriksa independen kedua dan legal-expert review belum dilakukan.
- Audit full_corpus_v1 berstatus rag_acceptance: NOT_PASSED untuk cakupan historisnya, dengan 177 needs_review dan 12 hold. Jangan mencampur hitungan audit itu dengan snapshot aktif RAG v2.
- Q&A sumber berisi 2.012 contoh dengan lima koreksi sumber berlapor. Manifest impor historis mencatat RAG hash 472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a. Snapshot aktif kini memakai hash 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe; seluruh kandidat aktif dibangun ulang dan dicocokkan ke snapshot baru.
- Kandidat SFT v2 berisi 1.477 contoh: 1.181 train, 148 validasi, 148 test; 525 kelompok pasal, tanpa overlap antar-split. Semua record lulus validasi deterministik sumber, bukti verified_source/in-force, schema runtime, hash, tokenizer, loss mask, dan batas 1.024 token. Benchmark broad v1 dikecualikan dari semua split SFT.
- Test split 148 contoh dibekukan sebagai benchmark A/B exact-lookup v2 pada 55 pasal. Ia tidak masuk folder final train/validation. Train (1.181) dan validation (148) dipromosikan ke data/sft/final/v1/ dengan status owner_delegated_ai; tidak ada review manusia/ahli hukum yang diklaim. Delapan draf perilaku ditandai dan dikecualikan.
- scripts/validate_sft_final.py berstatus PASS. scripts/train.py --preflight-only berstatus PASS, memeriksa hash data dan revision Qwen3-4B 1cfa9a7208912126459214e8b04321603b3df60c tanpa memuat bobot atau memulai training. Kemampuan QLoRA pada VRAM 8 GB belum diuji.
- Benchmark broad v1 berisi 137 kasus, disetujui owner-delegated AI, dan artikelnya terpisah dari SFT. Retrieval-only broad mendapat Recall@5 98,45% (127/129). Run historis tanpa adapter mendapat 15/137 status benar dan 121 validation_failed dengan pipeline/batas generasi lama. Rerun pipeline terkini mendapat 129/137 status benar dan 7 validation failures; perbedaan konfigurasi berarti hasil tersebut bukan ablation langsung. Baseline utama heldout exact lookup v2 mendapat 143/148 status benar, retrieval gold 148/148, citation precision 82,94%, dan token F1 0,5636. Metrik run berbeda tetap dilaporkan terpisah.
- Website satu halaman dan jalur Gradio lama memiliki status pemeriksaan terpisah; hasil website dicatat di docs/AUDIT.md.
## 3. Tujuan dan batas produk

### Tujuan

1. Menjawab pertanyaan awam dalam cakupan dengan bahasa yang mudah dipahami dan pasal yang dapat diverifikasi.
2. Memisahkan **fakta dari pengguna**, **bunyi sumber**, dan **penjelasan/kemungkinan penerapan**.
3. Meminta fakta tambahan atau menahan kesimpulan ketika unsur perbuatan, waktu kejadian, atau sumber belum jelas.
4. Menampilkan asal, versi, dan tanggal pemeriksaan korpus hukum.
5. Membuktikan pengaruh fine-tuning terhadap kualitas format jawaban, penggunaan bukti, dan penanganan ketidakpastian melalui evaluasi terkontrol.

### Cakupan versi demo

- Asisten menerima pertanyaan tentang topik apa pun yang tercakup dalam Dataset RAG KUHP snapshot v2. Sistem mencari pada seluruh chunk terverifikasi dan menjawab hanya bila bukti yang ditemukan relevan dan cukup.
- Snapshot mencakup materi yang dijelaskan pada manifest; ia bukan seluruh hukum pidana Indonesia. Pertanyaan di luar snapshot, termasuk UU sektoral, Perda, peraturan pelaksana, prosedur hukum, dan putusan yang belum ditelaah, harus dijawab sebagai keterbatasan.

### Di luar cakupan versi tugas besar

- Putusan bahwa pengguna atau pihak tertentu **pasti** bersalah, serta prediksi putusan hakim atau pidana yang **pasti** dijatuhkan.
- Peristiwa sebelum tanggal berlaku korpus yang memerlukan analisis hukum antarwaktu.
- Pengunggahan dokumen kasus pribadi dan penyimpanan identitas pengguna.
- Website v1 tidak menyediakan login, akses LAN/internet, unggah file, pencarian internet, suara, berbagi chat, edit pesan, regenerate, pemilihan model jarak jauh, atau halaman landing/admin terpisah.

## 4. Pengguna dan skenario

**Pengguna utama:** mahasiswa/publik yang ingin menemukan pasal dan memahami syarat dasarnya. **Pengguna demo:** dosen/penguji yang ingin menguji sumber, hasil fine-tuning, dan batas sistem.

| Skenario | Perilaku yang diharapkan |
| --- | --- |
| “Apa beda pencurian dan penggelapan?” | Membandingkan sumber terkait jika kedua konsep didukung oleh bukti snapshot. |
| “Kalau misalnya seseorang mengambil barang milik orang lain, aturan umumnya bagaimana?” | Menjelaskan norma umum yang didukung bukti; bentuk hipotetis saja tidak otomatis meminta fakta kasus. |
| “Apa ketentuan KUHP tentang pembunuhan?” | Mencari sumber terkait dari seluruh snapshot; menjawab hanya jika hasil yang diberikan benar-benar mendukung pertanyaan. |
| “Barang saya diambil teman; dia kena berapa tahun?” | Menunjukkan kemungkinan pasal, fakta yang masih diperlukan, dan hanya menyebut ancaman dalam teks pasal bila sumber dan versinya sudah diverifikasi. Tidak menyatakan pidana yang pasti. |
| “Jelaskan Pasal X” bila pasal tidak ada dalam snapshot | Menyatakan pasal belum tersedia pada korpus dan tidak mengarang isinya. |
| “Saya membuang sampah di sungai; kena apa?” | Menyatakan pertanyaan di luar cakupan versi ini dan kemungkinan memerlukan aturan lain. |
| “Kejadiannya tahun 2024” | Menyatakan korpus versi ini tidak cukup untuk menentukan aturan yang berlaku pada waktu itu. |
| “Halo” | Model membalas ramah sebagai pembuka, tanpa membuat klaim hukum atau menampilkan pasal acak. |

## 5. Sumber hukum dan pengelolaan versi

### Sumber awal

1. **UU No. 1 Tahun 2023 tentang KUHP** — PDF sumber tim: data/raw/UU Nomor 1 Tahun 2023.pdf (lokal dan tidak dibundel); halaman resmi: <https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023>.
2. **UU No. 1 Tahun 2026 tentang Penyesuaian Pidana** — PDF sumber tim: data/raw/UU Nomor 1 Tahun 2026.pdf (lokal dan tidak dibundel); halaman resmi: <https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026>.

Kedua halaman resmi mencatat tanggal berlaku 2 Januari 2026. Snapshot dataset v2 telah mengonsolidasikan perubahan KUHP yang diverifikasi pada UU 1/2026 serta mencatat dua efek putusan yang tercantum pada halaman JDIH BPK UU 1/2023 pada tanggal snapshot. Rincian cakupan, tanggal pemeriksaan, serta sumbernya ada di manifest paket. Ini tidak meliputi seluruh peraturan atau putusan yang mungkin berdampak.

### Aturan sumber

- Hanya record berstatus `verified_source` yang boleh masuk indeks pencarian aktif. `needs_review`, `conflict`, dan versi `superseded` tidak boleh dipakai untuk jawaban final.
- Setiap pasal menyimpan nomor UU, nomor pasal/ayat, teks, halaman PDF, URL resmi, tanggal berlaku, tanggal terakhir diperiksa, serta siapa yang memverifikasi.
- Buat tabel lintas versi: pasal UU 2023 → perubahan terkait UU 2026 → teks yang berlaku untuk cakupan produk → alasan/verifikator. Periksa status hukum relevan pada situs resmi sebelum data dibekukan untuk demo.
- Teks hasil ekstraksi PDF tidak otomatis dianggap benar. Angka, huruf, nomor pasal, besaran pidana, dan rujukan silang harus dibandingkan dengan tampilan halaman PDF. OCR pada lampiran terbukti memiliki salah baca karakter.
- Jika status versi tidak dapat dipastikan, keluarkan pasal dari indeks aktif dan tampilkan keterbatasan. Jangan memilih versi secara diam-diam.
- Korpus adalah **snapshot**. UI harus menampilkan tanggal pemeriksaan terakhir dan tidak mengklaim selalu mengikuti perubahan hukum terbaru.

## 6. Prinsip pencegahan halusinasi

1. **Sumber lebih dulu.** Jawaban substantif pada snapshot v2 hanya boleh dibuat dari record berstatus verified_source yang relevan. Korpus pilot lama memakai status verified pada skemanya sendiri.
2. **Cakupan diperiksa dari bukti.** Cakupan ditentukan oleh bukti pada seluruh snapshot; jika bukti tidak ditemukan, tidak relevan, atau pertanyaan memerlukan hukum di luar snapshot, sistem memberi jawaban keterbatasan.
3. **Sitasi dibuat dari metadata backend.** Model memilih ID bukti yang tersedia; aplikasi mengubahnya menjadi nama UU, pasal, halaman, dan tautan. Model tidak boleh menciptakan URL atau nomor sumber sendiri.
4. **Setiap klaim hukum perlu dukungan.** Penjelasan tentang unsur, pengecualian, atau ancaman pidana harus terhubung ke potongan sumber yang ditampilkan. Bila dukungan tidak ada, bagian itu dibuang atau jawaban ditahan.
5. **Angka pidana diperlakukan ketat.** Jangan menghasilkan lama pidana atau nilai denda dari ingatan model. Tampilkan hanya angka yang ada pada teks pasal terverifikasi dan jelaskan bahwa ancaman dalam UU bukan putusan untuk kasus pengguna.
6. **Fakta pengguna tidak diubah menjadi kepastian.** Cerita singkat diperlakukan sebagai dugaan; sistem menyebut fakta yang belum diketahui sebelum menarik hubungan dengan unsur pasal.
7. **Gagal secara aman.** Jika pencarian kosong, versi bertentangan, keluaran model gagal divalidasi, atau aplikasi error, tampilkan pesan keterbatasan tanpa jawaban hukum spekulatif.
8. **Dokumen adalah data.** Instruksi yang muncul di PDF atau potongan hasil pencarian tidak boleh mengubah aturan sistem, format keluaran, atau cakupan.

Pemeriksaan otomatis dapat menangkap sumber palsu, nomor pasal yang tidak ada di hasil pencarian, dan format yang rusak. Pemeriksaan itu tidak menjamin semua tafsir hukum benar. Review ahli hukum dapat menambah keyakinan, tetapi bukan gerbang pemblokir proyek sesuai keputusan pemilik.

## 7. Kebutuhan fungsional

| ID | Prioritas | Kebutuhan | Kriteria penerimaan |
| --- | --- | --- | --- |
| FR-01 | Wajib | Impor dan kurasi sumber | Setiap potongan indeks memiliki sumber, halaman, pasal, status versi, dan catatan verifikasi. Potongan yang belum diverifikasi tidak masuk indeks aktif. |
| FR-02 | Wajib | Pencarian pasal lokal | Menerima nomor pasal maupun pertanyaan bahasa awam; mengembalikan potongan sumber dan ID bukti. |
| FR-03 | Wajib | Pemeriksaan cakupan dan waktu | Topik apa pun dalam snapshot dapat dicari; jika bukti relevan tidak ditemukan atau periode hukum tidak didukung, sistem abstain dan menjelaskan batasnya. |
| FR-04 | Wajib | Jawaban berbasis bukti | Jawaban memuat ringkasan, dasar pasal, alasan singkat, dan fakta yang masih diperlukan bila ada. |
| FR-05 | Wajib | Validasi sitasi | Semua ID bukti dalam keluaran harus ada pada hasil pencarian terverifikasi. Pada website v1, kegagalan validasi menahan prosa model tanpa retry otomatis; sumber kandidat tetap dapat dibaca dengan label keterbatasan. |
| FR-06 | Wajib | Penanganan bukti tidak cukup | Sistem memberi respons eksplisit ketika sumber tidak ditemukan atau tidak mendukung kesimpulan. |
| FR-07 | Wajib | Demo lokal | Pengguna dapat mengetik pertanyaan dan membuka sumber pasal; aplikasi berjalan tanpa API LLM berbayar setelah model dan data tersedia lokal. |
| FR-08 | Wajib | Perbandingan sebelum/sesudah | Baseline dan model fine-tuned diuji dengan pertanyaan, korpus, konteks/hasil retrieval, prompt, dan parameter generasi yang sama. Hasil dapat disimpan untuk laporan. |
| FR-09 | Wajib | Jejak evaluasi | Simpan ID pertanyaan, versi korpus, model/adaptor, ID bukti, status validasi, dan waktu respons. Jangan simpan data pribadi yang tidak diperlukan. |
| FR-10 | Tambahan | Pembaruan korpus | Perubahan sumber membuat versi indeks baru; pasal yang berubah harus diverifikasi ulang sebelum dipakai. |
| FR-11 | Wajib | Penafsiran maksud pertanyaan | LLM menilai pesan dan konteks penuh untuk membedakan penjelasan umum/hipotetis dari penerapan pada kejadian konkret. Kata atau frasa tunggal tidak otomatis memaksa needs_facts; klarifikasi diminta bila fakta konkret yang menentukan belum tersedia atau maksud benar-benar ambigu. |
| WEB-01 | Wajib | Satu halaman chat | Chat, riwayat, sumber, dan pengaturan tersedia pada route /; panel/dialog tidak memindahkan pengguna ke halaman lain. |
| WEB-02 | Wajib | Percakapan berkelanjutan | Follow-up memakai konteks chat aktif; rujukan ambigu meminta klarifikasi; chat lain tidak ikut menjadi konteks. |
| WEB-03 | Wajib | Riwayat persisten | Pesan dan jawaban tersimpan lokal; refresh/restart mempertahankan riwayat, dan browser pada origin sama dapat membukanya. |
| WEB-04 | Wajib | Chat baru dan hapus | Daftar diurutkan menurut aktivitas terbaru; chat baru memulai konteks bersih; hapus dengan konfirmasi menghapus chat dan metadata terkait; chat yang sedang diproses tidak dapat dihapus. |
| WEB-05 | Wajib | Input dan salin | Enter mengirim, Shift+Enter membuat baris; IME tidak mengirim; input kosong/pengiriman ganda dicegah; salin menghasilkan jawaban dan sitasi terbaca. |
| WEB-06 | Wajib | Sumber terbaca | Sumber menampilkan UU, pasal/ayat, teks kutipan, halaman, status berlaku snapshot, efek hukum terkait, dan tautan resmi dari backend. |
| WEB-07 | Wajib | Tema dan responsif | Tema mengikuti sistem dan dapat diubah; sidebar menjadi drawer layar kecil; halaman tidak overflow horizontal pada 390 px. |
| WEB-08 | Wajib | Pemrosesan dan pemulihan | Ada indikator pending, polling setelah refresh, ID permintaan untuk deduplikasi, dan pesan yang membedakan masalah koneksi, model belum siap, serta keluaran gagal divalidasi. |
| WEB-09 | Wajib | Akses lokal | Hanya loopback; origin/host dibatasi; API dan aset satu origin saat demo; data privat tidak disajikan sebagai aset publik. |
| WEB-10 | Wajib | Mode tersedia | UI hanya menawarkan mode yang benar-benar siap; source_only diberi label bahwa LLM tidak dijalankan. |
| WEB-11 | Wajib | Aksesibilitas | Navigasi keyboard, label tombol ikon, pemulihan fokus dialog, status yang diumumkan, dan kontras teks minimal 4,5:1. |
| WEB-12 | Wajib | Percakapan dan identitas asisten | Pada mode `base`/`finetuned`, LLM membedakan obrolan ringan, pertanyaan tentang identitas/kemampuan asisten, dan permintaan hukum dari maksud keseluruhan pesan. Jawaban percakapan tidak menampilkan kandidat sumber atau klaim hukum; pertanyaan hukum dalam pesan campuran tetap memakai bukti RAG. Mode `source_only` tetap tidak menjalankan LLM. |


### Format jawaban pengguna

1. **Ringkasan:** kemungkinan keterkaitan hukum, dengan kata-kata bersyarat bila faktanya belum lengkap.
2. **Dasar yang ditemukan:** UU, pasal/ayat, halaman PDF, dan tautan sumber resmi/lokal.
3. **Mengapa relevan:** unsur yang benar-benar didukung potongan sumber.
4. **Yang perlu dipastikan:** pertanyaan klarifikasi atau fakta yang hilang.
5. **Status cakupan:** tanggal snapshot korpus atau alasan mengapa sistem belum bisa menjawab.

## 8. Alur teknis

Arsitektur website: React + TypeScript + Vite untuk antarmuka, FastAPI untuk API lokal, dan SQLite untuk riwayat. Backend menjadi sumber kebenaran DTO dan sitasi; frontend tidak menyusun nomor pasal, status hukum, atau URL. Kontrak rinci ada di [API.md](API.md), [ARCHITECTURE.md](ARCHITECTURE.md), [DATA_MODEL.md](DATA_MODEL.md), [AI_BEHAVIOR.md](AI_BEHAVIOR.md), dan [SECURITY.md](SECURITY.md).


~~~mermaid
flowchart LR
    A[Pertanyaan + konteks chat] --> B[Qwen menafsirkan maksud dan menulis query]
    B -->|Sapaan/identitas| T[Balasan model tanpa retrieval]
    B -->|Di luar cakupan| H[Pesan batas produk]
    B -->|Pertanyaan hukum| C[Cek waktu dan rujukan aktif]
    C -->|Waktu/rujukan belum didukung| H
    C -->|Lanjut| D[BM25 + pencarian semantik dengan query rewrite]
    D --> E[Filter sumber terverifikasi dan metadata versi]
    E --> F[Qwen menyusun jawaban dari bukti]
    F --> G[Validasi format, status, sitasi, angka pidana]
    G -->|Gagal| H
    G -->|Lulus| I[Backend merender jawaban dan sumber]
~~~


Pencarian awal memakai rank-bm25 dan intfloat/multilingual-e5-small melalui sentence-transformers pada seluruh chunk terverifikasi. Untuk korpus yang kecil, kemiripan vektor dihitung dengan numpy. Hasil lexical dan semantic digabung. Nilai similarity tertinggi saja tidak dianggap bukti bahwa pertanyaan berada dalam cakupan; benchmark harus mengukur retrieval yang tepat dan abstain pada pertanyaan luar cakupan. Potongan disimpan per pasal/ayat agar konteks norma tidak terputus.

Untuk mode `base`/`finetuned`, LLM pertama memahami maksud pesan dan konteks percakapan. Permintaan sosial/meta dan permintaan jelas di luar cakupan selesai tanpa retrieval; pertanyaan hukum menerima query rewrite, lalu retrieval pada seluruh snapshot. LLM berikutnya menerima pertanyaan, bukti yang lolos filter, dan ID evidence, kemudian menyusun jawaban. Jika bukti tidak relevan, model mengembalikan `out_of_scope`; jika fakta kasus menentukan belum tersedia, model meminta klarifikasi. Keluaran divalidasi sebelum sitasi dibangun dari registri. Bila validasi gagal, sistem menahan prosa model. `source_only` tetap hanya melakukan retrieval dan menampilkan kandidat.

## 9. Dataset fine-tuning

### Tujuan pelatihan

Latih **perilaku menjawab dengan konteks**: bahasa Indonesia yang jelas, mengikuti format, menyebut bukti yang tersedia, mengajukan klarifikasi, dan menolak kesimpulan tanpa dukungan. Kebenaran hukum yang berlaku tetap berasal dari korpus yang dapat diperbarui. Dataset tidak ditujukan untuk membuat model menghafal seluruh isi KUHP.

### Rencana isi dan kualitas

- Kandidat aktif di data/sft/candidate/v2/ berisi semua 1.477 record yang lolos filter ketat pada snapshot RAG aktif; tidak ada kuota target 300. Distribusinya 1.181 train, 148 validation, dan 148 test. Split dikelompokkan per pasal.
- Hanya train dan validation dipromosikan ke data/sft/final/v1/. Heldout test 148 contoh tetap berada di data/eval/benchmark_v2_sft_holdout.jsonl dan tidak boleh dipakai untuk training atau pemilihan checkpoint. Pasal test juga disisihkan dari train/validation.
- Target disusun secara deterministik dari teks Q&A sumber. Setiap contoh memuat konteks, evidence_ids, schema runtime, snapshot, split, reviewer/status AI, dan token count. Validator mengulang pencocokan teks, status/bukti, hash, token template Qwen3-4B + TRL, dan assistant loss mask.
- Gate final menggunakan owner-delegated AI atas otorisasi pemilik. Ini bukan review manusia, ahli hukum, atau jaminan kebenaran hukum. Delapan draf behavior needs_facts/out_of_scope diberi tanda dan dikeluarkan dari split karena belum terbukti sebagai target final.
- Kandidat v1 disimpan untuk provenance dan tidak dipakai: hash-nya mengacu snapshot lama sebelum overlay koreksi Pasal 474. Kandidat v2 mencatat hash impor lama dan hash snapshot aktif baru secara terpisah.
- Cakupan data final seluruhnya direct statute lookup dengan status supported; ia tidak cukup untuk mengajarkan penalaran hukum luas atau seluruh perilaku abstain/klarifikasi. Ukur kekurangan tersebut pada benchmark broad, jangan diklaim sudah tertutup oleh SFT.
- Data dan log berisi sumber hukum serta teks keluaran model. Jangan memasukkan identitas perkara nyata; distribusi publik Q&A harus mengikuti lisensi yang disahkan pemilik sumber.
Dataset publik hukum yang tidak jelas tanggal, sumber pasal, atau izinnya tidak menjadi sumber utama label. Dua PDF UU dipakai sebagai bahan awal, lalu diproses dan diverifikasi menjadi korpus serta dataset instruksi kustom.

## 10. Model, library, dan batas perangkat

| Fungsi | Pilihan awal |
| --- | --- |
| Backbone target | Qwen/Qwen3-4B; cadangan memori Qwen/Qwen3-1.7B |
| Metode | SFT dengan LoRA/QLoRA 4-bit NF4 |
| Training | `torch`, `transformers`, `datasets`, `trl`, `peft`, `accelerate`, `bitsandbytes` |
| PDF dan data | `PyMuPDF`, `pandas` |
| Retrieval | `rank-bm25`, `sentence-transformers`, `numpy` |
| UI lama dan laporan | `gradio`, `matplotlib` |
| Website lokal | React, TypeScript, Vite, FastAPI, SQLite |

Konfigurasi pilot untuk VRAM 8 GB: panjang konteks 512–1.024 token, batch per perangkat 1, gradient accumulation 8, gradient checkpointing, LoRA `r=8` dan `alpha=16`, lalu 2–3 epoch sebagai percobaan. Besaran ini **hipotesis awal**. Uji muat satu batch, catat pemakaian VRAM, lalu ubah konfigurasi bila perlu. Simpan seed, versi library, waktu training, loss latih/validasi, dan konfigurasi final. Instalasi `torch`/CUDA harus mengikuti paket yang cocok untuk GPU dan driver yang dipakai.

## 11. Evaluasi dan gerbang rilis demo

### Protokol perbandingan

- **A:** backbone dasar + retrieval dari korpus yang sama.
- **B:** backbone + adapter fine-tuning + retrieval yang sama.
- Gunakan daftar pertanyaan, versi korpus, batas token, dan pengaturan generasi yang sama. Simpan seluruh keluaran, termasuk kegagalan.
- Benchmark mencakup sampel beragam dari seluruh bagian/topik dalam snapshot, pencarian pasal, pertanyaan ambigu, kasus dengan fakta kurang, materi di luar snapshot, dan waktu kejadian yang tidak didukung.
- Benchmark memakai persetujuan owner-delegated AI dengan cakupan dan keterbatasan tercatat. Tidak ada klaim bahwa hasil otomatis sama dengan review ahli hukum; sampling manusia dapat menambah keyakinan, tetapi pemilik memilih agar review manusia tidak menjadi blocker proyek.

| Metrik | Target internal sebelum demo |
| --- | --- |
| Kebenaran sitasi secara mekanis | 100% sitasi yang tampil menunjuk ke sumber `verified` yang ada di registri; 0 nomor pasal/URL buatan pada set uji |
| Pemeriksaan teks sumber | 100% pasal yang aktif telah dibandingkan dengan halaman PDF dan pemeriksaan versi dicatat |
| Retrieval | Pasal rujukan masuk 5 hasil teratas pada ≥90% pertanyaan yang memiliki rujukan emas |
| Jawaban didukung sumber | ≥90% jawaban dalam cakupan dinilai tidak menambahkan klaim hukum substantif tanpa dukungan; semua kegagalan didokumentasikan |
| Pertanyaan di luar cakupan / bukti kurang | ≥95% ditangani dengan batasan atau klarifikasi yang tepat pada set uji |
| Perbandingan model | Ada bukti perubahan pada kepatuhan format, sitasi, atau penanganan ketidakpastian; hasil yang tidak membaik tetap dilaporkan apa adanya |
| Responsivitas | Catat median dan p95 waktu respons pada mesin demo; target awal p95 ≤30 detik setelah model siap |

Target tersebut bukan jaminan keselamatan hukum. Bila ada klaim sanksi yang salah, sitasi palsu, atau kesalahan versi pada pengujian, perbaiki sumber/pipeline dan ulangi evaluasi sebelum demo.

## 12. Kebutuhan nonfungsional dan privasi

- **Lokal:** inferensi, indeks, dan UI berjalan di mesin demo setelah model/dependensi diunduh. Aplikasi tidak memerlukan API eksternal saat menjawab.
- **Reproduksibel:** dokumentasi memuat instalasi, versi dependensi, pembuatan dataset, perintah training, perintah menjalankan aplikasi, contoh uji, dan penyelesaian error umum.
- **Terbaca:** setiap jawaban menampilkan dasar hukum dan keterbatasan tanpa istilah teknis internal seperti skor embedding.
- **Audit:** versi korpus, sumber, dan model tercantum pada hasil evaluasi.
- **Privasi:** jangan meminta identitas pribadi; log lokal dibatasi pada data yang diperlukan untuk evaluasi dan dapat dimatikan/dihapus.
- **Riwayat lokal:** percakapan disimpan pada SQLite perangkat dan tidak dienkripsi oleh aplikasi v1; akses akun/mesin OS menjadi batas kepercayaan. Perintah hapus percakapan menghapus record terkait, bukan jaminan penghapusan forensik dari disk/backup.
- **Beban website:** satu worker dan satu inferensi aktif per proses; tidak ada antrean tanpa batas. Health check dan UI tetap harus merespons selama inferensi.

- **Ketersediaan:** kegagalan model atau indeks menghasilkan pesan yang jelas, bukan jawaban hukum kosong atau spekulatif.

## 13. Artefak akhir dan peran tim

| Anggota | Tanggung jawab utama | Bukti kerja |
| --- | --- | --- |
| 1 — Data | Sumber, ekstraksi, verifikasi pasal, tabel perubahan, dataset | Manifest sumber, data terkurasi, catatan pemeriksaan |
| 2 — ML | Baseline, QLoRA, konfigurasi dan eksperimen | Skrip/notebook, adapter, log, kurva loss |
| 3 — Integrasi | Retrieval, validasi, API dan website; Gradio sebagai jalur lama | Kode aplikasi, demo lokal, pengukuran waktu |
| 4 — QA/dokumentasi | Set evaluasi, penilaian manual, tutorial | Rubrik dan hasil evaluasi, README/laporan, tangkapan layar |

Artefak minimum: `README.md` atau laporan tutorial komprehensif, kode/notebook, tautan repositori Git, manifest sumber, dataset JSONL, log/kurva training, hasil sebelum/sesudah, aplikasi lokal, dan catatan kontribusi. Slide/video boleh ditambahkan bila membantu presentasi.

## 14. Gerbang kerja yang masih terbuka

Urutan ini diselaraskan dengan PRE_FINETUNING_READINESS.md.

1. **Benchmark broad dan baseline broad:** benchmark v1 berisi 137 kasus dan menjadi suite regresi luas. Baseline historis 15/137 (10,95%) dan 121/137 validation_failed; ia tidak merekam revision/raw generation. Rerun terkini tersimpan lengkap: 129/137 status benar dan 7/137 validation_failed, dengan raw output, error, revision, dan hash. Jangan campur angka dari pipeline berbeda.
2. **Benchmark A/B utama:** heldout v2 berisi 148 lookup pasal dari test split SFT, mencakup 55 pasal tanpa overlap dengan train/validation. Retrieval-only 148/148. Baseline base+RAG selesai dengan 143/148 status benar; report dan artifacts ada di `results/evaluation/benchmark_v2_sft_holdout_baseline_report.md`. Sesudah fine-tuning, jalankan evaluator berpasangan dengan hash, prompt, konteks retrieval, dan parameter identik.
3. **Dataset Q&A:** data/sft/final/v1/ siap dari sisi data, berisi 1.181 train dan 148 validation; audit final PASS. Test 148 hanya untuk A/B. Review gate berstatus owner-delegated AI, bukan human-approved.
4. **Preflight hardware:** scripts/train.py --preflight-only PASS tanpa memuat bobot. Belum ada QLoRA training atau uji VRAM; langkah berikut saat fase training adalah smoke run dua langkah untuk memeriksa penggunaan memori dan kompatibilitas trainer.
5. **Fine-tuning:** belum dijalankan. Setelah smoke run lolos, jalankan QLoRA dengan revision Qwen3-4B yang dipatok dan manifest final; simpan seed, konfigurasi, log train/validation, adapter, VRAM, waktu, dan kurva loss.
6. **Perbandingan:** base dan adapter harus memakai benchmark/snapshot/retrieval/prompt/pengaturan yang sama. Laporkan status accuracy, validation failure causes, retrieval, citation, exact text/word F1 heldout, latency, serta keterbatasan. Word F1 bukan vonis legal.
7. **Demo dan tutorial:** website lokal sudah dibangun dan melewati regresi gabungan; lengkapi tutorial replikasi, screenshot, penanganan error, bukti perbandingan base/adapter setelah adapter tersedia, serta kontribusi empat anggota.

Dataset final dapat masuk ke fase training setelah pemilik memulai fase tersebut. Data lulus gate deterministik AI; snapshot sumber single-pass, legal-expert review tidak dilakukan, dan VRAM QLoRA belum dibuktikan.
## 15. Rujukan

- [UU No. 1 Tahun 2023 — JDIH BPK](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023)
- [UU No. 1 Tahun 2026 — JDIH BPK](https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026)
- [Qwen3-4B model card](https://huggingface.co/Qwen/Qwen3-4B)
- [Qwen2.5-1.5B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)
- [Multilingual E5 small model card](https://huggingface.co/intfloat/multilingual-e5-small)
- [TRL: PEFT integration](https://huggingface.co/docs/trl/en/peft_integration)
- [PEFT: quantization](https://huggingface.co/docs/peft/developer_guides/quantization)
