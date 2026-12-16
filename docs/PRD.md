# PRD — Asisten Hukum KUHP Lokal

**Status:** Spesifikasi website disetujui; website belum diimplementasikan. Korpus RAG v2, indeks, kode Gradio dan integrasi snapshot tersedia; inferensi end-to-end belum diverifikasi pada checkout ini; dataset SFT final belum disiapkan.
**Versi:** 0.4
**Pembaruan:** 16 Desember 2026
**Pemilik:** Kelompok tugas besar (4 anggota)

## 1. Ringkasan produk

Asisten Hukum KUHP Lokal adalah aplikasi tanya jawab berbahasa Indonesia untuk mencari dan memahami materi yang tercakup dalam seluruh Dataset RAG KUHP snapshot. Pertanyaan dapat memakai bahasa awam atau menyebut nomor pasal; sistem hanya menyusun jawaban jika hasil retrieval memberi bukti yang relevan dan cukup.

Antarmuka target adalah website satu halaman berbahasa Indonesia, berjalan lokal tanpa login. Tampilan terinspirasi pola ChatGPT: sidebar percakapan, area chat di tengah, kolom pesan, tema terang/gelap, dan sumber pasal yang dapat diperluas. Riwayat disimpan di database lokal dan digunakan untuk memahami pertanyaan lanjutan. Website ini belum tersedia dalam kode.

Peta acuan implementasi ada di [README.md](../README.md). PRD memiliki kebutuhan dan kriteria penerimaan; [DESIGN.md](DESIGN.md) memiliki spesifikasi interaksi, [API.md](API.md) memiliki kontrak jaringan, dan [DATA_MODEL.md](DATA_MODEL.md) memiliki skema penyimpanan. Catatan keputusan ada di [DECISIONS.md](DECISIONS.md).

Produk ini adalah **alat informasi dan pembelajaran**, bukan penentu kesalahan seseorang, penasihat hukum pribadi, atau pengganti pemeriksaan fakta oleh ahli hukum. Sasaran teknis utamanya adalah mengurangi jawaban hukum yang dikarang melalui kurasi sumber, pembatasan cakupan, pemeriksaan sitasi, dan kemampuan menyatakan bahwa bukti belum cukup. Tidak ada klaim bahwa sistem dapat menghilangkan seluruh halusinasi.

Proyek juga harus memenuhi tugas besar: menyiapkan dataset kustom, melakukan fine-tuning local LLM, mendemokan model secara lokal, membandingkan hasil sebelum dan sesudah fine-tuning, dan menyediakan tutorial yang dapat direplikasi.

## 2. Dasar tugas dan keputusan awal

Panduan proyek yang digunakan sebagai dasar PRD adalah Panduan Proyek 2 - Local LLM.docx yang diberikan tim; dokumen tersebut tidak dibundel di repo.

| Komponen penilaian | Bobot | Bukti yang harus tersedia |
| --- | ---: | --- |
| Tutorial | 25% | README/laporan langkah demi langkah, arsitektur, tangkapan layar, cara mengatasi kesalahan |
| Dataset | 20% | Dataset kustom bersih yang memenuhi kebutuhan jumlah untuk kasus, format JSONL/tokenized, analisis dan proses pemeriksaan data |
| Fine-tuning | 25% | Konfigurasi LoRA/QLoRA, log, kurva loss, checkpoint/adapter, penjelasan hasil |
| Deployment dan demo | 20% | Aplikasi lokal yang bisa dicoba, contoh perbandingan sebelum/sesudah |
| Kontribusi kelompok | 10% | Peran dan bukti kerja keempat anggota |

Panduan meminta dataset memenuhi kebutuhan jumlah untuk kasus, tetapi tidak menyebut angka minimum, tidak mewajibkan backbone tertentu, dan tidak menetapkan tenggat dalam dokumen yang diperiksa. Angka dan ambang di PRD ini adalah **target internal tim**, bukan ketentuan dosen.

