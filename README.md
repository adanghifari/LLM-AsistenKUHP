# Asisten Hukum KUHP Lokal

Proyek tugas besar membangun asisten informasi KUHP berbahasa Indonesia dengan local LLM, Dataset RAG KUHP, evaluasi sebelum/sesudah fine-tuning, dan website chat satu halaman lokal.

## Dokumentasi utama

- [PRD dan batas produk](docs/PRD.md)
- [Panduan pengembangan dan demo website](docs/DEVELOPMENT.md)
- [Arsitektur](docs/ARCHITECTURE.md) · [kontrak API](docs/API.md) · [model data](docs/DATA_MODEL.md)
- [Audit website](docs/AUDIT.md) · [prosedur pengujian](docs/TESTING.md)
- [Kesiapan fine-tuning](docs/PRE_FINETUNING_READINESS.md) · [riwayat Dataset RAG](docs/RAG_DATASET.md)

## Status proyek — 20 Desember 2026

- **Dataset RAG KUHP:** snapshot v2 dan indeks tersedia di data/rag/v2/ (623 pasal, 937 penjelasan, 5 efek hukum, 1.929 chunk). Validator paket sumber PASS. Pemeriksaan sumber tercatat single-pass; ini bukan jaminan bebas kesalahan hukum atau seluruh hukum pidana Indonesia.
- **Backbone:** Qwen3-4B lokal, revision 1cfa9a7208912126459214e8b04321603b3df60c, sudah berjalan untuk inferensi 4-bit NF4 pada RTX 5060 Laptop 8 GB.
- **Dataset Q&A SFT:** sumber 2.012 baris; kurasi v1 menghasilkan 1.477 contoh (1.181 train, 148 validation, 148 heldout). `final/v1` dipertahankan sebagai arsip run Colab terdahulu.
- **Dataset behavior v2:** `data/sft/final/v2/` memuat 1.165 train dan 161 validation. V2 menyelaraskan system prompt dengan runtime, mengeluarkan 233 baris yang melampaui 1.024 token setelah prompt diperbarui, serta menambahkan 100 contoh `needs_facts` dan 100 `out_of_scope` pada train. Lima kelompok pasal dipindah penuh ke validation agar tidak bocor. Run Colab baru selesai 292/292 step. Data sintetis dan benchmark hanya mendapat review owner-delegated AI; review manusia/ahli hukum belum dilakukan.
- **Pemisahan evaluasi:** 148 contoh test diubah menjadi benchmark A/B data/eval/benchmark_v2_sft_holdout.jsonl; 55 artikel test tidak muncul di train/validasi. Benchmark broad v1 memiliki 137 kasus dari 95 pasal dan tidak overlap dengan semua split SFT.
- **Baseline utama historis sebelum fine-tuning:** Qwen3-4B base + RAG meraih 143/148 (96,62%) status benar pada heldout; retrieval gold 148/148, satu validation failure, empat jawaban keliru abstain sebagai `out_of_scope`. Pada run pasangan A/B terbaru, base mendapat 144/148; metadata run historis tidak cukup untuk menyamakan keduanya, sehingga pembanding utama adapter adalah angka pasangan 144/148. Rincian ada di `results/evaluation/benchmark_v2_sft_holdout_baseline_report.md` dan laporan A/B.
- **Benchmark broad:** versi v1 berisi 137 kasus untuk cakupan perilaku tambahan. Run historis mencatat 15/137 status benar dan 121 validation_failed dengan pipeline/batas 320 token lama; run base guardfix2 terpisah mencatat 129/137. Pada pasangan A/B terbaru base mendapat 126/137 dan adapter 124/137. Angka dari run terpisah tidak digabungkan karena konfigurasi/prompt/provenance berbeda; rincian pasangan ada di laporan A/B.
- **Website lokal:** frontend React/Vite dan backend FastAPI/SQLite telah tergabung. Working tree memakai `chat-v8`: LLM menafsirkan maksud dan menulis query sebelum retrieval; sapaan, pertanyaan tentang asisten, dan topik di luar cakupan tidak menjalankan retrieval; pertanyaan hukum memakai generasi kedua untuk jawaban berbukti. Smoke test offline Qwen menunjukkan percakapan dan follow-up tanpa pola gate sapaan, tetapi ringkasan unsur hukum masih kadang terlalu padat. Pemeriksaan terarah lulus 20 tes chat, 28 tes guardrail, serta typecheck, lint, dan build frontend. Ini bukan benchmark atau review hukum; submit chat melalui browser belum diuji ulang. Evaluasi A/B adapter selesai; demo UI dengan adapter dan review manusia masih perlu dilengkapi. Rincian serta batas bukti ada di [docs/AUDIT.md](docs/AUDIT.md).
- **Fine-tuning v1 (riwayat):** Colab attempt-003 selesai pada 296/296 step setelah resume dari checkpoint-44. Hasil A/B berpasangan: heldout 146/148 vs base 144/148, broad v1 124/137 vs base 126/137. Detail ada di [laporan v1](results/evaluation/finetuning_colab_52bedf0b_ab_report.md).
- **Fine-tuning behavior v2:** handoff run `776c2996-f250-4229-8543-0b542ceebb82` selesai 292/292 step, adapter best step 292 telah diimpor. Heldout exact-lookup: 148/148 status cocok vs base 144/148; citation recall turun dari 94,59% ke 86,49%. Behavior holdout 30 kasus: 28/30 vs base 29/30; `needs_facts` sama-sama 9/10, `out_of_scope` 19/20 vs 20/20, dengan satu adapter validation failure karena evidence tak relevan. Hasil campuran ini bukan bukti peningkatan hukum menyeluruh. Lihat [laporan A/B v2](results/evaluation/colab_behavior_v2_776c2996_ab_report.md), [laporan eksperimen](docs/FINETUNING_EXPERIMENT.md), [panduan Colab](colab/README.md), dan [audit](docs/AUDIT.md).
- **Fine-tuning behavior v3:** handoff `132d6a58` selesai pada 372/372 step. Pada heldout exact-lookup hasilnya 146/148 status benar (baseline 144/148), citation precision/recall 89,81%/95,27%; pada behavior v2 hasilnya 30/30 (baseline 29/30). Pada 10 kasus `needs_facts`, citation recall 90% (baseline 100%). Dari tiga adapter, v3 paling seimbang pada bukti yang tersedia; v2 tertinggi untuk exact lookup saja. [Laporan perbandingan dan grafik ketiga run](results/evaluation/three_finetune_comparison.md) mencatat bahwa benchmark behavior berbeda untuk v1, dan seluruh skor masih otomatis tanpa review ahli.
- **Langkah tugas besar berikutnya:** review manusia/ahli hukum atas sampel jawaban dan sitasi, lalu uji kandidat adapter lewat UI dan simpan bukti demo. Belum ada adapter yang ditetapkan sebagai model default. Benchmark behavior hanya 30 kasus untuk v2/v3 dan tidak cukup untuk klaim statistik luas.

