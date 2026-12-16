# Catatan keputusan

**Status:** keputusan rancangan disetujui; penerapan belum dimulai.

**Pembaruan:** 16 Desember 2026.

Keputusan produk mengacu pada [PRD.md](PRD.md). Perubahan keputusan dicatat sebagai entri baru yang menyebut entri yang digantikan; jangan menghapus alasan lama. Implementasi yang menyimpang harus menyelaraskan kontrak terkait dalam perubahan yang sama.

| ID | Keputusan | Alasan dan konsekuensi |
| --- | --- | --- |
| D-01 | Asisten KUHP, lokal, satu pengguna tanpa login | Sesuai demo tugas. Semua browser pada backend yang sama melihat riwayat yang sama; tidak ada isolasi akun. Akses LAN/internet perlu rancangan baru. |
| D-02 | Satu route chat dengan panel/dialog | Fokus pada percakapan. Tidak membuat landing, dashboard atau halaman admin. Pemilihan chat memakai query ID. |
| D-03 | React + TypeScript + Vite, FastAPI, SQLite | Frontend khusus memenuhi pola chat, Python mempertahankan mesin RAG/model, SQLite menyimpan riwayat tanpa layanan database tambahan. Versi pasti dikunci saat implementasi. |
| D-04 | Korpus dan guardrail yang ada menjadi dasar | Perubahan UI tidak memberi izin mengubah status sumber, benchmark, dataset SFT, atau menjalankan training. |
| D-05 | Gradio tetap tersedia selama migrasi | Demo lama tetap dapat dipakai; website adalah jalur baru. Ini menggantikan asumsi UI utama hanya Gradio pada PRD v0.3, tanpa menghapus entrypoint lama. |
| D-06 | Riwayat di database lokal; tema per browser | Riwayat bertahan setelah restart dan berganti browser. Teks chat dapat sensitif; database bukan terenkripsi dan bukan sinkronisasi cloud. |
| D-07 | Jawaban tampil setelah validasi | Tidak ada token streaming mentah, SSE, atau WebSocket v1. Indikator pending dan polling menyampaikan proses tanpa menampilkan prosa yang belum lolos. |
| D-08 | Satu inferensi aktif, satu proses server | Menghindari perebutan GPU dan pergantian adapter serentak. Turn lain ditolak dengan busy, bukan antrean tak terbatas. |
| D-09 | Penerimaan turn asinkron dengan ID deduplikasi | Refresh/putus jaringan dapat dipulihkan tanpa generasi ganda. Memerlukan status turn persisten dan rekonsiliasi pending saat restart. |
| D-10 | Konteks dari backend, bukti dicari ulang | Riwayat membantu rujukan percakapan; jawaban lama tidak dianggap hukum yang terverifikasi untuk turn baru. Rujukan ambigu meminta klarifikasi. |
| D-11 | Tidak ada retry generasi otomatis | Kegagalan validasi menghasilkan jawaban keterbatasan dan sumber; error teknis membuat turn failed. Retry HTTP memakai identitas turn yang sama, bukan inferensi baru. |
| D-12 | Kontrak API v1 mempertahankan status domain lama | Status proses turn terpisah dari Answer.status; DTO website melengkapi metadata Evidence yang belum lengkap pada serializer lama. |
| D-13 | Batas konteks terukur, tanpa ringkasan model otomatis | Token dihitung dengan tokenizer aktif; riwayat dipotong per pasangan turn; sumber dan efek hukum tidak dipotong di tengah. Detail di AI_BEHAVIOR. |
| D-14 | Adopsi token visual monokrom pada DESIGN dan penunjuk AGENTS root | [DESIGN.md](DESIGN.md) mengadopsi fondasi token visual monokrom editorial dari berkas `getdesign.md` pilihan pengguna sambil mengesampingkan elemen pemasaran/login demi `D-01` dan `D-02`, menambah token tema gelap (`D-06`), font sistem lokal untuk CSP, aturan judul 60 code point, serta spesifikasi penuh chat satu halaman. [AGENTS.md](../AGENTS.md) di root menjadi penunjuk singkat agar aturan tunggal tetap di [docs/AGENTS.md](AGENTS.md). |
| D-15 | Penguncian versi runtime fondasi website | Fondasi website memakai `Python 3.12.13` (`.venv`), `Node 24.18.0` (`.node-version`), `npm 11.16.0`, `fastapi==0.168.1`, `uvicorn==0.58.0`, `httpx==0.29.0`, serta paket ML kompatibel (`torch==2.9.0+cu129`, `transformers==5.27.1`, `sentence-transformers==6.3.0`, `peft==0.22.0`, `trl==1.20.0`, `gradio==6.33.1`) yang dikunci di `requirements.lock`; frontend memakai `react@19.3.1`, `react-dom@19.3.1`, `vite@8.4.4`, `typescript@5.9.3`, `eslint@10.17.0` yang dikunci di `web/package-lock.json`. |
| D-16 | `use_kernels=False` pada `HFGenerator` & pemisahan error generasi | Pada `transformers==5.27.1` Windows, default Hub kernelize memuat `liger-kernels` yang membutuhkan `triton` (gagal import). `HFGenerator` menyetel `use_kernels=False` agar inferensi memakai kernel PyTorch/bitsandbytes lokal tanpa internet dan meneruskan `cancel_event`/`deadline` lewat `StoppingCriteria`. `ChatEngine` dan `service.py` memisahkan exception generasi/OOM/timeout menjadi status turn teknis `failed` alih-alih `validation_failed`. Diuji pada RTX 4050 6 GB dengan `Qwen3-4B` 4-bit NF4 tanpa OOM pada proses tunggal (`max_total_tokens=4096`). |

## Dasar teknis

Dokumentasi berikut diakses melalui Context7 saat perencanaan/penyusunan pada 16 Desember 2026; ini dasar rancangan, bukan bukti library sudah dipasang:

- [React: membangun aplikasi dari awal](https://react.dev/learn/build-a-react-app-from-scratch).
- [Vite: integrasi backend](https://vite.dev/guide/backend-integration.html) dan [proxy pengembangan](https://vite.dev/config/server-options.html#server-proxy).
- [FastAPI: lifespan](https://fastapi.tiangolo.com/advanced/events/) dan [frontend statis](https://fastapi.tiangolo.com/tutorial/frontend/).

## Keputusan yang belum menjadi bukti

Kelayakan Qwen3-4B pada mesin demo, latensi, budget konteks yang muat VRAM, kualitas jawaban multi-turn, dan keberhasilan adapter harus diuji. Nilai konfigurasi awal di panduan bukan hasil benchmark. Bila pengukuran memerlukan perubahan default, catat keputusan baru, konfigurasi, dan hasil di [AUDIT.md](AUDIT.md).
