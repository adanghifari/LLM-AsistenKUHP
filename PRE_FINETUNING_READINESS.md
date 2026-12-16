# Kesiapan sebelum fine-tuning

Status per 16 Desember 2026: Dataset RAG KUHP snapshot v2 dan indeksnya sudah dibundel. Qwen3-4B sudah diunduh dan hash shard diperiksa. Qwen3-4B belum dimuat, aplikasi belum dijalankan, dan training belum dilakukan.

Sumber Q&A 2.012 contoh ada di data/sft/source/v1/. Kandidat hasil kurasi mesin memakai semua 1.308 contoh yang lolos filter, dengan split 1.046/131/131 tanpa kebocoran pasal; validator kandidat berstatus PASS. Setiap contoh memiliki konteks RAG, evidence_ids, schema runtime, hash, dan split, tetapi tetap pending_human_review. Delapan draf needs_facts/out_of_scope dipisahkan. Dataset final data/sft/final/v1/ masih kosong sampai review manusia dan validasi final selesai. Data pilot lama telah dihapus karena tidak digunakan.

Rujukan utama: PRD.md, data/rag/v2/README.md, README.md.

## Dua jenis data

- **Dataset RAG KUHP** (data/rag/v2/): teks hukum, metadata sumber, status, dan indeks untuk mencari bukti ketika pengguna bertanya. Ini bukan training bobot model.
- **Dataset Q&A sumber** (data/sft/source/v1/): 2.012 Q&A asal yang telah menerima lima koreksi terlapor; sumber ini bukan file training.
- **Kandidat SFT** (data/sft/candidate/v1/): semua 1.308 contoh yang lolos filter, sudah memiliki konteks/bukti dan lulus validasi mesin; 1.046/131/131, dikelompokkan per pasal. Tetap perlu review manusia. Delapan draf perilaku terpisah dan belum disetujui.
- **Dataset Q&A SFT final** (data/sft/final/v1/): masih kosong; hanya berisi contoh yang sudah disetujui reviewer dan lulus validator final yang boleh dipromosikan.

Tidak ada kuota 300. Target kurasi adalah memakai semua contoh yang memenuhi pemeriksaan sumber, konteks bukti, runtime, dan panjang token; kandidat v1 saat ini memuat 1.308/2.012 yang lolos pada max_length 1.024. Sumber mentah dan kandidat yang belum ditinjau tetap tidak boleh langsung dilatih. Baseline dan training juga tetap menunggu benchmark serta persetujuan tahap terkait.

## Status bahan saat ini

- RAG v2 berisi 623 record pasal, 937 penjelasan, 5 efek hukum, dan 1.928 chunk. validation.json paket sumber mencatat PASS.
- Target dalam scope v2 tercatat verified_source; review sumber paket tercatat single-pass. Ini bukan jaminan seluruh teks atau tafsir hukum bebas kesalahan.
- Indeks cocok dengan hash chunk. Bobot E5 tidak masuk Git dan harus diunduh pada clone baru.
- Qwen3-4B revision 1cfa9a7208912126459214e8b04321603b3df60c tersedia lokal. Kelayakan QLoRA 4-bit pada VRAM 8 GB belum dibuktikan.
- Data Q&A pilot lama telah dihapus karena tidak digunakan.
- Kandidat data/sft/candidate/v1/ berisi 1.308 contoh dan lulus scripts/validate_sft_candidate.py; laporan ada di audit/sft_curation_v1/REPORT.md dan hasil mesin di validation.json. Semua tetap menunggu review manusia. Folder final masih kosong dan tidak boleh dilatih.
- Retrieval default sudah diperluas ke seluruh chunk snapshot. Probe E5-only diagnostik menunjukkan skor query dalam dan luar cakupan berdekatan; belum ada benchmark untuk menilai relevansi/abstention. Rincian probe ada di audit/scope_expansion/RETRIEVAL_PROBE.md.
- Benchmark lama berisi 12 pertanyaan yang sudah dipakai untuk diagnosis. Evaluator lama memakai korpus pilot, sedangkan aplikasi default memakai SnapshotAssistant. Benchmark tersebut bukan test set final yang belum tersentuh.
- scripts/plot_training.py dapat membuat grafik train/validation loss setelah training kelak.

### Catatan perluasan retrieval

Probe diagnostik kecil memakai 8 pertanyaan tentang materi dalam snapshot dan 5 pertanyaan di luar snapshot. Skor cosine E5 tertinggi untuk contoh dalam snapshot berkisar 0,8523–0,8913; contoh luar snapshot mencapai 0,8484. Selisih pada sampel ini terlalu tipis dan jumlah contoh terlalu kecil untuk menetapkan ambang produksi. Skor embedding tidak dipakai sendirian untuk memutuskan cakupan; benchmark independen dan penilaian relevansi bukti tetap diperlukan. Probe ini bukan benchmark dan tidak menjalankan Qwen atau aplikasi.