Bobot model dan PDF sumber tidak masuk Git. Dataset dan indeks RAG sudah dibundel; clone repo ini tidak membutuhkan clone repo dataset tambahan.

## Alur proyek

~~~mermaid
flowchart TD
    A[PDF dan sumber hukum] --> B[Ekstraksi dan audit sumber]
    B --> C[Dataset RAG KUHP + indeks]
    C --> D[Pertanyaan pengguna]
    D --> E[Qwen3-4B menafsirkan maksud dan menulis query]
    E -->|Pertanyaan hukum| F[Retrieval bukti]
    F --> G[Qwen3-4B menyusun jawaban dari bukti]
    E -->|Percakapan/meta/luar-cakupan| H[Respons tanpa retrieval]
    G --> I[Validator dan registri sumber]
    I --> J[Jawaban, klarifikasi, atau fallback berbukti]

    H[QnA sumber 2.012 baris] --> I[Kurasi deterministik ke snapshot aktif]
    I --> J[Validasi seluruh baris dan split per pasal]
    J --> K[Train 1.165 + validation 161]
    J --> L[Heldout 148; tidak untuk training]
    L --> M[Baseline base + RAG]
    K --> N[QLoRA setelah tahap persiapan]
    N --> O[Base vs adapter pada benchmark, RAG, prompt, dan parameter yang sama]
    M --> O
