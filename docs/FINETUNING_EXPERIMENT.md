# Eksperimen fine-tuning Qwen3-4B

**Tanggal mulai:** 18 Desember 2026. **Riwayat V1/V2:** v1 Colab attempt-003 dan v2 Colab behavior run `776c2996` selesai, handoff v2 telah diimpor, dan A/B kedua benchmark v2 sudah tercatat. Run v2 selesai 292/292 step; heldout exact-lookup base 144/148, adapter 148/148; behavior holdout base 29/30, adapter 28/30. Hasil tetap campuran karena citation recall heldout turun dan behavior holdout turun satu kasus. Metrik otomatis bukan review kebenaran hukum. Catatan primer run v2 ada di `audit/sft_training_runs/kuhp-sft-colab-776c2996/` dan [laporan A/B](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md).

**Riwayat persiapan 18 Desember 2026:** evaluasi v1 mengungkap regresi kategori `needs_facts` dan `out_of_scope`. Dataset behavior final v2, benchmark tambahan, validator, dan paket Colab baru lalu disiapkan. Eksperimen v2 kini telah selesai dan dievaluasi terpisah; hasil attempt-003 tetap tidak digabungkan dengan run v2.

## Finalisasi V3 — 20 Desember 2026

**Keputusan pemilik:** V3 adalah model final eksperimen tugas besar. Iterasi fine-tuning dihentikan sementara; tidak ada V4 atau training ulang tanpa instruksi baru. Pemilihan ini bukan kelulusan demo atau jaminan kebenaran hukum.

| Bukti training aktual | Nilai |
| --- | --- |
| Run | `132d6a58-18aa-45fe-82ba-0e05b72d366d` |
| Backbone revision | `1cfa9a7208912126459214e8b04321603b3df60c` |
| Data aktual | 1.488 train, 177 validation; 18 train dikeluarkan karena budget; 185 test_candidate hanya diagnostik |
| Metode | QLoRA NF4 FP16, LoRA r=8, alpha=16, dropout 0,05, q_proj/v_proj, assistant-only loss |
| Konfigurasi | Tesla T4, 2 epoch, 372/372 optimizer step, max_length 3.072, learning rate 1e-4, batch 1, gradient accumulation 8 |
| Train loss / validation loss terbaik | 0,544077 / 0,475503 (step 372) |
| Durasi training | 15.469,59 detik (sekitar 4 jam 18 menit) |

Sumber: handoff lokal `colab/kuhp-sft-colab-handoff-132d6a58/` (HANDOFF.json, audit/run_config.json, data/sft/final/v3/manifest.json, validation.json, train/valid JSONL). Pemeriksaan read-only 20 Desember: 16/16 file inventaris cocok ukuran/SHA-256, jumlah baris train/valid cocok manifest, hash ketiga benchmark beku dan chunks RAG v2 sesuai catatan. Adapter terpilih: `best_adapter/` di handoff tersebut; SHA-256 bobot `9a1d8c2aee87a7f221823bf02007cbf2dcb6dbb085dd5a6321b10511f2121f09`. Tidak menyalin bobot/dataset.

**Evaluasi pasca-SFT:** grafik Colab yang diperlihatkan pemilik mendukung pemilihan V3 (status accuracy sekitar 98,0% exact lookup, 100% behavior, 98,5% broad; validation failure sekitar 0,7%, 0%, 0%). Angka ini mula-mula dibaca dari grafik; kini telah diverifikasi dari hasil per kasus yang diarsipkan lokal (lihat pemeriksaan berikut). V1/V2 adalah run historis dengan konfigurasi yang belum sepenuhnya dapat disamakan. Tiga benchmark beku merupakan evaluasi regresi, bukan test baru yang independen; citation recall, status accuracy dan validation failure tidak membuktikan kebenaran hukum. Review manusia/ahli hukum belum dilakukan. Data SFT menggunakan chunks koreksi terpisah; RAG runtime tetap snapshot v2 tanpa promosi sumber/indeks.

### Ringkasan CSV evaluasi Colab (20 Desember 2026)

