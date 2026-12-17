# Dataset Q&A fine-tuning final — v1

Status: siap untuk memasuki fase training dari sisi data dan provenance. Ini bukan klaim legal-expert review atau bukti bahwa training sudah berhasil.

## Isi final

- train.jsonl: 1.181 contoh untuk gradient training.
- valid.jsonl: 148 contoh untuk pemilihan checkpoint.
- manifest.json: hash file, revision/tokenizer/template, snapshot RAG, proses AI terdelegasi, batas token, dan rujukan heldout.
- Tidak ada test.jsonl di folder final agar split evaluasi tidak terambil trainer secara tidak sengaja.
- Heldout 148 kasus ada di data/eval/benchmark_v2_sft_holdout.jsonl dan hanya untuk A/B. Pasal pada heldout tidak ada di train/validation.

Semua 1.477 contoh terpilih (1181/148/148) lulus validator v2 per-record. Seleksi memakai seluruh Q&A sumber yang muat dalam batas trainer dan memiliki satu potongan bukti verified_source yang mendukung seluruh teks jawaban. Delapan draf perilaku ditandai dan dikecualikan.

## Pemeriksaan dan persetujuan

Gate promosi memakai owner-delegated AI sesuai otorisasi pemilik proyek. Proses memeriksa teks terhadap Q&A sumber, pasal aktif, evidence ID dan context, schema runtime, split, hash, jumlah token, dan assistant loss mask. Tidak ada review manusia atau ahli hukum yang dilakukan. Status ready_for_training berarti data dan skema lolos gerbang yang dapat diulang; bukan jaminan kebenaran hukum atau kelayakan VRAM untuk QLoRA.

Kandidat v1 disimpan sebagai arsip lama dan mempunyai hash snapshot lama. Jangan gunakan data/sft/candidate/v1/ untuk training. Kandidat aktif adalah data/sft/candidate/v2/.

## Validasi ulang dan preflight tanpa training

~~~powershell
.venv\Scripts\python.exe scripts/validate_sft_candidate.py
.venv\Scripts\python.exe scripts/validate_sft_final.py
.venv\Scripts\python.exe scripts/train.py --preflight-only
~~~

Preflight memeriksa hash train/validation, metadata, token budget, dan revision model lokal. Ia tidak memuat bobot model dan tidak memulai training. Hasil yang lulus terakhir tercatat di audit/sft_curation_v2/final_validation.json.

## Batas cakupan

Semua contoh train/validation adalah pertanyaan lookup bunyi pasal/ayat dengan jawaban supported dan konteks bukti. Dataset ini tidak mengajarkan secara memadai penalaran hukum luas, perbandingan, klarifikasi fakta, atau abstention; perilaku tersebut tetap dibatasi prompt, retrieval, validator, dan diukur pada benchmark broad.

Paket sumber Q&A berasal dari repo dataset milik proyek. Lisensi distribusi publik belum dikonfirmasi dalam metadata impor. Snapshot hukum juga masih single-pass review. Kelayakan training QLoRA pada RTX 5060 Laptop 8 GB belum diuji; langkah berikut setelah persiapan ini adalah smoke run dua langkah untuk mengukur VRAM, lalu training penuh jika berjalan baik.
