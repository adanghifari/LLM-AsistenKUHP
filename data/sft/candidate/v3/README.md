# Dataset SFT V3 — pilot dan iterasi kandidat

**19 Desember 2026 — DRAFT, belum siap training.** Pilot dan iterasi kandidat V3 disimpan terpisah. Kandidat terkini adalah [rewrite source-grounded 331 pertanyaan P0](p0_rewrite/README.md), bukan `final/v3`. Tidak ada model, aplikasi, tokenizer, validator runtime, atau training yang dijalankan.

Riwayat folder ini: pilot 140 Q&A; full candidate; revisi rujukan/semantik 2.000 record; lalu rewrite 331 pertanyaan P0. Artefak pilot dan iterasi sebelumnya tetap menjadi rekam jejak; status serta keputusan pada bagian pilot di bawah berlaku untuk tahap pilot saat dibuat dan digantikan oleh status kandidat terkini di README rewrite.

## Isi

- `pilot_specs.jsonl`: 140 spesifikasi pertanyaan dan target draf yang disusun AI, beserta artikel sumber. Kutipan exact lookup diisi saat materialisasi dari `source_excerpt`.
- `pilot.jsonl`: 140 contoh chat JSONL dengan konteks sumber, target JSON, provenance, dan status `pending_review`.
- `manifest.json`: status kesiapan, distribusi, metode, dan checksum.

## Distribusi pilot

| Kategori | Status | Jumlah pilot | Target train final (usulan) |
| --- | --- | ---: | ---: |
| Exact article lookup | supported | 20 | 400 |
| Plain language | supported | 20 | 350 |
| Conceptual explanation | supported | 20 | 200 |
| Article comparison | supported | 20 | 100 |
| Hypothetical scenario | supported | 20 | 150 |
| Incomplete facts | needs_facts | 20 | 250 |
| Insufficient evidence | out_of_scope | 20 | 150 |
| Total | | 140 | 1.600 |

Target final terpisah: 200 validation dan 200 independent test; angka bukan minimum yang sudah teruji. Pilot berfokus pada answer generator, bukan intent router. Tidak mengubah prompt atau kontrak aplikasi; prompt kandidat direkonstruksi secara statis dari `chat-v8` dan metadata snapshot.

## Konteks dan pemisahan

| Chunk per contoh | Jumlah |
| ---: | ---: |
| 0 | 7 |
| 1 | 35 |
| 2 | 22 |
| 3 | 27 |
| 4 | 27 |
| 5 | 22 |

Seluruh 378 blok konteks berasal dari 50 kelompok pasal pada kelompok `supported` train V2; hanya chunk statute_article `verified_source`, retrieval eligible, in-force, tanpa relasi efek hukum. Kelompok validation V2 dan kelompok expected evidence pada tiga benchmark beku tidak dipakai. Kutipan sumber dipertahankan (normalisasi hanya whitespace akhir blok untuk penyajian); tidak membangun kembali korpus atau indeks. Konteks dibentuk dari klaster topik secara simulasi, **bukan** hasil BM25/E5 aktual. Non-gold candidate belum tentu tidak relevan, sehingga tidak boleh dipakai sebagai label negatif retrieval tanpa review.

Pada tahap final, kelompok setiap perbandingan multi-pasal dan skenario terkait harus dipisahkan bersama; jangan gunakan `scenario_group` pilot sebagai bukti deduplikasi semantik. Pisahkan validation dan test baru sebelum pengembangan lanjutan, tetap jaga benchmark historis. Pilot adalah calon train, bukan test independen.

## Gerbang review sebelum promosi

Pemeriksaan readback PowerShell: 140 JSONL/target JSON dapat diparse, ID dan teks pertanyaan unik (juga dibanding train/validation V1 dan V2), status dan field struktur sesuai subset kontrak, citation ada dalam konteks, sumber dan kutipan exact lookup cocok, comparison memiliki dua kelompok pasal. Saat materialisasi juga diperiksa exact question against ketiga benchmark. Ini bukan eksekusi validator proyek.

- Review semantik: periksa apakah setiap klaim dan pertanyaan klarifikasi ditopang sumber; periksa target perbandingan dan kedekatan antarpertanyaan. Pilot terkonsentrasi pada definisi dan pedoman umum; cakupan BAB substantif perlu diperluas sebelum final.
- Periksa ulang contoh OOS, khususnya kasus yang mungkin sebenarnya bisa dijawab dengan sumber lain dalam snapshot. Tidak ada bukti hasil retrieval atau penilaian relevansi aktual.
- Prompt `chat-v8` memuat aturan bersama dari prompt lama; periksa potensi konflik instruksi exact lookup dengan needs_facts.
- Token belum diukur: `target_token_count: null`. Prompt saja 4.871 karakter, total teks pesan rata-rata 6.828 karakter, maksimum 8.239 karakter. Jangan mengasumsikan muat 1.024 token. Ukur dengan tokenizer yang dipatok dan tentukan budget di Colab sebelum promosi.
- Jalankan validator khusus V3 dan pemeriksaan data leakage/near duplicates setelah persetujuan. Jangan menjalankan training atau mengubah dataset/benchmark lama secara otomatis.
- Dapatkan review manusia/ahli hukum; cek status lisensi sebelum redistribusi. Tidak ada klaim kebenaran hukum maupun `ready_for_training`.

Keputusan pada tahap pilot adalah menunggu review sebelum perluasan. Setelah itu, perluasan dan revisi dilakukan atas persetujuan pemilik sebagaimana dicatat dalam [audit proyek](../../../../docs/AUDIT.md). Status sekarang tetap draft, belum ada artefak `final/v3`, dan kandidat belum siap training.
