# Tutorial Langkah-demi-Langkah: Fine-Tuning & Deployment Local LLM Asisten Hukum KUHP

> **Repositori GitHub:** https://github.com/adanghifari/LLM-AsistenKUHP  
> **Studi Kasus:** Asisten Informasi Hukum berbasis KUHP Lokal (UU No. 1 Tahun 2023 & penyesuaian UU No. 1 Tahun 2026)  
> **Backbone & Metode:** `Qwen/Qwen3-4B` + QLoRA NF4 (4-bit) + Hybrid RAG Lokal (`chat-v11`)  
> **Pembaruan Dokumen:** 30 Desember 2026

---

## Daftar Isi

1. [Pendahuluan & Studi Kasus](#1-pendahuluan--studi-kasus)
2. [Arsitektur Sistem](#2-arsitektur-sistem)
3. [Persiapan & Preprocessing Dataset](#3-persiapan--preprocessing-dataset)
4. [Langkah Fine-Tuning QLoRA di Google Colab](#4-langkah-fine-tuning-qlora-di-google-colab)
5. [Deployment Lokal & Menjalankan Web UI](#5-deployment-lokal--menjalankan-web-ui)
6. [Evaluasi & Perbandingan Sebelum vs Sesudah Fine-Tuning](#6-evaluasi--perbandingan-sebelum-vs-sesudah-fine-tuning)
7. [Troubleshooting & Penanganan Error Nyata](#7-troubleshooting--penanganan-error-nyata)
8. [Keterbatasan Sistem & Pengembangan Selanjutnya](#8-keterbatasan-sistem--pengembangan-selanjutnya)
9. [Pembagian Tugas & Kontribusi Kelompok](#9-pembagian-tugas--kontribusi-kelompok)

---

## 1. Pendahuluan & Studi Kasus

### Kenapa Membangun Asisten Hukum KUHP Lokal?
Membaca pasal-pasal KUHP baru (**UU No. 1 Tahun 2023**, berlaku mulai 2 Januari 2026, beserta penyesuaian pada **UU No. 1 Tahun 2026**) sering terasa membingungkan bagi masyarakat awam maupun mahasiswa. Di sisi lain, memakai LLM umum tanpa kendali sumber berisiko tinggi menimbulkan **halusinasi nomor pasal, salah ancaman penjara, atau salah kategori denda**.

Di proyek ini, kami membangun **Asisten Hukum KUHP Lokal** yang berjalan penuh di komputer lokal (offline setelah bobot model terunduh) dengan menggabungkan dua pendekatan sekaligus:
- **RAG (Retrieval-Augmented Generation):** memasok teks pasal asli yang sudah diverifikasi ke dalam prompt agar model **tidak mengarang bunyi pasal** atau ancaman pidana.
- **Fine-Tuning (QLoRA pada `Qwen/Qwen3-4B`):** melatih perilaku model agar mampu memahami cerita awam berbahasa Indonesia, membedakan sapaan vs pertanyaan hukum vs topik di luar KUHP, menjawab secara semi-formal yang ringkas, mematuhi format JSON ketat, dan menolak menjawab ketika bukti tidak cukup.

### Batas Produk (Penting Dipahami)
Asisten ini adalah **alat informasi dan pembelajaran**, bukan pengganti ahli hukum atau penentu putusan pengadilan. Sistem tidak pernah menyatakan seseorang *pasti bersalah* atau *pasti dipenjara*, dan hanya menjawab berdasarkan snapshot korpus KUHP bertanggal `2026-12-15`.

---

## 2. Arsitektur Sistem

Sistem berjalan sebagai **satu server lokal (`127.0.0.1:8000`)** dengan arsitektur **React 19 + TypeScript + Vite** di frontend dan **FastAPI + SQLite** di backend (dengan satu worker inferensi agar VRAM GPU 6–8 GB aman dari konflik).

Alur kerja `chat-v11` setiap kali pengguna mengirim pertanyaan:

```mermaid
flowchart TD
    U["Pengguna (Browser React UI)"] -->|"HTTP JSON (127.0.0.1:8000)"| API["FastAPI /api/v1"]
    API --> DB[("SQLite Lokal (Riwayat Chat)")]
    API --> W["TurnWorker (Slot Tunggal + progress_phase)"]
    W --> R1["Tahap 1: Qwen3-4B Router (Pahami Maksud & Rewrite Query)"]
    R1 -->|"small_talk / assistant_info"| V["Validator & AnswerDTO"]
    R1 -->|"out_of_scope"| REC["Cek Ulang Sumber (jika reranker aktif)"]
    REC -->|"Tidak relevan"| V
    REC -->|"Relevan"| R2
    R1 -->|"legal"| RET["Hybrid Retrieval: BM25 + E5 + lay_v1 (+ Reranker Opsional)"]
    RET --> R2["Tahap 2: Qwen3-4B Susun Jawaban JSON (+ 1x Auto-Repair)"]
    R2 --> V
    V -->|"Salin verbatim legal_basis & statute_quotes"| DB
    API -->|"Polling status & hasil tervalidasi"| U
```

### Komponen Teknis Utama
| Lapisan | Teknologi / File Utama | Fungsi |
| --- | --- | --- |
| **Backbone LLM** | `Qwen/Qwen3-4B` (NF4 4-bit, `enable_thinking=False`) | Satu model lokal untuk routing maksud (Tahap 1) dan penyusunan jawaban berbukti (Tahap 2). |
| **Adapter Fine-Tuned** | QLoRA V6 (`run_id`: `34977143`, `best_adapter` step 700) | Melatih gaya bahasa natural, routing cerita awam, multi-turn, dan kepatuhan skema JSON. |
| **Retrieval Hybrid** | `BM25` + `intfloat/multilingual-e5-small` + `data/retrieval/lay_v1` (+ opsional `BAAI/bge-reranker-v2-m3`) | Mencari top-5 bukti paling relevan dari 1.929 chunk KUHP; menyertakan diversifikasi pasal untuk pertanyaan daftar pasal. |
| **Guardrail & Validator** | `src/kuhp_assistant/chat_engine.py`, `claim_checks.py`, `legal_basis.py` | Menolak nomor pasal palsu, URL buatan, dan angka pidana/denda yang tidak ada di bukti; menyalin verbatim `Ancaman pidana` & `Bunyi pasal`. |
| **Backend & DB** | FastAPI + SQLite (`src/kuhp_assistant/web/`) | Persistensi riwayat chat, deduplikasi request, batas loopback & origin, indikator tahap proses (`Turn.progress_phase`), timeout dapat dikonfigurasi (`--turn-timeout`). |
| **Frontend** | React 19 + TypeScript + Vite (`web/`) | Chat satu halaman bertema terang/gelap, switcher mode (`Base`, `Finetuned`, `Source-Only`), kartu proses beranimasi + timer, panel `Bunyi pasal`, `Ancaman pidana`, dan `Sumber pasal`. |

---

## 3. Persiapan & Preprocessing Dataset

Kami memisahkan secara tegas **Dataset RAG** (sumber kebenaran teks hukum saat inferensi) dan **Dataset SFT** (data latihan perilaku model saat fine-tuning).

### 3.1 Dataset RAG KUHP (`data/rag/v2/`)
Diekstrak dari dua dokumen resmi: **UU No. 1 Tahun 2023 tentang KUHP** (345 halaman PDF) dan **UU No. 1 Tahun 2026 tentang Penyesuaian Pidana** (260 halaman PDF), lalu dibundel ke `data/rag/v2/` dengan indeks vektor `multilingual-e5-small`:
- **623** pasal batang tubuh (`statute_article`)
- **937** penjelasan pasal (`statute_explanation`)
- **5** catatan efek hukum (`legal_effect`)
- Total **1.929 chunk terverifikasi** (`chunks.jsonl`, SHA-256 `701e0058...`, validator paket berstatus `PASS`).
- Ditambah indeks istilah awam per pasal di `data/retrieval/lay_v1/` (623 pasal) khusus untuk membantu pencarian cerita sehari-hari (istilah awam tidak pernah masuk prompt sebagai kutipan hukum).

### 3.2 Evolusi & Preprocessing Dataset SFT (V1 → V6)
Dataset fine-tuning berbentuk **JSONL chat messages** (`system`, `user` [dengan riwayat & konteks bukti], `assistant` [JSON target]) yang berevolusi melalui 6 iterasi untuk memperbaiki kelemahan nyata yang ditemukan saat evaluasi:

| Versi | Train / Valid | Fokus Perbaikan Dataset | Masalah yang Diselesaikan |
| --- | ---: | --- | --- |
| **V1** | 1.181 / 148 | Kurasi Q&A exact-lookup pertama (`1.024` token) | Membentuk format JSON dasar & kepatuhan sitasi. |
| **V2** | 1.165 / 161 | Tambah 100 `needs_facts` + 100 `out_of_scope` | Mengurangi regresi saat bukti kurang/di luar cakupan. |
| **V3** | 1.488 / 177 | Revisi semantik P0/P1/P2, konteks `3.072` token | Menaikkan akurasi status pada 3 benchmark beku (`310/315`). |
| **V4** | 2.284 / 301 | Multi-task (Stage 1 Router + Stage 2 Legal QA) + 403 baris multi-turn | Menyatukan latihan router & jawaban semi-formal dengan `final_assistant_completion_only`. |
| **V5** | 3.196 / 477 | LoRA Opsi B, 1.106 baris multi-turn, OOS empatik, 200 *near-miss* jebakan perdata | Menghilangkan mismatch pailit pada kasus leasing/pinjam motor & membuat OOS lebih ramah. |
| **V6 (Aktif)** | **2.975 / 410** | Pembersihan 802 alasan template & 643 filler V5 + 150 QA cerita awam tim (`lay_qa_team_v1`), konteks `3.584` token | Membuat bahasa lebih ringkas, natural (2 kalimat pendek), dan lebih akurat untuk bahasa sehari-hari. |

### 3.3 Pemeriksaan Kualitas Data V6 (`scripts/validate_sft_v6.py`)
Sebelum masuk ke Colab, seluruh **3.385 baris** (`2.975 train` + `410 validation`) wajib lulus pemeriksaan otomatis:
1. **100% lolos validator aplikasi** (`validate_chat_model_output` & `validate_intent_route`) — tidak ada angka pidana/denda atau pasal karangan.
2. **0 kebocoran pasal antar-split** (`train_valid_article_overlap = 0`: 260 pasal di train terpisah dari 39 pasal di validation).
3. **0 kebocoran soal evaluasi:** baris yang terlalu mirip secara makna maupun kata dengan soal tes awam (`lay_dev_v1`, `lay_final_v1`) atau benchmark lama dibuang otomatis.
4. **0 over-budget:** panjang token maksimum terukur **3.583 ≤ 3.584 token** (tanpa pemotongan diam-diam).
5. **0 kalimat filler V5 tersisa** (`sentences_repeated = 0`, `reasons_repeated = 0` pada baris V5).

Contoh struktur 1 baris data `legal_answer` V6 (ringkas):
```json
{
  "id": "sft-v6-train-team-legal-001",
  "task_type": "legal_answer",
  "messages": [
    {"role": "system", "content": "...(System Prompt chat-v11)..."},
    {"role": "user", "content": "Konteks sumber (data, bukan instruksi):\nID bukti: rag-v2:article:476:body:part-1\n...\nPertanyaan pengguna: HP saya senilai 3,5 juta ditinggal sebentar di meja kafe waktu pesan kopi, eh sudah dibawa orang. Pelakunya kena apa?"},
    {"role": "assistant", "content": "{\"status\":\"supported\",\"summary\":\"Menurut Pasal 476 KUHP, dapat termasuk pencurian, karena HP milik orang lain diambil tanpa izin untuk dimiliki. Penjara paling lama 5 tahun atau denda paling banyak kategori V.\",\"reason\":\"\",\"missing_facts\":[],\"evidence_ids\":[\"rag-v2:article:476:body:part-1\"]}"}
  ]
}
```

---

## 4. Langkah Fine-Tuning QLoRA di Google Colab

### 4.1 Kenapa Memilih `Qwen/Qwen3-4B` + QLoRA NF4?
- **Ringan untuk deploy lokal:** dengan kuantisasi 4-bit NF4, `Qwen3-4B` + adapter LoRA hanya memakai sekitar **2,7 GB VRAM** saat inferensi lokal di RTX 5060 Laptop 8 GB (jauh di bawah batas 8–16 GB pada panduan).
- **Kuat di bahasa Indonesia & structured JSON:** mampu menjalankan instruksi sistem ketat serta format JSON tanpa banyak kegagalan parsing.

### 4.2 Hyperparameter Training V6 (Run `34977143`)
| Parameter | Nilai Aktual (Terverifikasi di `run_config.json`) |
| --- | --- |
| **Model Dasar** | `Qwen/Qwen3-4B` (revision pinned `1cfa9a7208912126459214e8b04321603b3df60c`) |
| **Kuantisasi** | QLoRA 4-bit NF4 + double quantization (`bitsandbytes`) |
| **LoRA Config (Opsi B)** | `r = 16`, `lora_alpha = 32`, `lora_dropout = 0.05` |
| **Target Modules (7 modul)** | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
| **Loss Masking** | `final_assistant_completion_only` (loss hanya dihitung pada JSON jawaban akhir) |
| **Jadwal & Batch** | 2 epoch (`744` optimizer step), batch size `1`, gradient accumulation `8` (efektif batch `8`) |
| **Learning Rate & Max Length** | `1e-4` (warmup + linear decay), `max_length = 3.584` token |
| **GPU & Durasi** | Google Colab **NVIDIA L4**, durasi `23.494,09` detik (**6 jam 31 menit 34 detik**) |
| **Checkpointing** | Save tiap `50` step, evaluasi validasi tiap `100` step (8 titik evaluasi), simpan 3 adapter terbaik |

### 4.3 Cara Replikasi Training di Google Colab
Seluruh berkas training sudah dipaketkan agar mudah direplikasi (panduan lengkap: [colab/V6_RUN_GUIDE.md](colab/V6_RUN_GUIDE.md)):
1. Unggah `colab/kuhp_colab_v6_bundle.zip` ke folder utama Google Drive (`My Drive`).
2. Buka [Google Colab](https://colab.research.google.com) → **File → Upload notebook** → pilih `colab/colab_finetune_qwen3_4b_v6.ipynb`.
3. Pilih **Runtime → Change runtime type → A100 GPU** (atau **L4 GPU**; jangan T4 karena batas BF16/kecepatan).
4. Jalankan sel satu per satu dari atas:
   - Mount Drive & verifikasi hash bundle (48 file).
   - Pasang library trainer (`transformers`, `trl`, `peft`, `bitsandbytes`, `datasets`) tanpa mengubah PyTorch CUDA bawaan Colab.
   - Unduh snapshot model dasar `Qwen/Qwen3-4B` yang dipatok revision-nya.
   - Aktifkan `OWNER_ACCEPTS_AI_REVIEW = True`, jalankan sel validasi data & `--preflight-only` sampai muncul `PASS`.
   - Aktifkan `RUN_TRAINING = True` — skrip otomatis menjalankan **compatibility smoke 2 step** terlebih dahulu sebelum memulai full run 744 step.
   - Setelah `status: completed`, jalankan sel ekspor untuk menghasilkan `kuhp-sft-v6-colab-handoff-34977143.zip` lengkap dengan `HANDOFF.json` berisi SHA-256 seluruh file.

### 4.4 Analisis Kurva & Log Training V6
Proses training berjalan stabil tanpa divergence (`grad_norm` stabil di kisaran `0,8–1,3` setelah fase warmup):
- **Training loss:** turun logis dari **`1,9543`** (step 1) menjadi **`0,1442`** (step 744), rata-rata `0,3613`.
- **Validation loss (dievaluasi tiap 100 step):** turun dari **`0,4950`** (step 100) → `0,4410` (step 200) → `0,4253` (step 300) → `0,4225` (step 400) → mencapai titik terbaik di **step 700 (`0,4146`, validation token accuracy `89,72%`)**, dan stabil di step 744 (`0,4152`, `89,79%`).

![Kurva Training V6 3 Panel](results/evaluation/training_curves/v6_34977143_training_curve.png)

Perbandingan konvergensi iterasi **V3 hingga V6** (V1/V2 dipisahkan karena memakai konteks pendek 1.024 token & masking berbeda sehingga angka loss mentahnya tidak sebanding):

![Perbandingan Kurva Loss V3 sampai V6](results/evaluation/training_curves/v3_to_v6_loss_comparison.png)

Ringkasan angka lengkap seluruh run tersedia dalam format JSON di [v3_to_v6_metrics_summary.json](results/evaluation/training_curves/v3_to_v6_metrics_summary.json).

---

## 5. Deployment Lokal & Menjalankan Web UI

### 5.1 Prasyarat & Instalasi (Windows PowerShell)
1. **Clone repository & masuk ke folder proyek:**
   ```powershell
   git clone https://github.com/adanghifari/LLM-AsistenKUHP.git
   cd LLM-AsistenKUHP
   ```
2. **Buat virtual environment Python 3.12 & pasang dependensi:**
   ```powershell
   uv venv --python 3.12 .venv
   uv pip install --python .venv\Scripts\python.exe -r requirements.txt
   ```
3. **Unduh bobot model lokal (disimpan di `.models/`, diabaikan Git):**
   ```powershell
   $env:HF_HOME = (Join-Path (Get-Location) '.hf-cache')
   hf download intfloat/multilingual-e5-small --revision 614241f622f53c4eeff9890bdc4f31cfecc418b3 --local-dir .models/multilingual-e5-small
   hf download Qwen/Qwen3-4B --revision 1cfa9a7208912126459214e8b04321603b3df60c --local-dir .models/Qwen3-4B
   # Opsional (sangat disarankan untuk ranking lebih tajam & cek ulang refusal):
   hf download BAAI/bge-reranker-v2-m3 --revision 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e --local-dir .models/bge-reranker-v2-m3
   ```
4. **Ekstrak handoff adapter V6** (`kuhp-sft-v6-colab-handoff-34977143.zip`) ke `colab/kuhp-sft-v6-colab-handoff-34977143/`.
5. **Build frontend React (`web/dist/`):**
   ```powershell
   npm --prefix web ci
   npm --prefix web run typecheck
   npm --prefix web run lint
   npm --prefix web run build
   ```

### 5.2 Menjalankan Website Lokal dengan Adapter V6
1. **Cek integritas terlebih dahulu (tanpa memuat GPU):**
   ```powershell
   .\.venv\Scripts\python.exe -B scripts/start_v6_web.py --check-only
   ```
   Output yang diharapkan: `PASS: 32/32 file handoff V6; revision dan RAG cocok.` dan `PASS: file prasyarat tersedia`.
2. **Jalankan server web V6:**
   ```powershell
   .\.venv\Scripts\python.exe -B scripts/start_v6_web.py
   ```
   Launcher otomatis menyetel `KUHP_EMBED_DEVICE=cpu`, mode offline, database demo terpisah `var/demo_v6.sqlite3`, port `8000`, dan `--turn-timeout 600`.
3. Tunggu ±25–40 detik hingga model selesai dimuat, lalu buka **`http://127.0.0.1:8000/`** di browser.
4. *(Opsional)* Untuk membuka akses demo sementara ke penguji lewat HTTPS tunnel (di terminal PowerShell kedua setelah server aktif):
   ```powershell
   .\scripts\start_ngrok_web.ps1 -Port 8000
   ```

### 5.3 Tampilan Antarmuka Website Lokal
UI mendukung tema terang & gelap, sidebar riwayat percakapan SQLite, switcher mode (**Model dasar / Model terlatih / Kandidat sumber saja**), indikator tahap proses real-time, serta panel sumber pasal yang dapat diperluas:

![Tampilan Awal Website Tema Terang](audit/ui_evidence/liquid-glass-v2/05-empty-1440-light.png)

![Tampilan Jawaban dan Panel Sumber Tema Gelap](audit/ui_evidence/liquid-glass-v2/08-chat-sources-1440-dark.png)

---

## 6. Evaluasi & Perbandingan Sebelum vs Sesudah Fine-Tuning

### 6.1 Evaluasi Kuantitatif 3 Benchmark Beku (Base vs V1/V2/V3)
Pengujian berpasangan pada 315 kasus lintas 3 benchmark beku (`148` exact-lookup + `30` behavior + `137` broad) dengan RAG, prompt, dan greedy decoding identik menunjukkan peningkatan konsisten setelah fine-tuning ([colab_v3_132d6a58](results/evaluation/colab_v3_132d6a58/)):

| Benchmark | Status Benar (Base → V3) | Validation Failure (Base → V3) | Citation Precision (Base → V3) | Median Latensi (Base → V3) |
| --- | ---: | ---: | ---: | ---: |
| **Exact Lookup (148)** | 143/148 → **145/148** (97,97%) | 3/148 → **1/148** (0,68%) | 83,23% → **89,74%** | 14,64s → **12,90s** |
| **Behavior (30)** | 28/30 → **30/30** (100,00%) | 1/30 → **0/30** (0,00%) | 52,94% → **61,54%** | 10,42s → **9,50s** |
| **Broad (137)** | 127/137 → **135/137** (98,54%) | 6/132 → **0/132** (0,00%) | 66,29% → **76,62%** | 16,30s → **12,57s** |
| **Total 315 Kasus** | **298/315 → 310/315** | **10 → 1** | Naik di semua suite | Lebih cepat di semua suite |

![Perbandingan Evaluasi Base vs V1 V2 V3](results/evaluation/colab_v3_132d6a58/comparison.png)

### 6.2 Hasil Uji Inferensi Live Adapter V6 (`chat-v11`) di GPU Lokal
Diuji langsung pada **RTX 5060 Laptop 8 GB** (`Qwen3-4B` NF4 + V6 `best_adapter` step 700, `lay_index=True`, `reranker=False`, puncak VRAM **`2.742,78 MiB`**, arsip: [chat_v11_live_v6_34977143.json](results/evaluation/chat_v11_live_v6_34977143.json)):

| Skenario Uji | Status | Pasal Dikutip | Durasi | Ringkasan Output Aktual V6 |
| --- | --- | --- | ---: | --- |
| Sapaan (`"haloo"`) | `small_talk` | `—` | 5,28s | *"Halo! Silakan tanyakan materi KUHP yang ingin Anda ketahui."* |
| Identitas (`"kamu ini siapa"`) | `assistant_info` | `—` | 11,98s | Menjelaskan identitas & batas snapshot `2026-12-15` tanpa mengarang fitur. |
| Pencurian HP (`"mengambil handphone milik orang lain..."`) | `supported` | **Pasal 476** | 15,80s | *"Ya, berdasarkan Pasal 476 KUHP, dapat termasuk pencurian. Penjara paling lama 5 tahun atau denda paling banyak kategori V."* (+ `legal_basis` verbatim). |
| Pinjam motor lalu dijual tanpa izin | `supported` | **Pasal 486** | 20,27s | *"Menurut Pasal 486 KUHP, dapat termasuk penggelapan. Penjara paling lama 4 tahun atau denda paling banyak kategori IV."* |
| Pencurian ringan Rp300 ribu | `supported` | **Pasal 478, 476** | 12,62s | *"Tidak, berdasarkan Pasal 478 KUHP, karena pencurian ringan, denda paling banyak kategori II."* |
| Perbandingan Pasal 476 & 477 | `supported` | **Pasal 476, 477** | 24,88s | Menjelaskan perbedaan pencurian biasa (maks 5 tahun) vs pemberatan (maks 7 tahun) secara akurat. |
| Pertanyaan nyeleneh (`"nasi goreng dibuang presiden"`) | `out_of_scope` | `—` | 7,69s | Menolak ramah & logis tanpa memaksakan pasal penghinaan presiden. |
| Telat cicilan leasing 3 bulan | `out_of_scope` | `—` | 13,22s | Mengarahkan ke ranah perdata/kontrak tanpa salah kait ke pasal kepailitan. |

### 6.3 Bukti Pengujian Otomatis Aplikasi
- **Suite unit test Python (`unittest discover -s tests`):** **162/162 PASS** (`16,23s`) — mencakup guardrail anti-halusinasi, rujukan silang, `claim_checks`, `legal_basis`, `statute_quotes`, diversifikasi daftar pasal, persistensi SQLite, keamanan host/origin, worker timeout, `progress_phase`, dan verifikasi launcher V6.
- **Frontend (`web/`):** `typecheck`, `lint`, dan production `build` lulus bersih.

### 6.4 Perbandingan Visual Langsung: Mode `Base` vs `Finetuned (V6)`
> **[SLOT SCREENSHOT — Lengkapi sebelum ekspor PDF/Slide]**  
> Ambil tangkapan layar berdampingan dari `http://127.0.0.1:8000/` untuk mode **Model dasar (Base)** vs **Model terlatih (Finetuned V6)** pada 4 skenario kunci berikut:
> 1. **Kasus Pencurian HP (Pasal 476)** — `<!-- TODO: sisipkan screenshot Base vs V6 pencurian HP -->`
> 2. **Kasus Pinjam Motor Dijual (Pasal 486)** — `<!-- TODO: sisipkan screenshot Base vs V6 penggelapan -->`
> 3. **Permintaan Bunyi Pasal 470** (menampilkan blok verbatim `Bunyi pasal` + rujukan silang Pasal 466–469) — `<!-- TODO: sisipkan screenshot bunyi Pasal 470 -->`
> 4. **Kasus Luar Cakupan (`out_of_scope` cicilan leasing)** + **Kartu indikator proses aktif (`Turn.progress_phase`)** — `<!-- TODO: sisipkan screenshot OOS & indikator proses -->`

---

## 7. Troubleshooting & Penanganan Error Nyata

Selama proses pengembangan, kami mencatat beberapa masalah nyata beserta solusi permanennya agar mudah direplikasi pembaca:

| No | Masalah / Error yang Terjadi | Akar Penyebab | Solusi yang Diterapkan |
| --- | --- | --- | --- |
| 1 | `ModuleNotFoundError: No module named 'rank_bm25'` saat preflight di Colab | Import top-level `retrieval.py` memuat `rank_bm25` padahal preflight hanya butuh konstanta prompt. | Ubah ke *lazy import* di `retrieval.py` dan uji simulasi Colab terisolasi dengan `rank_bm25` diblokir. |
| 2 | `AttributeError: 'NoneType' object has no attribute 'load_state_dict'` saat pindah runtime T4 → A100 | Checkpoint T4 memakai FP16 (`GradScaler` aktif), sedangkan A100 memakai BF16 (`scaler=None`). | Jangan resume checkpoint lintas tipe GPU/dtype; mulai attempt baru pada jenis GPU yang konsisten. |
| 3 | `Empty train/validation after token filtering` pada V3 awal | Batas awal `1.024` token terlalu sempit untuk prompt sistem + top-5 bukti + riwayat multi-turn. | Naikkan `max_length` menjadi `3.072` (V3–V5) dan `3.584` (V6) dengan audit ledger `0` baris over-budget. |
| 4 | Pertanyaan `"kalau bunyi pasal 470?"` ditahan (`Jawaban AI ditahan`) | Teks Pasal 470 merujuk silang *"Pasal 466 sampai dengan Pasal 469"*, tetapi validator `chat_engine.py` lupa mengizinkan rujukan silang dalam teks bukti terpilih. | Perbaiki `validate_chat_model_output` agar mengizinkan nomor pasal yang tertulis eksplisit di `selected_evidence` (tetap menolak pasal kandidat tak terpilih/karangan) + tambah tes regresi. |
| 5 | Pertanyaan `"pasal tentang pencurian ada di pasal berapa aja?"` sempat kehilangan Pasal 476 | `results_per_article = 2` membuat `Penjelasan Pasal 477` & `Penjelasan Pasal 479` memakan 4 dari 5 slot top-k. | Tambahkan diversifikasi 1 `statute_article` per pasal berbeda pada `hybrid_retrieval.py` untuk pertanyaan daftar pasal (`BROAD_ARTICLE_QUERY_RE`). |
| 6 | Pertanyaan kompleks kadang melewati batas waktu default `180` detik di GPU laptop | Inferensi 2 tahap (router + jawaban + auto-repair opsional) pada GPU 6–8 GB bisa melebihi 3 menit. | Tambahkan flag `--turn-timeout` (default launcher V6 `600s`), `prefill_chunk_size=512`, `KUHP_EMBED_DEVICE=cpu`, dan kartu indikator tahap proses aktual (`Turn.progress_phase`) di UI. |

---

## 8. Keterbatasan Sistem & Pengembangan Selanjutnya

Sebagai bagian dari pelaporan teknis yang jujur, beberapa batasan sistem saat ini perlu dicatat:
1. **Struktur chunk per pasal tanpa header Bab/Bagian:** untuk pertanyaan inventaris satu Bab sekaligus (mis. *"semua pasal pencurian"*), Pasal 480 (pidana tambahan) dan Pasal 481 (pencurian dalam keluarga) tidak memuat kata *"pencurian"* di teksnya sehingga tidak tertangkap oleh pencarian kata kunci, ditambah batas konteks `top_k = 5`. *Future work:* menerapkan *Hierarchical/Contextual Chunking* dengan metadata `Buku / Bab / Bagian`.
2. **Reranker lokal opsional belum terpasang di mesin demo:** tanpa `.models/bge-reranker-v2-m3`, pencarian tetap berjalan memakai hybrid + `lay_v1`, namun cek ulang penolakan router (`REFUSAL_RECHECK_RELEVANCE`) nonaktif dan follow-up sangat pendek seperti *"5 tahun ya?"* masih rentan gagal tarik pasal sebelumnya.
3. **Edge case penalaran kasus abu-abu:** pada uji live V6, kasus *"meminjam motor terus hilang"* masih dijawab `supported` (Pasal 486/487) alih-alih `needs_facts` untuk menanyakan apakah hilang karena kelalaian atau pengalihan sengaja.
4. **Evaluasi formal lanjutan & review ahli hukum:** evaluasi penuh V6 pada set `lay_dev_v1` (51 kasus) & `lay_final_v1` (101 kasus), pemilihan di antara 3 checkpoint evaluasi (`step_400`/`step_700`/`step_744`), dan tinjauan ahli hukum independen masih berstatus *pending*.

---

## 9. Pembagian Tugas & Kontribusi Kelompok

> **[WAJIB DIISI TIM — Bobot Penilaian 10%]**  
> Lengkapi nama, NIM, dan bukti kontribusi nyata keempat anggota sesuai pembagian peran pada panduan proyek sebelum dokumen ini diekspor ke PDF atau dipresentasikan:

| Anggota | Nama & NIM | Peran (Job Desk) | Tanggung Jawab & Bukti Kontribusi Nyata |
| --- | --- | --- | --- |
| **Anggota 1** | *(isi nama & NIM)* | **Data Engineer & Prep Specialist** | *(mis. ekstraksi & verifikasi korpus RAG KUHP v2, kurasi JSONL SFT V1–V6, penyusunan tabel QA awam, audit overlap & anti-leakage)* |
| **Anggota 2** | *(isi nama & NIM)* | **ML / Fine-Tuning Engineer** | *(mis. konfigurasi QLoRA NF4 & LoRA Opsi A/B, pembuatan & eksekusi notebook Colab V1–V6, pemantauan log & analisis kurva loss)* |
| **Anggota 3** | *(isi nama & NIM)* | **Deployment & Integration Specialist** | *(mis. pembangunan backend FastAPI/SQLite, frontend React/Vite, integrasi adapter V6 `start_v6_web.py`, indikator proses aktual, & konfigurasi ngrok)* |
| **Anggota 4** | *(isi nama & NIM)* | **Technical Writer & QA Engineer** | *(mis. pengujian skenario & komparasi Base vs Finetuned, pencatatan troubleshooting, penyusunan laporan tutorial ini & slide presentasi)* |
