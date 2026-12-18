# Eksperimen fine-tuning Qwen3-4B

**Tanggal mulai:** 18 Desember 2026. **Status:** smoke run lokal lulus; run penuh lokal dihentikan pada 3/296 step tanpa checkpoint. Colab attempt-001/002 gagal sebelum optimizer update akibat BF16 pada T4. Pengguna melaporkan attempt-003 lulus compatibility smoke dua langkah dan full run dimulai dari base model; hasil training belum tersedia di repo. Notebook diperbarui agar menampilkan log per langkah, ETA perkiraan, checkpoint, dan telemetri GPU dengan membaca `training_log.json`; perubahan tidak mengubah trainer, dataset, konfigurasi training, atau bundle ZIP. `run_config.json` dan `training_log.json` per run adalah catatan primer; jangan mengganti nilainya dengan angka ringkasan dokumen ini.

## Data dan model yang dibekukan

- Data final SFT v1: 1.181 contoh train dan 148 validation. Test 148 contoh/55 pasal tidak masuk file yang dibaca trainer, tidak dipakai memilih checkpoint, dan disimpan sebagai benchmark A/B setelah training.
- Snapshot RAG v2 tetap terpisah dari data pelatihan; hash chunks `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`.
- Backbone: Qwen3-4B lokal, revision `1cfa9a7208912126459214e8b04321603b3df60c`, SHA-256 manifest snapshot `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`.
- Hash final manifest, train, validation, template, system prompt, benchmark heldout, manifest heldout, candidate validation, dan script tercatat pada `run_config.json` setiap percobaan. Data final dan benchmark tidak diubah untuk menjalankan training.

## Metode dan konfigurasi training penuh

Training yang direncanakan memakai QLoRA 4-bit NF4 dengan double quantization dan dtype yang dipilih dari kapabilitas GPU; adapter LoRA `r=8`, `alpha=16`, dropout `0.05`, target `q_proj` dan `v_proj`, tanpa bias. `SFTTrainer` memakai assistant-only loss, panjang maksimum 1.024 token, batch per perangkat 1, akumulasi gradien 8, gradient checkpointing, learning rate `1e-4`, warmup 15 langkah (5% dari 296 langkah terestimasi), AdamW fused, scheduler linear, dua epoch, dan seed 42. Notebook menyimpan checkpoint Trainer setiap 4 optimizer step ke Drive dan mengevaluasi validation di akhir tiap epoch. Karena strategi simpan dan evaluasi berbeda, adapter dengan `eval_loss` terbaik disimpan callback secara terpisah; gunakan `best_adapter_directory` untuk A/B. Semua nilai aktual harus dibaca dari `run_config.json` Colab.

Smoke memakai dua optimizer step dengan akumulasi gradien 1 agar memeriksa forward/backward dan penyimpanan adapter secara singkat. Nilai smoke tersebut bukan konfigurasi training penuh. Parameter aktual masing-masing run tercatat dalam metadata run.

## Lingkungan

- Windows 11, Python 3.12.13, RTX 5060 Laptop GPU, 8.151 MiB total VRAM, CUDA runtime yang dilaporkan PyTorch 13.0.
- Versi aktif saat run: `torch 2.14.1+cu130`, `transformers 5.27.1`, `datasets 5.2.0`, `trl 1.20.0`, `peft 0.22.0`, `accelerate 1.16.0`, `bitsandbytes 0.51.0`.
- `requirements.lock` masih mematok `torch 2.9.0+cu129`. Karena itu run ini membuktikan konfigurasi pada environment aktif, bukan replikasi terhadap lock yang dipatok. Ketidakcocokan ini harus dilaporkan pada tutorial.
- Cache Hugging Face diarahkan ke `.hf-cache/` di root repo agar run tidak mencoba menulis ke cache profil pengguna.
- Smoke dua batch memerlukan 145,53 detik. Ekstrapolasi awalnya sekitar 47,7 jam sebelum validasi/penyimpanan. Langkah pertama training penuh (8 batch mikro) memerlukan 806,44 detik; laju awal itu memproyeksikan sekitar 66 jam untuk 296 langkah, belum termasuk validasi. Ini hanya proyeksi dari satu langkah dan dapat berubah mengikuti panjang sequence serta kondisi GPU.
- Transformers mengeluarkan `FutureWarning`: argumen `gradient_checkpointing` akan diganti `activation_checkpointing` pada versi 6. Run saat ini memakai versi 5.27.1 dan menerima konfigurasi tersebut; belum ada migrasi ke API mendatang pada run ini.

## Riwayat percobaan

Semua percobaan—termasuk yang gagal atau dihentikan—disimpan terpisah di `audit/sft_training_runs/`. Status dihitung dari log/berkas yang benar-benar tersimpan.