Folder Drive `MyDrive/kuhp_eval_v3/20261219-173328/` ditemukan. Isi `comparison.csv` (557 byte) dibaca melalui konektor Drive dan cocok dengan grafik lokal `colab/khup_eval_v3.png` setelah pembulatan satu desimal. Tabel berikut menggunakan base dan V3 dari run saat ini; V1/V2 tetap historis.

| Benchmark | Status accuracy base → V3 | Citation recall base → V3 | Validation failure base → V3 |
| --- | ---: | ---: | ---: |
| Exact lookup (148) | 96,62% → 97,97% | 93,92% → 94,59% | 2,03% → 0,68% |
| Behavior (30) | 93,33% → 100,00% | 90,00% → 80,00% | 3,33% → 0,00% |
| Broad (137) | 92,70% → 98,54% | 91,47% → 91,47% | 4,55% → 0,00% |

Status accuracy naik pada ketiga benchmark relatif terhadap base saat ini; citation recall behavior turun 10 poin persentase, sedangkan broad tidak berubah. Ini mendukung pemilihan V3 untuk regresi, bukan klaim peningkatan semua metrik atau validitas hukum. File asli kini telah tersedia di [arsip evaluasi lokal](../results/evaluation/colab_v3_132d6a58/).

### Verifikasi arsip dan analisis kesalahan otomatis

**PASS — 20 Desember 2026 (read-only):** 20/20 file arsip cocok SHA-256 terhadap ZIP yang diunduh pemilik; 45/45 isi bundle evaluasi cocok manifest, 6/6 berkas adapter dalam bundle identik dengan best_adapter handoff run 132d6a58. Ketiga run mencatat revision backbone, hash benchmark/RAG yang cocok file lokal, case IDs lengkap (bukan subset diagnostik), top-k 5, 512 max new tokens, greedy decoding, dan path adapter yang sama. Run metadata tidak merekam hash bobot adapter yang benar-benar dimuat; integritas bundle dan prosedur notebook mendukung identitas adapter, bukan attestation runtime independen.

630 baris (315 pertanyaan × 2 mode) memiliki pasangan ID lengkap/unik serta question, category, expected status dan gold evidence identik dengan benchmark. Retrieval evidence IDs sama untuk semua 315 pasangan. Routing dan gold counts diperiksa dari data; semua metrik keseluruhan/per kategori dihitung kembali dengan fungsi scoring murni dari bundle evaluator tanpa menjalankan model. 3/3 file metrics cocok dengan hasil hitung ulang dan run metadata; 10/10 baris comparison.csv cocok, termasuk empat run historis dengan tujuh key kompatibilitas yang diperiksa dalam notebook. Ini tidak menghapus perbedaan runtime historis.

| Benchmark | Status benar base → V3 | Validation failure base → V3 | Citation precision base → V3 | Median latensi base → V3 |
| --- | ---: | ---: | ---: | ---: |
| Exact lookup | 143/148 → 145/148 | 3/148 → 1/148 | 83,23% → 89,74% | 14,636 → 12,904 s |
| Behavior | 28/30 → 30/30 | 1/30 → 0/30 | 52,94% → 61,54% | 10,424 → 9,501 s |
| Broad | 127/137 → 135/137 | 6/132 → 0/132 | 66,29% → 76,62% | 16,297 → 12,574 s |

Validation failure dihitung per percobaan generasi, bukan selalu per kasus; broad memiliki 132 percobaan mode base dan V3. Agregat deskriptif (bukan tes independen baru): 298/315 menjadi 310/315 status benar; 14 kasus membaik, dua regresi, lima masih salah. Error analysis otomatis:

- Exact lookup: 0002 dan 0049 membaik; 0017 dan 0020 masih salah abstain; 0100 masih validation_failed.
- Behavior: needs_facts 003 dan 006 membaik; seluruh status benar, tetapi citation recall turun 10 poin. Status benar tidak cukup untuk menyatakan seluruh jawaban benar.
- Broad: 10 kasus membaik; dua regresi `manual-plain-006` dan `manual-plain-008` (supported menjadi needs_facts). Verifikasi semantik manual masih diperlukan.

