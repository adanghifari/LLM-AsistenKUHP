# Kandidat Dataset Q&A SFT KUHP — v1

Status: kandidat lolos validasi mesin; belum disetujui untuk training. Semua record masih berstatus pending_human_review.

## Isi

- train.jsonl: 1.046 contoh
- valid.jsonl: 131 contoh
- test.jsonl: 131 contoh
- behavior_examples_pending_review.jsonl: 8 draf tambahan (4 needs_facts, 4 out_of_scope); tidak masuk split
- manifest.json: provenance, hash, jumlah, aturan seleksi, dan batasan

Semua 1.308 kandidat yang memenuhi filter pada max_length 1.024 dipakai. Tidak ada batas 300. Pemisahan dilakukan berdasarkan nomor pasal, jadi satu pasal tidak muncul pada lebih dari satu split. Jumlah pasal unik: train 424, valid 55, test 45.

## Validasi yang sudah dilakukan

Skrip scripts/validate_sft_candidate.py memeriksa ulang setiap kandidat terhadap Q&A sumber dan snapshot RAG, mencakup:

- kesamaan teks jawaban terhadap teks sumber dan teks pasal yang diminta;
- kesesuaian satu evidence ID dengan chunk terverifikasi, masih berlaku, dan pasal yang ditanya;
- kesamaan konteks prompt dengan blok evidence snapshot;
- kesesuaian schema target dengan validator runtime;
- hash sumber dan snapshot;
- keunikan ID, pertanyaan, dan baris sumber; akuntansi semua 2.012 baris;
- tidak ada pasal yang tumpang tindih antar-split;
- jumlah token aktual memakai tokenizer Qwen3-4B dan template TRL yang dipatok;
- assistant-only loss mask tidak kosong.

Hasil terkini: PASS untuk 1.308/1.308; maksimum 1.024 token, sama dengan batas trainer dan tidak memerlukan truncation. Validasi ini tidak menggantikan review manusia.

## Sebelum digunakan training

1. Reviewer manusia memeriksa setiap contoh ke sumber hukum dan chunk evidence.
2. Catat keputusan, nama reviewer, tanggal, dan koreksi/alasannya dalam prosedur tim.
3. Contoh gagal harus dikoreksi atau dikeluarkan, lalu validator dijalankan kembali.
4. Review delapan draf perilaku terpisah. Jangan menggabungkannya otomatis.
5. Pastikan cakupan data cocok dengan benchmark; data saat ini seluruhnya adalah lookup bunyi pasal/ayat.
6. Promosikan hanya record yang disetujui ke data/sft/final/v1/ setelah validator final lulus.

Jangan gunakan folder ini langsung sebagai input scripts/train.py. Dataset final sengaja tetap kosong sampai review manusia selesai.

## Artefak terkait

- audit/sft_curation_v1/REPORT.md
- audit/sft_curation_v1/review_batches/README.md (empat worklist review manusia, 327 contoh per sesi)
- audit/sft_curation_v1/validation.json
- audit/sft_curation_v1/selection_report.json
- audit/sft_curation_v1/excluded_source_rows.jsonl
- PRE_FINETUNING_READINESS.md
