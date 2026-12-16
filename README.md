# Asisten Hukum KUHP Lokal

Proyek tugas besar Local LLM untuk membangun asisten informasi KUHP berbahasa Indonesia berbasis **website chat satu halaman lokal** (`http://127.0.0.1:8000`) tanpa login, dilengkapi riwayat persisten SQLite, konteks percakapan multi-turn, sumber pasal lengkap, tema terang/gelap, dan pembatasan akses lokal.

**Status singkat:** Website (Tahap 0–4: antarmuka `web/` + `web/dist/`, backend `src/kuhp_assistant/web/`, SQLite, retrieval `source_only`, integrasi `Qwen/Qwen3-4B` `base`, keamanan `T-11`, serta penerimaan end-to-end) telah lulus pengujian aplikasi lokal. **Jalur eksperimen ML dan kualitas hukum tetap terbuka:** dataset SFT final, adapter `--adapter`, benchmark independen (`T-16`), dan peninjauan hukum oleh manusia (`LEGAL-01`) belum dilakukan. Gradio (`app.py`) dipertahankan selama masa migrasi.

## Peta dokumentasi

| Dokumen | Gunakan untuk |
| --- | --- |
| [docs/AGENTS.md](docs/AGENTS.md) | Aturan kerja agen dan urutan membaca ([AGENTS.md](AGENTS.md) di root menunjuk ke dokumen ini). |
| [docs/PRD.md](docs/PRD.md) | Kebutuhan produk, cakupan dan kriteria penerimaan. |
| [docs/DESIGN.md](docs/DESIGN.md) | Tampilan chat, komponen, tema, responsif dan aksesibilitas. |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Lapisan sistem dan alur turn/worker. |
| [docs/API.md](docs/API.md) | Endpoint, DTO, error dan deduplikasi. |
| [docs/DATA_MODEL.md](docs/DATA_MODEL.md) | Database, persistensi, provenance dan penghapusan. |
| [docs/AI_BEHAVIOR.md](docs/AI_BEHAVIOR.md) | Konteks, retrieval, budget dan guardrail. |
| [docs/SECURITY.md](docs/SECURITY.md) | Batas lokal, perlindungan riwayat dan kontrol keamanan. |
| [docs/TESTING.md](docs/TESTING.md) | Skenario uji dan matriks kebutuhan–penerimaan. |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Persiapan, perintah aktual website & dev, langkah demo, dan troubleshooting. |
| [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) | Urutan pembangunan dan syarat selesai. |
| [docs/AUDIT.md](docs/AUDIT.md) | Temuan, bukti pemeriksaan dan batas verifikasi. |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Keputusan rancangan dan konsekuensinya. |

Dokumen domain yang tetap berlaku: [kesiapan fine-tuning](docs/PRE_FINETUNING_READINESS.md), [riwayat dataset RAG](docs/RAG_DATASET.md), [kartu dataset](data/DATASET_CARD.md), [paket snapshot](data/rag/v2/README.md), [skema snapshot](data/rag/v2/SCHEMA.md), dan [indeks audit historis](audit/INDEX.md). Status AUDIT website tidak mengganti status audit korpus.

PRD memiliki kebutuhan; dokumen khusus memiliki kontraknya masing-masing. Jika catatan kesiapan lama menyebut bobot/model tersedia, verifikasi lagi pada lingkungan sekarang; ringkasan checkout berikut adalah hasil inspeksi terbaru, bukan klaim kesiapan mesin lain.

## Status proyek — 16 Desember 2026

