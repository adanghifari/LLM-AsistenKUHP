# Kandidat SFT KUHP v2

Status: seluruh 1.477 contoh lulus scripts/validate_sft_candidate.py terhadap sumber Q&A dan snapshot RAG aktif.

## Split dan cakupan

- train: 1.181
- valid: 148
- test: 148 (ditahan untuk benchmark exact-lookup, tidak disalin ke folder final)
- Total: 1.477 contoh; 525 kelompok pasal terpilih.
- Semua split dikelompokkan per pasal. Artikel benchmark broad v1 dikecualikan dari seluruh split SFT.
- Semua target merupakan lookup langsung bunyi pasal/ayat; delapan draf perilaku terpisah, ditandai, dan tidak dimasukkan.

Semua target dibuat deterministik dari Q&A sumber, disertai satu konteks bukti verified_source/in-force, dan sesuai schema runtime. Qwen3-4B tokenizer serta chat template TRL lokal dipakai untuk pengukuran; maksimum 1.024 token, tanpa assistant mask kosong. Tidak ada model generatif yang dipakai untuk menulis target hukum.

Snapshot impor sumber Q&A memiliki hash chunks 472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a. Kandidat v2 direvalidasi pada snapshot aktif hash 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe. Teks jawaban seluruh 1.477 kandidat cocok dengan teks pasal saat ini. Jangan mengubah source manifest historis; provenance dua snapshot tersimpan di manifest kandidat.

## Artefak terkait

- manifest.json dan split JSONL: kandidat kurasi aktif.
- audit/sft_curation_v2/REPORT.md: metode, hitungan, pengecualian, iterasi, batasan.
- audit/sft_curation_v2/validation.json: hasil validasi kandidat.
- audit/sft_curation_v2/final_validation.json: hasil final promotion gate.
- data/sft/final/v1/: train/valid yang dipromosikan melalui owner-delegated AI.
- data/eval/benchmark_v2_sft_holdout.jsonl: test split yang dibekukan untuk A/B.

Kandidat v1 berada di data/sft/candidate/v1/ dan disimpan sebagai arsip lama karena memakai hash snapshot sebelum overlay koreksi Pasal 474.
