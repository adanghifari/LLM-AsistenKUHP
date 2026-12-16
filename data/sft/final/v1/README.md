# Dataset Q&A fine-tuning final — menunggu review

Folder ini sengaja belum berisi train.jsonl, valid.jsonl, atau test.jsonl. Training script hanya boleh menerima data final yang sudah disetujui manusia dan lolos validator.

Kandidat lengkap yang lolos filter mesin tersedia di data/sft/candidate/v1/: 1.308 contoh, seluruhnya masuk split train/valid/test, dengan semua contoh dari pasal yang sama berada pada split yang sama. Validasi mesin PASS; ini belum menyatakan persetujuan manusia. Ada 8 draf perilaku tambahan yang terpisah dan belum disetujui. Lihat audit/sft_curation_v1/REPORT.md.

Sebelum promosi: review setiap contoh terhadap sumber dan bukti, catat keputusan/reviewer, perbaiki atau keluarkan contoh bermasalah, review draf perilaku, lalu jalankan validator final. Jangan menyalin candidate ke folder ini secara otomatis. Ikuti PRE_FINETUNING_READINESS.md.