**Backbone target:** Qwen/Qwen3-4B, fine-tuning QLoRA 4-bit, dengan enable_thinking=False saat demo. **Cadangan memori:** Qwen/Qwen3-1.7B; Qwen/Qwen2.5-1.5B-Instruct tetap alternatif. Catatan persiapan sebelumnya menyebut RTX 5060 Laptop dengan VRAM 8 GB dan unduhan model; folder .models/ tidak ada pada checkout yang diperiksa saat penyusunan panduan website. Ketersediaan bobot, kemampuan inferensi, dan kemampuan training harus dibuktikan pada mesin demo. Pemilihan dan kapasitas final dicatat dari hasil uji.

### Status implementasi data — 16 Desember 2026

- Snapshot dataset kanonis dibundel di `data/rag/v2/`; 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.928 chunk. Validator paket berstatus PASS. Cakupan dan batas ada di `data/rag/v2/README.md` dan `manifest.json`; repo dataset asal tetap menyimpan artefak audit/rebuild.
- Scope recuration v2 mencatat 1.759 target verified_source dan nol needs_review dalam scope tersebut. Ini status sumber/pemetaan, bukan verifikasi otomatis untuk jawaban Q&A fine-tuning. Pemeriksaan sumber snapshot masih single-pass; pemeriksa independen kedua belum tercatat.
- Audit full_corpus_v1 tetap rag_acceptance: NOT_PASSED dengan 177 needs_review dan 12 hold untuk scope historisnya. Jangan campur angka audit tersebut dengan snapshot RAG v2.
- Indeks BM25 + intfloat/multilingual-e5-small dibundel pada `data/rag/v2/index/`. Smoke retrieval sebelumnya sudah dicatat, tetapi benchmark retrieval independen belum selesai.
- Dataset Q&A SFT final sengaja belum dibuat; folder data/sft/final/v1/ hanya berisi README placeholder. Data Q&A pilot yang lama telah dihapus karena tidak digunakan; tidak ada Q&A fine-tuning aktif.
- Benchmark lama berisi 12 pertanyaan yang sudah dipakai untuk diagnosis; bukan test set final yang belum tersentuh. Evaluator masih memakai korpus pilot, sedangkan aplikasi default memakai SnapshotAssistant.
- UI Gradio dan jalur integrasi model tersedia dalam kode (app.py dan src/), tetapi belum dijalankan end-to-end. Training dan perbandingan base/adaptor belum dilakukan. Lihat [PRE_FINETUNING_READINESS.md](PRE_FINETUNING_READINESS.md) untuk gerbang persiapan terbaru.
- Frontend khusus, API percakapan, database riwayat, konteks lintas pesan, dan pengamanan origin/host website masih direncanakan. Semua kontrak dalam dokumen website adalah target implementasi, bukan kemampuan yang sudah berjalan.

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
- Website v1 tidak mencakup login, akses LAN/internet, unggah file, pencarian internet, suara, berbagi chat, edit pesan, regenerate, atau pemilihan model jarak jauh. Tidak ada halaman landing, dashboard, atau admin terpisah.

### Penyimpanan percakapan lokal

Riwayat chat disimpan otomatis sampai pengguna menghapus percakapan. Tidak ada profil identitas, tetapi teks yang diketik pengguna tetap dapat memuat informasi pribadi. UI menjelaskan penyimpanan lokal, menyarankan skenario tanpa identitas, dan menyediakan hapus percakapan beserta seluruh pesannya. Log operasional terpisah dari riwayat dan tidak menyimpan isi chat secara default.

## 4. Pengguna dan skenario

**Pengguna utama:** mahasiswa/publik yang ingin menemukan pasal dan memahami syarat dasarnya. **Pengguna demo:** dosen/penguji yang ingin menguji sumber, hasil fine-tuning, dan batas sistem.