- **Dataset RAG KUHP:** snapshot v2 dan indeks retrieval tersedia di data/rag/v2/. Paket berisi 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.928 chunk. Validator paket sumber berstatus PASS. Review sumber tercatat single-pass; snapshot bukan seluruh hukum pidana Indonesia.
- **Backbone & embedding:** pada checkout sekarang, `.models/multilingual-e5-small` (revisi `614241f622f53c4eeff9890bdc4f31cfecc418b3`, SHA-256 cocok dengan manifest indeks) dan `.models/Qwen3-4B` (revisi `1cfa9a7208912126459214e8b04321603b3df60c`, 4-bit NF4 pada GPU) sudah disiapkan dan diuji pada server website mode `source_only` dan `base`. Adapter hasil fine-tuning belum tersedia (`finetuned` nonaktif). Catatan uji aktual ada di [docs/AUDIT.md](docs/AUDIT.md).
- **Dataset Q&A fine-tuning final:** sengaja belum dibuat. data/sft/final/v1/ hanya berisi README placeholder; belum ada contoh Q&A atau berkas train/validation/test.
- **Data Q&A pilot lama:** dihapus atas keputusan tim karena tidak digunakan. Repo ini tidak menyertakan contoh Q&A fine-tuning.
- **Artefak prototipe lama:** delapan pasal curated dan 33 kandidat ekstraksi masih ada untuk jalur/script lama; itu bukan snapshot RAG aktif. Benchmark lama 12 pertanyaan hanya diagnostik, bukan set evaluasi final.
- **Aplikasi dan eksperimen:** website telah diverifikasi berjalan lokal dalam mode `source_only` dan smoke test `base` (`Qwen/Qwen3-4B` 4-bit NF4). Jalur eksperimen ML terpisah — benchmark independen (`T-16`), baseline terukur, fine-tuning QLoRA, `--adapter`, dan perbandingan sebelum/sesudah — **belum dilakukan**.
- **Website & bukti UI:** Tahap 0–4 selesai dan diuji (`62/62` tes Python, `typecheck`/`lint`/`build` `web/`, probe keamanan HTTP/TCP, serta uji Chromium Playwright pada hasil build satu origin `web/dist/` pra-restart & pasca-restart). Screenshot antarmuka tersedia di [audit/ui_evidence/](audit/ui_evidence/01-empty-1440-light.png). Detail angka cold start, latensi, dan batas ada di [docs/AUDIT.md](docs/AUDIT.md).

Bobot model dan PDF sumber tidak masuk Git. Ledger verifikasi utama dan bahan rebuild tetap berada di repo dataset asal. Repo ini menyimpan ringkasan visual-adjudication terpilih di audit/full_corpus_v1/visual_review_v3/; catatan itu hanya diagnostik dan tidak mengubah status dataset. Dataset RAG dan indeks runtime sudah dibundel, jadi aplikasi tidak memerlukan clone repo dataset kedua.

## Gambaran alur

~~~mermaid
flowchart TD
    A["PDF UU 1/2023 dan UU 1/2026"] --> B["Ekstraksi, pemetaan, dan verifikasi sumber"]
    B --> C["Dataset RAG KUHP + indeks"]
    C --> D["Pertanyaan pengguna"]
    D --> E["Retrieval seluruh snapshot"]
    E --> F["Qwen3-4B menilai relevansi bukti"]
    F -->|Bukti tidak cukup/relevan| N["Jawaban keterbatasan"]
    F -->|Bukti mendukung| O["Validasi status dan sitasi"]
    O -->|Gagal| N
    O -->|Lulus| P["Jawaban dengan sumber"]

    C --> G["Bekukan benchmark independen"]
    G --> H["Baseline Qwen3-4B + RAG"]
    C --> I["Kelak: susun Q&A berkonteks"]
    I --> J["Review, deduplikasi, dan split"]
    J --> K["Fine-tuning QLoRA"]
    K --> L["Qwen3-4B + adapter + RAG"]
    H --> M["Bandingkan pada benchmark dan konteks yang sama"]
    L --> M
~~~

Dataset RAG dan dataset Q&A mempunyai fungsi berbeda. Dataset RAG memasok sumber hukum ketika menjawab. Dataset Q&A kelak melatih perilaku model: mengikuti format, menggunakan bukti, meminta fakta yang kurang, dan menahan kesimpulan yang tidak didukung. PDF atau seluruh pasal tidak langsung dipakai untuk melatih bobot model.

