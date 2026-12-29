# Kesiapan Pemenuhan Tugas Besar — Fine-Tuning Local LLM

**Pembaruan:** 27 Desember 2026  
**Branch acuan:** `feat/v6-web-integration` (repository: `https://github.com/adanghifari/LLM-AsistenKUHP.git`)  
**Acuan rubrik:** *Panduan Proyek Kelompok: Fine-Tuning Local LLM* (4 halaman, total 100 poin).

Dokumen ini memetakan **status pemenuhan aktual** setiap kriteria tugas besar terhadap artefak nyata di repository, sekaligus memisahkan dengan jujur mana yang **sudah tersedia dan terverifikasi** versus mana yang **masih perlu dilengkapi tim** sebelum pengumpulan atau presentasi.

---

## 1. Matriks Pemenuhan Rubrik (100 Poin)

| No | Kriteria Penilaian | Bobot | Status Saat Ini | Bukti Nyata di Repository | Kekurangan yang Masih Perlu Dilengkapi |
| --- | --- | ---: | --- | --- | --- |
| 1 | **Kualitas & Struktur Dokumen Tutorial** | 25% | **Siap Bahan, Belum Dikemas Final** | [README.md](../README.md), [ARCHITECTURE.md](ARCHITECTURE.md), [DEVELOPMENT.md](DEVELOPMENT.md), [V6_RUN_GUIDE.md](../colab/V6_RUN_GUIDE.md), [FINETUNING_EXPERIMENT.md](FINETUNING_EXPERIMENT.md), [AUDIT.md](AUDIT.md), 30+ tangkapan layar UI di `audit/ui_evidence/` | Belum ada **1 dokumen laporan tutorial step-by-step tunggal** (PDF / Slide PPTX / Video / Blog) yang ditulis santai & mengalir dari awal sampai akhir khusus untuk dibaca dosen/pembaca awam, beserta screenshot kode & perbandingan Base vs V6. |
| 2 | **Persiapan & Preprocessing Dataset** | 20% | **Terpenuhi Penuh** | Korpus RAG [data/rag/v2/](../data/rag/v2/README.md) (`623` pasal, `937` penjelasan, `5` efek hukum, `1.929` chunk, validator `PASS`); indeks awam `data/retrieval/lay_v1/`; dataset SFT V1–V6 (`data/sft/candidate/v6/`: `2.975` train + `410` valid, JSONL + `token_ledger.jsonl`, `build_report.json`, `validation.json`) | Secara teknis lengkap; tinggal merangkum evolusi & analisis dataset (V1→V6, pemisahan pasal, anti-leakage, pembersihan filler) ke dalam laporan tutorial. |
| 3 | **Proses Fine-Tuning & Teknis AI** | 25% | **Terpenuhi Penuh** | Backbone `Qwen/Qwen3-4B` (rev `1cfa9a72...`); 6 iterasi QLoRA NF4 terdokumentasi ([FINETUNING_EXPERIMENT.md](FINETUNING_EXPERIMENT.md)); notebook Colab V1–V6 (`colab/*.ipynb`); log & config run di `audit/sft_training_runs/` termasuk V6 `34977143`; grafik A/B V1–V3 (`results/evaluation/colab_v3_132d6a58/`); **grafik kurva training/validation loss V6 & perbandingan V3–V6** ([v6_34977143_training_curve.png](../results/evaluation/training_curves/v6_34977143_training_curve.png), [v3_to_v6_loss_comparison.png](../results/evaluation/training_curves/v3_to_v6_loss_comparison.png), [v3_to_v6_metrics_summary.json](../results/evaluation/training_curves/v3_to_v6_metrics_summary.json)) | Evaluasi formal V6 pada `lay_dev_v1`/`lay_final_v1` masih `pending` (opsional jika sudah memakai bukti A/B V3 + uji live V4–V6 + kurva training V6). |
| 4 | **Deployment & Demo Sistem** | 20% | **Terpenuhi Penuh (Siap Demo)** | Website lokal full-stack React 19 + TypeScript + FastAPI + SQLite (`web/`, `src/kuhp_assistant/web/`); launcher 1 perintah [start_v6_web.py](../scripts/start_v6_web.py); switcher mode **Base vs Finetuned vs Source-Only** langsung di UI; indikator proses real-time (`Turn.progress_phase`); panel `Bunyi pasal` & `Ancaman pidana` verbatim; tunnel opsional [start_ngrok_web.ps1](../scripts/start_ngrok_web.ps1); **162/162 unit test PASS** | Siapkan **3–4 skenario pertanyaan demo** untuk perbandingan langsung Base vs Finetuned (V6) + ambil screenshot berdampingan untuk dilampirkan di laporan/slide. |
| 5 | **Kontribusi & Kerja Kelompok** | 10% | **Belum Lengkap** | Templat kebutuhan di [PRD.md](PRD.md) | **Belum ada daftar nama, NIM, pembagian 4 peran (job desk), dan bukti kontribusi tiap anggota** di dokumen/laporan. Wajib diisi tim sebelum submit & dikuasai masing-masing anggota untuk sesi tanya jawab. |