| Skenario | Perilaku yang diharapkan |
| --- | --- |
| “Apa beda pencurian dan penggelapan?” | Membandingkan sumber terkait jika kedua konsep didukung oleh bukti snapshot. |
| “Apa ketentuan KUHP tentang pembunuhan?” | Mencari sumber terkait dari seluruh snapshot; menjawab hanya jika hasil yang diberikan benar-benar mendukung pertanyaan. |
| “Barang saya diambil teman; dia kena berapa tahun?” | Menunjukkan kemungkinan pasal, fakta yang masih diperlukan, dan hanya menyebut ancaman dalam teks pasal bila sumber dan versinya sudah diverifikasi. Tidak menyatakan pidana yang pasti. |
| “Jelaskan Pasal X” bila pasal tidak ada dalam snapshot | Menyatakan pasal belum tersedia pada korpus dan tidak mengarang isinya. |
| “Saya membuang sampah di sungai; kena apa?” | Menyatakan pertanyaan di luar cakupan versi ini dan kemungkinan memerlukan aturan lain. |
| “Kejadiannya tahun 2024” | Menyatakan korpus versi ini tidak cukup untuk menentukan aturan yang berlaku pada waktu itu. |

## 5. Sumber hukum dan pengelolaan versi

### Sumber awal

1. **UU No. 1 Tahun 2023 tentang KUHP** — PDF sumber tim: data/raw/UU Nomor 1 Tahun 2023.pdf (lokal dan tidak dibundel); halaman resmi: <https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023>.
2. **UU No. 1 Tahun 2026 tentang Penyesuaian Pidana** — PDF sumber tim: data/raw/UU Nomor 1 Tahun 2026.pdf (lokal dan tidak dibundel); halaman resmi: <https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026>.

Menurut metadata paket sumber, tanggal berlaku cakupan adalah 2 Januari 2026. Snapshot dataset v2 mencatat konsolidasi perubahan KUHP serta efek putusan/pencabutan sesuai manifest paket. Rincian cakupan, tanggal pemeriksaan, serta sumbernya ada di [manifest snapshot](../data/rag/v2/manifest.json). Dokumen website tidak memverifikasi ulang status hukum terkini dan tidak memperluas cakupan paket.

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

Pemeriksaan otomatis dapat menangkap sumber palsu, nomor pasal yang tidak ada di hasil pencarian, dan format yang rusak. Pemeriksaan itu tidak dapat menjamin semua penafsiran hukum benar; evaluasi manusia tetap wajib.

## 7. Kebutuhan fungsional

