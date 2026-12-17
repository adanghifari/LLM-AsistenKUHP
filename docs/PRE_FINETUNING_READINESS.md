# Kesiapan sebelum fine-tuning

Status diperbarui 18 Desember 2026. Dokumen ini memisahkan kesiapan data, hasil baseline, serta hal yang belum dibuktikan. Fine-tuning belum dijalankan.

## Ringkasan status

| Area | Status | Bukti |
| --- | --- | --- |
| Dataset RAG KUHP | Siap untuk eksperimen RAG lokal | Snapshot v2 berisi 623 pasal, 937 penjelasan, 5 efek hukum, dan 1.929 chunk; validator paket PASS. Pemeriksaan sumber tercatat single-pass. |
| Dataset Q&A sumber | Sudah tersedia | 2.012 baris di `data/sft/source/v1/`. |
| Data SFT hasil kurasi | Siap secara teknis untuk tahap training | Kandidat v2: 1.477 contoh; train 1.181, validation 148, test 148. Validator kandidat dan final PASS. |
| Pemisahan evaluasi | Siap | Test 148 contoh dibekukan sebagai heldout; 55 pasalnya tidak ada pada train/validation. Benchmark broad v1 disisihkan dari semua split SFT. |
| Preflight trainer | PASS pada 18 Desember tanpa training | Di checkout `main` saat ini, `scripts/train.py --preflight-only` memeriksa hash/record data dan revision model, tidak memuat bobot dan tidak melakukan update parameter. |
| Baseline utama base + RAG | Selesai | Heldout 148: 143/148 status benar (96,62%); metrics/run dan audit mismatch sudah disimpan. |
| Regression broad v1 | Selesai | Pipeline terkini: 129/137 status benar; 7/137 validation failure; full raw output, alasan error, revision, hash, dan metrics tersimpan. |
| Fine-tuning dan uji memori QLoRA | Belum dilakukan | CUDA dan RTX 5060 Laptop 8 GB terdeteksi; saat preflight 3.656 MiB sedang dipakai. Kelayakan QLoRA tetap belum dibuktikan oleh smoke run. `torch` aktif (`2.14.1+cu130`) berbeda dari pin `requirements.lock` (`2.9.0+cu129`). |

Dataset dan pipeline ini disiapkan untuk eksperimen, bukan jaminan nasihat hukum yang selalu benar. Review hukum sumber tercatat single-pass dan persetujuan kurasi data memakai `owner_delegated_ai`; tidak ada review manusia atau ahli hukum yang diklaim.

## Berkas yang menjadi acuan

- `README.md`: ringkasan proyek dan setup.
- `PRD.md`: kebutuhan sistem dan alur proyek.
- `data/rag/v2/README.md`: snapshot RAG kanonis dan indeks.
- `data/sft/source/v1/README.md`: provenance Q&A sumber.
- `data/sft/candidate/v2/README.md`: proses kurasi dan pembagian split.
- `data/sft/final/v1/README.md`: berkas train/validation yang dibaca trainer.
- `audit/sft_curation_v2/REPORT.md`: audit seleksi, pengecualian, hash, dan hasil validator.
- `data/eval/README.md`: jenis benchmark, konfigurasi run, dan batas interpretasi.

## Dataset dan penggunaan yang benar

### Dataset RAG KUHP

Snapshot aktif ada di `data/rag/v2/` dan terikat pada hash chunk `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`. Data ini dipakai retrieval untuk memasok kutipan hukum saat inferensi; isinya bukan data untuk memperbarui bobot model. Indeks BM25 dan vektor terkait snapshot ini. Review sumber tetap single-pass, sehingga status `verified_source`/validator PASS harus dibaca dalam batas prosedur audit yang dicatat.

### Dataset Q&A untuk SFT

Sumber berisi 2.012 contoh. Kurasi v2 mencocokkan setiap jawaban dengan teks pasal snapshot aktif, menuntut satu chunk bukti yang mendukung seluruh jawaban, memeriksa schema dan konteks runtime, serta menerapkan batas 1.024 token. Hasil:

| Bagian | Jumlah | Kegunaan |
| --- | ---: | --- |
| Train | 1.181 | Pembaruan bobot saat SFT |
| Validation | 148 | Pemantauan/pemilihan checkpoint |
| Test/heldout | 148 | Evaluasi A/B saja; jangan latih atau pilih checkpoint dengannya |
| Total lolos | 1.477 | Kandidat hasil kurasi |

Split dibuat per kelompok pasal agar satu pasal tidak tersebar antara train, validation, dan test. Seluruh pasal broad benchmark v1 dikecualikan dari split SFT. Test tidak disalin ke `data/sft/final/v1/`; file yang dibaca trainer adalah `train.jsonl` dan `valid.jsonl` saja. Delapan draft perilaku terpisah ditandai dan dikecualikan. Rincian pengecualian dan validator ada di laporan audit.

