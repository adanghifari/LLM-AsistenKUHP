# Q&A source candidate v1

File qna_kuhp_2012.jsonl berasal dari repo KUHP_RAG_Dataset, commit yang menambahkan file awal 1c02a89e998581c9c5181d4bf8d84239f1fe1981. Lima koreksi sumber terdokumentasi diterapkan pada baris 1682–1685 dan 1954 setelah pemeriksaan terhadap PDF/chunk resmi; hash final tercatat dalam manifest dan laporan impor. Jumlah barisnya 2.012; angka 2012 pada nama file merujuk jumlah Q&A, bukan tahun KUHP.

File ini adalah bahan sumber untuk kurasi SFT. File belum siap dimasukkan langsung ke training: setiap baris hanya memiliki question dan answer, tanpa konteks RAG, evidence_ids, status answerability, metadata reviewer, atau split. Simpan file ini sebagai input tidak berubah; hasil transformasi harus ditempatkan terpisah dan mengikuti skema runtime.

Provenance dan hash ada di manifest.json. Hasil pemeriksaan sumber ada di audit/qna_import/IMPORT_REPORT.md. Hasil kurasi kandidat ada di ../candidate/v1/ dan audit/sft_curation_v1/REPORT.md. Dataset final train/validation/test tetap kosong sampai semua contoh yang akan dipakai ditinjau manusia, diperbaiki bila perlu, dan lolos validasi final.