| ID | Prioritas | Kebutuhan | Kriteria penerimaan |
| --- | --- | --- | --- |
| FR-01 | Wajib | Impor dan kurasi sumber | Setiap potongan indeks memiliki sumber, halaman, pasal, status versi, dan catatan verifikasi. Potongan yang belum diverifikasi tidak masuk indeks aktif. |
| FR-02 | Wajib | Pencarian pasal lokal | Menerima nomor pasal maupun pertanyaan bahasa awam; mengembalikan potongan sumber dan ID bukti. |
| FR-03 | Wajib | Pemeriksaan cakupan dan waktu | Topik apa pun dalam snapshot dapat dicari; jika bukti relevan tidak ditemukan atau periode hukum tidak didukung, sistem abstain dan menjelaskan batasnya. |
| FR-04 | Wajib | Jawaban berbasis bukti | Jawaban memuat ringkasan, dasar pasal, alasan singkat, dan fakta yang masih diperlukan bila ada. |
| FR-05 | Wajib | Validasi sitasi | Semua ID bukti dalam keluaran harus ada pada hasil pencarian terverifikasi. Pada website v1, kegagalan validasi menahan jawaban model tanpa retry generasi otomatis; sumber tetap dapat dibaca dengan label keterbatasan. |
| FR-06 | Wajib | Penanganan bukti tidak cukup | Sistem memberi respons eksplisit ketika sumber tidak ditemukan atau tidak mendukung kesimpulan. |
| FR-07 | Wajib | Demo lokal | Pengguna dapat mengetik pertanyaan dan membuka sumber pasal; aplikasi berjalan tanpa API LLM berbayar setelah model dan data tersedia lokal. |
| FR-08 | Wajib | Perbandingan sebelum/sesudah | Baseline dan model fine-tuned diuji dengan pertanyaan, korpus, konteks/hasil retrieval, prompt, dan parameter generasi yang sama. Hasil dapat disimpan untuk laporan. |
| FR-09 | Wajib | Jejak evaluasi | Simpan ID pertanyaan, versi korpus, model/adaptor, ID bukti, status validasi, dan waktu respons. Jangan simpan data pribadi yang tidak diperlukan. |
| FR-10 | Tambahan | Pembaruan korpus | Perubahan sumber membuat versi indeks baru; pasal yang berubah harus diverifikasi ulang sebelum dipakai. |
| WEB-01 | Wajib | Satu halaman chat | Chat, riwayat, sumber, dan pengaturan tersedia pada route /; dialog/panel tidak memindahkan pengguna ke halaman lain. |
| WEB-02 | Wajib | Percakapan berkelanjutan | Pertanyaan lanjutan memakai riwayat milik percakapan aktif; rujukan ambigu meminta klarifikasi; percakapan lain tidak ikut menjadi konteks. |
| WEB-03 | Wajib | Riwayat persisten | Pesan dan jawaban tersimpan lokal; refresh, restart aplikasi, dan pergantian browser pada origin yang sama dapat membuka riwayat setelah backend tersedia. |
| WEB-04 | Wajib | Chat baru dan hapus | Chat baru mulai dengan konteks kosong; daftar berurutan aktivitas terbaru; hapus dengan konfirmasi menghapus pesan dan metadata terkait. Percakapan aktif diproses tidak dapat dihapus sampai selesai. |
| WEB-05 | Wajib | Input dan salin | Enter mengirim, Shift+Enter membuat baris; komposisi IME tidak mengirim; input kosong/pengiriman ganda dicegah; salin menghasilkan teks jawaban dan sitasi terbaca. |
| WEB-06 | Wajib | Sumber terbaca | Jawaban memuat tanggal snapshot, label pasal/penjelasan, teks, halaman, status hukum, efek terkait, dan tautan resmi dari backend. |
| WEB-07 | Wajib | Tema dan responsif | Pilihan awal mengikuti sistem; pilihan tema disimpan per browser; sidebar menjadi drawer di layar kecil; tidak ada scroll horizontal halaman pada lebar 390 px. |
| WEB-08 | Wajib | Pemrosesan dan pemulihan | Indikator pending, polling setelah refresh, identitas permintaan untuk deduplikasi, dan pesan error membedakan koneksi, kesiapan model, serta kegagalan validasi bukti. |
| WEB-09 | Wajib | Akses lokal | Hanya loopback; origin/host dibatasi; API dan aset satu origin saat demo; riwayat, model, dan file konfigurasi tidak dapat diakses sebagai aset publik. |
| WEB-10 | Wajib | Ketersediaan mode | UI hanya menawarkan base, finetuned, atau source_only yang benar-benar siap; source_only menyatakan belum menjalankan LLM. |
| WEB-11 | Wajib | Aksesibilitas | Navigasi keyboard lengkap, label tombol ikon, fokus dialog kembali ke pemicu, status diumumkan secara wajar, dan kontras teks minimal 4,5:1. |

### Format jawaban pengguna

