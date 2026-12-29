# Menjalankan fine-tuning Qwen3-4B di Google Colab

**Status V6 — 27 Desember 2026:** training Colab V6 telah selesai (`run_id`: `34977143-1d4b-447b-9c27-2a5c49ce195b`, 744 step, `best_adapter` step 700, `best_validation_loss = 0,4146`). Handoff `kuhp-sft-v6-colab-handoff-34977143/` terverifikasi **32/32 file** (SHA-256, revision model, hash RAG v2, dan SHA-256 system prompt `chat-v11` cocok). Jalur demo lokal tersedia melalui [start_v6_web.py](../scripts/start_v6_web.py) dan [panduan demo V6](../docs/DEVELOPMENT.md#demo-adapter-v6-chat-v11-run-34977143). Paket training asalnya (`kuhp_colab_v6_bundle.zip` & `colab_finetune_qwen3_4b_v6.ipynb`) tetap diarsipkan; lihat [panduan V6](V6_RUN_GUIDE.md) dan [D-26](../docs/DECISIONS.md).

**Status V3 — 20 Desember 2026:** training selesai dan adapter best step 372 ditetapkan sebagai model final eksperimen. Jangan memulai training/resume ulang. Simpan hasil evaluasi dari `MyDrive/kuhp_eval_v3/<timestamp>/` untuk audit dan laporan. [Catatan finalisasi](../docs/FINETUNING_EXPERIMENT.md#finalisasi-v3--20-desember-2026).

**Riwayat persiapan V3 — 19 Desember 2026:** gunakan [panduan V3](V3_RUN_GUIDE.md), [notebook V3](colab_finetune_qwen3_4b_v3.ipynb) dan `kuhp_colab_v3_bundle.zip`. Paket memuat 1.506 kandidat train dan 177 validation sebelum validasi token di Colab; seluruh 185 test_candidate hanya diagnostik. Pengguna menjalankan sendiri gate, smoke dan training; persiapan lokal tidak memulai model/training. Bagian di bawah merekam prosedur V2.

**Status 18 Desember 2026:** v1 attempt-003 tetap sebagai riwayat terpisah. Run behavior v2 `776c2996-f250-4229-8543-0b542ceebb82` selesai 292/292 step; handoff sudah diverifikasi dan diimpor. A/B: heldout utama 148/148 vs base 144/148, tetapi citation recall turun 94,59% ke 86,49%; behavior holdout 28/30 vs base 29/30, dengan satu validation failure pada jawaban `out_of_scope`. Hasil campuran, bukan bukti kebenaran hukum. Rincian ada di [laporan A/B v2](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md).

## Prosedur yang digunakan untuk run final behavior v2

Langkah berikut merekam prosedur run yang menghasilkan handoff ini. Untuk eksperimen baru, gunakan attempt Drive baru; jangan menimpa atau me-resume run `attempt-001` yang sudah selesai. Bundle dan notebook pasangannya ada di `colab/`. Dataset berisi 1.165 train + 161 validation: 965 contoh `supported`, 100 `needs_facts`, 100 `out_of_scope` pada train; validation memuat 131 `supported`, 10 `needs_facts`, dan 20 `out_of_scope`. Dua epoch menghasilkan 292 optimizer step. Benchmark exact-lookup 148 kasus tetap di luar training; benchmark behavior tambahan berisi 30 kasus.

1. Unggah ZIP dan notebook terbaru dari checkout ini ke Drive/Colab; jangan gunakan file lama dari tab notebook attempt-003.
2. Pilih GPU lalu jalankan semua sel dari atas. Training baru dimulai setelah bundle hash, data, model revision, dan compatibility smoke dua langkah lolos.
3. Run v2 disimpan di `MyDrive/kuhp_sft_experiments/qwen3_4b_behavior_v2/attempt-001/`. Jika terputus, lanjutkan hanya checkpoint lengkap di folder v2 tersebut. Attempt-003 tetap sebagai riwayat terpisah.
4. Setelah status `completed`, ekspor ZIP handoff dan impor melalui `scripts/import_colab_handoff.py`. Evaluasi base dan adapter secara berpasangan pada heldout exact-lookup dan benchmark behavior v2, lalu catat hasil serta keterbatasannya.

Run v2 telah selesai dan dinilai dengan A/B. Penambahan data menargetkan pola regresi yang teramati, tetapi hasil behavior holdout masih turun satu kasus; penambahan data bukan jaminan hasil meningkat. Contoh sintetis belum mendapat review manusia/ahli hukum.

## Artefak

- `colab_finetune_qwen3_4b.ipynb`: notebook untuk dataset behavior v2 yang memasang dependensi, memeriksa GPU, mengunduh snapshot model yang dipatok, memvalidasi hash, lalu menjalankan/resume training pada folder v2 baru.
- `kuhp_colab_training_bundle.zip`: bundle sumber/data ber-hash untuk diunggah ke Google Drive.
- `kuhp_colab_training_bundle.manifest.json`: sidecar berisi hash SHA-256 setiap file bundle dan provenance checkout.
- `requirements-colab.txt`: pin trainer tanpa pin `torch`, agar instalasi tidak sengaja mengganti PyTorch CUDA yang disediakan Colab.
- `scripts/import_colab_handoff.py`: pemeriksa dan importer lokal untuk ZIP hasil Colab.
- `PROMPT_SETELAH_TRAINING.md`: prompt siap salin untuk verifikasi handoff v2, impor adapter, evaluasi A/B, dan dokumentasi setelah run selesai.

Bangun ulang bundle setelah perubahan kode atau data dengan:

```powershell
python scripts/package_colab_bundle.py
```

Notebook memeriksa seluruh hash di dalam `COLAB_BUNDLE.json` sebelum menggunakan file. Bundle tidak berisi bobot model, checkpoint, adapter, secret, `.git`, cache lokal, atau riwayat aplikasi.

**Bundle lama yang dipindahkan ke `D:\Project\GenAI\kuhp_colab_training_bundle.zip` adalah v1** (SHA-256 `ada127a8efec9975b1da39b0d005504194f9dbf1ee53a8a5c0082f708a187563`; manifest `e50be7f59af48fcd2c501182135f91596e6f6eb51094b460a0ae43aad4d21f8f`; trainer `5541aea42bd00c957c68469997f711c703304f6eee116d98fe6229423194c78c`). Itu bukan bundle untuk run berikutnya. Gunakan hanya `colab/kuhp_colab_training_bundle.zip` dan notebook terbaru dari repo. Bundle terbaru v2 memiliki SHA-256 `1a701cc5668b3968ce0a4e6241084e8006f0bc03d037aca60114f87290af9805`; manifest internal/sidecar `391dbc5a10bc184c659d753d81a3aaad8af9359e40a3d7ffec71f781329049f7`; hash trainer `a8cacc14bf57bfbf411427047654a2c4b5e90ff5d27e37ba21da7a8ab98059d0`. Handoff attempt-003 merekam manifest `0b4ab33a19f192258bf63af113e6e6ce229a732e87b85950498f153904b747d4` dan trainer `5a5f276aaae4f3a772e6fe735d566145a87d65a83c4c20317e27598990bc681c`; keduanya berbeda dari paket v2.

## Persiapan dan pelaksanaan

1. Unggah `kuhp_colab_training_bundle.zip` ke `MyDrive/kuhp_colab_training_bundle.zip`.
2. Buka versi terbaru `colab_finetune_qwen3_4b.ipynb` di Google Colab (file notebook terpisah dari ZIP bundle; gunakan **File → Upload notebook** bila tab Anda masih memuat versi lama). Pilih GPU pada **Runtime → Change runtime type**; notebook akan berhenti sebelum training jika CUDA tidak tersedia atau pemeriksaan konservatif melihat memori di bawah 12 GiB total / 10 GiB bebas. Angka ini adalah pagar operasional, bukan jaminan kebutuhan VRAM yang telah diuji di Colab.
3. Jalankan sel dari atas. Sel mount Drive akan meminta otorisasi Google di UI Colab. Model Qwen3-4B diunduh pada revision `1cfa9a7208912126459214e8b04321603b3df60c`; bobot tidak masuk bundle.
4. Trainer memilih dtype dari compute capability GPU: BF16 hanya untuk GPU dengan dukungan native (CC 8.0 atau lebih baru); GPU T4 (CC 7.5) memakai FP16 untuk quantization dan saat memuat model. Notebook mencatat nama GPU, compute capability, dtype model/output head di `run_config.json`, lalu menjalankan smoke dua optimizer step pada folder terpisah. Full run v2 baru dimulai jika smoke lulus. Training penuh memakai dua epoch dan diperkirakan 292 optimizer step; notebook menyimpan checkpoint setiap 4 step, mencatat log tiap step, dan mengevaluasi validation di akhir tiap epoch. Sel training menampilkan timestamp, loss, grad norm, learning rate, token accuracy, waktu/step, ETA sementara, status checkpoint, dan telemetri GPU berkala. Jika subprocess gagal, sel menampilkan ekor stdout/stderr serta `run_config.failure`. ETA mulai saat sesi trainer baru masuk fase optimizer; evaluasi/penyimpanan tidak diproyeksikan terpisah, sehingga durasi total aktual bisa lebih panjang.
5. Jika runtime habis/terputus, buka runtime baru, pasang GPU lagi, jalankan notebook dari awal dengan bundle dan folder Drive behavior v2 yang sama. Sel training memilih checkpoint Trainer paling baru yang lengkap di experiment v2. Langkah setelah checkpoint terakhir dapat terulang; log dari langkah yang diulang tetap dicatat pada `resume_events` di run config.
6. Setelah selesai, sel ekspor membuat `kuhp-sft-colab-handoff-<run-id>.zip` di folder `handoff` pada Drive dan mengunduhnya lewat browser. ZIP hanya berisi adapter validation-terbaik, `run_config.json`, `training_log.json`, manifest bundle, serta `HANDOFF.json` yang mengikat hash; checkpoint optimizer dan bobot base tidak disertakan. Jalankan sel ekspor lagi jika runtime sempat putus setelah training completed.
7. Di repo lokal, simpan ZIP yang terunduh lalu verifikasi dan impor:

   ```powershell
   $handoff = "$env:USERPROFILE\Downloads\kuhp-sft-colab-handoff-<run-id>.zip"
   .\.venv\Scripts\python.exe scripts\import_colab_handoff.py $handoff --check-only
   .\.venv\Scripts\python.exe scripts\import_colab_handoff.py $handoff
   ```

   Secara default importer menolak mismatch manifest model. Jika revision pinned cocok tetapi hash manifest cache berbeda, tinjau alasan dan seluruh pemeriksaan file terlebih dahulu. Untuk kasus terverifikasi seperti attempt-003, pemeriksaan eksplisit dapat dijalankan dengan `--allow-pinned-revision-manifest-mismatch`; opsi ini tetap mengecek ukuran file, hash semua LFS yang tersedia, serta config/tokenizer/index/shard, dan mencatat mismatch di receipt. Jangan gunakan flag tersebut untuk melewati mismatch revision atau data. Importer juga menolak hash dataset/benchmark/RAG, skrip, adapter, atau metadata run yang tidak cocok serta menolak menimpa hasil impor lama. Folder adapter ditentukan dari `dataset_id` run (v2: `checkpoints/kuhp-sft-final-v2-behavior-colab-<id>/best_adapter/`); metadata/log ada di `audit/sft_training_runs/kuhp-sft-colab-<id>/`.
8. Gunakan `local_adapter_path` dari receipt dengan `scripts/evaluate_snapshot.py` pada dua benchmark: `data/eval/benchmark_v2_sft_holdout.jsonl` (utama) dan `data/eval/benchmark_v2_behavior_holdout.jsonl` (tambahan). Evaluator lokal memakai base Qwen3-4B dengan revision yang dipatok. Adapter di folder root output Colab adalah bobot epoch terakhir; gunakan adapter validation-terbaik yang diekspor.

Run lokal sebelumnya dihentikan atas instruksi pengguna pada **3/296 step**, loss terakhir `0.9545758`; update lokal itu tidak dapat dilanjutkan. Colab attempt-001 gagal di global step 0 dan attempt-002 gagal saat backward karena BF16. Attempt-003 dimulai dari base model setelah smoke terpisah, lalu sesi resume memakai checkpoint-44 setelah perbaikan bug log. Handoff menyatakan run selesai pada step 296 dan menyertakan adapter validation-best. Semua berkas handoff lulus hash internal. Importer menerima mismatch manifest model hanya melalui pemeriksaan pin revision, ukuran file, LFS SHA-256, config/tokenizer/index/shard dan mencatat ketidakcocokan itu di `IMPORT_RECEIPT.json`; ini bukan klaim bahwa seluruh manifest identik. Hasil A/B heldout dan broad kini tercatat di `docs/FINETUNING_EXPERIMENT.md` dan laporan khusus.

Handoff attempt-003 telah diimpor ke `checkpoints/kuhp-sft-final-v1-colab-52bedf0b/best_adapter/`; receipt ada di `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/IMPORT_RECEIPT.json`. Ini catatan run v1. Run behavior v2 kemudian memakai attempt Drive terpisah, selesai pada step 292, dan telah diimpor ke `checkpoints/kuhp-sft-final-v2-behavior-colab-776c2996/best_adapter/`; receipt serta evaluasinya ada di `audit/sft_training_runs/kuhp-sft-colab-776c2996/` dan [laporan A/B v2](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md). Kedua run mempertahankan catatan mismatch manifest snapshot secara terpisah.

## Durasi dan runtime

Satu langkah lokal pada eksperimen v1 memakan 806 detik, sehingga proyeksi kasarnya sekitar 66 jam untuk 296 step sebelum validasi. Itu bukan proyeksi runtime v2 maupun Colab. V2 memiliki 292 langkah; durasi Colab bergantung pada GPU yang dialokasikan, panjang sequence, dan kondisi runtime. Notebook menyimpan checkpoint agar run dapat dilanjutkan bila sesi terputus.

Sumber resmi: [Google Colab FAQ](https://research.google.com/colaboratory/faq.html), [Hugging Face TRL SFTTrainer](https://huggingface.co/docs/trl/sft_trainer), dan [Hugging Face Trainer](https://huggingface.co/docs/transformers/main_classes/trainer).
