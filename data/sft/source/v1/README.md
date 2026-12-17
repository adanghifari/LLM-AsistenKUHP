# Q&A source v1

File qna_kuhp_2012.jsonl memuat 2.012 record dari repo KUHP_RAG_Dataset, dengan lima koreksi terlapor pada baris 1682–1685 dan 1954. Hash sumber dan provenance impor ada di manifest.json dan audit/qna_import/.

Manifest ini merekam snapshot RAG yang dipakai saat impor (chunks hash 472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a). Snapshot aktif kini berbeda setelah koreksi Pasal 474; jangan menulis ulang riwayat impor. Semua kandidat yang dipakai sekarang dibangun ulang dan dicocokkan ke snapshot aktif di data/sft/candidate/v2/ dengan hash chunks 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe.

File sumber ini bukan input training langsung. Dataset aktif train/validation ada di data/sft/final/v1/; benchmark test khusus ada di data/eval/benchmark_v2_sft_holdout.jsonl.
