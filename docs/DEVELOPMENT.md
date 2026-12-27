# Panduan pengembangan dan operasi lokal

**Status:** panduan operasi website lokal yang telah dibangun dan diuji (`web/`, `src/kuhp_assistant/web/`, `web/dist/`), lengkap dengan langkah demo, bukti screenshot, dan troubleshooting. Backend kini memakai routing model-led `chat-v8`; smoke model langsung tercatat di [AUDIT.md](AUDIT.md), sedangkan submit chat melalui browser belum diuji ulang untuk versi ini.

**Pembaruan:** 17 Desember 2026.

**Acuan:** [ARCHITECTURE.md](ARCHITECTURE.md), [TESTING.md](TESTING.md), [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), [SECURITY.md](SECURITY.md), [AUDIT.md](AUDIT.md).

## 1. Lingkungan teruji dan persiapan clone

Lingkungan yang telah diuji pada checkout sekarang:
- **Python:** `.venv` dengan `Python 3.12.13` (`uv venv --python 3.12 .venv`), dependensi runtime dikunci di `requirements.lock` (99 paket, termasuk `torch 2.9.0+cu129`, `transformers==5.27.1`, `bitsandbytes==0.51.0`, `fastapi`, `uvicorn`, `sentence-transformers`, `rank-bm25`).
- **Node / Frontend:** `Node 24.18.0` (tercatat di `.node-version`), `web/package-lock.json` (`React 19`, `Vite 8.4.4`, `TypeScript`, `CSS Modules`, `@fontsource/inter` lokal bebas CDN).
- **Bobot lokal (tidak masuk Git):**
  - `.models/multilingual-e5-small` revisi `614241f622f53c4eeff9890bdc4f31cfecc418b3` (CPU secara default untuk menghemat VRAM).
  - `.models/Qwen3-4B` revisi `1cfa9a7208912126459214e8b04321603b3df60c` (NF4 4-bit + double quant pada GPU).

Persiapan ulang dari root repo (PowerShell):

~~~powershell
# 1. Masuk ke root repo, buat virtualenv & pasang dependensi Python yang dikunci (CUDA cu129)
cd LLM-AsistenKUHP
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe --extra-index-url https://download.pytorch.org/whl/cu129 --index-strategy unsafe-best-match -r requirements.lock
$env:HF_HOME = (Join-Path (Get-Location) '.hf-cache')

# 2. Unduh bobot lokal yang diperlukan (tambahkan HF_HUB_DISABLE_XET=1 di Windows bila unduhan shard besar terhenti)
hf download intfloat/multilingual-e5-small --revision 614241f622f53c4eeff9890bdc4f31cfecc418b3 --local-dir .models/multilingual-e5-small
hf download Qwen/Qwen3-4B --revision 1cfa9a7208912126459214e8b04321603b3df60c --local-dir .models/Qwen3-4B

# 3. Pasang & bangun frontend produksi ke web/dist/
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web run build
~~~

Dataset dan indeks RAG v2 sudah dibundel di `data/rag/v2/`; jangan membangun ulang indeks atau memodifikasi korpus untuk demo.

**Entry point legacy yang tetap dipertahankan selama migrasi:**

~~~powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe app.py --source-only
.\.venv\Scripts\python.exe scripts/ask_rag_v2.py "Apa isi Pasal 492?"
~~~

Jangan menjalankan Gradio bermodel dan website bermodel secara bersamaan: tiap proses dapat memuat salinan bobotnya sendiri. Pada komputer GPU 8 GB yang tercatat di PRD, jalankan satu proses inferensi bermodel pada satu waktu; gunakan `--source-only` untuk demo retrieval tanpa memuat LLM.

## 2. Konfigurasi runtime website

Konfigurasi diimplementasikan oleh [WebConfig](../src/kuhp_assistant/web/config.py) dan CLI [__main__.py](../src/kuhp_assistant/web/__main__.py):