1. **Ringkasan:** kemungkinan keterkaitan hukum, dengan kata-kata bersyarat bila faktanya belum lengkap.
2. **Dasar yang ditemukan:** UU, pasal/ayat, halaman PDF, dan tautan sumber resmi/lokal.
3. **Mengapa relevan:** unsur yang benar-benar didukung potongan sumber.
4. **Yang perlu dipastikan:** pertanyaan klarifikasi atau fakta yang hilang.
5. **Status cakupan:** tanggal snapshot korpus atau alasan mengapa sistem belum bisa menjawab.

## 8. Alur teknis

Arsitektur target website: React + TypeScript + Vite, FastAPI, dan SQLite lokal. Frontend membaca kontrak terstruktur, tidak memakai HTML render Gradio. Lihat [ARCHITECTURE.md](ARCHITECTURE.md) dan [AI_BEHAVIOR.md](AI_BEHAVIOR.md). Diagram berikut menggambarkan bagian AI/RAG; pengelolaan percakapan dan pemrosesan asinkron berada pada lapisan layanan website.

~~~mermaid
flowchart LR
    A[Pertanyaan] --> B[Cek tanggal dan validitas input]
    B -->|Waktu tidak didukung| H[Jawaban keterbatasan]
    B -->|Layak dicari| C[BM25 + pencarian semantik di seluruh snapshot]
    C --> D[Filter sumber terverifikasi dan metadata versi]
    D --> E[LLM menilai relevansi bukti dan menyusun status/jawaban]
    E -->|out_of_scope| H
    E -->|supported atau needs_facts| F[Validasi format, status, sitasi, angka pidana]
    F -->|Gagal| H
    F -->|Lulus| G[Backend merender jawaban dan sumber]
~~~


Pencarian awal memakai rank-bm25 dan intfloat/multilingual-e5-small melalui sentence-transformers pada seluruh chunk terverifikasi. Untuk korpus yang kecil, kemiripan vektor dihitung dengan numpy. Hasil lexical dan semantic digabung. Nilai similarity tertinggi saja tidak dianggap bukti bahwa pertanyaan berada dalam cakupan; benchmark harus mengukur retrieval yang tepat dan abstain pada pertanyaan luar cakupan. Potongan disimpan per pasal/ayat agar konteks norma tidak terputus.

LLM menerima pertanyaan, kandidat konteks dari seluruh snapshot, dan ID bukti. Model harus memeriksa apakah konteks benar-benar menjawab pertanyaan. Jika tidak, model mengembalikan status out_of_scope tanpa ID bukti; backend mengubahnya menjadi pesan keterbatasan tetap. Jika konteks mendukung topik tetapi fakta pengguna belum cukup, model meminta klarifikasi. Keluaran lain divalidasi sebelum sitasi dibangun dari registri. Bila validasi gagal, sistem menahan jawaban.

## 9. Dataset fine-tuning

### Tujuan pelatihan

Latih **perilaku menjawab dengan konteks**: bahasa Indonesia yang jelas, mengikuti format, menyebut bukti yang tersedia, mengajukan klarifikasi, dan menolak kesimpulan tanpa dukungan. Kebenaran hukum yang berlaku tetap berasal dari korpus yang dapat diperbarui. Dataset tidak ditujukan untuk membuat model menghafal seluruh isi KUHP.

### Rencana isi dan kualitas

- Target awal sekitar **300 contoh terkurasi** (sekitar 240 latih, 30 validasi, 30 uji). Jumlah akhir mengikuti kualitas dan kapasitas tim.
- Jenis contoh mencakup topik yang tersebar pada seluruh snapshot KUHP, pencarian nomor pasal, perbandingan, skenario dengan fakta kurang, pertanyaan di luar snapshot, dan periode hukum yang tidak didukung.
- Setiap contoh memuat `id`, `messages` atau `question/context/answer`, `evidence_ids`, `topic`, `answerability`, `source_version`, `split`, dan `reviewed_by`.
- Draf dapat dibuat dari template atau dibantu model, tetapi **semua contoh final harus diperiksa terhadap sumber oleh anggota tim**. Catat jumlah yang dibuat, ditolak, diperbaiki, dan alasan penolakannya.
- Hilangkan duplikat dan parafrasa yang terlalu mirip lintas split. Dataset evaluasi akhir ditulis terpisah dan tidak digunakan untuk memilih checkpoint berdasarkan isi jawabannya.
- Gunakan skenario rekaan; jangan memasukkan nama, kontak, atau detail perkara pribadi yang nyata.