| Run | Status | Catatan |
| --- | --- | --- |
| `kuhp-sft-final-v1-smoke-2026-12-18` | Gagal sebelum training | Cache Datasets default mengarah ke lokasi profil yang tidak dapat diakses. Tidak ada optimizer step. |
| `kuhp-sft-final-v1-smoke-retry-2026-12-18` | Gagal sebelum trainer | TRL terpasang menolak `warmup_ratio`; script diperbaiki memakai `warmup_steps`. Tidak ada optimizer step. |
| `kuhp-sft-final-v1-smoke-final-2026-12-18` | Dihentikan | Evaluasi seluruh 148 validation dijadwalkan setiap langkah smoke. Tidak ditemukan log atau adapter; global step tidak diketahui. |
| `kuhp-sft-final-v1-smoke2-2026-12-18` | Dihentikan | Akumulasi 8 membuat smoke tidak mencatat loss selama lebih dari enam menit. Tidak ditemukan log atau adapter; global step tidak diketahui. Smoke lalu diubah memakai akumulasi 1; training penuh tetap 8. |
| [`kuhp-sft-final-v1-smoke3-2026-12-18`](../audit/sft_training_runs/kuhp-sft-final-v1-smoke3-2026-12-18/run_config.json) | **Selesai** | Dua optimizer step, loss `1.5555355549` dan `0.7905`, train loss akhir `1.1729942262`, runtime `145.53 s`, adapter smoke tersimpan. Peak PyTorch allocator `4,738,843,136` byte; `nvidia-smi` mengamati penggunaan sekitar 7.67 GiB dari 7.96 GiB. Loss smoke hanya membuktikan jalur training, bukan peningkatan mutu. |
| [`kuhp-sft-final-v1-full-2026-12-18`](../audit/sft_training_runs/kuhp-sft-final-v1-full-2026-12-18/run_config.json) | **Dihentikan** | Atas instruksi pengguna, setelah 3/296 optimizer step; loss terakhir tersimpan `0.9545758`. Tidak ada checkpoint Trainer atau adapter, jadi tidak dapat di-resume. GPU kembali idle. |
| Colab `attempt-001` | **Gagal sebelum optimizer update** | Berdasarkan output Colab yang dilaporkan pengguna: `training_started=True`, `global_step=0`, `RuntimeError: gemm input type at::BFloat16 and output type float is only supported for CUDA devices with compute capability 8.0 or higher`; `training_log=[]`, tidak ada folder checkpoint. `training_started=True` hanya menandai pemanggilan `trainer.train()`, bukan bukti optimizer update. GPU yang dipilih sebelumnya adalah T4 (compute capability 7.5); tidak ada bukti masalah sesi atau data. Attempt gagal ini dipertahankan di Drive dan tidak dapat di-resume. |
| Colab `attempt-002` | **Gagal pada backward, 0/296** | Output yang ditempel pengguna menunjukkan model selesai dimuat, progress trainer masih `0/296`, lalu backward TRL `chunked_logprob.py` gagal pada GEMM BF16. Tidak ada optimizer step yang tercatat. Traceback tidak menyertakan `run_config.json`; karena itu hash script dan dtype aktual run ini belum terkonfirmasi, dan tidak dapat dipastikan apakah bundle terbaru sudah diekstrak. |
| Diagnosis tambahan | **MODEL DEFAULT DTYPE BF16** | Config Qwen3-4B pada revision terkunci menyatakan `torch_dtype: bfloat16`. Script sebelumnya tidak mengirim argumen `dtype` ke `from_pretrained`, sehingga pengaturan `bnb_4bit_compute_dtype=FP16` saja belum menjamin bobot non-quantized/output head keluar dalam dtype aman. Penyebab ini konsisten dengan traceback backward yang masih menerima BF16; run_config attempt-002 diperlukan untuk memastikan dtype apa yang benar-benar dimuat. |
| Perbaikan load dtype dan notebook | **Diterapkan; runtime belum diverifikasi** | `from_pretrained` kini menerima `dtype=compute_dtype`, metadata merekam dtype model/output head sebelum dan sesudah persiapan k-bit, dan script menghentikan run sebelum Trainer bila model atau output head tetap BF16 pada GPU tanpa native BF16. Notebook memastikan manifest ZIP sama dengan ekstraksi aktif, memeriksa hash trainer agar notebook dan bundle merupakan pasangan, lalu menjalankan compatibility smoke dua optimizer step terpisah sebelum full run. Full run baru berjalan bila smoke selesai pada step 2, dtype yang diminta FP16, dan metadata model/output head aktual tidak menunjukkan BF16. |

Loss tiga langkah lokal dan dua attempt Colab yang gagal tidak boleh digabung ke full run baru. Ganti bundle serta notebook terbaru, restart runtime, dan jalankan dari atas. Notebook akan memeriksa versi bundle dan menguji backward melalui smoke dua langkah; baru setelah itu full run dimulai dari base model. Jika run baru terputus setelah checkpoint tersimpan, gunakan checkpoint lengkap terbaru pada Drive.

