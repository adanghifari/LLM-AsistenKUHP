# Eksperimen fine-tuning Qwen3-4B

**Tanggal mulai:** 18 Desember 2026. **Status terbaru:** v1 Colab attempt-003 dan v2 Colab behavior run `776c2996` selesai, handoff v2 telah diimpor, dan A/B kedua benchmark v2 sudah tercatat. Run v2 selesai 292/292 step; heldout exact-lookup base 144/148, adapter 148/148; behavior holdout base 29/30, adapter 28/30. Hasil tetap campuran karena citation recall heldout turun dan behavior holdout turun satu kasus. Metrik otomatis bukan review kebenaran hukum. Catatan primer run v2 ada di `audit/sft_training_runs/kuhp-sft-colab-776c2996/` dan [laporan A/B](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md).

**Riwayat persiapan 18 Desember 2026:** evaluasi v1 mengungkap regresi kategori `needs_facts` dan `out_of_scope`. Dataset behavior final v2, benchmark tambahan, validator, dan paket Colab baru lalu disiapkan. Eksperimen v2 kini telah selesai dan dievaluasi terpisah; hasil attempt-003 tetap tidak digabungkan dengan run v2.

## Data dan model yang dibekukan

- Data final SFT v1: 1.181 contoh train dan 148 validation. Test 148 contoh/55 pasal tidak masuk file yang dibaca trainer, tidak dipakai memilih checkpoint, dan disimpan sebagai benchmark A/B setelah training.
- Snapshot RAG v2 tetap terpisah dari data pelatihan; hash chunks `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`.
- Backbone: Qwen3-4B lokal, revision `1cfa9a7208912126459214e8b04321603b3df60c`, SHA-256 manifest snapshot `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`.
- Hash final manifest, train, validation, template, system prompt, benchmark heldout, manifest heldout, candidate validation, dan script tercatat pada `run_config.json` setiap percobaan. Data final dan benchmark tidak diubah untuk menjalankan training.

## Persiapan eksperimen behavior v2

### Alasan perubahan

Run attempt-003 memakai dataset final v1 yang hampir seluruhnya berstatus `supported` dan mengajarkan lookup pasal langsung. Pada broad v1 berpasangan, adapter mendapat 2/6 untuk `needs_facts` (base 4/6) dan 5/9 untuk `out_of_scope` (base 8/9). Ini mendukung penambahan contoh dua perilaku itu, tetapi belum membuktikan bahwa komposisi data adalah satu-satunya penyebab; prompt, kapasitas model, format target, dan variansi generasi juga dapat berpengaruh.

Manifest final v1 menggunakan system prompt hash `31f68d…`, sedangkan prompt runtime saat ini memiliki hash `91777efddc5158519af74d8491576dc036feb039029e31550b4b03852aab04d2`. Dengan prompt runtime yang lebih panjang, 233 baris melewati batas input efektif 1.024 token. V2 menyelaraskan prompt untuk semua contoh yang dipertahankan dan mengecualikan baris tersebut, bukan membiarkan truncation menghapus sebagian isi atau jawaban.

### Dataset dan split v2

| Split/kategori | Jumlah | Penggunaan |
| --- | ---: | --- |
| Train `supported` | 965 | Contoh sumber Q&A yang lolos prompt/token budget |
| Train `needs_facts` sintetis | 100 | Klarifikasi fakta yang belum cukup, dengan satu evidence chunk aktif |
| Train `out_of_scope` sintetis | 100 | Penolakan permintaan non-KUHP; 80% disertai konteks hukum yang tidak relevan |
| **Total train** | **1.165** | Pembaruan bobot |
| Validation `supported` | 131 | Pemantauan dan pemilihan checkpoint |
| Validation `needs_facts` sintetis | 10 | Validation perilaku pada kelompok pasal yang terpisah |
| Validation `out_of_scope` sintetis | 20 | Setengah dengan konteks tak relevan dan setengah tanpa konteks |
| **Total validation** | **161** | Pemilihan checkpoint saja |
| Heldout exact lookup | 148 | Tetap hanya untuk evaluasi setelah training |