Dataset publik hukum yang tidak jelas tanggal, sumber pasal, atau izinnya tidak menjadi sumber utama label. Dua PDF UU dipakai sebagai bahan awal, lalu diproses dan diverifikasi menjadi korpus serta dataset instruksi kustom.

## 10. Model, library, dan batas perangkat

| Fungsi | Pilihan awal |
| --- | --- |
| Backbone target | Qwen/Qwen3-4B; cadangan memori Qwen/Qwen3-1.7B |
| Metode | SFT dengan LoRA/QLoRA 4-bit NF4 |
| Training | `torch`, `transformers`, `datasets`, `trl`, `peft`, `accelerate`, `bitsandbytes` |
| PDF dan data | `PyMuPDF`, `pandas` |
| Retrieval | `rank-bm25`, `sentence-transformers`, `numpy` |
| UI saat ini dan laporan | `gradio`, `matplotlib` |
| Website target, belum diimplementasikan | React, TypeScript, Vite, FastAPI, SQLite |

Konfigurasi pilot untuk VRAM 8 GB: panjang konteks 512–1.024 token, batch per perangkat 1, gradient accumulation 8, gradient checkpointing, LoRA `r=8` dan `alpha=16`, lalu 2–3 epoch sebagai percobaan. Besaran ini **hipotesis awal**. Uji muat satu batch, catat pemakaian VRAM, lalu ubah konfigurasi bila perlu. Simpan seed, versi library, waktu training, loss latih/validasi, dan konfigurasi final. Instalasi `torch`/CUDA harus mengikuti paket yang cocok untuk GPU dan driver yang dipakai.

## 11. Evaluasi dan gerbang rilis demo

### Protokol perbandingan

- **A:** backbone dasar + retrieval dari korpus yang sama.
- **B:** backbone + adapter fine-tuning + retrieval yang sama.
- Gunakan daftar pertanyaan, versi korpus, batas token, dan pengaturan generasi yang sama. Simpan seluruh keluaran, termasuk kegagalan.
- Benchmark mencakup sampel beragam dari seluruh bagian/topik dalam snapshot, pencarian pasal, pertanyaan ambigu, kasus dengan fakta kurang, materi di luar snapshot, dan waktu kejadian yang tidak didukung.
- Dua anggota menilai sampel jawaban dengan rubrik yang sama; perbedaan penilaian dibahas dan dicatat.

| Metrik | Target internal sebelum demo |
| --- | --- |
| Kebenaran sitasi secara mekanis | 100% sitasi yang tampil menunjuk ke sumber `verified_source` pada snapshot aktif; jalur pilot memakai `verified` pada skemanya sendiri; 0 nomor pasal/URL buatan pada set uji |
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
- **Riwayat:** database lokal tidak terenkripsi oleh aplikasi v1; akses mesin/akun OS adalah batas kepercayaan. Hapus chat menghapus record aplikasi, bukan jaminan penghapusan forensik pada disk atau backup.
- **Beban:** satu inferensi aktif per proses, satu worker server, tanpa antrean tanpa batas. UI dan health check tetap merespons saat inferensi berlangsung.
- **Ketersediaan:** kegagalan model atau indeks menghasilkan pesan yang jelas, bukan jawaban hukum kosong atau spekulatif.

## 13. Artefak akhir dan peran tim