Seluruh mode mencatat manual_groundedness_reviewed=0. Tidak ada review ahli hukum atau uji website V3. Latensi di atas adalah pengukuran Colab pada benchmark, bukan janji latensi website lokal.

**Pekerjaan penutupan (tanpa fine-tuning baru):**

1. **Selesai:** arsipkan hasil Colab dan verifikasi integritas, provenance tercatat, metrik serta error analysis otomatis. Review semantik/legal tetap terbuka.
2. **Integrasi kode selesai; demo end-to-end masih pending.** UI memilih mode finetuned saat tersedia. Frontend lolos typecheck, lint, dan build; backend melaporkan adapter V3 termuat. Pemeriksaan HTTP loopback dari sesi kerja timeout meskipun Uvicorn melaporkan startup berhasil, jadi bukti browser/API untuk mode base dan finetuned belum tercatat. Lihat [audit integrasi website](AUDIT.md#integrasi-adapter-v3-ke-website-20-desember-2026).
3. Lengkapi peninjauan sampel jawaban/sitasi, keterbatasan, laporan tugas besar dan kontribusi anggota.

V1/V2, benchmark, dataset, snapshot RAG dan bukti audit historis dipertahankan.

## Eksperimen V4 multi-task/multi-turn — 20 Desember 2026

**Status:** training Colab A100 selesai (`completed`, run `b4daf81b`), handoff diverifikasi 15/15 file SHA-256, adapter diekstrak ke `checkpoints/kuhp-sft-v4-multitask-colab-b4daf81b/`, dan evaluasi live `chat-v9` lokal telah dijalankan. Evaluasi regresi 3 benchmark beku (148, 30, 137) terhadap V4 serta review ahli hukum independen masih pending.

**Alasan membuka iterasi V4 (D-23):** audit browser langsung terhadap V3 pada website lokal mengungkap celah yang berasal dari kombinasi bug RRF zero-score serta kesenjangan distribusi data V3 (V3 hanya melatih Stage 2 single-turn dengan prompt beku lama, belum melatih Stage 1 router/query rewrite, multi-turn follow-up, penolakan near-miss saat pasal pokok tidak tersedia, maupun gaya jawaban semi-formal yang tuntas).

| Bukti training & persiapan V4 | Nilai terverifikasi |
| --- | --- |
| Run & handoff | `b4daf81b-c1a5-4a7f-bd5a-1152b7f65f15` (`colab/kuhp-sft-v4-colab-handoff-b4daf81b/`, 15/15 file cocok `HANDOFF.json`, `COLAB_BUNDLE.json` cocok manifest lokal) |
| Backbone & adapter weights | `Qwen/Qwen3-4B` rev `1cfa9a7208912126459214e8b04321603b3df60c`; SHA-256 `adapter_model.safetensors`: `52cba20341294fef9193bb2483e9c81460d9de1687af58cda33731633d13b1b0` |
| Data aktual | **2.284 train** (`1.843 legal_answer` + `441 router`) + **301 validation** (`228 legal_answer` + `73 router`); **403** baris multi-turn; **0** over-budget (maks 3.071 ≤ 3.072 token); **0** overlap 3 benchmark beku; **0** kebocoran pasal antar-split |
| Metode & hardware | QLoRA NF4 native BF16 di `NVIDIA A100-SXM4-40GB` (`CC=[8, 0]`); LoRA Opsi A (`r=8`, `alpha=16`, `dropout=0,05`, `q_proj/v_proj`); `final_assistant_completion_only` (`completion_only_loss=True`, `enable_thinking=False`) |
| Jadwal & durasi | 2 epoch, 572/572 optimizer step, batch 1, gradient accumulation 8, LR `1e-4`, durasi `3.114,91` detik (~51 menit 55 detik) |
| Validation loss & token acc | Epoch 1 (step 286): `eval_loss = 0,425483` (`89,76%`) → Epoch 2 (step 572, terbaik): **`eval_loss = 0,400022`** (**`90,16%`**); `train_loss = 0,521107` |
| Evaluasi live `chat-v9` lokal | [chat_v9_live_v4_b4daf81b.json](../results/evaluation/chat_v9_live_v4_b4daf81b.json): **0/12 `validation_failed`**, **9/12 turn** lulus ketat (Pasal 492 juga benar secara semantik menulis `"empat tahun"` alih-alih digit `"4 tahun"` → 10/12 benar secara substantif); trace tambahan membuktikan `"pencurian handphone"` → **Pasal 476** (bahkan saat Pasal 477 rank #1), follow-up `"pencurian nilainya kecil"` → **Pasal 478**, dan `"nasi goreng dibuang presiden"` → aman `out_of_scope` tanpa halusinasi. Dua cerita sehari-hari bernoise (`meja kafe`, `pinjam motor` tanpa kata `"penggelapan"`) masih abstain `out_of_scope` karena Stage 1 Router menyalin kata literal sehingga retrieval melewatkan Pasal 476/486. |
| Review & batas klaim | Pemilik meninjau 22 sampel sebelum training; `legal_expert_review_performed: false`; evaluasi 3 benchmark beku untuk V4 masih pending. |

## Eksperimen V5 Final (`chat-v10`, LoRA Opsi B) — 20 Desember 2026

**Status:** training Colab A100 selesai (`completed`, run `883c24aa`), handoff diverifikasi **15/15 file SHA-256**, adapter validation-best (`best_adapter_step_400`) diimpor ke `checkpoints/kuhp-sft-v5-conversational-colab-883c24aa/`, evaluasi live 20 turn `chat-v10` selesai di RTX 5060 lokal, dan terpasang pada server web lokal port `8000`. Evaluasi 3 benchmark beku V5 serta review ahli hukum independen masih pending.

**Alasan membuka V5 Final (D-24):** inspeksi percakapan nyata V4 menunjukkan akurasi & keamanan yang baik (0 `validation_failed`, Pasal 476/477/478 benar), tetapi (1) gaya bahasa masih kaku akibat 68% data V4 mewarisi template definisi V3, (2) router masih menyalin kata literal pada cerita awam, dan (3) audit lanjutan menemukan celah *lexical-trap mismatch* (misal `"saya telah meminjam motor terus hilang, apa hukumnya"` memicu pasal *pengusaha pailit* lalu memaksa `needs_facts`) serta penolakan `out_of_scope` yang belum memproses/mengakui maksud pengguna lebih dulu.

| Bukti training & evaluasi V5 | Nilai terverifikasi |
| --- | --- |
| Run & handoff | `883c24aa-5602-46d2-a5ca-c517eebb1994` (`colab/kuhp-sft-v5-colab-handoff-883c24aa/`, **15/15 file** cocok `HANDOFF.json`, `COLAB_BUNDLE.json` cocok manifest lokal `32338011...`, SHA-256 ZIP `957075d0...`) |
| Backbone & adapter weights | `Qwen/Qwen3-4B` rev `1cfa9a7208912126459214e8b04321603b3df60c`; `best_adapter_step_400` (`66,13 MB`, SHA-256 `adapter_model.safetensors`: `2a7f2fdc7c0ee0da6be1f647b19c1cf51129414fa6129ed1f9b5eb5f67d26ae0`) |
| Data aktual | `data/sft/candidate/v5/` — **3.196 train** + **477 validation** (**3.673 total**); `2.914 legal_answer` + `759 router`; **1.106 baris multi-turn (30,1%)**; **0** over-budget (maks 3.070 ≤ 3.072 token); **0** overlap 3 benchmark beku; **0** kebocoran pasal/pertanyaan lintas split |
| Metode & hardware | QLoRA NF4 native BF16 di `NVIDIA A100-SXM4-40GB` (`CC=[8, 0]`); **LoRA Opsi B** (`r=16`, `alpha=32`, `dropout=0,05`, `q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj`); `final_assistant_completion_only` (`completion_only_loss=True`, `enable_thinking=False`) |
| Jadwal, loss & akurasi token | 2 epoch, **800/800** optimizer step, `train_runtime = 6.335,88s` (~1 jam 45 menit), `train_loss = 0,320186`; **Epoch 1 (step 400, terbaik):** **`eval_loss = 0,393753`** (`eval_mean_token_accuracy = 90,04%`); Epoch 2 (step 800): `eval_loss = 0,398979` (`90,41%`); `failure: null` |
| Evaluasi live 20 turn `chat-v10` lokal | [chat_v10_live_v5_883c24aa.json](../results/evaluation/chat_v10_live_v5_883c24aa.json) (`385,29s` total di RTX 5060 GPU, E5 CPU): **0/20 `validation_failed`**; suite standar 12 turn naik dari V4 `9/12` → **V5 `10/12` strict (`11/12` substantif**, termasuk `mencuri HP di meja kafe → Pasal 476`, `pencurian vs penggelapan → Pasal 476 & 486`, follow-up `pencurian nilai kecil → Pasal 478`, multi-turn `Pasal 486`, OOS resep/KUHAP empatik). Pada 8 turn stress: `cicilan leasing` → OOS perdata natural (nol mismatch pailit), `curi HP` → `Pasal 476`, `maling sajadah` → `Pasal 477(1)`, `beda 476 & 477` → `Pasal 476 + 477(1)+(2)`, `nasi goreng presiden` → OOS empatik tanpa halusinasi, `Halo + curi HP kafe` → `Pasal 476`. Batas tersisa: `"meminjam motor terus hilang"` sudah bebas mismatch pailit tetapi masih merujuk `Pasal 476` alih-alih `Pasal 486`; `"meminjam motor lalu dijual"` tanpa kata `"penggelapan"` masih ditahan sebagai OOS deskriptif di Router. |
| Review & batas klaim | `legal_expert_review_performed: false`; evaluasi 3 benchmark beku V5 masih pending. |

## Eksperimen V6 (pertanyaan awam, `chat-v11`) — 24–27 Desember 2026

**Status (27 Desember 2026):** training Colab selesai (`completed`, run `34977143-1d4b-447b-9c27-2a5c49ce195b`, 744 step, `best_adapter` step 700, `best_validation_loss = 0,414609`), handoff ZIP (`SHA-256 e251cd96...`) terverifikasi **32/32 file** (ukuran, SHA-256, revision `Qwen3-4B`, hash RAG v2, dan SHA-256 system prompt `chat-v11` identik), metadata audit diarsipkan ke `audit/sft_training_runs/kuhp-sft-v6-colab-34977143/`, dan adapter terintegrasi ke website lokal melalui `scripts/start_v6_web.py`. Evaluasi kuantitatif `lay_dev_v1`/`lay_final_v1`, pemilihan di antara 3 eval adapter (`step_400`/`step_700`/`step_744`), dan review ahli hukum independen masih pending. Alasan dan aturan ada di [D-26](DECISIONS.md) dan [D-27 s.d. D-29](DECISIONS.md).

| Bagian | Nilai |
| --- | --- |
| Run & handoff | `34977143-1d4b-447b-9c27-2a5c49ce195b`; selesai 744 step, 3 eval adapter tersimpan (`step_700` `eval_loss=0,414609`, `step_744` `0,415241`, `step_400` `0,422455`). Handoff `colab/kuhp-sft-v6-colab-handoff-34977143/` (diabaikan Git) lulus 32/32 file; metadata audit tersimpan di `audit/sft_training_runs/kuhp-sft-v6-colab-34977143/`. |
| Data | `data/sft/candidate/v6/`: **2.975 train** (2.174 `legal_answer` + 801 `router`) + **410 validation** (305 + 105). 3.085 baris berasal dari V5 yang dibersihkan dan 300 baris (150 jawaban + 150 router) dari tabel tim. |
| Tabel tim | `data/sft/source/v6/lay_qa_team_v1.jsonl`, diimpor dari `Pertanyaan_KUHP_200.xlsx` (SHA-256 `987d3318…`, tercatat di `lay_qa_team_v1_manifest.json`). Menurut file itu, isinya ditulis AI dan belum ditinjau ahli hukum. Dibuang: 25 baris yang maknanya terlalu mirip soal tes awam, 5 baris lain yang kasusnya sama dengan giliran tes (`lay_test_overlap_review.json`), 3 baris yang klaim penentunya tidak ada di teks pasal (no. 59, 94, 142), dan 17 baris `needs_facts` yang pernyataannya hanya "tergantung/belum bisa dipastikan" tanpa aturan. 150 sisanya lolos validator aplikasi; 27 pasangan baris–giliran tes yang memakai titik penentu yang sama (cerita berbeda) dicatat di `build_report.json` agar hasil tes itu dapat dibaca terpisah. |
| Pembersihan V5 | 6 baris dibuang karena mirip soal tes awam atau soal benchmark lama; 643 ringkasan kehilangan kalimat template; 802 alasan template (dipakai untuk ≥ 3 pasal) dikosongkan; 132 penolakan identik dan 449 permintaan kutipan (semua bentuk kalimat; sisa 100 train/15 validation) dibuang; 429 kueri router buatan generator diganti pertanyaannya tanpa pembuka "Kalau bahas hal lain," (permintaan kutipan menjadi "kutipan Pasal N"); 1.819 konteks ditambah hasil `search_many` sampai 5 chunk (7 dibatasi panjang token; 72 baris yang menyebut bagian pasal tidak tersedia tidak diberi chunk dari pasal itu); 1 baris ditolak validator aplikasi. |
| Pemeriksaan | `scripts/validate_sft_v6.py`: 100% baris lolos validator aplikasi; 0 soal benchmark lama, termasuk yang mirip kata (≥ 0,6); 0 pasal benchmark lama kecuali 476, 478, 487, 494, 79, dan 262 yang diizinkan D-26; 0 pasal di train dan validation sekaligus; 0 soal yang mirip tes awam; 0 filler V5 tersisa; token maksimum 3.583 dari 3.584. |
| Konfigurasi | Qwen3-4B dari base model, QLoRA NF4, LoRA r=16/alpha=32/dropout 0,05 pada 7 modul, LR 1e-4, batch 1 × akumulasi 8, maksimal 2 epoch (744 step aktual), max length 3.584, loss hanya pada jawaban akhir. Checkpoint tiap 50 step, validation tiap 100 step, berhenti setelah 3 validation tanpa perbaikan, dan 3 adapter terbaik disimpan. |
| Paket | `colab/kuhp_colab_v6_bundle.zip` (48 file), `colab/colab_finetune_qwen3_4b_v6.ipynb`, dan [panduan](../colab/V6_RUN_GUIDE.md). Simulasi lokal dengan `rank_bm25` dan `sentence_transformers` diblokir: `prepare_sft_v6_colab.py` dan `train.py --preflight-only` berstatus PASS. |
| Uji live lokal (`chat-v11`, 27 Des 2026) | [chat_v11_live_v6_34977143.json](../results/evaluation/chat_v11_live_v6_34977143.json) (`lay_index=True`, `reranker=False`, puncak VRAM `2,74 GB`): pencurian HP → Pasal 476 alami (bebas phrasing janggal V5), pinjam motor lalu dijual → Pasal 486, pencurian ringan Rp300 ribu → Pasal 478, perbandingan Pasal 476 & 477, sapaan/identitas/`nasgor_oos` lulus. Batas terbuka: follow-up sangat pendek `"5 tahun ya?"` terkena `validation_failed` (tanpa bobot reranker), `"pinjam motor terus hilang"` dijawab `supported` Pasal 486/487 alih-alih `needs_facts`, dan redaksi OOS cicilan leasing masih agak canggung. |
| Kurva training & metrik visual | Dihasilkan deterministik oleh [plot_training_curves.py](../scripts/plot_training_curves.py): [v6_34977143_training_curve.png](../results/evaluation/training_curves/v6_34977143_training_curve.png) (3 panel: train/val loss, token accuracy, grad norm & LR pada NVIDIA L4 selama `6j 31m 34d`), [v3_to_v6_loss_comparison.png](../results/evaluation/training_curves/v3_to_v6_loss_comparison.png), dan [v3_to_v6_metrics_summary.json](../results/evaluation/training_curves/v3_to_v6_metrics_summary.json). |
| Pemilihan & penerimaan | Satu dari 3 adapter rencananya dipilih dengan `lay_dev_v1`, lalu base/V3/V4/V5/V6 dibandingkan pada `lay_final_v1` (masih pending; saat ini demo memakai `best_adapter` step 700 dengan `eval_loss` terendah). |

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