Status `ready_for_training` berarti pemeriksaan deterministik data dan trainer preflight lulus dengan kebijakan kurasi owner-delegated AI. Itu bukan persetujuan manusia/ahli hukum atau bukti bahwa seluruh tafsir hukumnya benar.

## Benchmark dan alasan angka 137

`data/eval/benchmark_v1_frozen.jsonl` berisi 137 kasus. Angka ini bukan jumlah yang diturunkan dari rumus ukuran sampel statistik. Ia adalah hasil desain benchmark cakupan perilaku:

| Jenis kasus | Jumlah |
| --- | ---: |
| Exact lookup pasal | 95 |
| Pertanyaan bahasa awam | 17 |
| Perbandingan | 4 |
| Fakta kasus belum cukup (`needs_facts`) | 6 |
| Di luar cakupan | 9 |
| Nomor pasal tidak dikenal | 2 |
| Waktu hukum tidak didukung | 3 |
| Batas tanggal efektif | 1 |
| **Total** | **137** |

Dengan demikian, 137 = 95 lookup + 42 kasus perilaku/batas. Ukuran ini dipilih untuk mencakup skenario yang dirancang saat benchmark dibangun; bukan bukti bahwa 137 cukup mewakili semua pertanyaan pengguna. Suite ini berat di exact lookup dan memiliki kategori kecil, sehingga metrik total perlu dibaca bersama metrik per kategori. Review benchmark menggunakan persetujuan owner-delegated AI, bukan review ahli hukum.

### Apa arti 121 `validation_failed`

Run historis Qwen3-4B dasar + RAG pada benchmark broad v1 mencatat 121/137 output berstatus `validation_failed`. Ini berarti keluaran model tidak lolos kontrak parser/validator aplikasi dan diganti fallback konservatif. Angka tersebut **bukan** 121 baris dataset Q&A yang rusak, dan dengan bukti run lama saja tidak dapat disimpulkan bahwa semuanya hallucination atau semuanya akibat satu penyebab. Run awal tidak menyimpan raw generation dan alasan validator per kasus; satu contoh diagnostik mengonfirmasi adanya penolakan validator, tetapi tidak cukup menjelaskan seluruh 121.

Run historis itu juga memakai pipeline sebelum perbaikan prompt/guard, batas generasi 320 token, dan tidak mencatat revision model. Maka hasil itu tetap sebagai catatan historis, bukan baseline A/B yang akan dipasangkan dengan adapter. Tingkat kegagalan yang tinggi memang menunjukkan bahwa pipeline saat itu belum memadai untuk menjawab kasus positif, meskipun retrieval-nya kuat.

## Protokol baseline sebelum fine-tuning

### Benchmark utama untuk perbandingan berpasangan

Benchmark utama adalah `data/eval/benchmark_v2_sft_holdout.jsonl`: 148 kasus exact lookup yang berasal dari split test, mencakup 55 pasal. Manifest mengikatnya ke hash benchmark dan snapshot RAG. Pasal-pasalnya tidak ada pada train maupun validation. Ini merupakan heldout yang paling langsung untuk membandingkan hasil SFT pada jenis data yang dilatih.

Untuk A/B setelah fine-tuning, jalankan base model dan adapter pada benchmark/hash, snapshot RAG, prompt, top-k, revision backbone, batas token, dan decoding yang sama. Test tidak boleh dipakai untuk mengubah prompt atau memilih checkpoint. Perubahan pipeline sesudah baseline membatalkan pasangan A/B; dalam kondisi itu baseline harus dijalankan ulang.

### Benchmark broad sebagai regresi tambahan

Benchmark broad v1 mencakup batas perilaku (misalnya kebutuhan klarifikasi, di luar cakupan, waktu, dan perbandingan). Beberapa kasusnya sudah dibuka untuk diagnosis prompt, jadi suite ini berguna sebagai regresi tambahan tetapi bukan satu-satunya estimasi independen. Benchmark ini tetap tidak overlap secara pasal dengan seluruh split SFT.

### Hasil run dan artefak

