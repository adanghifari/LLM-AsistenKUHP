# Menjalankan fine-tuning Qwen3-4B di Google Colab

Status pada 18 Desember 2026: attempt-001/002 gagal akibat BF16 di T4. Attempt-003 selesai pada step 296 setelah resume dari checkpoint-44. Handoff run `52bedf0b-d07d-4703-865c-d8f1fb0224ca` telah diimpor; evaluasi heldout dan broad selesai. Hasilnya campuran: heldout 146/148 vs base berpasangan 144/148, broad 124/137 vs base 126/137. Tidak perlu menjalankan Colab lagi untuk memeriksa hasil run ini. Lihat laporan A/B dan eksperimen untuk batas interpretasinya.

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

ZIP training bundle yang dipindahkan ke `D:\Project\GenAI\kuhp_colab_training_bundle.zip` adalah paket kode/data untuk menjalankan training, bukan file hasil training. SHA-256-nya `ada127a8efec9975b1da39b0d005504194f9dbf1ee53a8a5c0082f708a187563`; manifest di dalamnya `e50be7f59af48fcd2c501182135f91596e6f6eb51094b460a0ae43aad4d21f8f` dan hash trainer `5541aea42bd00c957c68469997f711c703304f6eee116d98fe6229423194c78c`. Handoff attempt-003 merekam manifest `0b4ab33a19f192258bf63af113e6e6ce229a732e87b85950498f153904b747d4` dan trainer `5a5f276aaae4f3a772e6fe735d566145a87d65a83c4c20317e27598990bc681c`; keduanya berbeda. Karena training sudah selesai dan adapter telah diimpor, bundle tersebut tidak perlu diunggah untuk langkah berikutnya dan bukan bukti hasil model.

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

   Secara default importer menolak mismatch manifest model. Jika revision pinned cocok tetapi hash manifest cache berbeda, tinjau alasan dan seluruh pemeriksaan file terlebih dahulu. Untuk kasus terverifikasi seperti attempt-003, pemeriksaan eksplisit dapat dijalankan dengan `--allow-pinned-revision-manifest-mismatch`; opsi ini tetap mengecek ukuran file, hash semua LFS yang tersedia, serta config/tokenizer/index/shard, dan mencatat mismatch di receipt. Jangan gunakan flag tersebut untuk melewati mismatch revision atau data. Importer juga menolak hash dataset/benchmark/RAG, skrip, adapter, atau metadata run yang tidak cocok serta menolak menimpa hasil impor lama. File ditempatkan di `checkpoints/kuhp-sft-final-v1-colab-<id>/best_adapter/`, metadata/log di `audit/sft_training_runs/kuhp-sft-colab-<id>/`, dan `IMPORT_RECEIPT.json` mencatat hash arsip serta metode verifikasi.
8. Gunakan path `local_adapter_path` dari receipt dengan `scripts/evaluate_snapshot.py` pada heldout yang sama. Evaluator lokal memakai base Qwen3-4B lokal yang revision-nya dipatok dan memuat adapter dari path hasil impor. Adapter di folder root output Colab adalah bobot epoch terakhir; gunakan adapter validation-terbaik yang diekspor.

Run lokal sebelumnya dihentikan atas instruksi pengguna pada **3/296 step**, loss terakhir `0.9545758`; update lokal itu tidak dapat dilanjutkan. Colab attempt-001 gagal di global step 0 dan attempt-002 gagal saat backward karena BF16. Attempt-003 dimulai dari base model setelah smoke terpisah, lalu sesi resume memakai checkpoint-44 setelah perbaikan bug log. Handoff menyatakan run selesai pada step 296 dan menyertakan adapter validation-best. Semua berkas handoff lulus hash internal. Importer menerima mismatch manifest model hanya melalui pemeriksaan pin revision, ukuran file, LFS SHA-256, config/tokenizer/index/shard dan mencatat ketidakcocokan itu di `IMPORT_RECEIPT.json`; ini bukan klaim bahwa seluruh manifest identik. Hasil A/B heldout dan broad kini tercatat di `docs/FINETUNING_EXPERIMENT.md` dan laporan khusus.

Handoff sudah diimpor ke `checkpoints/kuhp-sft-final-v1-colab-52bedf0b/best_adapter/`; receipt ada di `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/IMPORT_RECEIPT.json`. Strict `--check-only` awal memang berhenti pada manifest snapshot. Import berhasil lewat flag eksplisit untuk mismatch manifest setelah pemeriksaan pin revision dan isi file model lokal; mismatch tetap dicatat, bukan diabaikan. Untuk run ini, langkah berikut bukan unggah ZIP atau mengulang training. Tinjau [laporan A/B](../results/evaluation/finetuning_colab_52bedf0b_ab_report.md), kemudian lakukan review keluaran representatif dan demo lokal adapter.

## Durasi dan runtime

Satu langkah lokal penuh yang terukur memakan 806 detik, sehingga proyeksi lokal kasar sekitar 66 jam untuk 296 step sebelum validasi. Angka ini bukan estimasi Colab: kecepatan Colab bergantung pada GPU yang dialokasikan, panjang sequence, serta kondisi runtime. FAQ Colab menyebut ketersediaan GPU dan batas runtime dapat berubah; sesi umum dapat dibatasi sekitar 12 jam dan Pro+ dapat berjalan hingga 24 jam jika compute units mencukupi. Karena itu notebook dirancang untuk menyimpan dan melanjutkan checkpoint.

Sumber resmi: [Google Colab FAQ](https://research.google.com/colaboratory/faq.html), [Hugging Face TRL SFTTrainer](https://huggingface.co/docs/trl/sft_trainer), dan [Hugging Face Trainer](https://huggingface.co/docs/transformers/main_classes/trainer).