---

## 2. Cek Instruksi Tugas Umum (Halaman 1 Panduan)

| Syarat Panduan | Status | Catatan Factual |
| --- | --- | --- |
| Format output laporan tutorial step-by-step + code/notebook + link Git | **Parsial** | Code, skrip Python, grafik kurva training, dan notebook Colab (`.ipynb`) sudah lengkap dan tersinkron di branch `feat/v6-web-integration` pada GitHub. Dokumen laporan tutorial final (PDF/PPTX/Video/Blog) tinggal disusun dari bahan terverifikasi di Bagian 4. |
| Ruang lingkup: dataset → fine-tuning LoRA/QLoRA → kuantisasi → deployment lokal (CLI/Web UI/API) | **Terpenuhi** | Lengkap dari ekstraksi & kurasi dataset, QLoRA NF4 4-bit, sampai deployment lokal FastAPI + React Web UI + jalur Gradio (`app.py`) + launcher CLI. |
| Kriteria demo: model bisa diuji langsung & menunjukkan perbedaan sebelum vs sesudah fine-tuning | **Terpenuhi** | UI lokal menyediakan pilihan mode **Model dasar (Base)** dan **Model terlatih (Finetuned)** pada halaman yang sama, serta ada bukti terukur V3 (`results/evaluation/colab_v3_132d6a58/`) dan uji live V4/V5/V6 (`results/evaluation/chat_*_live_*.json`). |
| Media publikasi (PDF/Markdown, Slide PPTX, Video, atau Blog) + ilustrasi pendukung | **Belum Final** | Diagram Mermaid & 30+ screenshot UI lama tersedia; tinggal pilih media pengumpulan (mis. PDF/Slide/Video) lalu lengkapi dengan grafik loss V6 dan screenshot perbandingan Base vs V6 terbaru. |

---

## 3. Ringkasan Terverifikasi Evolusi Fine-Tuning (V1–V6)

Seluruh angka di bawah dibaca langsung dari `run_config.json`, `HANDOFF.json`, dan arsip evaluasi di repository (bukan perkiraan):