| Pengaturan | Default / perilaku terimplementasi |
| --- | --- |
| `KUHP_RAG_DATASET_DIR` | `data/rag/v2` |
| `KUHP_RAG_INDEX_DIR` | `data/rag/v2/index` |
| `KUHP_EMBED_MODEL` | `.models/multilingual-e5-small` |
| `KUHP_EMBED_DEVICE` | `cpu` (menghemat VRAM untuk `Qwen3-4B`) |
| `KUHP_RERANK_MODEL` | `.models/bge-reranker-v2-m3` (opsional; tanpa bobot ini, `search_many` tetap berjalan memakai hybrid + `lay_index`) |
| `KUHP_RERANK_DEVICE` | `auto` (memilih `cuda` bila VRAM ≥ 5,5 GiB, selain itu `cpu`) |
| `KUHP_CHAT_DB` | `var/chat.sqlite3` (diselesaikan relatif terhadap root repo) |
| `--model` | `.models/Qwen3-4B` (wajib direktori lokal valid) |
| `--adapter` | Tidak ada default (`None`); mode `finetuned` nonaktif kecuali path adapter valid disertakan |
| `--source-only` | Tidak memuat LLM; hanya mengaktifkan mode `source_only` (kandidat sumber) |
| `--dev` | Mengaktifkan `/api/docs`, `/api/openapi.json`, dan tambahan origin `http://127.0.0.1:5173` (proxy Vite); **jangan dipakai untuk demo** |
| `--port` | `8000` (bind tetap ke loopback `127.0.0.1`) |
| `--turn-timeout` | Batas total pemrosesan satu pertanyaan, integer positif dalam detik; default CLI umum `180`, default launcher demo V6 `600` |

Server tidak mengunduh model otomatis saat start dan tidak membuka bind `0.0.0.0`. Batas timeout default satu turn adalah `180 s` dengan slot worker tunggal dan dapat dikonfigurasi melalui `--turn-timeout`. Nilainya berlaku untuk keseluruhan turn termasuk routing, retrieval, generasi jawaban, dan perbaikan validasi.

## 3. Langkah menjalankan website, mode development, dan pengujian

**A. Demo satu origin (hasil build `web/dist/` disajikan langsung oleh backend):**

1. Mode `source_only` (ringan, retrieval nyata tanpa LLM — `ready` pada UI hanya menampilkan kandidat sumber):

~~~powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --source-only --port 8000
~~~

2. Mode model lokal `base` (`Qwen/Qwen3-4B` NF4 4-bit + `source_only`; tunggu ±41 s cold start hingga `GET /api/v1/health` melaporkan `ready: true`):

~~~powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --port 8000
~~~

3. Buka **`http://127.0.0.1:8000/`** di browser. Jangan gunakan `localhost` jika header `Host` browser mengirim nama host non-kanonis; akses wajib melalui `127.0.0.1:8000`.
4. Untuk menguji tanpa mencampur riwayat di `var/chat.sqlite3`, tetapkan database sementara sebelum menjalankan server:

~~~powershell
$env:KUHP_CHAT_DB = "var/demo_sandbox.sqlite3"
~~~

### Demo adapter V6 (`chat-v11`, run `34977143`)

Handoff `colab/kuhp-sft-v6-colab-handoff-34977143/` berisi hasil training Colab V6 yang sudah selesai (744 step; gunakan `best_adapter` step 700, `best_validation_loss = 0,4146`). Runtime `chat-v11` pada checkout ini memakai system prompt `legal_answer` dan `router` yang SHA-256-nya identik dengan konfigurasi training V6.

Periksa integritas handoff dan prasyarat lokal terlebih dahulu (tanpa memuat model atau menjalankan server):

~~~powershell
.\.venv\Scripts\python.exe -B scripts/start_v6_web.py --check-only
~~~

Jalankan demo website V6 (memakai `best_adapter` langsung, DB terpisah `var/demo_v6.sqlite3`, `KUHP_EMBED_DEVICE=cpu` secara default, timeout `600` detik):

~~~powershell
.\.venv\Scripts\python.exe -B scripts/start_v6_web.py
~~~

Untuk menyesuaikan batas waktu atau port:

~~~powershell
.\.venv\Scripts\python.exe -B scripts/start_v6_web.py --port 8000 --turn-timeout 600
~~~