## Log Colab per langkah

Sel training notebook menampilkan event bertimestamp melalui `training_log.json` yang ditulis trainer setiap optimizer step. Log console mencakup step dan epoch, loss, grad norm, learning rate, token accuracy, jumlah token, waktu langkah teramati, rata-rata bergerak, serta ETA sementara. Sel juga memeriksa checkpoint lengkap yang baru tersimpan dan meminta `nvidia-smi` melaporkan utilisasi, VRAM, dan suhu GPU tiap 30 detik. ETA dimulai saat trainer masuk fase optimizer dan mengikuti interval log yang diamati; evaluasi/penyimpanan tidak diproyeksikan terpisah, sehingga durasi total aktual bisa lebih panjang. Gunakan `training_log.json` dan `run_config.json` sebagai catatan utama.

Pembaruan ini mengganti sel training/status pada notebook saja. `scripts/train.py`, hash trainer dalam bundle, dataset, hyperparameter, pemilihan checkpoint, dan tujuan evaluasi tidak berubah. Notebook versi baru perlu dibuka/diunggah setelah sel Colab aktif dihentikan; runtime tidak memuat ulang isi notebook secara otomatis. Pada 18 Desember, pengguna melaporkan attempt-003 sudah melewati smoke dua langkah dan full run mulai berjalan. Perubahan tampilan log ini belum dijalankan di Colab.

Setelah monitor pertama dicoba saat resume attempt-003, subprocess berakhir dengan exit code 1 setelah output monitor menampilkan step 45/46. Pembacaan metadata oleh pengguna kemudian menunjukkan `status=training`, `global_step=46`, dan `failure=null`; penyebab training gagal belum dapat dipastikan. Sel diperbarui untuk mengikat pembacaan log pada session ID baru, memulai ETA dari session tersebut, serta menangkap dan menampilkan traceback subprocess bersama metadata error yang disimpan trainer. Pembaruan ini tidak mengubah script trainer maupun checkpoint.

## Evaluasi setelah training

Setelah status run Colab `completed` dan adapter tersimpan:

1. Unduh ZIP handoff dari sel terakhir notebook. Jalankan `scripts/import_colab_handoff.py <zip> --check-only`, lalu impor ZIP dengan perintah yang sama tanpa `--check-only`. Importer memverifikasi data, benchmark, snapshot RAG, model revision, bundle, training script, adapter, dan berkas output; salinan lokal serta `IMPORT_RECEIPT.json` ditempatkan di path baru tanpa menimpa run lama.
2. Buat grafik loss dari `audit/sft_training_runs/kuhp-sft-colab-<id>/training_log.json`.
3. Jalankan evaluator berpasangan pada `data/eval/benchmark_v2_sft_holdout.jsonl` dengan manifest, prompt, snapshot RAG, parameter retrieval, backbone revision, dan decoding yang sama seperti baseline. Gunakan adapter pada `checkpoints/kuhp-sft-final-v1-colab-<id>/best_adapter/`; simpan output, metrics, dan run metadata di `results/evaluation/`.
4. Jalankan benchmark broad v1 sebagai regresi tambahan. Jangan gunakan heldout untuk mengubah prompt atau memilih checkpoint.
5. Buat grafik A/B dan ringkasan metrik per kategori, validation failure, sitasi, dan latency. Jangan menyebut kenaikan sebelum hasil aktual ada; metrik otomatis bukan penilaian kebenaran hukum.
6. Uji adapter melalui aplikasi lokal dan simpan screenshot alur demo yang dapat direproduksi. Dokumentasikan kontribusi tiap anggota tim berdasarkan bukti yang diberikan, bukan dugaan.

Contoh perintah evaluasi adapter:

```powershell
$runIdShort = "<8-karakter-run-id>" # dari IMPORT_RECEIPT.json
$bestAdapter = "checkpoints\kuhp-sft-final-v1-colab-$runIdShort\best_adapter"
.\.venv\Scripts\python.exe scripts\evaluate_snapshot.py `
  --cases data\eval\benchmark_v2_sft_holdout.jsonl `
  --manifest data\eval\benchmark_v2_sft_holdout_manifest.json `
  --adapter $bestAdapter `
  --output results\evaluation\benchmark_v2_sft_holdout_qwen3_4b_finetuned.jsonl
```

## Referensi implementasi

Context7 tidak tersedia pada sesi ini. Referensi yang diperiksa adalah dokumentasi resmi Hugging Face untuk [`SFTTrainer` dan assistant-only loss](https://huggingface.co/docs/trl/sft_trainer), [quantization dengan PEFT](https://huggingface.co/docs/peft/en/developer_guides/quantization), dan [bitsandbytes pada Transformers](https://huggingface.co/docs/transformers/en/quantization/bitsandbytes). Nama/dukungan argumen diperiksa terhadap API versi yang terpasang sebelum run.
