# Kesiapan sebelum fine-tuning

Status per 16 Desember 2026: Dataset RAG KUHP snapshot v2 dan indeksnya sudah dibundel. Qwen3-4B sudah diunduh dan hash shard diperiksa. Qwen3-4B belum dimuat, aplikasi belum dijalankan, dan training belum dilakukan.

Dataset Q&A fine-tuning final sengaja belum dibuat di data/sft/final/v1/. Folder itu hanya berisi README placeholder; belum ada contoh Q&A atau berkas train/validation/test. Data pilot lama telah dihapus karena tidak digunakan.

Rujukan utama: [PRD.md](PRD.md), [data/rag/v2/README.md](../data/rag/v2/README.md), [README.md](../README.md).

## Dua jenis data

- **Dataset RAG KUHP** (data/rag/v2/): teks hukum, metadata sumber, status, dan indeks untuk mencari bukti ketika pengguna bertanya. Ini bukan training bobot model.
- **Dataset Q&A SFT** (data/sft/final/v1/, belum dibuat): contoh pertanyaan, konteks sumber, dan jawaban yang direview untuk melatih perilaku model. Jawaban harus ditopang konteks dan menyertakan ID bukti.

Target sekitar 300 contoh (240/30/30) adalah rencana internal PRD, bukan syarat jumlah dari dosen. Jangan membuat atau mengisi contoh final sampai tahap kurasi dimulai.

## Status bahan saat ini

- RAG v2 berisi 623 record pasal, 937 penjelasan, 5 efek hukum, dan 1.928 chunk. validation.json paket sumber mencatat PASS.
- Target dalam scope v2 tercatat verified_source; review sumber paket tercatat single-pass. Ini bukan jaminan seluruh teks atau tafsir hukum bebas kesalahan.
- Indeks cocok dengan hash chunk. Bobot E5 tidak masuk Git dan harus diunduh pada clone baru.
- Qwen3-4B revision 1cfa9a7208912126459214e8b04321603b3df60c tersedia lokal. Kelayakan QLoRA 4-bit pada VRAM 8 GB belum dibuktikan.
- Data Q&A pilot lama telah dihapus. Tidak ada data latih, validasi, atau uji SFT di repo saat ini.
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

Folder data/sft/final/v1/ belum berisi data Q&A sampai tugas ini dimulai. Kelak buat train/validation/test dan manifest. Cakupan contoh perlu mewakili berbagai bagian/topik KUHP dalam snapshot, pertanyaan langsung dan bahasa awam, perbandingan konsep, kasus dengan fakta kurang, luar snapshot, periode yang tidak didukung, serta efek perubahan/putusan. Setiap jawaban harus mengacu pada record yang relevan.

Setiap contoh final perlu memuat ID, pesan system/user/assistant, konteks yang diberikan, evidence_ids, label status, topik, versi/hash snapshot, split, reviewer, dan catatan koreksi. Gunakan skenario sintetis, bukan identitas/perkara nyata.

### 4. Review, deduplikasi, dan validasi

- Review setiap jawaban terhadap record dan status hukum snapshot, bukan hanya terhadap draf model.
- Catat contoh yang ditolak/diperbaiki dan alasannya.
- Hapus duplikat dan kelompokkan parafrasa/templat kasus sebelum pembagian split.
- Validasi JSONL, ID unik, label, konteks, bukti, hash snapshot, status hukum, dan ketiadaan duplikasi lintas split.
- Benchmark A/B harus terpisah dari data yang digunakan melatih atau memilih checkpoint.

### 5. Kunci lingkungan dan lakukan smoke test

Konfigurasi kode adalah hipotesis awal: Qwen3-4B, QLoRA NF4, LoRA r=8/alpha=16, panjang 768, batch 1, gradient accumulation 8, learning rate 1e-4, 2 epoch. Kelayakan pada GPU 8 GB belum diketahui.

Catat revision/tokenizer, versi Python dan library, PyTorch/CUDA, GPU/driver/VRAM, ruang disk, seed, dan path output. Pastikan chat template serta masking loss benar. Smoke test satu batch baru dilakukan setelah Dataset Q&A final lulus gate dan ada instruksi untuk memulai training. Catat VRAM puncak, durasi, loss, dan error; itu belum training penuh.

### 6. Fine-tune dan evaluasi ulang

Setelah data final lolos review/validasi dan training dimulai atas instruksi, lakukan SFT QLoRA. Simpan konfigurasi, hash data, log train/validation, adapter, dan kurva loss.

Bandingkan baseline dan model ber-adapter dengan benchmark, retrieval/context, prompt, dan parameter generasi yang sama. Laporkan terpisah ketepatan sitasi, dukungan bukti, abstention/klarifikasi, Recall@k retrieval, dan latensi. Laporkan hasil apa adanya, termasuk jika tidak membaik.

### 7. Demo dan tutorial

Integrasikan model dasar dan adapter ke aplikasi lokal. Siapkan tutorial langkah demi langkah, arsitektur, setup, screenshot/ilustrasi, error handling, hasil before/after, dan bukti kontribusi empat anggota.

## Batas status saat ini

- Jangan menganggap dataset Q&A fine-tuning tersedia.
- Jangan isi folder final atau mengklaim dataset Q&A sudah siap.
- Jangan sebut baseline, hasil training, kurva loss, atau A/B sebagai hasil aktual sebelum direkam.
- Jangan klaim RAG v2 mencakup seluruh hukum pidana Indonesia atau menghapus batas single-pass review.
