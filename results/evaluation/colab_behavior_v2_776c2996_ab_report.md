# Hasil A/B fine-tuning behavior v2 — handoff 776c2996

**Tanggal evaluasi:** 18 Desember 2026. **Status:** handoff diverifikasi dan diimpor; training selesai; dua benchmark dievaluasi base-versus-adapter dengan konfigurasi berpasangan. **Review manusia/ahli hukum:** belum dilakukan.

## Ringkasan

Run Colab v2 selesai pada 292/292 optimizer step dan menghasilkan adapter validation-terbaik di step 292. Pada heldout exact-lookup utama, adapter lebih baik pada metrik status dan validasi: 148/148 status cocok dengan label benchmark dan tidak ada validation failure, dibanding base 144/148 dan dua failure. Retrieval gold sama-sama 100% pada kedua mode. Namun citation recall adapter turun 8,10 poin persentase.

Pada benchmark behavior tambahan yang baru (30 kasus), base benar 29/30 dan adapter 28/30. Kategori `needs_facts` sama-sama 9/10; `out_of_scope` berubah dari 20/20 menjadi 19/20. Adapter menghasilkan satu jawaban luar-cakupan yang menyertakan evidence tidak relevan dan ditolak validator. Hasil ini **tidak menunjukkan peningkatan menyeluruh**. Kedua suite kecil/terbatas, dinilai otomatis, dan tidak mengukur kebenaran hukum secara manual.

## Identitas training dan handoff

| Item | Nilai |
| --- | --- |
| Handoff | `kuhp-sft-colab-handoff-776c2996.zip`; SHA-256 `c0fae07cfcc4998f8242fc9b483358c5d7d7de73f24695c4256c8372a91643a7` |
| Run ID / status | `776c2996-f250-4229-8543-0b542ceebb82`; `completed`, `run_kind=full`, `failure=null` |
| Backbone | Qwen3-4B, revision `1cfa9a7208912126459214e8b04321603b3df60c` |
| Dataset | `kuhp_sft_final_v2_behavior` (`final-v2`), train 1.165, validation 161; manifest SHA-256 `a3c0031dcd0606145935e66fee52e22a8de888aa39e5dedf05d7bcb760f3af55` |
| Training | 2 epoch; 292 optimizer step; batch 1; gradient accumulation 8; QLoRA NF4; LoRA r=8, alpha=16, dropout 0.05, target `q_proj`/`v_proj`; max length 1.024 |
| Hardware/dtype | Tesla T4, compute capability 7.5; load/compute FP16; output head FP32 setelah k-bit preparation |
| Hasil trainer | best adapter step 292; best validation loss `0.03148806467652321`; `train_loss=0.13037334838387724`; waktu trainer 5.288 detik (88,1 menit; run tercatat 5.307 detik/88,5 menit) |
| Adapter lokal | `checkpoints/kuhp-sft-final-v2-behavior-colab-776c2996/best_adapter/` |

`IMPORT_RECEIPT.json` menyatakan `imported_and_verified`. Semua hash berkas handoff, data, dan source bundle cocok. Revision model yang dipatok juga cocok, tetapi SHA-256 manifest snapshot Colab `1a8579eb5625188611857bf5f457dcbce38f40b73493ea5b6d92f28a9a88a057` berbeda dari manifest cache lokal `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`. Karena itu impor memakai opsi eksplisit mismatch pada revision yang dipatok; receipt mencatat ketidakcocokan. Verifikasi lokal mencakup ukuran 13 entri manifest, SHA-256 empat file LFS lokal (termasuk tiga shard model; total 8.056.404.654 byte), config/tokenizer/index, serta cakupan shard. Hasil ini **tidak mengklaim seluruh manifest snapshot identik**.

## Protokol A/B

Setiap mode menggunakan backbone revision, RAG chunks (`701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`), prompt runtime, retrieval top-5, `max_new_tokens=512`, dan greedy decoding (`do_sample=false`) yang sama. Heldout utama berisi 148 kasus; behavior v2 berisi 30 kasus (10 `needs_facts`, 20 `out_of_scope`). Kedua run bukan diagnostic subset. Output mencakup raw model output untuk pemeriksaan.

## Benchmark utama: exact-lookup heldout (148 kasus)

| Metrik | Base | Adapter | Delta |
| --- | ---: | ---: | ---: |
| Status cocok dengan label | 144/148 (97,30%) | 148/148 (100%) | +4 kasus / +2,70 pp |
| Validation failure | 2 (1,35%) | 0 (0%) | −2 |
| Retrieval gold hit / recall / MRR @5 | 100% / 100% / 100% | 100% / 100% / 100% | tetap |
| Citation precision / recall | 83,33% / 94,59% | 83,12% / 86,49% | −0,21 / −8,10 pp |
| Exact answer-text match | 0% | 92,57% | +92,57 pp |
| Answer-text token F1 | 58,82% | 96,69% | +37,87 pp |
| Median / p90 latency | 7,422 / 9,715 dtk | 8,002 / 12,259 dtk | +0,580 / +2,544 dtk |

Empat perubahan status yang teramati semuanya menjadi benar pada adapter: `sft-holdout-0017` dan `sft-holdout-0020` berubah dari `out_of_scope` ke `supported`; `sft-holdout-0049` lolos dari error `Invented article number`; `sft-holdout-0100` lolos dari error `Invented or unverified evidence ID`. Adapter tetap mempunyai citation recall lebih rendah, jadi kenaikan status dan skor teks tidak cukup untuk menyimpulkan semua rujukan lebih baik atau jawaban hukum benar. Exact match dan token F1 adalah ukuran teks otomatis.

