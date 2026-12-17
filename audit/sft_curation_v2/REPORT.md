# Laporan kurasi dan kesiapan Dataset Q&A SFT — v2

- **Tanggal:** 17 Desember 2026
- **Status data:** PASS; dataset final siap memasuki fase training. Fine-tuning belum dijalankan.
- **Review:** owner-delegated AI sesuai otorisasi pemilik; tidak ada review manusia atau ahli hukum yang diklaim.

## Tujuan

Membuat data SFT yang terikat ke versi Dataset RAG KUHP aktif, dapat ditelusuri ke Q&A sumber dan evidence chunk, tidak bercampur dengan benchmark evaluasi, dan muat pada konfigurasi tokenizer/trainer yang dipatok.

## Sumber dan versi korpus

- Q&A sumber: 2.012 baris, SHA-256 b283de67bbe16e6d1f5a1e4de6aefadc92fbc245620b7bfa3726644aa5fafe23. Lima koreksi sumber terdahulu pada baris 1682–1685 dan 1954 tetap tercatat dalam manifest impor.
- Hash snapshot saat impor sumber: 472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a.
- Hash chunk RAG aktif: 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe; tanggal snapshot 2026-12-15.
- Snapshot berubah setelah koreksi overlay visual Pasal 474. Source manifest historis dipertahankan; builder v2 tidak mengubah sejarah, tetapi memeriksa setiap target dan evidence terpilih terhadap snapshot aktif.
- Perbandingan seluruh target terpilih: 1.477/1.477 teks jawaban Q&A cocok pada pasal snapshot saat ini; evidence ID/context cocok dengan chunk verified_source/in-force.
- Revision tokenizer: 1cfa9a7208912126459214e8b04321603b3df60c. Batas chat sequence: 1024 token; maksimum kandidat 1024.

## Hasil seleksi

| Tahap | Jumlah |
| --- | ---: |
| Q&A sumber | 2.012 |
| Eligible dan terpilih | 1.477 |
| Train | 1.181 |
| Validation | 148 |
| Test/heldout | 148 |
| Kelompok pasal terpilih | 525 |
| Draf perilaku ditandai dan dikecualikan | 8 |

Semua baris yang terpilih adalah supported direct statute lookup. Dataset sumber tidak menyediakan label representatif untuk kebutuhan fakta, abstention, perbandingan hukum, atau penalaran luas. Delapan draf perilaku tetap diberi tanda dan tidak masuk split.

### Baris sumber yang tidak masuk split

| Alasan | Jumlah |
| --- | ---: |
| no_single_verified_scope_compatible_chunk | 236 |
| over_trainer_token_budget | 83 |
| reserved_for_independent_benchmark | 204 |
| special_or_non_direct_question | 9 |
| subunit_scope_boundary_unproven | 3 |


Pengecualian benchmark bersifat disengaja untuk menghindari data train beririsan dengan 95 pasal pada broad benchmark v1. Pengecualian lainnya mempertahankan syarat satu chunk bukti, batas 1.024 token, schema runtime, dan batas ayat/huruf. Tidak ada baris yang dibuang tanpa kode alasan; seluruh 2.012 baris terakuntansi.

## Split dan benchmark

- Train/validation/test dikelompokkan per nomor pasal; tidak ada pasal yang tersebar antar-split.
- Semua artikel pada broad benchmark v1 dikecualikan dari kandidat.
- Test SFT 148 contoh diubah secara deterministik menjadi data/eval/benchmark_v2_sft_holdout.jsonl, mencakup 55 pasal.
- Tidak ada artikel test pada train atau validation. Test tidak disalin ke data/sft/final/v1/ dan tidak boleh dipakai untuk gradient update atau pemilihan checkpoint.
- Retrieval-only pada heldout: gold hit 148/148, recall 148/148, MRR 1,0.

## Audit dan gerbang

- Kandidat penuh: scripts/validate_sft_candidate.py — status PASS; teks exact 1.477/1.477; runtime validator 1.477/1.477; assistant loss mask kosong 0.
- Final promotion: scripts/promote_sft_candidate.py — menghasilkan 1.181 train + 148 validation; test tetap eval-only.
- Final validator: scripts/validate_sft_final.py — status PASS, training_ready true; heldout dan split artikel disjoint.
- Trainer preflight scripts/train.py --preflight-only — PASS; revision model dan hash data cocok. Tidak memuat bobot dan tidak menjalankan training.
- QLoRA smoke run belum dilakukan. Kelayakan VRAM 8 GB dan waktu training tetap belum diketahui.
- Sumber hukum snapshot masih single-pass; machine checks menjamin konsistensi transformasi yang diuji, bukan penilaian hukum final.

## Jejak iterasi yang tidak dipromosikan

- Iterasi 1 (iterations/iteration_01_duration_guard_false_positive/): guard durasi terlalu luas dan salah menolak kutipan durasi yang persis ada di sumber. Build ini diarsipkan; tidak dipakai.
- Iterasi 2 (iterations/iteration_02_prompt_budget/): prompt/token budget dan guard nominal belum memenuhi final policy. Build ini diarsipkan; tidak dipakai.
- Kandidat aktif v2 dibangun ulang setelah perbaikan, lalu seluruh baris diperiksa ulang. Hanya output v2 utama dan final-v1 yang boleh menjadi input fase training.

## Penggunaan

Trainer hanya membaca data/sft/final/v1/train.jsonl dan valid.jsonl. Manifest final menyimpan hash dan status review. Heldout benchmark harus tetap terpisah. Gunakan PRE_FINETUNING_READINESS.md sebagai checklist operasional.

## Batas interpretasi dan distribusi

- ready_for_training berarti data dan schema lolos gate deterministik owner-delegated AI, bukan bahwa legal expert menilai semua jawaban.
- Fine-tuning belum dilakukan. Baseline Qwen3-4B base + RAG telah direkam; lihat `results/evaluation/benchmark_v2_sft_holdout_baseline_report.md` untuk primary heldout dan `results/evaluation/benchmark_v1_broad_regression_baseline_report.md` untuk broad regression. Metrik adapter belum tersedia.
- Q&A source license untuk distribusi publik belum dipastikan dari metadata impor.
- Delapan draf perilaku tidak dianggap jawaban yang disetujui.