Sebelas contoh dasar dipindah ke validation untuk menjaga pemisahan kelompok pasal; lima kelompok pasal validation tidak muncul pada train. Dataset menghasilkan perkiraan `ceil(1.165 / 8) × 2 = 292` optimizer step dengan konfigurasi batch 1 dan akumulasi gradien 8. Catatan hash dan pengecualian ada di `data/sft/final/v2/manifest.json` serta `audit/sft_behavior_v2/`.

Semua contoh sintetis melewati pemeriksaan schema/runtime, bukti snapshot untuk `needs_facts`, duplicate check, dan pemeriksaan token yang dapat diulang. Namun review-nya `owner_delegated_ai`: tidak ada manusia atau ahli hukum yang memeriksa target. Karena itu data ini adalah rancangan eksperimen yang perlu review hukum, bukan kebenaran hukum otoritatif. File v1 dipertahankan tanpa perubahan.

### Evaluasi dan protokol run baru

`data/eval/benchmark_v2_behavior_holdout.jsonl` menambah 30 pertanyaan evaluasi baru (10 `needs_facts`, 20 `out_of_scope`). Sepuluh kasus `needs_facts` memakai kelompok pasal dari benchmark exact-lookup heldout, tetapi pertanyaannya baru dan tidak muncul pada data train/validation; tumpang tindih kelompok pasal dengan v2 train/validation adalah nol. Semua sepuluh evidence gold ditemukan retriever default. Ini suite tambahan kecil, bukan benchmark dengan kekuatan statistik atau review ahli. Karena broad v1 telah digunakan untuk mendiagnosis kategori dan membuat contoh, hasil broad v1 berikutnya hanya diagnostik.

Protokol yang disiapkan untuk v2 memakai base Qwen3-4B dan direktori Drive `kuhp_sft_experiments/qwen3_4b_behavior_v2/`, terpisah dari checkpoint-44/adapter attempt-003. Compatibility smoke dua optimizer step lulus sebelum full run. Training dan evaluasi yang mengikuti protokol tersebut kini tercatat pada bagian “Hasil run Colab behavior v2 — handoff 776c2996”; hasilnya campuran dan belum membuktikan peningkatan menyeluruh.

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
| Colab `attempt-003` | **Selesai, 296/296** | Handoff run ID `52bedf0b-d07d-4703-865c-d8f1fb0224ca`; full run selesai pada 2 epoch. Sesi pertama dimulai dari base model, lalu sesi kedua melanjutkan checkpoint-44 setelah perbaikan resume. `run_config.failure=null`, checkpoint-296 tercatat, adapter terbaik step 296 diekspor. Rincian hasil dan batas verifikasi ada di bagian “Hasil handoff attempt-003” dan `docs/AUDIT.md`. |
| Diagnosis tambahan | **MODEL DEFAULT DTYPE BF16** | Config Qwen3-4B pada revision terkunci menyatakan `torch_dtype: bfloat16`. Script sebelumnya tidak mengirim argumen `dtype` ke `from_pretrained`, sehingga pengaturan `bnb_4bit_compute_dtype=FP16` saja belum menjamin bobot non-quantized/output head keluar dalam dtype aman. Penyebab ini konsisten dengan traceback backward yang masih menerima BF16; run_config attempt-002 diperlukan untuk memastikan dtype apa yang benar-benar dimuat. |
| Perbaikan load dtype dan notebook | **Diterapkan; runtime belum diverifikasi** | `from_pretrained` kini menerima `dtype=compute_dtype`, metadata merekam dtype model/output head sebelum dan sesudah persiapan k-bit, dan script menghentikan run sebelum Trainer bila model atau output head tetap BF16 pada GPU tanpa native BF16. Notebook memastikan manifest ZIP sama dengan ekstraksi aktif, memeriksa hash trainer agar notebook dan bundle merupakan pasangan, lalu menjalankan compatibility smoke dua optimizer step terpisah sebelum full run. Full run baru berjalan bila smoke selesai pada step 2, dtype yang diminta FP16, dan metadata model/output head aktual tidak menunjukkan BF16. |