| Anggota | Tanggung jawab utama | Bukti kerja |
| --- | --- | --- |
| 1 — Data | Sumber, ekstraksi, verifikasi pasal, tabel perubahan, dataset | Manifest sumber, data terkurasi, catatan pemeriksaan |
| 2 — ML | Baseline, QLoRA, konfigurasi dan eksperimen | Skrip/notebook, adapter, log, kurva loss |
| 3 — Integrasi | Retrieval, validasi, API dan website; Gradio sebagai demo lama | Kode aplikasi, demo lokal, pengukuran waktu |
| 4 — QA/dokumentasi | Set evaluasi, penilaian manual, tutorial | Rubrik dan hasil evaluasi, README/laporan, tangkapan layar |

Artefak minimum: `README.md` atau laporan tutorial komprehensif, kode/notebook, tautan repositori Git, manifest sumber, dataset JSONL, log/kurva training, hasil sebelum/sesudah, aplikasi lokal, dan catatan kontribusi. Slide/video boleh ditambahkan bila membantu presentasi.

## 14. Gerbang kerja yang masih terbuka

Urutan berikut adalah checklist aktif dan harus konsisten dengan [PRE_FINETUNING_READINESS.md](PRE_FINETUNING_READINESS.md).

Jalur pembangunan website mengikuti [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) dan dapat dimulai dengan generator tiruan tanpa training. Selesainya website tidak menutup gerbang ML di bawah. Training tetap mengikuti gerbang dan instruksi yang sudah berlaku.

1. **Evaluator dan benchmark.** Selaraskan evaluator dengan SnapshotAssistant dan buat benchmark independen yang mencakup ragam materi di seluruh snapshot serta pertanyaan di luar cakupannya.
2. **Baseline.** Jalankan Qwen3-4B dasar + snapshot RAG v2 pada benchmark beku. Simpan jawaban, konteks/ID bukti, prompt, konfigurasi, revision, dan latensi sebelum fine-tuning.
3. **Dataset Q&A final.** Setelah baseline tersimpan, susun data berkonteks, review setiap jawaban, deduplikasi, kelompokkan parafrasa sebelum split, dan validasi. Dataset final saat ini sengaja kosong; target sekitar 300 contoh (240/30/30) hanya target internal.
4. **Gerbang training.** Pastikan skema, bukti, status versi, split, dan hash lulus; kunci lingkungan dan lakukan smoke test satu batch hanya setelah dataset lolos dan ada instruksi untuk memulai training.
5. **Fine-tuning.** Jalankan QLoRA pada dataset final yang disetujui. Simpan konfigurasi, seed, log train/validation, adapter, dan kurva loss.
6. **Perbandingan.** Evaluasi model ber-adapter pada benchmark, snapshot, retrieval/context, prompt, dan parameter generasi yang sama dengan baseline. Laporkan hasil baik maupun tidak membaik.
7. **Demo dan tutorial.** Integrasikan aplikasi lokal, dokumentasikan langkah replikasi, screenshot/ilustrasi, penanganan error, dan kontribusi empat anggota.

Data Q&A pilot lama telah dihapus; dataset final tetap kosong dan benchmark baru belum dibuat. Tidak ada model yang dimuat, aplikasi yang dijalankan, atau training yang dilakukan dalam pembaruan dokumentasi ini.

Detail gerbang dan status terkini ada di [PRE_FINETUNING_READINESS.md](PRE_FINETUNING_READINESS.md).

## 15. Rujukan

- [UU No. 1 Tahun 2023 — JDIH BPK](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023)
- [UU No. 1 Tahun 2026 — JDIH BPK](https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026)
- [Qwen3-4B model card](https://huggingface.co/Qwen/Qwen3-4B)
- [Qwen2.5-1.5B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)
- [Multilingual E5 small model card](https://huggingface.co/intfloat/multilingual-e5-small)
- [TRL: PEFT integration](https://huggingface.co/docs/trl/en/peft_integration)
- [PEFT: quantization](https://huggingface.co/docs/peft/developer_guides/quantization)
