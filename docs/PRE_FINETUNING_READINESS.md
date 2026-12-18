# Kesiapan dan status fine-tuning

Status diperbarui 18 Desember 2026. Dokumen ini tetap mencatat gerbang pra-training sebagai riwayat; training Colab attempt-003, impor handoff, dan evaluasi A/B kini selesai. Pada heldout utama hasil berpasangan adalah base 144/148 dan adapter 146/148; pada broad v1 base 126/137 dan adapter 124/137. Hasil campuran, dan kualitas hukum belum ditinjau manusia/ahli. Rincian ada di laporan eksperimen dan laporan A/B.

## Ringkasan status

| Area | Status | Bukti |
| --- | --- | --- |
| Dataset RAG KUHP | Siap untuk eksperimen RAG lokal | Snapshot v2 berisi 623 pasal, 937 penjelasan, 5 efek hukum, dan 1.929 chunk; validator paket PASS. Pemeriksaan sumber tercatat single-pass. |
| Dataset Q&A sumber | Sudah tersedia | 2.012 baris di `data/sft/source/v1/`. |
| Data SFT hasil kurasi | Siap secara teknis untuk tahap training | Kandidat v2: 1.477 contoh; train 1.181, validation 148, test 148. Validator kandidat dan final PASS. |
| Pemisahan evaluasi | Siap | Test 148 contoh dibekukan sebagai heldout; 55 pasalnya tidak ada pada train/validation. Benchmark broad v1 disisihkan dari semua split SFT. |
| Preflight trainer | PASS pada 18 Desember tanpa training | Di checkout `main` saat ini, `scripts/train.py --preflight-only` memeriksa hash/record data dan revision model, tidak memuat bobot dan tidak melakukan update parameter. |
| Baseline utama base + RAG (historis) | Selesai | Run terdokumentasi sebelum training: heldout 143/148 (96,62%). Baseline base pada run A/B terbaru adalah 144/148; metadata run historis berbeda/tidak lengkap sehingga angka 143 tidak dipakai sebagai pasangan utama. |
| Regression broad v1 base (guardfix2 historis) | Selesai | Run baseline terpisah: 129/137 status benar. Pada evaluasi A/B terbaru, base mendapat 126/137 dan adapter 124/137; jangan samakan angka dari run berbeda. |
| Smoke QLoRA | PASS terbatas | Dua optimizer step selesai tanpa OOM; loss finite 1,5555 dan 0,7905; adapter smoke tersimpan. Runtime sekitar 145,5 detik; puncak allocator PyTorch 4.738.843.136 byte. Smoke memakai gradient accumulation 1 agar lebih singkat. |
| Training penuh lokal QLoRA | INTERRUPTED | Langkah 3/296 tercatat, loss terakhir `0.9545758`; run dihentikan atas instruksi. Tidak ada checkpoint Trainer atau adapter; update lokal tidak dapat dilanjutkan. |
| Training penuh Colab attempt-003 | COMPLETED | `global_step=296`, epoch 2, `failure=null`, T4 CC 7.5/FP16. Adapter validation-best step 296 dengan `eval_loss=0.0019725389`; hasil objective training tercatat, bukan bukti mutu jawaban hukum. Rincian ada di `docs/FINETUNING_EXPERIMENT.md`. |
| Paket training dan transfer Colab | HANDOFF DIIMPOR DENGAN MISMATCH TERCATAT | ZIP run ID `52bedf0b-d07d-4703-865c-d8f1fb0224ca`; berkas handoff cocok ukuran/hash. Revision cocok. Hash manifest Colab `1a8579eb...` tidak sama dengan lokal `074d9213...`; importer memakai pemeriksaan eksplisit pin revision dan file LFS, lalu mencatat batas di `IMPORT_RECEIPT.json`. Adapter dan audit lokal tersedia. |
| Kompatibilitas runtime | FULL RUN PASS; MISMATCH MANIFEST TERCATAT | Training penuh berjalan di Tesla T4 (CC 7.5), compute/model load dtype FP16, output head setelah persiapan k-bit FP32; status completed. Run memakai Torch `2.14.1+cu130`, sementara `requirements.lock` mematok `2.9.0+cu129`, jadi ini bukti pada runtime Colab aktual, bukan replikasi lock lokal. |
| Evaluasi pasca-SFT A/B | SELESAI; HASIL CAMPURAN | Run berpasangan saat ini: heldout base 144/148, adapter 146/148; broad base 126/137, adapter 124/137. Baseline historis 143/148 berasal dari run/config berbeda dan tidak dipakai sebagai pasangan utama. Metrik otomatis bukan review hukum; groundedness manual belum dilakukan. |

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