Loss tiga langkah lokal dan dua attempt Colab yang gagal tidak boleh digabung ke full run baru. Ganti bundle serta notebook terbaru, restart runtime, dan jalankan dari atas. Notebook akan memeriksa versi bundle dan menguji backward melalui smoke dua langkah; baru setelah itu full run dimulai dari base model. Jika run baru terputus setelah checkpoint tersimpan, gunakan checkpoint lengkap terbaru pada Drive.

## Log Colab per langkah

Sel training notebook menampilkan event bertimestamp melalui `training_log.json` yang ditulis trainer setiap optimizer step. Log console mencakup step dan epoch, loss, grad norm, learning rate, token accuracy, jumlah token, waktu langkah teramati, rata-rata bergerak, serta ETA sementara. Sel juga memeriksa checkpoint lengkap yang baru tersimpan dan meminta `nvidia-smi` melaporkan utilisasi, VRAM, dan suhu GPU tiap 30 detik. ETA dimulai saat trainer masuk fase optimizer dan mengikuti interval log yang diamati; evaluasi/penyimpanan tidak diproyeksikan terpisah, sehingga durasi total aktual bisa lebih panjang. Gunakan `training_log.json` dan `run_config.json` sebagai catatan utama.

Pembaruan logging awal hanya mengganti sel notebook. Setelah traceback resume ditemukan, `scripts/train.py` ikut diperbaiki dan bundle dibangun ulang. Dataset, hyperparameter, loss, pemilihan checkpoint, serta tujuan evaluasi tetap sama. Notebook dan ZIP bundle terbaru harus diunggah bersama, lalu runtime di-restart agar pasangan hash yang baru dimuat.

Setelah monitor dicoba saat resume attempt-003, subprocess berakhir dengan exit code 1 dan output menunjukkan `UnboundLocalError: cannot access local variable 'existing_history' where it is not associated with a value` pada `scripts/train.py` saat membentuk riwayat yang terlewati setelah checkpoint. Pembacaan metadata Drive tetap menunjukkan `status=training`, `global_step=46`, dan `failure=null`; error muncul sebelum handler training. Skrip kini membaca log lama sebelum membandingkan riwayat resume. Migrasi provenance yang hanya cocok dengan hash trainer dan bundle asal attempt-003 mencatat perubahan ini, sambil tetap memeriksa hash data, lock, pengaturan training, dan trainer baru dalam bundle.

## Progres Colab attempt-003

Pada output yang dilaporkan pengguna pukul **08:30 UTC**, notebook melanjutkan dari `checkpoint-44` pada T4 (CC 7.5) dengan FP16, lalu mencatat step 45–48 dari total 296. Loss per langkah yang tampil adalah 0.0163, 0.0307, 0.0275, dan 0.0267; laju teramati sekitar 10–22 detik per optimizer step. GPU dilaporkan 100% utilitas, 4.383/15.360 MiB VRAM, suhu 60 °C. ETA sementara saat step 48 sekitar 1 jam 5 menit untuk langkah training, belum termasuk validasi dan penyimpanan. Ini snapshot progres dari laporan pengguna; status akhir yang diverifikasi dari handoff tercatat di bagian berikut.

## Hasil handoff attempt-003

Handoff ZIP `kuhp-sft-colab-handoff-52bedf0b.zip` mencatat run `52bedf0b-d07d-4703-865c-d8f1fb0224ca`, `status=completed`, `run_kind=full`, `global_step=296`, epoch 2, dan `failure=null`. Data yang dicatat tetap 1.181 train serta 148 validation; model Qwen3-4B revision `1cfa9a7208912126459214e8b04321603b3df60c`; QLoRA NF4/FP16 pada Tesla T4 (CC 7.5). Sesi kedua resume dari checkpoint-44. Handoff menandai validation-best adapter pada step 296 dengan `eval_loss=0.0019725389`; nilai validation sebelumnya pada step 148 adalah `0.0028360866`. Log memiliki 296 step unik, seluruh loss training finite; token accuracy validasi yang tercatat sekitar 99.95–99.96%.

