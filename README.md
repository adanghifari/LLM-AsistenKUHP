# Asisten Hukum KUHP Lokal

Proyek tugas besar membangun asisten informasi KUHP berbahasa Indonesia dengan local LLM, Dataset RAG KUHP, evaluasi sebelum/sesudah fine-tuning, dan website chat satu halaman lokal.

## Dokumentasi utama

- [Tutorial lengkap tugas besar (step-by-step)](TUTORIAL.md) · [kesiapan tugas besar](docs/KESIAPAN_TUGAS_BESAR.md)
- [PRD dan batas produk](docs/PRD.md)
- [Panduan pengembangan dan demo website](docs/DEVELOPMENT.md)
- [Arsitektur](docs/ARCHITECTURE.md) · [kontrak API](docs/API.md) · [model data](docs/DATA_MODEL.md)
- [Audit website](docs/AUDIT.md) · [prosedur pengujian](docs/TESTING.md)
- [Kesiapan fine-tuning](docs/PRE_FINETUNING_READINESS.md) · [riwayat Dataset RAG](docs/RAG_DATASET.md)

## Integrasi V6 (`chat-v11`, run `34977143`) — 27 Desember 2026

- **Integrasi penuh V6 di atas runtime `chat-v11`:** handoff `colab/kuhp-sft-v6-colab-handoff-34977143/` terverifikasi **32/32 file** (ukuran & SHA-256 cocok; run `34977143-1d4b-447b-9c27-2a5c49ce195b`, 744 step, `best_adapter` step 700, `best_validation_loss = 0,4146`, 2.975 train + 410 valid, revision `Qwen3-4B` & hash RAG v2 cocok). System prompt `legal_answer` dan `router` runtime `chat-v11` **identik SHA-256** dengan konfigurasi training V6.
- **Fitur web & launcher tergabung:** menyatukan alur `chat-v11` (`lay_index`, `legal_basis`, `statute_quotes`, `claim_checks`, 1x auto-repair validasi, `prefill_chunk_size=512`, reranker opsional `bge-reranker-v2-m3`) dengan launcher [start_v6_web.py](scripts/start_v6_web.py) (tanpa menyalin bobot, default `KUHP_EMBED_DEVICE=cpu`, DB terpisah `var/demo_v6.sqlite3`), flag `--turn-timeout` (default CLI `180s`, launcher V6 `600s`), serta indikator tahap pemrosesan aktual (`Turn.progress_phase`) di UI. Rincian keputusan ada di [D-25 s.d. D-29](docs/DECISIONS.md) dan panduan di [demo adapter V6](docs/DEVELOPMENT.md#demo-adapter-v6-chat-v11-run-34977143).

## Status proyek — 20 Desember 2026

- **Eksperimen V5 Final (`chat-v10`, LoRA Opsi B, run `883c24aa` selesai & terpasang aktif):** Training Colab A100 BF16 selesai `800/800` step (~1 jam 45m), `best_adapter_step_400` mencapai **`eval_loss = 0,3938`** (`eval_mean_token_accuracy = 90,04%`; lebih baik dari V4 `0,4000` dan V3 `0,4755`), handoff **15/15 file SHA-256** terverifikasi dan diimpor ke `checkpoints/kuhp-sft-v5-conversational-colab-883c24aa/`. Evaluasi live 20 turn `chat-v10` lokal ([chat_v10_live_v5_883c24aa.json](results/evaluation/chat_v10_live_v5_883c24aa.json)) mencatat **0/20 `validation_failed`**, suite standar naik ke **10/12 strict (11/12 substantif)** (termasuk `mencuri HP di meja kafe → Pasal 476`, `maling sajadah → Pasal 477(1)`, `beda Pasal 476 & 477`, OOS empatik natural untuk `cicilan leasing`, `resep`, `KUHAP`, dan `nasi goreng presiden` tanpa halusinasi maupun mismatch pailit). Evaluasi 3 benchmark beku V5 dan review ahli hukum masih pending.
- **Eksperimen fine-tuning V4 (`chat-v9`, run `b4daf81b` selesai di Colab A100):** Working tree memuat perbaikan matematis RRF (`hybrid_retrieval.py`), orkestrasi semi-formal `chat-v9` (`max_new_tokens=512`), trainer multi-task/multi-turn `final_assistant_completion_only` (LoRA Opsi A `r=8, alpha=16, q_proj/v_proj`), dan adapter V4 hasil run Colab `b4daf81b` (`572/572` step, A100 BF16, 51m 55s, `eval_loss` `0,4255 → 0,4000`, `eval_mean_token_accuracy 90,16%`, handoff 15/15 file terverifikasi di `checkpoints/kuhp-sft-v4-multitask-colab-b4daf81b/`). Evaluasi live `chat-v9` lokal ([chat_v9_live_v4_b4daf81b.json](results/evaluation/chat_v9_live_v4_b4daf81b.json)) mencatat **0 `validation_failed`**, lulus pada sapaan/identitas, Pasal 492, multi-turn follow-up ke Pasal 478, pencurian HP → Pasal 476, serta OOS/edge-case tanpa halusinasi; paket evaluasi 3 benchmark V4 tersedia di [colab/kuhp_colab_eval_v4.zip](colab/kuhp_colab_eval_v4.zip) & [colab/colab_evaluate_v4.ipynb](colab/colab_evaluate_v4.ipynb). Lihat [catatan eksperimen V4/V5](docs/FINETUNING_EXPERIMENT.md#eksperimen-v4-multi-taskmulti-turn--20-desember-2026) dan [audit V4/V5](docs/AUDIT.md#audit-browser-langsung-v3-dan-persiapan-paket-colab-v4-20-desember-2026).
- **Model terlatih terakhir: Qwen3-4B + adapter V3.** Pemilik memilih run Colab `132d6a58` (best step 372) sebagai baseline terlatih V3. Training selesai 372/372 step, 2 epoch, 1.488 train + 177 validation setelah 18 train dikeluarkan karena batas 3.072 token. Handoff 16/16 file cocok ukuran dan SHA-256. Evaluasi V3 telah diarsipkan di [results/evaluation/colab_v3_132d6a58](results/evaluation/colab_v3_132d6a58/): 20/20 file cocok ZIP; 630 baris base/adapter, seluruh metrics dan 10 baris comparison.csv terverifikasi. Status accuracy exact lookup 145/148, behavior 30/30, broad 135/137; citation recall behavior turun dari 90% ke 80%. Website sudah diubah agar memilih finetuned sebagai mode awal saat adapter tersedia. Lihat [catatan integrasi & audit V3/V4](docs/AUDIT.md#integrasi-adapter-v3-ke-website-20-desember-2026) dan [catatan eksperimen](docs/FINETUNING_EXPERIMENT.md#finalisasi-v3--20-desember-2026). V1/V2 dipertahankan sebagai pembanding; snapshot RAG v2 tetap aktif.

### Riwayat persiapan hingga 19 Desember 2026

- **Paket eksekusi Colab V3:** [panduan langkah pengguna](colab/V3_RUN_GUIDE.md) dan notebook/bundle V3 tersedia. Tujuh target kompatibilitas diperbaiki; kedua fungsi validator produksi lulus pada 1.868 record. Tokenisasi dan persetujuan review AI dilakukan di gate Colab sebelum smoke/training yang dijalankan pengguna; belum ada training V3. Final V1/V2 dan snapshot/indeks aktif tidak dipromosikan.

- **Status kandidat V3 terbaru:** [review P2 dan pengecualian P1](data/sft/candidate/v3/p2_revision/README.md) selesai pada level draf AI. Seluruh 265 P2 ditelaah: 67 direvisi, 188 dipertahankan, 10 dikeluarkan. Bersama 99 hold P1 dan 23 konsumen sumber bermasalah lainnya, total 132 record dikeluarkan; kandidat virtual tersisa 1.868. Patch incremental dan ledger tersedia; snapshot/final/index tetap. Review hukum independen, token, retrieval/runtime serta overlap benchmark lama belum selesai; `training_ready=false`. Catatan iterasi V3 di bawah adalah riwayat.

- **Revisi semantik P0 V3:** [`semantic_revision`](data/sft/candidate/v3/semantic_revision/README.md) adalah iterasi kandidat 2.000 record berdasarkan review 331 P0: 319 target direvisi, 202 pertanyaan diperbarui, 16 ID masih hold (12 tidak diubah dan 4 target diperbaiki tetapi chunk ditahan). 1.669 non-P0 tidak berubah. Belum siap training; review independen, 1.100 flag non-P0, token dan test candidate belum selesai.

- **Kandidat Q&A SFT V3:** `data/sft/candidate/v3/p0_rewrite/` berisi kandidat 2.000 record setelah 331 pertanyaan terpotong ditulis ulang berdasarkan evidence RAG terpilih. Semua contoh masih `pending_review`; token belum divalidasi, review manusia/ahli hukum dan 1.100 flag non-P0 belum selesai. Bukan `final/v3` atau `ready_for_training`; lihat [catatan kandidat](data/sft/candidate/v3/p0_rewrite/README.md).

- **Dataset RAG KUHP:** snapshot v2 dan indeks tersedia di data/rag/v2/ (623 pasal, 937 penjelasan, 5 efek hukum, 1.929 chunk). Validator paket sumber PASS. Pemeriksaan sumber tercatat single-pass; ini bukan jaminan bebas kesalahan hukum atau seluruh hukum pidana Indonesia.
- **Backbone:** Qwen3-4B lokal, revision 1cfa9a7208912126459214e8b04321603b3df60c, sudah berjalan untuk inferensi 4-bit NF4 pada RTX 5060 Laptop 8 GB.
- **Dataset Q&A SFT:** sumber 2.012 baris; kurasi v1 menghasilkan 1.477 contoh (1.181 train, 148 validation, 148 heldout). `final/v1` dipertahankan sebagai arsip run Colab terdahulu.
- **Dataset behavior v2:** `data/sft/final/v2/` memuat 1.165 train dan 161 validation. V2 menyelaraskan system prompt dengan runtime, mengeluarkan 233 baris yang melampaui 1.024 token setelah prompt diperbarui, serta menambahkan 100 contoh `needs_facts` dan 100 `out_of_scope` pada train. Lima kelompok pasal dipindah penuh ke validation agar tidak bocor. Run Colab baru selesai 292/292 step. Data sintetis dan benchmark hanya mendapat review owner-delegated AI; review manusia/ahli hukum belum dilakukan.
- **Pemisahan evaluasi:** 148 contoh test diubah menjadi benchmark A/B data/eval/benchmark_v2_sft_holdout.jsonl; 55 artikel test tidak muncul di train/validasi. Benchmark broad v1 memiliki 137 kasus dari 95 pasal dan tidak overlap dengan semua split SFT.
- **Baseline utama historis sebelum fine-tuning:** Qwen3-4B base + RAG meraih 143/148 (96,62%) status benar pada heldout; retrieval gold 148/148, satu validation failure, empat jawaban keliru abstain sebagai `out_of_scope`. Pada run pasangan A/B terbaru, base mendapat 144/148; metadata run historis tidak cukup untuk menyamakan keduanya, sehingga pembanding utama adapter adalah angka pasangan 144/148. Rincian ada di `results/evaluation/benchmark_v2_sft_holdout_baseline_report.md` dan laporan A/B.
- **Benchmark broad:** versi v1 berisi 137 kasus untuk cakupan perilaku tambahan. Run historis mencatat 15/137 status benar dan 121 validation_failed dengan pipeline/batas 320 token lama; run base guardfix2 terpisah mencatat 129/137. Pada pasangan A/B terbaru base mendapat 126/137 dan adapter 124/137. Angka dari run terpisah tidak digabungkan karena konfigurasi/prompt/provenance berbeda; rincian pasangan ada di laporan A/B.
- **Website lokal (riwayat 19 Desember):** frontend React/Vite dan backend FastAPI/SQLite telah tergabung. Saat itu working tree memakai `chat-v8`: LLM menafsirkan maksud dan menulis query sebelum retrieval; sapaan, pertanyaan tentang asisten, dan topik di luar cakupan tidak menjalankan retrieval; pertanyaan hukum memakai generasi kedua untuk jawaban berbukti. Smoke test offline Qwen menunjukkan percakapan dan follow-up tanpa pola gate sapaan, tetapi ringkasan unsur hukum masih kadang terlalu padat. Pemeriksaan terarah lulus 20 tes chat, 28 tes guardrail, serta typecheck, lint, dan build frontend. Ini bukan benchmark atau review hukum; submit chat melalui browser belum diuji ulang. Evaluasi A/B adapter selesai; demo UI dengan adapter dan review manusia masih perlu dilengkapi. Rincian serta batas bukti ada di [docs/AUDIT.md](docs/AUDIT.md).
- **Fine-tuning v1 (riwayat):** Colab attempt-003 selesai pada 296/296 step setelah resume dari checkpoint-44. Hasil A/B berpasangan: heldout 146/148 vs base 144/148, broad v1 124/137 vs base 126/137. Detail ada di [laporan v1](results/evaluation/finetuning_colab_52bedf0b_ab_report.md).
- **Fine-tuning behavior v2:** handoff run `776c2996-f250-4229-8543-0b542ceebb82` selesai 292/292 step, adapter best step 292 telah diimpor. Heldout exact-lookup: 148/148 status cocok vs base 144/148; citation recall turun dari 94,59% ke 86,49%. Behavior holdout 30 kasus: 28/30 vs base 29/30; `needs_facts` sama-sama 9/10, `out_of_scope` 19/20 vs 20/20, dengan satu adapter validation failure karena evidence tak relevan. Hasil campuran ini bukan bukti peningkatan hukum menyeluruh. Lihat [laporan A/B v2](results/evaluation/colab_behavior_v2_776c2996_ab_report.md), [laporan eksperimen](docs/FINETUNING_EXPERIMENT.md), [panduan Colab](colab/README.md), dan [audit](docs/AUDIT.md).
- **Langkah tugas besar berikutnya (riwayat 20 Desember):** review manusia/ahli hukum atas sampel jawaban dan sitasi, lalu uji adapter lewat UI dan simpan bukti demo. V3 saat itu dipilih sebagai model final eksperimen; default CLI tetap tanpa adapter sampai integrasi runtime diverifikasi. Benchmark behavior v2 hanya 30 kasus dan tidak cukup untuk klaim statistik luas.
- **Arsip catatan persiapan V3:** [overlay `hold_resolution`](data/sft/candidate/v3/hold_resolution/README.md), [draf koreksi P0 terisolasi](data/sft/candidate/v3/hold_resolution/final_source_patch/README.md), [review P1/P2](data/sft/candidate/v3/p1_p2_review/README.md), dan [review individual P1](data/sft/candidate/v3/p1_revision/README.md) tetap disimpan sebagai riwayat audit V3 tanpa mempromosikan snapshot aktif.

Bobot model dan PDF sumber tidak masuk Git. Dataset dan indeks RAG sudah dibundel; clone repo ini tidak membutuhkan clone repo dataset tambahan.

## Alur proyek

~~~mermaid
flowchart TD
    A[PDF dan sumber hukum] --> B[Ekstraksi dan audit sumber]
    B --> C[Dataset RAG KUHP v2 + indeks]
    C --> D[Pertanyaan pengguna]
    D --> E["Qwen3-4B router: maksud & query"]
    E -->|Pertanyaan hukum| F["Retrieval hybrid + lay_index (+ reranker opsional)"]
    F --> G["Qwen3-4B jawaban dari bukti (+ 1x repair)"]
    E -->|Percakapan / meta| H[Respons tanpa retrieval]
    E -->|Luar cakupan| I["Cek ulang sumber (bila reranker aktif)"]
    I -->|Tidak relevan| H
    I -->|Relevan| G
    G --> J["Validator, legal_basis, statute_quotes & registri sumber"]
    J --> K[Jawaban, klarifikasi, atau fallback berbukti]

    S1[QnA sumber & kurasi V1–V6] --> S2[Validasi & split per pasal]
    S2 --> S3["Train 2.975 + valid 410 (V6)"]
    S2 --> S4[Benchmark beku & tes awam]
    S4 --> S5[Baseline base + RAG]
    S3 --> S6[QLoRA NF4 di Colab]
    S6 --> S7[Perbandingan base vs adapter]
    S5 --> S7
~~~

Dataset RAG memasok sumber hukum saat menjawab. Dataset SFT melatih perilaku keluaran dengan konteks dan bukti; ia tidak menggantikan RAG atau memperbarui hukum di luar snapshot.

## Batas asisten

Demo hanya mencakup materi yang tersedia di Dataset RAG KUHP snapshot v2. Sistem mencari bukti di seluruh snapshot dan menahan jawaban bila bukti tidak cukup. Topik di luar snapshot tidak boleh ditebak. Sistem memberi informasi, bukan menetapkan kesalahan atau menggantikan nasihat ahli hukum. Rincian dan batas tanggal ada di [docs/PRD.md](docs/PRD.md).

## Struktur utama

~~~
app.py                            UI Gradio lokal (jalur lama)
data/rag/v2/                      Dataset RAG KUHP aktif dan indeks
data/retrieval/lay_v1/            Indeks istilah awam per pasal (chat-v11)
data/sft/source/v1/               Q&A asal 2.012 baris dan provenance
data/sft/source/v6/               Tabel pertanyaan awam tim (200 baris) & audit overlap
data/sft/candidate/v1..v6/        Kandidat kurasi SFT V1 hingga V6 (aktif: v6)
data/sft/final/v1..v2/            Dataset final historis V1/V2
data/eval/                        Benchmark beku (148, 30, 137) dan set awam lay_v1
src/kuhp_assistant/               Retrieval, reranker, prompt chat-v11, validasi, model, backend web
web/                              Frontend chat React + TypeScript + Vite
docs/                             PRD, arsitektur, keamanan, demo, audit, kesiapan ML
scripts/                          Build/validate dataset, launcher V6, evaluasi, preflight, training
audit/sft_training_runs/          Arsip metadata run & handoff Colab (V1–V6)
docs/PRE_FINETUNING_READINESS.md  Status dan gerbang pra-finetuning
docs/PRD.md                       Kebutuhan dan batas produk
docs/RAG_DATASET.md               Konteks persiapan Dataset RAG
~~~

## Model dan library

- Backbone lokal: Qwen3-4B, revision dipatok pada manifest.
- Retrieval: BM25 + intfloat/multilingual-e5-small + istilah awam per pasal, diurutkan BAAI/bge-reranker-v2-m3 (opsional).
- Fine-tuning yang digunakan: QLoRA NF4 melalui PyTorch, Transformers, Datasets, TRL, PEFT, Accelerate, dan bitsandbytes.
- UI lama dan grafik: Gradio dan Matplotlib.
- Website lokal: React, TypeScript, Vite, FastAPI, dan SQLite.

## Persiapan clone

Gunakan Python 3.12. Pasang PyTorch CUDA yang cocok dengan GPU/driver, lalu dependensi repo. Contoh PowerShell dari root proyek:

~~~powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
$env:HF_HOME=(Join-Path (Get-Location) '.hf-cache')
~~~

Unduh bobot ke direktori lokal yang diabaikan Git:

~~~powershell
hf download intfloat/multilingual-e5-small --revision 614241f622f53c4eeff9890bdc4f31cfecc418b3 --local-dir .models/multilingual-e5-small
hf download Qwen/Qwen3-4B --revision 1cfa9a7208912126459214e8b04321603b3df60c --local-dir .models/Qwen3-4B
hf download BAAI/bge-reranker-v2-m3 --revision 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e --local-dir .models/bge-reranker-v2-m3
~~~

Reranker (sekitar 2,3 GB unduhan, 1,1 GB VRAM) sangat memengaruhi ketepatan pencarian. Tanpa bobot ini website tetap berjalan, tetapi urutan sumber lebih lemah dan penolakan router tidak dicek ulang.

Data dan indeks RAG sudah dibundel, jadi tidak perlu membangun ulang indeks untuk demo.

## Menjalankan website lokal

Build frontend dan jalankan backend dari root repository:

~~~powershell
npm --prefix web ci
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web run build

$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --source-only --port 8000
~~~

Untuk mode dengan backbone Qwen3-4B lokal tanpa adapter fine-tuned, jalankan backend tanpa flag --source-only:

~~~powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m kuhp_assistant.web --port 8000
~~~

Untuk demo V6 (`chat-v11`, run `34977143`), gunakan launcher [scripts/start_v6_web.py](scripts/start_v6_web.py) sesuai [panduan demo adapter V6](docs/DEVELOPMENT.md#demo-adapter-v6-chat-v11-run-34977143). Untuk demo V3 historis, ikuti [panduan adapter V3](docs/DEVELOPMENT.md#demo-model-final-v3-historis). Buka http://127.0.0.1:8000/. Langkah setup lengkap, konfigurasi, troubleshooting, dan batas demo ada di [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Jalur Gradio lama tetap tersedia melalui app.py.

## Evaluasi A/B

- Broad benchmark v1: 137 kasus, dipakai untuk diagnostik luas termasuk out-of-scope, needs-facts, waktu, dan perbandingan. Run awalnya rendah; sesudah dibuka untuk diagnosis, gunakan sebagai hasil supplementary.
- Primary exact-lookup holdout v2: 148 kasus dari split test, per artikel disjoint dari train/validation. Hasil retrieval-only 148/148 gold evidence terambil.
- Metrik: status accuracy, validation failure rate beserta alasan, retrieval hit/recall/MRR, gold citation precision/recall, latency, dan pada holdout v2 exact text match serta word-level token F1. Word F1 adalah kemiripan leksikal, bukan penilaian hukum.
- Run base dan adapter harus memakai benchmark/hash yang sama, RAG yang sama, prompt, top-k, batas token, dan greedy generation yang sama. Raw generation hanya disimpan pada artefak evaluasi statis untuk audit.

Perintah baseline heldout:

~~~powershell
.venv\Scripts\python.exe scripts/evaluate_snapshot.py --cases data/eval/benchmark_v2_sft_holdout.jsonl --manifest data/eval/benchmark_v2_sft_holdout_manifest.json --output results/evaluation/benchmark_v2_sft_holdout_base_qwen3_4b.jsonl
~~~

Setelah adapter tersedia, evaluator menerima argumen --adapter dengan path folder adapter dan merekam mode base serta finetuned secara berpasangan. Grafik dibuat dengan scripts/plot_evaluation.py dari file metrics berpasangan.

## Gerbang dan bukti fine-tuning

Bagian ini merekam prosedur historis V2; tidak perlu menjalankan ulang training.

1. `data/sft/final/v2/` dan `data/eval/benchmark_v2_behavior_holdout.jsonl` harus lolos pemeriksaan hash, schema, token, prompt, evidence, dan pemisahan pasal.
2. Heldout exact-lookup 148 kasus tetap tidak dipakai untuk training/pemilihan checkpoint; benchmark behavior baru menjadi evaluasi tambahan.
3. `scripts/train.py --preflight-only` harus PASS pada model revision dan data v2 lokal.
4. Compatibility smoke dua optimizer step harus lulus pada GPU Colab sebelum full run. Smoke lama memakai dataset v1 dan tidak menggantikan pemeriksaan v2.
5. Jalankan eksperimen baru dari base Qwen3-4B, bukan checkpoint/adapter attempt-003. Jadwal saat ini diperkirakan 292 optimizer step untuk 2 epoch.
6. Setelah training, evaluasi base dan adapter berpasangan pada heldout utama serta benchmark behavior v2; catat config, log, kurva loss, metrik, dan batas hasil.

Lihat `docs/PRE_FINETUNING_READINESS.md` untuk status kesiapan dan `docs/FINETUNING_EXPERIMENT.md` untuk jejak run serta keluaran yang perlu dilengkapi. Rencana tugas besar ada di `docs/PRD.md`.