| Versi | Run ID | GPU | Data (Train / Valid) | Max Length | LoRA | Optimizer Steps (Best) | Best Val Loss | Artefak Audit / Evaluasi |
| --- | --- | --- | ---: | ---: | --- | ---: | ---: | --- |
| **V1** | `52bedf0b` | Tesla T4 | 1.181 / 148 | 1.024 | `r=8, α=16` (2 modul) | 296 (296) | `0,0020`\* | `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/`, `results/evaluation/finetuning_colab_52bedf0b_ab_report.md` |
| **V2** | `776c2996` | Tesla T4 | 1.165 / 161 | 1.024 | `r=8, α=16` (2 modul) | 292 (292) | `0,0315`\* | `audit/sft_training_runs/kuhp-sft-colab-776c2996/`, `results/evaluation/colab_behavior_v2_776c2996_ab_report.md` |
| **V3** | `132d6a58` | Tesla T4 | 1.488 / 177 | 3.072 | `r=8, α=16` (2 modul) | 372 (372) | `0,4755` | `colab/kuhp-sft-colab-handoff-132d6a58/`, `results/evaluation/colab_v3_132d6a58/` (310/315 vs Base 298/315) |
| **V4** | `b4daf81b` | A100 40GB | 2.284 / 301 | 3.072 | `r=8, α=16` (2 modul) | 572 (572) | `0,4000` | `audit/sft_training_runs/kuhp-sft-v4-colab-b4daf81b/`, `results/evaluation/chat_v9_live_v4_b4daf81b.json` |
| **V5** | `883c24aa` | A100 40GB | 3.196 / 477 | 3.072 | `r=16, α=32` (7 modul) | 800 (400) | `0,3938` | `audit/sft_training_runs/kuhp-sft-v5-colab-883c24aa/`, `results/evaluation/chat_v10_live_v5_883c24aa.json` |
| **V6** | `34977143` | NVIDIA L4 | 2.975 / 410 | 3.584 | `r=16, α=32` (7 modul) | 744 (700) | `0,4146` | `audit/sft_training_runs/kuhp-sft-v6-colab-34977143/`, `results/evaluation/chat_v11_live_v6_34977143.json` |

> \*Catatan teknis penting untuk presentasi/tanya jawab: angka validation loss V1/V2 **tidak dapat dibandingkan mentah** dengan V3–V6 karena distribusi tugas, panjang konteks (`1.024` vs `3.072–3.584`), dan masking loss berbeda (V4–V6 memakai `final_assistant_completion_only` pada multi-task router + legal QA + multi-turn).

### Artefak Visual Grafik Siap Pakai untuk Laporan & Slide

Semua grafik dihasilkan langsung secara deterministik dari `training_log.json` & arsip evaluasi (skrip reproduksi: [plot_training_curves.py](../scripts/plot_training_curves.py)):

- **Kurva detail training V6 (3 panel: Loss, Token Accuracy, Gradient Norm & LR):** [v6_34977143_training_curve.png](../results/evaluation/training_curves/v6_34977143_training_curve.png)
- **Perbandingan evolusi loss & validation accuracy V3–V6:** [v3_to_v6_loss_comparison.png](../results/evaluation/training_curves/v3_to_v6_loss_comparison.png)
- **Ringkasan metrik JSON terverifikasi V3–V6:** [v3_to_v6_metrics_summary.json](../results/evaluation/training_curves/v3_to_v6_metrics_summary.json)
- **Grafik perbandingan benchmark Base vs V1/V2/V3:** [comparison.png](../results/evaluation/colab_v3_132d6a58/comparison.png)
- **Screenshot UI website (light/dark, desktop/mobile, zoom 200%):** folder `audit/ui_evidence/` (30+ tangkapan layar)

---

## 4. Peta Sumber Dokumentasi untuk Menyusun Laporan / Tutorial

Dokumentasi di repository sudah teraudit (0 tautan putus, 0 pagar code block tak tertutup, seluruh kontrak API/UI/runtime selaras dengan kode `feat/v6-web-integration`) dan dapat langsung dipakai sebagai **sumber primer bebas halusinasi** untuk setiap bab laporan:

| Bab Laporan / Tutorial | Dokumen Sumber Primer di Repo |
| --- | --- |
| Latar belakang, tujuan, ruang lingkup & batas produk | [PRD.md](PRD.md), [README.md](../README.md) |
| Arsitektur sistem, alur RAG `chat-v11`, worker & API | [ARCHITECTURE.md](ARCHITECTURE.md), [API.md](API.md), [DATA_MODEL.md](DATA_MODEL.md) |
| Persiapan korpus RAG KUHP (UU 1/2023 & UU 1/2026) | [RAG_DATASET.md](RAG_DATASET.md), [data/rag/v2/README.md](../data/rag/v2/README.md) |
| Kurasi dataset SFT, validasi, & eksperimen fine-tuning V1–V6 | [FINETUNING_EXPERIMENT.md](FINETUNING_EXPERIMENT.md), [PRE_FINETUNING_READINESS.md](PRE_FINETUNING_READINESS.md), [DECISIONS.md](DECISIONS.md) |
| Langkah replikasi training di Google Colab | [colab/V6_RUN_GUIDE.md](../colab/V6_RUN_GUIDE.md), [colab/README.md](../colab/README.md), `colab/colab_finetune_qwen3_4b_v6.ipynb` |
| Instalasi lokal, menjalankan website V6, & ngrok | [DEVELOPMENT.md](DEVELOPMENT.md), [start_v6_web.py](../scripts/start_v6_web.py), [start_ngrok_web.ps1](../scripts/start_ngrok_web.ps1) |
| Perilaku AI, guardrail anti-halusinasi & keamanan | [AI_BEHAVIOR.md](AI_BEHAVIOR.md), [SECURITY.md](SECURITY.md) |
| Pengujian, bukti audit, & keterbatasan jujur | [TESTING.md](TESTING.md), [AUDIT.md](AUDIT.md) |

---

## 5. Templat Pembagian Peran 4 Anggota (Wajib Diisi Tim — Bobot 10%)

Lengkapi tabel berikut sebelum pengumpulan laporan agar kriteria **Kontribusi & Kerja Kelompok (10%)** terpenuhi penuh:

| Anggota | Nama & NIM | Peran (sesuai Panduan) | Tanggung Jawab & Bukti Kontribusi Nyata |
| --- | --- | --- | --- |
| Anggota 1 | *(isi nama & NIM)* | Data Engineer & Prep Specialist | *(mis. ekstraksi/audit RAG v2, kurasi JSONL SFT, tabel QA awam, validasi overlap)* |
| Anggota 2 | *(isi nama & NIM)* | ML / Fine-Tuning Engineer | *(mis. setup QLoRA NF4, hyperparameter LoRA, eksekusi Colab V1–V6, analisis kurva loss)* |
| Anggota 3 | *(isi nama & NIM)* | Deployment & Integration Specialist | *(mis. backend FastAPI/SQLite, frontend React/Vite, launcher V6, indikator proses, ngrok)* |
| Anggota 4 | *(isi nama & NIM)* | Technical Writer & QA Engineer | *(mis. pengujian skenario, komparasi Base vs Finetuned, penyusunan laporan tutorial & slide)* |

---

## 6. Checklist Final Sebelum Pengumpulan

- [x] **Buat grafik PNG kurva training/validation loss V6 & perbandingan V3–V6** (`results/evaluation/training_curves/`).
- [x] **Commit & push** branch `feat/v6-web-integration` ke GitHub agar link repositori memuat kode, tes (`162/162 PASS`), grafik, dan dokumentasi terbaru.
- [ ] **Ambil 3–4 screenshot perbandingan langsung `Base` vs `Finetuned (V6)`** di website lokal (disarankan: pencurian HP Pasal 476, pinjam motor lalu dijual Pasal 486, bunyi Pasal 470 dengan blok `Bunyi pasal` + `Ancaman pidana`, serta cicilan leasing `out_of_scope`).
- [ ] **Susun 1 dokumen laporan tutorial step-by-step** (PDF / Slide PPTX / Video / Blog) memakai bahan terverifikasi dari Bagian 4 di atas.
- [ ] **Lengkapi tabel pembagian peran 4 anggota** (Bagian 5) dan pastikan tiap anggota memahami alur teknis serta batas sistem (chunk-level RAG tanpa header Bab/Bagian, batas `top_k = 5`, opsionalitas `bge-reranker-v2-m3`, dan `legal_expert_review_performed: false`).
