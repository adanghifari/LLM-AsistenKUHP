# Menjalankan fine-tuning Qwen3-4B di Google Colab

Status pada 18 Desember 2026: attempt-001 dan attempt-002 gagal sebelum optimizer update akibat jalur BF16 di GPU T4. Pengguna melaporkan attempt-003 lulus compatibility smoke dua optimizer step dan full run dimulai dari base model; hasil akhir belum tersedia di repo. Skrip mengoverride dtype model untuk T4 dan merekam dtype output head. Sel training notebook menampilkan log per langkah dari `training_log.json`, ETA perkiraan, checkpoint, dan telemetri GPU. Perubahan sel notebook tidak mengubah bundle ZIP atau hash skrip; upload notebook terbaru untuk memakai format log ini.

## Artefak

- `colab_finetune_qwen3_4b.ipynb`: notebook yang memasang dependensi, memeriksa GPU, mengunduh snapshot model yang dipatok, memvalidasi hash, lalu menjalankan/resume training.
- `kuhp_colab_training_bundle.zip`: bundle sumber/data ber-hash untuk diunggah ke Google Drive.
- `kuhp_colab_training_bundle.manifest.json`: sidecar berisi hash SHA-256 setiap file bundle dan provenance checkout.
- `requirements-colab.txt`: pin trainer tanpa pin `torch`, agar instalasi tidak sengaja mengganti PyTorch CUDA yang disediakan Colab.
- `scripts/import_colab_handoff.py`: pemeriksa dan importer lokal untuk ZIP hasil Colab.

Bangun ulang bundle setelah perubahan kode atau data dengan:

```powershell
python scripts/package_colab_bundle.py
```

Notebook memeriksa seluruh hash di dalam `COLAB_BUNDLE.json` sebelum menggunakan file. Bundle tidak berisi bobot model, checkpoint, adapter, secret, `.git`, cache lokal, atau riwayat aplikasi.

## Persiapan dan pelaksanaan

1. Unggah `kuhp_colab_training_bundle.zip` ke `MyDrive/kuhp_colab_training_bundle.zip`.
2. Buka versi terbaru `colab_finetune_qwen3_4b.ipynb` di Google Colab (file notebook terpisah dari ZIP bundle; gunakan **File → Upload notebook** bila tab Anda masih memuat versi lama). Pilih GPU pada **Runtime → Change runtime type**; notebook akan berhenti sebelum training jika CUDA tidak tersedia atau pemeriksaan konservatif melihat memori di bawah 12 GiB total / 10 GiB bebas. Angka ini adalah pagar operasional, bukan jaminan kebutuhan VRAM yang telah diuji di Colab.
3. Jalankan sel dari atas. Sel mount Drive akan meminta otorisasi Google di UI Colab. Model Qwen3-4B diunduh pada revision `1cfa9a7208912126459214e8b04321603b3df60c`; bobot tidak masuk bundle.
4. Trainer memilih dtype dari compute capability GPU: BF16 hanya untuk GPU dengan dukungan native (CC 8.0 atau lebih baru); GPU T4 (CC 7.5) memakai FP16 untuk quantization dan saat memuat model. Notebook mencatat nama GPU, compute capability, dtype model/output head di `run_config.json`, lalu menjalankan smoke dua optimizer step pada folder terpisah. Full run baru dimulai jika smoke lulus. Training penuh memakai dua epoch dan diperkirakan 296 optimizer step; notebook menyimpan checkpoint setiap 4 step, mencatat log tiap step, dan mengevaluasi validation di akhir tiap epoch. Sel training menampilkan timestamp, loss, grad norm, learning rate, token accuracy, waktu/step, ETA sementara, status checkpoint, dan telemetri GPU berkala. Jika subprocess gagal, sel menampilkan ekor stdout/stderr serta `run_config.failure`. ETA mulai saat sesi trainer baru masuk fase optimizer; evaluasi/penyimpanan tidak diproyeksikan terpisah, sehingga durasi total aktual bisa lebih panjang.
5. Jika runtime habis/terputus, buka runtime baru, pasang GPU lagi, jalankan notebook dari awal dengan bundle dan folder Drive yang sama. Sel training memilih checkpoint Trainer paling baru yang lengkap. Langkah setelah checkpoint terakhir dapat terulang; log dari langkah yang diulang tetap dicatat pada `resume_events` di run config.
6. Setelah selesai, sel ekspor membuat `kuhp-sft-colab-handoff-<run-id>.zip` di folder `handoff` pada Drive dan mengunduhnya lewat browser. ZIP hanya berisi adapter validation-terbaik, `run_config.json`, `training_log.json`, manifest bundle, serta `HANDOFF.json` yang mengikat hash; checkpoint optimizer dan bobot base tidak disertakan. Jalankan sel ekspor lagi jika runtime sempat putus setelah training completed.
7. Di repo lokal, simpan ZIP yang terunduh lalu verifikasi dan impor:

   ```powershell
   $handoff = "$env:USERPROFILE\Downloads\kuhp-sft-colab-handoff-<run-id>.zip"
   .\.venv\Scripts\python.exe scripts\import_colab_handoff.py $handoff --check-only
   .\.venv\Scripts\python.exe scripts\import_colab_handoff.py $handoff
   ```

   Importer menolak jika hash dataset/benchmark/RAG, revision base model, skrip, adapter, atau metadata run tidak cocok; ia juga menolak menimpa hasil impor lama. File akan ditempatkan di `checkpoints/kuhp-sft-final-v1-colab-<id>/best_adapter/` dan metadata/log di `audit/sft_training_runs/kuhp-sft-colab-<id>/`. `IMPORT_RECEIPT.json` mencatat hash arsip dan path lokal.