Angka tersebut mengonfirmasi objective SFT dan validation Trainer selesai, tetapi bukan akurasi jawaban hukum. Nilai loss/token accuracy yang nyaris sempurna hanya mengukur objective token pada split validation. Hasil kualitas jawaban ditentukan dari evaluasi heldout dan broad yang dicatat pada bagian “Evaluasi setelah training”.

Pemeriksaan ZIP lokal menemukan 10 entri; semua 9 berkas yang terdaftar di `HANDOFF.json` lulus pemeriksaan ukuran dan SHA-256. Pemeriksaan ketat awal menemukan mismatch `model_snapshot_manifest_sha256`: Colab merekam `1a8579eb5625188611857bf5f457dcbce38f40b73493ea5b6d92f28a9a88a057`, sedangkan cache snapshot lokal `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`. Revision backbone sama; pemeriksaan lokal memverifikasi ukuran seluruh 13 entri manifest, SHA-256 semua 4 berkas LFS yang tersedia (termasuk tiga shard model dan tokenizer; total 8.056.404.654 byte), keberadaan config/tokenizer/index, serta cakupan seluruh shard di index. Vocab dan added token adapter sama dengan base. Karena hash manifest tidak identik, impor dilakukan hanya melalui opsi eksplisit yang memverifikasi pin revision dan berkas LFS; mismatch tetap dicatat di `IMPORT_RECEIPT.json` dan tidak dinyatakan sebagai kesamaan seluruh snapshot.

ZIP: SHA-256 `cd09d22afbd8e67ae3497e68bb278803bc569dbf18ee9813cd0157f2d72a8d54`. Handoff mencatat field waktu berakhiran `_utc` dengan offset `+07:00`; offset lokal dipertahankan sebagai bukti, bukan ditafsirkan sebagai UTC. Model card `best_adapter/README.md` masih berupa template PEFT dengan placeholder.

## Evaluasi setelah training

Handoff telah diimpor ke `checkpoints/kuhp-sft-final-v1-colab-52bedf0b/best_adapter/`; catatan impor ada di `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/IMPORT_RECEIPT.json`. Ringkasan metrik, run metadata, hasil per kasus, dan batas perbandingan tersedia di [laporan A/B Colab](../results/evaluation/finetuning_colab_52bedf0b_ab_report.md). Evaluasi memakai benchmark, manifest, prompt, snapshot RAG, retrieval top-5, backbone revision, dan decoding yang sama untuk base dan adapter. Heldout tidak dipakai untuk memilih checkpoint atau mengubah prompt.

Pada heldout utama 148 kasus, base mendapat 144/148 status benar (97,30%), adapter 146/148 (98,65%), selisih +2 kasus atau +1,35 poin persentase. Precision sitasi naik 83,33% menjadi 85,09%, sedangkan recall turun 94,59% menjadi 92,57%. Kedua mode memiliki dua validation failure, tetapi pada kasus berbeda. Token F1 dan exact text match naik pada 147 jawaban adapter yang bisa diskor; metrik leksikal ini tidak memvalidasi isi hukum. Retrieval gold tetap 148/148.

Pada broad v1 137 kasus, base mendapat 126/137 (91,97%), adapter 124/137 (90,51%), selisih -2 kasus atau -1,46 poin. Status exact lookup berubah 92/95 menjadi 91/95; bahasa awam 12/17 menjadi 16/17; needs_facts 4/6 menjadi 2/6; out_of_scope 8/9 menjadi 5/9. Perbandingan, batas tanggal efektif, nomor artikel tidak dikenal, dan waktu yang tidak didukung memiliki skor sama. Adapter juga memiliki tiga keluaran JSON tak valid pada kategori out_of_scope; aplikasi menolaknya sebagai validation failure. Precision sitasi turun 67,65% menjadi 64,44%; median latency naik 8,153 ke 8,401 detik dan p90 10,610 ke 20,411 detik. Rincian kesalahan per ID dan semua batas interpretasi ada di laporan.