Catatan opsional: jika bobot `BAAI/bge-reranker-v2-m3` belum dipasang di `.models/bge-reranker-v2-m3/model.safetensors`, launcher tetap berjalan normal menggunakan pencarian hybrid + indeks istilah awam (`data/retrieval/lay_v1`), tanpa cross-encoder reranking maupun cek ulang penolakan router.

### Demo model final V5 (`chat-v10`, LoRA Opsi B)

Setelah prasyarat model lokal, embedding, environment Python, dan build frontend tersedia, jalankan website dengan adapter validation-best V5 (`best_adapter_step_400`, `eval_loss = 0,3938`) pada folder checkpoint lokal:

~~~powershell
$env:PYTHONPATH = "src"
$env:KUHP_EMBED_DEVICE = "cpu"
$adapter = "checkpoints/kuhp-sft-v5-conversational-colab-883c24aa"
$expectedAdapterHash = "2a7f2fdc7c0ee0da6be1f647b19c1cf51129414fa6129ed1f9b5eb5f67d26ae0"
$adapterModel = Join-Path $adapter "adapter_model.safetensors"
if (!(Test-Path $adapterModel)) { throw "Adapter V5 belum tersedia: $adapterModel" }
if ((Get-FileHash $adapterModel -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedAdapterHash) {
    throw "Hash bobot adapter V5 tidak cocok dengan handoff 883c24aa."
}
.\.venv\Scripts\python.exe -m kuhp_assistant.web --model .models/Qwen3-4B --adapter $adapter --port 8000
~~~

### Demo model final V3 (historis)

Setelah prasyarat model lokal, embedding, environment Python dan build frontend tersedia, gunakan adapter validation-best V3 pada folder checkpoint lokal:

~~~powershell
$env:PYTHONPATH = "src"
$env:KUHP_CHAT_DB = "var/demo_v3.sqlite3"
$adapter = "checkpoints/kuhp-sft-v3-reviewed-colab-132d6a58/best_adapter"
$expectedAdapterHash = "9a1d8c2aee87a7f221823bf02007cbf2dcb6dbb085dd5a6321b10511f2121f09"
$adapterModel = Join-Path $adapter "adapter_model.safetensors"
if (!(Test-Path $adapterModel)) { throw "Adapter V3 belum tersedia: $adapterModel" }
if ((Get-FileHash $adapterModel -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedAdapterHash) {
    throw "Hash bobot adapter V3 tidak cocok dengan handoff 132d6a58."
}
.\.venv\Scripts\python.exe -m kuhp_assistant.web --adapter $adapter --port 8000
~~~

Buka http://127.0.0.1:8000/ dan tunggu health menunjukkan `finetuned` tersedia. UI memilih mode terlatih sebagai mode awal bila adapter berhasil dimuat; mode `base` tetap bisa dipilih untuk perbandingan. Gunakan pertanyaan sintetis yang sama untuk kedua mode, periksa sumber dan follow-up, lalu rekam bukti demo. Jalankan hanya satu proses model pada satu waktu.

Branch Git menyertakan metadata/tokenizer V3 tetapi tidak melacak `adapter_model.safetensors`. Untuk komputer baru, ambil bobot dari handoff resmi `132d6a58`, verifikasi SHA-256 `9a1d8c2aee87a7f221823bf02007cbf2dcb6dbb085dd5a6321b10511f2121f09`, lalu letakkan bersama berkas adapter lain di path checkpoint di atas. Bobot lokal saat ini sudah cocok dengan hash handoff. Lihat [status final V3](FINETUNING_EXPERIMENT.md#finalisasi-v3--20-desember-2026).

**B. Mode development frontend (`Vite` hot-reload):**

Terminal 1 (backend `--dev`):

~~~powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --source-only --dev --port 8000
~~~

Terminal 2 (frontend `web/` — mengikat `127.0.0.1:5173` strictPort dan mem-proxy `/api` ke `127.0.0.1:8000`):

~~~powershell
npm --prefix web run dev
~~~

**C. Pengujian otomatis (semua menggunakan DB sementara, tidak menyentuh `var/chat.sqlite3`):**

~~~powershell
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web run build
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

## 4. Akses demo sementara melalui ngrok

Untuk membagikan demo melalui ngrok, tunnel HTTPS meneruskan request ke backend yang tetap terikat pada `127.0.0.1`. Backend harus sudah berjalan di port yang dipilih. Skrip memakai Basic Auth secara default dan mempertahankan pembatasan 600 request/menit per IP.

1. Autentikasi ngrok satu kali pada terminal lokal memakai token dari dashboard akun. Jangan masukkan token ke repository atau kirim melalui chat:

~~~powershell
ngrok config add-authtoken YOUR_AUTHTOKEN
~~~

2. Jalankan website seperti biasa. Untuk memisahkan riwayat demo dari riwayat lokal utama, gunakan database demo khusus sebelum memulai backend:

~~~powershell
$env:KUHP_CHAT_DB = "var/ngrok_demo.sqlite3"
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --port 8001
~~~

Pilih `--source-only` bila demo tidak perlu jawaban dari LLM. Database ini tetap dipakai bersama oleh seluruh pengunjung tunnel.
Jika port 8000 sedang dipakai atau tidak dapat di-bind, gunakan `--port 8001` pada backend dan jalankan skrip dengan `-Port 8001`.

3. Di terminal kedua, untuk membuka demo langsung tanpa prompt login, jalankan:

~~~powershell
.\scripts\start_ngrok_web.ps1 -Port 8001 -NoAuth
~~~

Mode `-NoAuth` memberi akses kepada siapa pun yang memperoleh URL; semua pengunjung dapat melihat, menambah, dan menghapus percakapan dalam database demo bersama. Skrip tetap membatasi laju berdasarkan IP dan mengubah `Host`/`Origin` menjadi origin loopback yang diterima aplikasi. Pemeriksaan `Sec-Fetch-Site` diteruskan. Inspector HTTP lokal ngrok dimatikan agar isi request tidak tertangkap di `localhost:4040`. Tanpa `-NoAuth`, skrip meminta username dan password Basic Auth.

Ngrok mengakhiri TLS di edge dan meneruskan request melalui layanan ngrok. Gunakan hanya contoh sintetis; pengunjung berbagi satu slot inferensi. Traffic Inspector cloud ngrok menyimpan metadata request secara default; pastikan Full Capture akun tidak aktif karena opsi itu dapat menyimpan body request/response. Hentikan tunnel dengan `Ctrl+C` setelah demo.

## 5. Bukti tangkapan layar antarmuka demo

Tangkapan layar aktual (dibersihkan dari data pribadi) tersimpan di [audit/ui_evidence/](../audit/ui_evidence/01-empty-1440-light.png). Screenshot di bawah membuktikan keadaan antarmuka dan alur yang diuji saat itu; screenshot tersebut bukan bukti submit browser untuk routing `chat-v8`, yang belum dijalankan ulang.

| Berkas | Cakupan tampilan yang diverifikasi |
| --- | --- |
| [01-empty-1440-light.png](../audit/ui_evidence/01-empty-1440-light.png) | Layar kosong terpusat `1440 px` (terang), chip saran prompt, search-pill kaca, header `64 px`. |
| [02-source-only-1440-light.png](../audit/ui_evidence/02-source-only-1440-light.png) | Percakapan mode `source_only` nyata pada tema terang. |
| [03-source-only-1440-dark.png](../audit/ui_evidence/03-source-only-1440-dark.png) | Percakapan mode `source_only` nyata pada tema gelap. |
| [04-mobile-390-drawer-dark.png](../audit/ui_evidence/04-mobile-390-drawer-dark.png) | Drawer riwayat seluler `390 px` (tema gelap, `inert` pada latar belakang). |
| [05-mobile-390-chat-dark.png](../audit/ui_evidence/05-mobile-390-chat-dark.png) | Tampilan chat & composer seluler `390 px` tanpa scroll horizontal. |
| [06-zoom-200-light.png](../audit/ui_evidence/06-zoom-200-light.png) | Uji zoom browser `200%` (`720x450` @ 2x) pada tema terang. |
| [07-rich-sources-effects-light.png](../audit/ui_evidence/07-rich-sources-effects-light.png) | Detail sumber lengkap (`legal_status`, `pdf_pages`, `related_legal_effects`, tautan `https://`). |
| [08-live-qwen3-base-light.png](../audit/ui_evidence/08-live-qwen3-base-light.png) | Demo langsung model `Qwen/Qwen3-4B` (`base`) tema terang + dialog `Pengaturan & Info`. |
| [09-final-acceptance-dark.png](../audit/ui_evidence/09-final-acceptance-dark.png) | Uji penerimaan akhir pasca-hardening: multi-turn `base` + follow-up + sumber diperluas + tema gelap. |

## 6. Troubleshooting

| Gejala | Tindakan |
| --- | --- |
| Import `kuhp_assistant` atau paket gagal | Pastikan menjalankan `.\.venv\Scripts\python.exe` dan `$env:PYTHONPATH = "src"`. Periksa `requirements.lock` tanpa memasang paket acak. |
| Embedding/bobot tidak ada (`ready=false`, `model=error`/`retrieval=error`) | Unduh model ke `.models/` sesuai revisi di Bagian 1 (tambahkan `HF_HUB_DISABLE_XET=1` di Windows bila unduhan shard besar terhenti); mode `--source-only` tetap membutuhkan `.models/multilingual-e5-small`. |
| Hash snapshot/indeks tidak cocok | Loader sengaja menolak indeks rusak tanpa membangun ulang. Periksa kembali file di `data/rag/v2/` atau salin ulang dari arsip dataset bersih. |
| Model OOM pada GPU | Tutup proses bermodel lain dan aplikasi GPU berat. Audit historis pada RTX 4050 6 GB mencatat `Qwen3-4B` 4-bit memakai hingga ~`5,57 GiB` total sistem; ini bukan jaminan kebutuhan pada GPU/driver lain. Jalankan `--source-only` bila VRAM tidak cukup untuk memuat model. |
| UI terbuka tetapi kirim nonaktif | Klik `Segarkan status` atau buka `GET /api/v1/health`; tunggu proses loading (`base` ±41 s), atau periksa `components.retrieval` / `components.model`. |
| Aset build tidak ada atau muncul pesan statis | Jalankan `npm --prefix web run build` agar `web/dist/` terisi; backend tidak melayani file sumber di luar `web/dist/`. |
| HTTP 403 (`forbidden_host` / `forbidden_origin`) | Buka tepat di `http://127.0.0.1:8000` (bukan `localhost` atau IP lain). Gunakan `--dev` hanya saat memakai server dev Vite `127.0.0.1:5173`. |
| Turn `pending` setelah koneksi/refresh | Muat ulang `?chat=<id>` agar polling pulih otomatis. Jika server baru dimulai ulang paksa, turn `pending` lama otomatis ditandai `failed/interrupted` dan dapat dikirim ulang. |
| Chrome DevTools / Playwright gagal terhubung saat audit | Subagen Chrome DevTools membutuhkan Chrome berjalan dengan `--remote-debugging` aktif; sebagai alternatif otomatis headless terisolasi, gunakan Chromium biner Playwright yang tersedia di cache pengguna. |
| DB terkunci / `database="error"` | Pastikan hanya satu proses `kuhp_assistant.web` berjalan. Jangan menghapus file `.sqlite3` atau `-wal`/`-shm` saat server aktif. |

## 7. Data lokal dan penutupan

Hentikan server (`Ctrl+C` dan tunggu worker selesai) sebelum memindahkan, membackup, atau mereset database. Gunakan backup WAL SQLite konsisten, bukan menyalin paksa file saat server hidup. Untuk mereset riwayat pengujian, hentikan server terlebih dahulu, pastikan path absolut `KUHP_CHAT_DB` (`var/chat.sqlite3` beserta `-wal`/`-shm`) sudah tepat, lalu hapus hanya file database uji tersebut. Penghapusan satu percakapan harian dilakukan melalui tombol hapus + dialog konfirmasi di sidebar UI.