- Run lama broad v1: `results/evaluation/benchmark_v1_base_qwen3_4b.jsonl`, file metrics/run pendamping, dan `benchmark_v1_baseline_report.md`. Nilainya 15/137 status benar; 121 validation failure. Revision model kosong dan raw token output tidak tersimpan.
- Retrieval-only broad v1: `benchmark_v1_source_only.*`; gold hit 137/137 kasus positif, recall 127/129 bukti, MRR 0,9688. Hit rate 100% berarti setidaknya satu bukti gold muncul, bukan seluruh bukti masuk top-5.
- Pre-fix heldout v2: `benchmark_v2_sft_holdout_base_qwen3_4b.*`. Hasil awal 96/148 status benar, 48 validation failure, retrieval gold 148/148. Pemeriksaan raw output menemukan 47 penolakan palsu karena sumber menulis angka dalam format `10 (sepuluh) tahun` sedangkan model menjawab `10 tahun`, serta satu jawaban tanpa evidence ID. Artefak ini dipertahankan sebagai diagnosis sebelum koreksi.
- Baseline heldout v2 sesudah koreksi guard selesai dengan nama `benchmark_v2_sft_holdout_base_qwen3_4b_guardfix1.*`. Hasil utama: 143/148 status benar, retrieval gold 148/148, satu validation failure, dan empat false abstention; interpretasi lengkap di `results/evaluation/benchmark_v2_sft_holdout_baseline_report.md`.
- Rerun broad v1 guardfix1 (8 validation failures) dipertahankan sebagai iterasi diagnosis. Rerun final `benchmark_v1_broad_regression_base_qwen3_4b_guardfix2.*` cocok dengan manifest 137/137: 129 status benar (94,16%) dan 7 validation failures (5,11% dari kasus); alasan tiap penolakan tercatat. Report lengkap ada di `results/evaluation/benchmark_v1_broad_regression_baseline_report.md`.
- Inference model: Qwen3-4B lokal, revision `1cfa9a7208912126459214e8b04321603b3df60c`, tanpa adapter, 4-bit NF4 + double quantization, greedy decoding, retrieval top-5. GPU yang terdeteksi adalah RTX 5060 Laptop 8 GB. Periksa metadata run untuk konfigurasi final, jangan mengira semua run lama memakai konfigurasi baru.

Metrik yang dilaporkan: akurasi status, tingkat dan alasan `validation_failed`, gold retrieval hit/recall/MRR, precision/recall sitasi, kesamaan jawaban heldout, serta latensi. Metrik otomatis tidak mengukur sendiri kebenaran hukum atau groundedness; hasil sitasi juga harus dibaca bersama jumlah kasus yang terskor.

## Yang siap dan yang belum

**Siap secara teknis untuk memasuki smoke run:** snapshot RAG berversi, kandidat/final Q&A tervalidasi deterministik, test terisolasi, hash dan revision cocok, trainer preflight lulus pada 18 Desember, dan API trainer dapat diimpor di `.venv`. **Belum ada smoke run atau training penuh.** Sebelum training penuh, tetapkan versi PyTorch/CUDA yang akan dijadikan lingkungan eksperimen agar `requirements.lock` dan catatan replikasi tidak bertentangan.

Sebelum training pertama:

1. Baseline heldout utama telah selesai dan file metrics/run tersedia.
2. Rerun broad v1 telah selesai; pertahankan sebagai regresi tambahan dan pisahkan hasilnya dari run historis.
3. Pastikan konfigurasi base/adapter memakai prompt serta parameter evaluator yang sama dan tidak memakai test untuk tuning.
4. Pada fase training, lakukan smoke test terbatas untuk memeriksa kompatibilitas QLoRA/VRAM 8 GB, baru lanjutkan training penuh jika tidak OOM.
5. Simpan config, log, seed, hash data/model, checkpoint, latency, dan hasil validasi; buat grafik loss setelah training dan grafik A/B setelah kedua model punya hasil pada benchmark yang sama.

### Perintah fase training

Jalankan dari root repo di PowerShell setelah versi runtime ditetapkan dan fase training diinstruksikan. Perintah ini disiapkan sebagai panduan; tidak dijalankan saat audit kesiapan 18 Desember.

```powershell
# Smoke dua langkah; gunakan direktori terpisah dari adapter final.
.\.venv\Scripts\python.exe scripts\train.py --max-steps 2 --output checkpoints\kuhp-sft-final-v1-smoke

# Training penuh hanya setelah smoke selesai tanpa OOM.
.\.venv\Scripts\python.exe scripts\train.py --epochs 2 --output checkpoints\kuhp-sft-final-v1

# Grafik loss dari training_log.json yang dibuat trainer.
.\.venv\Scripts\python.exe scripts\plot_training.py checkpoints\kuhp-sft-final-v1\training_log.json --output results\training_loss.png

# Evaluasi base dan adapter secara berpasangan pada heldout utama yang sama.
.\.venv\Scripts\python.exe scripts\evaluate_snapshot.py --cases data\eval\benchmark_v2_sft_holdout.jsonl --manifest data\eval\benchmark_v2_sft_holdout_manifest.json --adapter checkpoints\kuhp-sft-final-v1 --output results\evaluation\benchmark_v2_sft_holdout_qwen3_4b_finetuned.jsonl
```

Sebelum training penuh, rekam secara terpisah revision/hash model-data, versi library, GPU, puncak VRAM, seed, konfigurasi aktual, dan durasi. `run_config.json` saat ini hanya mencatat argumen CLI.

Preflight yang sudah lulus tidak membuktikan QLoRA muat di VRAM 8 GB; hal itu baru teruji melalui smoke run training yang memang belum dilakukan. Jangan menulis bahwa baseline sudah menunjukkan peningkatan pasca-SFT sebelum ada adapter dan run evaluasi pasangannya.