8. Gunakan path `local_adapter_path` dari receipt dengan `scripts/evaluate_snapshot.py` pada heldout yang sama. Evaluator lokal memakai base Qwen3-4B lokal yang revision-nya dipatok dan memuat adapter dari path hasil impor. Adapter di folder root output Colab adalah bobot epoch terakhir; gunakan adapter validation-terbaik yang diekspor.

Run lokal sebelumnya dihentikan atas instruksi pengguna pada **3/296 step**, loss terakhir `0.9545758`. Tidak ada checkpoint Trainer atau bobot adapter lokal, sehingga 3 update itu tidak dapat dilanjutkan. Colab attempt-001 gagal di global step 0; attempt-002 kembali gagal saat backward di 0/296 pada operasi GEMM BF16. Pengguna kemudian melaporkan attempt-003 lulus smoke dua langkah dan full run dimulai; status sesudahnya belum tercatat dari artefak Drive. Untuk memperbarui tampilan log, interrupt sel aktif, buka/upload notebook terbaru, lalu jalankan sel training yang diganti. ZIP bundle tetap sama. Sel memilih resume dari checkpoint lengkap jika ada; tanpa checkpoint lengkap, attempt lama dipertahankan dan attempt baru dimulai dari base model.

Jalur handoff lokal sudah disiapkan, tetapi belum dapat diuji ujung-ke-ujung sebelum ada hasil training Colab nyata. Importer menyediakan mode `--check-only` untuk memvalidasi ZIP dan kesesuaian provenance sebelum menyalin artefak.

## Durasi dan runtime

Satu langkah lokal penuh yang terukur memakan 806 detik, sehingga proyeksi lokal kasar sekitar 66 jam untuk 296 step sebelum validasi. Angka ini bukan estimasi Colab: kecepatan Colab bergantung pada GPU yang dialokasikan, panjang sequence, serta kondisi runtime. FAQ Colab menyebut ketersediaan GPU dan batas runtime dapat berubah; sesi umum dapat dibatasi sekitar 12 jam dan Pro+ dapat berjalan hingga 24 jam jika compute units mencukupi. Karena itu notebook dirancang untuk menyimpan dan melanjutkan checkpoint.

Sumber resmi: [Google Colab FAQ](https://research.google.com/colaboratory/faq.html), [Hugging Face TRL SFTTrainer](https://huggingface.co/docs/trl/sft_trainer), dan [Hugging Face Trainer](https://huggingface.co/docs/transformers/main_classes/trainer).