**Smoke QLoRA lokal lulus; full Colab attempt-003, impor handoff, dan evaluasi A/B selesai.** Adapter tersimpan lokal. Perbedaan hash manifest snapshot tetap tercatat, dengan revision serta file LFS/shard yang diperiksa sesuai receipt. Heldout menunjukkan kenaikan 2 kasus terhadap base berpasangan, sedangkan broad turun 2 kasus; hasilnya bukan peningkatan menyeluruh.

Setelah training Colab selesai, handoff dan dua benchmark sudah disimpan. Langkah tersisa untuk keluaran tugas besar:

1. Tinjau contoh kegagalan per kasus dan tulis analisis singkat untuk heldout serta broad.
2. Uji adapter melalui aplikasi lokal dan simpan screenshot alur demo yang dapat diulang.
3. Minta review manusia/ahli atas sampel jawaban dan sitasi; jangan menyajikan metrik otomatis sebagai review hukum.
4. Dokumentasikan kontribusi anggota kelompok berdasarkan bukti yang disediakan.
5. Jangan memilih checkpoint atau mengubah prompt memakai heldout; eksperimen perbaikan berikutnya perlu split/benchmark versi baru.

### Perintah fase training dan evaluasi

Perintah lokal di bawah hanya mencatat smoke yang pernah digunakan. Jangan jalankan perintah full lokal untuk meneruskan run yang dihentikan. Training penuh direncanakan lewat notebook `../colab/colab_finetune_qwen3_4b.ipynb`; petunjuknya ada di `../colab/README.md`.

```powershell
# Simpan cache Hugging Face di repo agar tidak memakai profil user.
$env:HF_HOME = (Join-Path (Get-Location) '.hf-cache')
$env:HF_DATASETS_CACHE = (Join-Path $env:HF_HOME 'datasets')
$runTag = Get-Date -Format 'yyyyMMdd-HHmmss'
$smokeOutput = "checkpoints\kuhp-sft-final-v1-smoke-$runTag"
$smokeAudit = "audit\sft_training_runs\qwen3-4b-smoke-$runTag"

# Smoke dua langkah; gunakan direktori terpisah dari adapter final.
.\.venv\Scripts\python.exe scripts\train.py --max-steps 2 --output $smokeOutput --audit-dir $smokeAudit

# Setelah run Colab, salin log dan adapter terbaik ke repo lokal.
$runIdShort = Read-Host '8 karakter pertama run_id dari IMPORT_RECEIPT.json'
$colabAudit = "audit\sft_training_runs\kuhp-sft-colab-$runIdShort"
$bestAdapter = "checkpoints\kuhp-sft-final-v1-colab-$runIdShort\best_adapter"
.\.venv\Scripts\python.exe scripts\plot_training.py "$colabAudit\training_log.json" --output "$colabAudit\training_loss.png"

# Evaluasi base dan adapter secara berpasangan pada heldout utama yang sama.
.\.venv\Scripts\python.exe scripts\evaluate_snapshot.py --cases data\eval\benchmark_v2_sft_holdout.jsonl --manifest data\eval\benchmark_v2_sft_holdout_manifest.json --adapter $bestAdapter --output results\evaluation\benchmark_v2_sft_holdout_qwen3_4b_finetuned.jsonl
```

Smoke lokal membuat `run_config.json` dan `training_log.json` pada folder audit. Adapter Colab, config, receipt, log, dan plot kini sudah ada pada path lokal yang dicatat di `IMPORT_RECEIPT.json`. Hasil pasangan base-versus-adapter pada hash benchmark yang sama tercatat di `results/evaluation/finetuning_colab_52bedf0b_ab_report.md`; angka per kategori dari run berbeda tetap dipisahkan.