Hasilnya mendukung kesimpulan terbatas: adapter membaik pada benchmark exact-lookup SFT heldout, tetapi belum menunjukkan peningkatan menyeluruh karena skor broad turun dan perilaku `needs_facts`/`out_of_scope` melemah. Belum ada review groundedness manual (0 kasus), review ahli hukum, atau demo UI adapter yang diuji di sesi ini. Sebelum menyebut adapter siap dipakai, tinjau contoh kegagalan yang tercantum di laporan dan uji alur aplikasi dengan adapter. Jangan menyetel ulang pada heldout; bila perlu memperbaiki perilaku broad, buat versi dataset/benchmark baru dan dokumentasikan eksperimen lanjutan secara terpisah.

### Perintah reproduksi evaluasi utama

```powershell
$bestAdapter = "checkpoints\kuhp-sft-final-v1-colab-52bedf0b\best_adapter"
.\.venv\Scripts\python.exe scripts\evaluate_snapshot.py `
  --cases data\eval\benchmark_v2_sft_holdout.jsonl `
  --manifest data\eval\benchmark_v2_sft_holdout_manifest.json `
  --adapter $bestAdapter `
  --output results\evaluation\benchmark_v2_sft_holdout_qwen3_4b_finetuned.jsonl
```

## Referensi implementasi