## Benchmark behavior v2 (30 kasus)

| Kategori/metrik | Base | Adapter | Delta |
| --- | ---: | ---: | ---: |
| Semua kasus: status cocok | 29/30 (96,67%) | 28/30 (93,33%) | −1 kasus / −3,34 pp |
| `needs_facts`: status cocok | 9/10 (90%) | 9/10 (90%) | tetap |
| `out_of_scope`: status cocok | 20/20 (100%) | 19/20 (95%) | −1 kasus |
| Validation failure | 0 | 1/30 (3,33%) | +1 |
| `needs_facts`: citation precision / recall | 55,56% / 100% | 50% / 80% | −5,56 / −20 pp |
| `needs_facts`: retrieval gold hit / recall; MRR @5 | 100% / 100%; 75,83% | 100% / 100%; 75,83% | tetap |
| Median / p90 latency | 4,946 / 11,254 dtk | 4,973 / 12,734 dtk | +0,027 / +1,480 dtk |

Kasus yang berbeda: `behavior-v2-needs-006` salah di kedua mode (`supported`, target `needs_facts`); `behavior-v2-oos-008` benar pada base tetapi adapter gagal validasi dengan `ValueError: Out-of-scope answer must not cite irrelevant evidence`. Raw output adapter menyebut status `out_of_scope` tetapi berisi evidence ID hukum yang tak relevan; aplikasi menolak respons itu. Raw output lengkap tersimpan pada baris terkait di JSONL. Citation metrics hanya dihitung pada 10 kasus `needs_facts`; 20 kasus `out_of_scope` memang tidak mempunyai target sitasi.

## Batas interpretasi dan tindak lanjut

- Hasil utama membaik pada 148 pertanyaan exact-lookup yang dekat dengan bentuk data SFT, tetapi hasil behavior tambahan turun satu kasus. Dataset behavior v2 **belum membuktikan perbaikan perilaku umum**; khusus `needs_facts`, status tetap 9/10 dan citation recall lebih rendah.
- Benchmark behavior hanya 30 contoh dan kategori `needs_facts` hanya 10. Contoh sintetis mendapat review `owner_delegated_ai`; tidak ada validasi manusia atau ahli hukum.
- `manual_groundedness_reviewed=0` pada kedua benchmark. Citation precision/recall dan status otomatis tidak menilai apakah penalaran, tafsir, atau kutipan benar secara hukum.
- Runtime Colab mencatat `torch 2.14.1+cu130`, sementara `requirements.lock` lokal mematok `torch 2.9.0+cu129`. Run membuktikan keberhasilan pada environment Colab yang tercatat, bukan reproduksi penuh lock lokal.
- Langkah lanjutan yang disarankan: minta reviewer manusia/ahli menilai sampel jawaban dan sitasi; tinjau raw output pada empat kasus heldout yang berubah dan dua kasus behavior yang salah; uji adapter lewat UI sebelum mempertimbangkan demo. Jangan ubah heldout yang sama untuk tuning; eksperimen baru membutuhkan versi evaluasi independen.

## Artefak dan checksum

| Artefak | SHA-256 |
| --- | --- |
| `audit/sft_training_runs/kuhp-sft-colab-776c2996/run_config.json` | `61f7c4ce6e97a2fd5af7f2616bdb6c7c6a69289c9c33ddf64ff8a6f56bebdd5f` |
| `audit/sft_training_runs/kuhp-sft-colab-776c2996/training_log.json` | `a539a1d2a3c061210d9fb5cc7f965128047bba19b1e480aee4ef59de759bf61e` |
| `audit/sft_training_runs/kuhp-sft-colab-776c2996/IMPORT_RECEIPT.json` | `8c0a2d9ebc8ca2ad3289bbb7fb9473f4e99c2948b150ab23b6659c2c91307a8a` |
| Heldout raw: `benchmark_v2_sft_holdout.jsonl` | `f1fd44dfb90e5b26e66edabd06fe604be125d2cd8b44fc76a360d73986818fdc` |
| Heldout metrics: `benchmark_v2_sft_holdout_metrics.json` | `670fc2626b6cdc515ad689c85a6a932e1e333fe3e5d28dc91f8769fb131bf3b6` |
| Heldout run: `benchmark_v2_sft_holdout_run.json` | `37c1e7900155495c978178baaccdde98a553a822527b2561e23f0302f1fd7ab9` |
| Behavior raw: `benchmark_v2_behavior_holdout.jsonl` | `ac5009a513d96078f15ffefde9aaebc737f52b1b87dd8f0b7b0193964cc3c761` |
| Behavior metrics: `benchmark_v2_behavior_holdout_metrics.json` | `25dffec6cf1f10977589e072e1477a672e464fc9823d2e3c0f12530b788feb17` |
| Behavior run: `benchmark_v2_behavior_holdout_run.json` | `3000a6d0f61862189bfa52ea84467d159353512141512656659fed73dcf66e90` |

Grafik loss ada di [`audit/sft_training_runs/kuhp-sft-colab-776c2996/training_loss.png`](../../audit/sft_training_runs/kuhp-sft-colab-776c2996/training_loss.png). Grafik A/B tersimpan di `results/evaluation/colab_behavior_v2_776c2996/plots/heldout/` dan `plots/behavior/`. Hasil per kasus, konfigurasi evaluator, dan metrik lengkap tersedia di `results/evaluation/colab_behavior_v2_776c2996/`.