~~~

Dataset RAG memasok sumber hukum saat menjawab. Dataset SFT melatih perilaku keluaran dengan konteks dan bukti; ia tidak menggantikan RAG atau memperbarui hukum di luar snapshot.

## Batas asisten

Demo hanya mencakup materi yang tersedia di Dataset RAG KUHP snapshot v2. Sistem mencari bukti di seluruh snapshot dan menahan jawaban bila bukti tidak cukup. Topik di luar snapshot tidak boleh ditebak. Sistem memberi informasi, bukan menetapkan kesalahan atau menggantikan nasihat ahli hukum. Rincian dan batas tanggal ada di [docs/PRD.md](docs/PRD.md).

## Struktur utama

~~~
app.py                            UI Gradio lokal (jalur lama)
data/rag/v2/                      Dataset RAG KUHP aktif dan indeks
data/sft/source/v1/               Q&A asal 2.012 baris dan provenance
data/sft/candidate/v1/            kandidat lama, disimpan sebagai arsip
data/sft/candidate/v2/            hasil kurasi terhadap snapshot RAG aktif
data/sft/final/v1/                dataset asli yang dipakai run Colab terdahulu
data/sft/final/v2/                dataset behavior yang dipakai pada run Colab v2
data/eval/                        broad, exact-lookup, dan behavior benchmark
src/kuhp_assistant/               retrieval, prompt, validasi, model, dan backend web
web/                               frontend chat React + TypeScript + Vite
docs/                              PRD, arsitektur, keamanan, demo, audit, kesiapan ML
scripts/                           build/validate dataset, evaluasi, preflight, training
audit/sft_curation_v2/            report, ledger pengecualian, validasi, iterasi
docs/PRE_FINETUNING_READINESS.md        status dan gerbang pra-finetuning
docs/PRD.md                             kebutuhan dan batas produk
docs/RAG_DATASET.md                     konteks persiapan Dataset RAG
~~~

## Model dan library

- Backbone lokal: Qwen3-4B, revision dipatok pada manifest.
- Retrieval: BM25 + intfloat/multilingual-e5-small + NumPy.
- Fine-tuning yang direncanakan: QLoRA NF4 melalui PyTorch, Transformers, Datasets, TRL, PEFT, Accelerate, dan bitsandbytes.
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
~~~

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

Buka http://127.0.0.1:8000/. Langkah setup lengkap, konfigurasi, troubleshooting, dan batas demo ada di [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Jalur Gradio lama tetap tersedia melalui app.py.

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

1. `data/sft/final/v2/` dan `data/eval/benchmark_v2_behavior_holdout.jsonl` harus lolos pemeriksaan hash, schema, token, prompt, evidence, dan pemisahan pasal.
2. Heldout exact-lookup 148 kasus tetap tidak dipakai untuk training/pemilihan checkpoint; benchmark behavior baru menjadi evaluasi tambahan.
3. `scripts/train.py --preflight-only` harus PASS pada model revision dan data v2 lokal.
4. Compatibility smoke dua optimizer step harus lulus pada GPU Colab sebelum full run. Smoke lama memakai dataset v1 dan tidak menggantikan pemeriksaan v2.
5. Jalankan eksperimen baru dari base Qwen3-4B, bukan checkpoint/adapter attempt-003. Jadwal saat ini diperkirakan 292 optimizer step untuk 2 epoch.
6. Setelah training, evaluasi base dan adapter berpasangan pada heldout utama serta benchmark behavior v2; catat config, log, kurva loss, metrik, dan batas hasil.

Lihat `docs/PRE_FINETUNING_READINESS.md` untuk status kesiapan dan `docs/FINETUNING_EXPERIMENT.md` untuk jejak run serta keluaran yang perlu dilengkapi. Rencana tugas besar ada di `docs/PRD.md`.