## Urutan kerja aktif

### 1. Selaraskan evaluator dan benchmark

- Selaraskan evaluator agar dapat menjalankan SnapshotAssistant, baseline tanpa adapter, dan adapter hasil fine-tuning.
- Gunakan 12 pertanyaan lama hanya sebagai referensi diagnostik.
- Buat benchmark baru yang terpisah dari SFT dan mewakili berbagai bagian/topik dalam seluruh snapshot, termasuk rujukan pasal, pertanyaan bahasa awam, kasus ambigu, sumber tidak relevan, materi di luar snapshot, dan tanggal kejadian yang tidak didukung.
- Bekukan benchmark dan catat versi/hash sebelum dipakai membandingkan model.

### 2. Rekam baseline sebelum training

Jalankan nanti Qwen3-4B dasar + RAG v2 pada benchmark beku. Simpan pertanyaan, konteks/ID bukti retrieval, jawaban mentah, prompt, parameter generasi, revision model, versi korpus, dan latensi. Ini merekam keluaran sebelum adapter dibuat.

### 3. Buat Dataset Q&A final

Kandidat awal semua contoh yang lolos sudah dibuat di data/sft/candidate/v1/; tidak dibatasi 300. Berikutnya review setiap record dan buktinya, koreksi atau tolak yang bermasalah, dan catat reviewer. Review juga delapan draf needs_facts/out_of_scope; tambah contoh terkurasi bila benchmark menunjukkan cakupan lain dibutuhkan. Kandidat saat ini didominasi lookup verbatim dan belum mengajarkan ragam topik/perbandingan/periode. Setiap jawaban final harus mengacu pada record relevan dan disetujui manusia.

Setiap contoh final perlu memuat ID, pesan system/user/assistant, konteks yang diberikan, evidence_ids, label status, topik, versi/hash snapshot, split, reviewer, dan catatan koreksi. Gunakan skenario sintetis, bukan identitas/perkara nyata.

### 4. Review, deduplikasi, dan validasi

- Review setiap jawaban terhadap record dan status hukum snapshot, bukan hanya terhadap draf model.
- Catat contoh yang ditolak/diperbaiki dan alasannya.
- Hapus duplikat dan kelompokkan parafrasa/templat kasus sebelum pembagian split.
- Validasi JSONL, ID unik, label, konteks, bukti, hash snapshot, status hukum, dan ketiadaan duplikasi lintas split.
- Benchmark A/B harus terpisah dari data yang digunakan melatih atau memilih checkpoint.

### 5. Kunci lingkungan dan lakukan smoke test

Konfigurasi kode adalah hipotesis awal: Qwen3-4B, QLoRA NF4, LoRA r=8/alpha=16, panjang 1.024, batch 1, gradient accumulation 8, learning rate 1e-4, 2 epoch. Kelayakan pada GPU 8 GB belum diketahui.

Catat revision/tokenizer, versi Python dan library, PyTorch/CUDA, GPU/driver/VRAM, ruang disk, seed, dan path output. Pastikan chat template serta masking loss benar. Smoke test satu batch baru dilakukan setelah Dataset Q&A final lulus gate dan ada instruksi untuk memulai training. Catat VRAM puncak, durasi, loss, dan error; itu belum training penuh.

### 6. Fine-tune dan evaluasi ulang

Setelah data final lolos review/validasi dan training dimulai atas instruksi, lakukan SFT QLoRA. Simpan konfigurasi, hash data, log train/validation, adapter, dan kurva loss.

Bandingkan baseline dan model ber-adapter dengan benchmark, retrieval/context, prompt, dan parameter generasi yang sama. Laporkan terpisah ketepatan sitasi, dukungan bukti, abstention/klarifikasi, Recall@k retrieval, dan latensi. Laporkan hasil apa adanya, termasuk jika tidak membaik.

### 7. Demo dan tutorial

Integrasikan model dasar dan adapter ke aplikasi lokal. Siapkan tutorial langkah demi langkah, arsitektur, setup, screenshot/ilustrasi, error handling, hasil before/after, dan bukti kontribusi empat anggota.

## Batas status saat ini

- Jangan menyebut kandidat ini sebagai final atau training-ready sebelum review seluruh record dan validator final.
- Jangan isi folder final dengan data yang belum disetujui reviewer.
- Jangan sebut baseline, hasil training, kurva loss, atau A/B sebagai hasil aktual sebelum direkam.
- Jangan klaim RAG v2 mencakup seluruh hukum pidana Indonesia atau menghapus batas single-pass review.
