# Asisten Hukum KUHP Lokal

Proyek tugas besar fine-tuning Local LLM untuk membangun asisten informasi KUHP berbahasa Indonesia. Dokumen utama: PRD.md, PRE_FINETUNING_READINESS.md, dan Dataset RAG KUHP.

## Status proyek — 16 Desember 2026

- **Dataset RAG KUHP:** snapshot v2 dan indeks retrieval tersedia di data/rag/v2/. Paket berisi 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.928 chunk. Validator paket sumber berstatus PASS. Review sumber tercatat single-pass; snapshot bukan seluruh hukum pidana Indonesia.
- **Backbone:** bobot Qwen3-4B revision 1cfa9a7208912126459214e8b04321603b3df60c sudah diunduh lokal dan hash shard telah diperiksa. Model belum dimuat. Bobot E5 untuk retrieval perlu diunduh pada clone baru.
- **Dataset Q&A SFT:** sumber 2.012 contoh ada di data/sft/source/v1/. Semua 1.308 contoh yang lolos filter sudah disiapkan sebagai kandidat di data/sft/candidate/v1/ (1.046/131/131, tanpa kebocoran antar-pasal) dan validator mesin PASS. Semuanya tetap menunggu review manusia; delapan draf perilaku terpisah. data/sft/final/v1/ masih kosong dan training belum dilakukan.
- **Data Q&A pilot lama:** dihapus karena tidak digunakan. File baru dari repo dataset ditempatkan sebagai sumber kandidat mentah, bukan dataset fine-tuning final.
- **Artefak prototipe lama:** delapan pasal curated dan 33 kandidat ekstraksi masih ada untuk jalur/script lama; itu bukan snapshot RAG aktif. Benchmark lama 12 pertanyaan hanya diagnostik, bukan set evaluasi final.
- **Aplikasi dan eksperimen:** aplikasi belum dijalankan, baseline belum direkam, fine-tuning belum dilakukan, dan hasil perbandingan belum tersedia.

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

Dataset RAG memasok sumber hukum saat asisten menjawab. File Q&A mentah yang diimpor belum menjadi dataset training karena belum memiliki konteks retrieval dan ID bukti. Setelah dikurasi menjadi final, Q&A akan melatih perilaku model: mengikuti format, menggunakan bukti, meminta fakta yang kurang, dan menahan kesimpulan yang tidak didukung. PDF atau seluruh pasal tidak langsung dipakai untuk melatih bobot model.

## Batas asisten

Cakupan demo adalah seluruh materi yang tersedia di Dataset RAG KUHP snapshot v2. Sistem mencari bukti di seluruh snapshot dan hanya menjawab jika bukti cukup relevan. Aturan di luar snapshot—misalnya aturan lingkungan untuk membuang sampah ke sungai—harus dijelaskan sebagai keterbatasan, bukan ditebak. Sistem memberi informasi, bukan memutus kesalahan atau menggantikan nasihat ahli hukum. Batas rinci ada di PRD.md.

## Struktur utama

~~~
app.py                         UI Gradio lokal
data/rag/v2/                   Dataset RAG KUHP, validasi, skema, dan indeks
data/sft/source/v1/            sumber kandidat Q&A mentah (2.012 baris)
data/sft/candidate/v1/         semua 1.308 kandidat lolos filter; menunggu review
data/sft/final/v1/              placeholder; hanya untuk data disetujui reviewer
data/eval/                     benchmark lama/diagnostik; belum menjadi set final
src/kuhp_assistant/             retrieval, validasi jawaban, dan integrasi model
scripts/                        ekstraksi pilot, retrieval, evaluasi, dan training
PRE_FINETUNING_READINESS.md     urutan kerja aktif dan gerbang sebelum training
RAG_DATASET.md                  konteks serta riwayat persiapan data RAG
dataset_readiness_update/       salinan petunjuk repo dataset, ditandai arsip
audit/                          laporan diagnostik historis dan ringkasan visual terpilih
~~~

data/DATASET_CARD.md adalah kartu ringkas Dataset RAG KUHP. Kandidat Q&A SFT sudah disiapkan di data/sft/candidate/v1/, tetapi belum disetujui untuk training.

## Model dan library yang direncanakan

- Backbone: Qwen3-4B; kemampuan QLoRA pada GPU demo harus dibuktikan lewat smoke test setelah data final lolos.
- Retrieval: BM25 + intfloat/multilingual-e5-small + NumPy.
- Fine-tuning: SFT dengan LoRA/QLoRA melalui PyTorch, Transformers, Datasets, TRL, PEFT, Accelerate, dan bitsandbytes.
- UI dan grafik: Gradio dan Matplotlib.

Panduan tugas memberi contoh backbone, bukan kewajiban memakai model tertentu. Pemilihan Qwen3-4B adalah keputusan proyek yang masih perlu dibuktikan kompatibilitas dan kapasitasnya.

## Persiapan clone

Gunakan Python 3.12. Pasang PyTorch CUDA yang cocok dengan GPU/driver, lalu dependensi repo. Contoh perintah PowerShell dari root proyek:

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

Dataset dan indeks RAG sudah dibundel; untuk pemakaian awal tidak perlu membangun ulang indeks. Petunjuk ini menjelaskan persiapan clone, bukan bukti bahwa aplikasi sudah dijalankan. Checklist persiapan ada di PRE_FINETUNING_READINESS.md.

## Evaluasi sebelum dan sesudah fine-tuning

- **Baseline:** Qwen3-4B tanpa adapter + Dataset RAG KUHP.
- **Setelah fine-tuning:** backbone yang sama + adapter QLoRA + Dataset RAG KUHP yang sama.

Kedua versi harus menerima benchmark, konteks hasil retrieval, prompt, dan parameter generasi yang sama. Benchmark lama 12 pertanyaan sudah dipakai untuk diagnosis dan evaluatornya masih mengarah ke pipeline pilot; jangan nyatakan itu sebagai evaluasi final. Simpan keluaran mentah, bukti yang ditemukan, penilaian reviewer, latensi, konfigurasi, serta grafik train/validation loss. Grafik loss menunjukkan proses training, bukan bukti tunggal bahwa jawaban hukum membaik.

## Langkah kerja aktif

1. Selaraskan evaluator dengan SnapshotAssistant dan siapkan benchmark baru yang independen, tersebar pada berbagai bagian/topik snapshot serta mencakup pertanyaan luar cakupan.
2. Bekukan benchmark, lalu rekam baseline Qwen3-4B + RAG.
3. Review semua kandidat SFT di data/sft/candidate/v1/; gunakan semua contoh yang lolos filter, tanpa kuota 300. Folder final tetap kosong sampai setiap contoh disetujui dan lolos validator final.
4. Validasi skema, sumber, bukti, split, dan duplikasi; kunci konfigurasi serta lakukan smoke test training hanya setelah ada instruksi.
5. Fine-tune QLoRA, simpan adapter/log/kurva loss, lalu evaluasi dengan benchmark dan konteks yang sama.
6. Lengkapi demo lokal dan tutorial replikasi, termasuk ilustrasi, screenshot, penanganan error, serta kontribusi empat anggota.

Panduan tugas meminta tutorial terstruktur, dataset bersih, bukti fine-tuning, demo lokal, perbandingan sebelum/sesudah, dan pembagian kontribusi empat anggota.