Context7 tidak tersedia pada sesi ini. Referensi yang diperiksa adalah dokumentasi resmi Hugging Face untuk [`SFTTrainer` dan assistant-only loss](https://huggingface.co/docs/trl/sft_trainer), [quantization dengan PEFT](https://huggingface.co/docs/peft/en/developer_guides/quantization), dan [bitsandbytes pada Transformers](https://huggingface.co/docs/transformers/en/quantization/bitsandbytes). Nama/dukungan argumen diperiksa terhadap API versi yang terpasang sebelum run.

## Hasil run Colab behavior v2 — handoff 776c2996

**Tanggal:** 18 Desember 2026. **Run ID:** `776c2996-f250-4229-8543-0b542ceebb82`. **Status:** full training completed, handoff diimpor, A/B selesai pada dua benchmark. Rincian angka, checksum, status per ID, dan batas interpretasi ada di [laporan A/B v2](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md).

Training menggunakan `kuhp_sft_final_v2_behavior` (`final-v2`: 1.165 train, 161 validation), Qwen3-4B revision `1cfa9a7208912126459214e8b04321603b3df60c`, QLoRA NF4, LoRA r=8/alpha=16/dropout 0,05 pada `q_proj`/`v_proj`, max length 1.024, dua epoch dan 292 step. Runtime tercatat Tesla T4 (CC 7.5), FP16 saat memuat model dan menghitung, output head FP32 sesudah k-bit preparation. `run_config.status=completed`, `failure=null`, global step 292. Adapter validation-best dipilih pada step 292 dengan validation loss `0.03148806467652321`; trainer mencatat `train_loss=0.13037334838387724`. Nilai loss mengukur objective token dan tidak menjadi bukti akurasi hukum.

Handoff `kuhp-sft-colab-handoff-776c2996.zip` memiliki SHA-256 `c0fae07cfcc4998f8242fc9b483358c5d7d7de73f24695c4256c8372a91643a7`. Receipt menyatakan `imported_and_verified`. Revision backbone cocok, tetapi manifest snapshot Colab (`1a8579eb…`) berbeda dari cache lokal (`074d9213…`); importer memakai pemeriksaan eksplisit untuk revision yang sama, ukuran file, LFS SHA-256, dan cakupan shard. Mismatch tetap disimpan pada `IMPORT_RECEIPT.json`; kesamaan seluruh manifest tidak diklaim.

| A/B | Base | Adapter | Delta |
| --- | ---: | ---: | ---: |
| Heldout utama, status benar (148) | 144/148 (97,30%) | 148/148 (100%) | +4 / +2,70 pp |
| Heldout, validation failure | 2 | 0 | −2 |
| Heldout, citation precision / recall | 83,33% / 94,59% | 83,12% / 86,49% | −0,21 / −8,10 pp |
| Heldout, exact text match / token F1 | 0% / 58,82% | 92,57% / 96,69% | metrik teks otomatis |
| Behavior holdout, status benar (30) | 29/30 (96,67%) | 28/30 (93,33%) | −1 / −3,34 pp |
| Behavior `needs_facts` (10) | 9/10 | 9/10 | tetap |
| Behavior `out_of_scope` (20) | 20/20 | 19/20 | −1 |
| Behavior, validation failure | 0 | 1 | +1 |

Pada heldout utama, empat ID yang berubah semuanya membaik: `sft-holdout-0017` dan `0020` berubah dari keliru `out_of_scope` menjadi `supported`; `0049` dan `0100` tidak lagi gagal validasi karena artikel/evidence tak terverifikasi. Citation recall turun 8,10 poin. Pada behavior v2, `behavior-v2-needs-006` tetap salah sebagai `supported` pada kedua mode. `behavior-v2-oos-008` berstatus benar di base, tetapi jawaban adapter menyertakan evidence hukum yang tidak relevan dan validator menghasilkan `validation_failed`; detail raw dipertahankan pada JSONL evaluasi.

Semua mode memakai revision, RAG hash, prompt, retrieval top-5, limit 512 token, dan greedy decoding yang sama. Integritas output dicek: 148 ID unik per mode pada heldout dan 30 ID unik per mode pada benchmark behavior; tidak ada ID duplikat atau hilang. Metrics file dan run metadata mencatat `manual_groundedness_reviewed=0`. Benchmark behavior v2 hanya 30 kasus dan mendapat review `owner_delegated_ai`; hasilnya belum membuktikan peningkatan perilaku umum. Review manusia/ahli hukum serta uji demo UI adapter masih terbuka.

Artefak lokal: adapter `checkpoints/kuhp-sft-final-v2-behavior-colab-776c2996/best_adapter/`; audit/import `audit/sft_training_runs/kuhp-sft-colab-776c2996/`; kurva training `audit/sft_training_runs/kuhp-sft-colab-776c2996/training_loss.png`; raw, metrics, run metadata, dan grafik A/B `results/evaluation/colab_behavior_v2_776c2996/`. Perintah evaluasi utama:

```powershell
$adapter = "checkpoints\kuhp-sft-final-v2-behavior-colab-776c2996\best_adapter"
$out = "results\evaluation\colab_behavior_v2_776c2996"
.\.venv\Scripts\python.exe scripts\evaluate_snapshot.py `
  --model .models\Qwen3-4B `
  --cases data\eval\benchmark_v2_sft_holdout.jsonl `
  --manifest data\eval\benchmark_v2_sft_holdout_manifest.json `
  --adapter $adapter --max-new-tokens 512 `
  --output "$out\benchmark_v2_sft_holdout.jsonl"
.\.venv\Scripts\python.exe scripts\evaluate_snapshot.py `
  --model .models\Qwen3-4B `
  --cases data\eval\benchmark_v2_behavior_holdout.jsonl `
  --manifest data\eval\benchmark_v2_behavior_holdout_manifest.json `
  --adapter $adapter --max-new-tokens 512 `
  --output "$out\benchmark_v2_behavior_holdout.jsonl"
```

## Audit dataset behavior v2 setelah evaluasi

Audit read-only mencatat dataset final v2 lulus pemeriksaan deterministik, tetapi belum mendapat review manusia/ahli hukum. Evaluasi OOS menggunakan lima chunk, sedangkan seluruh contoh OOS ber-konteks di train dan validation hanya berisi satu distractor. Pada kegagalan `behavior-v2-oos-008`, adapter menyatakan `out_of_scope` tetapi ikut mengutip bukti hukum tak relevan sehingga runtime menolak jawaban. Pola ini menunjukkan mismatch konteks yang layak ditangani pada eksperimen baru.

Kasus `needs_facts` Pasal 589 gagal pada base dan adapter; targetnya tampak sesuai unsur pada naskah resmi, tetapi perlu review ahli. Sebagian penurunan citation recall juga berasal dari ID alternatif untuk nomor pasal yang sama, sedangkan scorer hanya menerima ID gold persis; relevansi alternatif belum dinilai manual. Best adapter step 292 dipilih berdasarkan validation loss gabungan, bukan skor tiap kategori.

**Keputusan:** jangan mengulang training atau menambah QnA secara acak. Review target dan citation terlebih dahulu. Jika run lanjutan diperlukan, buat dataset/benchmark versi baru dengan konteks OOS top-5 yang realistis, variasi pola `needs_facts`, dan evaluasi per kategori yang disiapkan sebelum training. Benchmark yang sudah dibuka tidak lagi independen untuk tuning. Rincian dan batas bukti ada di [laporan audit dataset v2](../results/evaluation/colab_behavior_v2_776c2996_dataset_audit.md) dan [register audit proyek](AUDIT.md#38-audit-terarah-dataset-behavior-v2-setelah-ab).

## Benchmark lokal handoff fine-tune v3 — `132d6a58`

Handoff `kuhp-sft-colab-handoff-132d6a58.zip` lulus pemeriksaan SHA-256 untuk seluruh file yang terdaftar; run tercatat selesai pada 372/372 optimizer step selama 2 epoch dengan adapter best step 372. Adapter lokal berada pada `checkpoints/kuhp-sft-v3-reviewed-colab-132d6a58/best_adapter/`. Notebook dan bundle training tidak tersedia lokal, tetapi tidak diperlukan untuk memuat adapter pada benchmark inferensi.

Pada exact-lookup 148 kasus, base→adapter berubah dari 144/148 (97,30%) ke 146/148 (98,65%) status benar; precision/recall sitasi naik dari 83,33%/94,59% ke 89,81%/95,27%; token F1 naik dari 0,5882 ke 0,7994; validation failure turun dari 2 ke 1. Pada behavior v2 30 kasus, status benar naik dari 29/30 ke 30/30 dan `needs_facts` dari 9/10 ke 10/10, sedangkan `out_of_scope` tetap 20/20. Citation recall behavior turun dari 100% ke 90% meski precision naik. Benchmark utama adalah regresi lama; suite behavior kecil dan belum direview ahli. Selain itu, training v3 memakai RAG dan system prompt berbeda dari runtime lokal saat evaluasi. Karena itu hasil ini menunjukkan adapter kompatibel dan membaik pada beberapa metrik otomatis dalam stack lokal, tetapi belum menjadi bukti akurasi hukum atau peningkatan independen.

Rincian setup, hash, perbandingan lengkap, pasangan ID, dan caveat tersedia di [laporan A/B handoff v3](../results/evaluation/colab_v3_132d6a58_ab_report.md). Evaluasi tidak mengubah benchmark/dataset dan tidak menjalankan training ulang.

## Kesimpulan sementara lintas tiga fine-tune

Pada benchmark exact-lookup 148 kasus yang sama, v1 (`52bedf0b`) mendapat 146/148 status benar, v2 (`776c2996`) 148/148, dan v3 (`132d6a58`) 146/148; baseline berpasangan 144/148. V2 terbaik jika tujuan dibatasi pada status lookup dan exact text match, tetapi citation recall-nya 86,49% dan behavior holdout-nya turun menjadi 28/30. V1 juga turun pada broad v1 (126/137→124/137), khususnya `needs_facts` dan `out_of_scope`. V3 paling seimbang pada bukti yang tersedia: precision/recall citation exact-lookup tertinggi (89,81%/95,27%) dan 30/30 pada behavior v2 dibanding base 29/30, meski exact text match-nya lebih rendah.

Kesimpulan itu bersifat sementara dan bukan pengukuran kebenaran hukum. Suite tambahan V1 broad v1 (137 kasus) berbeda dari behavior v2 (30 kasus) untuk V2/V3; perbandingan antarsuite tidak langsung. Pada V3, citation recall turun 100%→90% pada 10 kasus `needs_facts`. Heldout utama telah dibuka pada eksperimen terdahulu, tidak ada groundedness manual/review ahli, dan prompt/RAG training V3 berbeda dari runtime lokal. Lihat [laporan perbandingan tiga fine-tune](../results/evaluation/three_finetune_comparison.md), [grafik](../results/evaluation/three_finetunes_vs_baseline.png), dan [data grafik](../results/evaluation/three_finetunes_vs_baseline.csv).