## Batas asisten

Cakupan demo adalah seluruh materi yang tersedia di Dataset RAG KUHP snapshot v2. Sistem mencari bukti di seluruh snapshot dan hanya menjawab jika bukti cukup relevan. Aturan di luar snapshot—misalnya aturan lingkungan untuk membuang sampah ke sungai—harus dijelaskan sebagai keterbatasan, bukan ditebak. Sistem memberi informasi, bukan memutus kesalahan atau menggantikan nasihat ahli hukum. Batas rinci ada di [docs/PRD.md](docs/PRD.md).

## Struktur utama

~~~
AGENTS.md                               penunjuk singkat root ke docs/AGENTS.md
app.py                                  UI Gradio lokal
web/                                    fondasi frontend React + TypeScript + Vite (CSS Modules)
docs/                                   aturan agen, spesifikasi website, kesiapan fine-tuning, dan riwayat RAG
data/rag/v2/                            Dataset RAG KUHP, validasi, skema, dan indeks
data/sft/final/v1/                      placeholder petunjuk; belum ada data Q&A
data/eval/                              benchmark lama/diagnostik; belum menjadi set final
src/kuhp_assistant/                     retrieval, validasi jawaban, chat_engine multi-turn, model, dan modul web/
scripts/                                ekstraksi pilot, retrieval, evaluasi, dan training
tests/                                  tes guardrail dan perilaku unit Python
dataset_readiness_update/               salinan petunjuk repo dataset, ditandai arsip
audit/                                  laporan diagnostik historis dan ringkasan visual terpilih
~~~

data/DATASET_CARD.md adalah kartu ringkas Dataset RAG KUHP. Data Q&A fine-tuning belum disiapkan.

## Model dan stack

- Backbone: Qwen3-4B; kemampuan QLoRA pada GPU demo harus dibuktikan lewat smoke test setelah data final lolos.
- Retrieval: BM25 + intfloat/multilingual-e5-small + NumPy.
- Fine-tuning: SFT dengan LoRA/QLoRA melalui PyTorch, Transformers, Datasets, TRL, PEFT, Accelerate, dan bitsandbytes.
- UI yang sudah ada dalam kode dan grafik: Gradio dan Matplotlib.
- Website satu halaman aktif: `React + TypeScript + Vite` (`web/`) dan `FastAPI + SQLite` lokal (`src/kuhp_assistant/web/`). Satu origin demo di `http://127.0.0.1:8000`; satu proses dan satu inferensi aktif. Gradio (`app.py`) dipertahankan selama migrasi.

Panduan tugas memberi contoh backbone, bukan kewajiban memakai model tertentu. Pemilihan Qwen3-4B adalah keputusan proyek yang masih perlu dibuktikan kompatibilitas dan kapasitasnya.

## Persiapan clone

Gunakan Python 3.12. Pasang PyTorch CUDA yang cocok dengan GPU/driver, lalu dependensi repo. Contoh perintah PowerShell dari root proyek:

~~~powershell
cd LLM-AsistenKUHP
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe --extra-index-url https://download.pytorch.org/whl/cu129 --index-strategy unsafe-best-match -r requirements.lock
$env:HF_HOME=(Join-Path (Get-Location) '.hf-cache')
~~~

*(Untuk GPU tanpa CUDA 12.9 atau CPU-only, pasang build `torch` yang sesuai dari [pytorch.org/get-started/locally](https://pytorch.org/get-started/locally/) terlebih dahulu lalu jalankan `uv pip install --python .venv\Scripts\python.exe -r requirements.txt`.)*

Unduh bobot ke direktori lokal yang diabaikan Git:

~~~powershell
hf download intfloat/multilingual-e5-small --revision 614241f622f53c4eeff9890bdc4f31cfecc418b3 --local-dir .models/multilingual-e5-small
hf download Qwen/Qwen3-4B --revision 1cfa9a7208912126459214e8b04321603b3df60c --local-dir .models/Qwen3-4B
~~~

Dataset dan indeks RAG sudah dibundel; untuk pemakaian awal tidak perlu membangun ulang indeks. Checklist persiapan eksperimen berada di [docs/PRE_FINETUNING_READINESS.md](docs/PRE_FINETUNING_READINESS.md).

Perintah yang telah dicoba pada lingkungan proyek (`.venv` Python 3.12 dan Node di `web/`):

~~~powershell
# Build frontend produksi ke web/dist/
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web run build

# Jalankan website mode retrieval saja (hanya kandidat sumber, tanpa LLM)
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --source-only --port 8000

# Jalankan website dengan model dasar lokal Qwen/Qwen3-4B (tanpa adapter finetuned)
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --port 8000

# Jalankan seluruh pengujian otomatis Python (memakai SQLite sementara)
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

Buka aplikasi demo melalui `http://127.0.0.1:8000` (Host/Origin lain ditolak oleh pembatasan lokal). Panduan langkah demi langkah demo, mode `--dev` Vite, konfigurasi variabel lingkungan, troubleshooting, dan daftar screenshot bukti (`audit/ui_evidence/01..09*.png`) tersedia di [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) dan [docs/SECURITY.md](docs/SECURITY.md). Jalur lama Gradio/CLI masih dapat dijalankan melalui `.\.venv\Scripts\python.exe app.py --source-only`.

## Cara menggunakan aplikasi

1. **Jalankan server lalu buka browser:** setelah menjalankan salah satu perintah server di atas (`--source-only` ±18 s siap untuk retrieval, atau tanpa `--source-only` ±41 s siap untuk model `Qwen/Qwen3-4B` `base`), buka tepat di **`http://127.0.0.1:8000/`**. (Jangan gunakan `localhost` atau IP lain karena diblokir pembatasan akses lokal.)
2. **Pilih mode di header kanan atas:**
   - **Model dasar (`base`):** menjalankan retrieval snapshot lalu menyusun jawaban menggunakan `Qwen/Qwen3-4B` lokal dan memvalidasi sitasi/aturan bukti (bila model melanggar batas bukti, aplikasi menahan prosa dan menandai **`Jawaban AI ditahan`** agar Anda tetap bisa membaca sumber di bawahnya).
   - **Kandidat sumber saja (`source_only`):** tidak menjalankan LLM; hanya mencari dan menampilkan potongan pasal/penjelasan kandidat dari snapshot (`±0,37 s`).
3. **Ajukan pertanyaan atau gunakan chip saran:**
   - Ketik pertanyaan hukum awam (mis. *"Apa beda pencurian dan penggelapan?"*), sebut nomor pasal (*"Apa isi Pasal 492?"*), atau klik chip contoh di layar awal untuk mengisi kolom pesan.
   - Tekan `Enter` (atau klik tombol kirim) untuk mengirim, dan `Shift + Enter` untuk membuat baris baru. Batas panjang input 1.000 karakter (code point).
   - Hindari memasukkan nama asli, NIK, alamat, nomor telepon, atau detail perkara pribadi.
4. **Ajukan pertanyaan lanjutan (*follow-up*) dalam chat yang sama:**
   - Anda dapat bertanya lanjutan seperti *"Jelaskan pasal itu secara ringkas"*; konteks pasal & keterangan waktu kejadian tetap terhubung ke percakapan aktif (maks. 4 pasangan pesan terbaru).
   - Jika merujuk kejadian sebelum **2 Januari 2026** atau rujukan terlalu ambigu, sistem akan meminta klarifikasi atau menyatakan batas waktu snapshot secara eksplisit.
   - Klik **`Chat baru`** di sidebar kiri untuk memulai topik baru yang bersih tanpa membawa konteks sebelumnya.
5. **Periksa sumber pasal & salin jawaban:**
   - Klik tombol **`Sumber pasal (...)`** di bawah balasan asisten untuk melihat nama UU, nomor pasal/ayat, halaman PDF, teks kutipan resmi, status berlaku menurut snapshot, catatan efek putusan terkait (bila ada), serta tautan resmi `https://`.
   - Klik **`Salin`** untuk menyalin ringkasan jawaban beserta daftar sitasinya sebagai teks biasa.
6. **Kelola riwayat lokal & tema:**
   - Seluruh percakapan tersimpan lokal di SQLite perangkat Anda (`var/chat.sqlite3`, atau path `KUHP_CHAT_DB`) dan tetap ada saat halaman di-refresh (`?chat=<id>`) maupun setelah server di-restart. Satu giliran hanya diproses pada satu waktu (percakapan yang sedang diproses tidak dapat dihapus sampai selesai).
   - Untuk menghapus chat, arahkan ke item percakapan di sidebar, klik ikon hapus, lalu konfirmasi pada dialog **`Hapus percakapan?`**.
   - Klik **`Pengaturan & Info`** di bagian bawah sidebar untuk mengganti tema (**Sistem**, **Terang**, atau **Gelap**) serta memeriksa status kesiapan server dan lokasi penyimpanan lokal.

## Evaluasi sebelum dan sesudah fine-tuning

- **Baseline:** Qwen3-4B tanpa adapter + Dataset RAG KUHP.
- **Setelah fine-tuning:** backbone yang sama + adapter QLoRA + Dataset RAG KUHP yang sama.

Kedua versi harus menerima benchmark, konteks hasil retrieval, prompt, dan parameter generasi yang sama. Benchmark lama 12 pertanyaan sudah dipakai untuk diagnosis dan evaluatornya masih mengarah ke pipeline pilot; jangan nyatakan itu sebagai evaluasi final. Simpan keluaran mentah, bukti yang ditemukan, penilaian reviewer, latensi, konfigurasi, serta grafik train/validation loss. Grafik loss menunjukkan proses training, bukan bukti tunggal bahwa jawaban hukum membaik.

## Langkah kerja aktif

**Jalur website (Tahap 0–4 selesai pada cakupan demo lokal):** implementasi backend, persistensi SQLite, snapshot `source_only`, integrasi `Qwen/Qwen3-4B` `base`, antarmuka satu halaman `web/`, dan audit keamanan (`T-11`) dicatat pada [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) dan [docs/AUDIT.md](docs/AUDIT.md). Mode `source_only` menampilkan kandidat sumber, sedangkan `base` tetap dilindungi guardrail (`validation_failed` bila keluaran melanggar aturan bukti) karena adapter `--adapter` belum tersedia.

**Jalur eksperimen ML (masih terbuka):** selesainya website tidak menutup evaluasi hukum (`LEGAL-01`) atau kesiapan model terlatih (`ML-01`); urutan berikut tetap mengikuti [docs/PRE_FINETUNING_READINESS.md](docs/PRE_FINETUNING_READINESS.md).

1. Selaraskan evaluator dengan SnapshotAssistant dan siapkan benchmark baru yang independen, tersebar pada berbagai bagian/topik snapshot serta mencakup pertanyaan luar cakupan.
2. Bekukan benchmark, lalu rekam baseline Qwen3-4B + RAG.
3. Setelah baseline tersimpan, buat dan review dataset Q&A final; sampai tahap itu folder final tetap kosong.
4. Validasi skema, sumber, bukti, split, dan duplikasi; kunci konfigurasi serta lakukan smoke test training hanya setelah ada instruksi.
5. Fine-tune QLoRA, simpan adapter/log/kurva loss, lalu evaluasi dengan benchmark dan konteks yang sama.
6. Lengkapi demo lokal dan tutorial replikasi, termasuk ilustrasi, screenshot, penanganan error, serta kontribusi empat anggota.

Panduan tugas meminta tutorial terstruktur, dataset bersih, bukti fine-tuning, demo lokal, perbandingan sebelum/sesudah, dan pembagian kontribusi empat anggota.
