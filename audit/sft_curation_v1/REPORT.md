# Laporan Kurasi Kandidat SFT KUHP v1

**Tanggal:** 16 Desember 2026
**Status:** validasi mesin PASS; belum direview dan disetujui manusia; belum siap langsung untuk training
**Panjang urutan:** maksimum 1.024 token, disamakan antara seleksi kandidat dan default trainer
**Input Q&A:** 2.012 record, SHA-256 b283de67bbe16e6d1f5a1e4de6aefadc92fbc245620b7bfa3726644aa5fafe23
**Snapshot RAG:** 2026-12-15, SHA-256 chunks 472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a

## Ringkasan hasil

Tidak ada batas kuota 300. Semua 1.308 record yang memenuhi filter keras dan muat di max_length 1.024 masuk ke salah satu split; tidak ada kandidat lolos yang dibuang setelah seleksi.

| Split | Record | Pasal unik |
| --- | ---: | ---: |
| Train | 1.046 | 424 |
| Validation | 131 | 55 |
| Test | 131 | 45 |
| Total | 1.308 | 524 |

Pemisahan dilakukan berdasarkan pasal, tanpa pasal yang sama di lebih dari satu split. Pembagian memakai target mendekati 80/10/10. Komposisi kandidat: 989 pertanyaan subunit dan 319 pertanyaan seluruh pasal. Semua target berstatus supported dan bertopik direct statute lookup.

Empat worklist review mencakup seluruh 1.308 kandidat tepat satu kali: masing-masing 327 record. Semua pertanyaan untuk satu pasal ditugaskan ke sesi yang sama. Belum ada reviewer yang ditugaskan atau menyetujui record.

Delapan draf perilaku terpisah: empat needs_facts dan empat out_of_scope. Draf ini tidak masuk split dan belum disetujui reviewer.

## Prosedur kurasi

Untuk setiap baris Q&A:

1. Memastikan skema mentah hanya berisi question dan answer, serta pertanyaannya meminta bunyi pasal/ayat/huruf secara langsung.
2. Mengambil isi jawaban dari record mentah; mencocokkan teks lengkap dengan pasal induk di snapshot.
3. Untuk ayat/huruf, memastikan jawaban dimulai dan berakhir dalam cakupan yang ditanya. Jawaban yang melebar ke ayat/huruf lain ditolak.
4. Memilih satu chunk snapshot yang memenuhi seluruh syarat: retrieval-eligible, verified_source, in_force_as_of_snapshot, pasal cocok, teks jawaban lengkap ada pada source excerpt dan evidence, serta locator tidak lebih sempit atau berbeda dari pertanyaan.
5. Membentuk target JSON secara deterministik dari teks sumber. Tidak ada jawaban yang dibuat atau dilengkapi oleh model generatif.
6. Memeriksa target dengan validate_model_output runtime.
7. Mengukur keseluruhan percakapan dengan tokenizer lokal Qwen3-4B dan training chat template TRL yang digunakan trainer. Batas seleksi sama dengan max_length trainer, 1.024 token; record terpilih tidak memerlukan truncation.
8. Membagi berdasarkan pasal dengan deterministic subset-sum agar tidak ada pasal yang tersebar antar-split dan rasio mendekati 80/10/10.

System prompt sama dengan SYSTEM_PROMPT runtime. Pesan user memakai Evidence.prompt_block() dari snapshot. Target jawaban menyalin bunyi ketentuan dan metadata minimum runtime; ini tidak dimaksudkan mengajari model penalaran hukum yang luas.

## Hasil pemeriksaan

Validator menjalankan pemeriksaan ulang, bukan sekadar membaca angka dari manifest:

- 1.308/1.308 baris kandidat cocok kembali ke pertanyaan dan teks jawaban sumber.
- 1.308/1.308 target lolos validate_model_output runtime dan mengutip ID yang ditemukan di snapshot.
- 1.308/1.308 konteks sama dengan blok evidence verified/in-force dari snapshot.
- 1.308/1.308 hitungan token cocok dengan tokenizer/template yang dipatok; maksimum 1.024.
- 0 assistant-only loss mask kosong.
- 0 duplikasi pertanyaan/ID/baris sumber; 0 kebocoran pasal antar-split.
- 2.012 baris terakuntansi: 1.308 kandidat terpilih + 704 dikecualikan.
- Worklist manusia mencakup semua 1.308 kandidat tepat sekali; tidak ada pasal yang dibagi ke beberapa reviewer.
- 8 draf perilaku lulus pemeriksaan struktur dan validator runtime; tetap butuh review sumber/manusia.

Hasil validator: validation.json. Manifest kandidat: data/sft/candidate/v1/manifest.json. Pemeriksaan ini memvalidasi data dan tokenizer saja; model tidak dimuat dan training tidak dijalankan.

## Baris sumber yang dikecualikan

| Alasan filter | Jumlah | Arti |
| --- | ---: | --- |
| over_trainer_token_budget | 109 | Total percakapan melebihi 1.024 token |
| no_single_verified_scope_compatible_chunk | 288 | Tidak ditemukan satu chunk verified/in-force dengan seluruh teks dan cakupan locator yang cocok |
| runtime_guard_cross_article_reference | 275 | Target memuat rujukan pasal lain yang ditolak guard runtime saat evidence hanya satu pasal |
| runtime_guard_money | 12 | Target memuat angka uang yang ditolak guard runtime saat ini |
| special_or_non_direct_question | 9 | Bukan pertanyaan lookup bunyi langsung; termasuk materi status/efek hukum |
| runtime_guard_numeric_duration | 8 | Target memuat durasi pidana numerik yang ditolak guard runtime |
| subunit_scope_boundary_unproven | 3 | Jawaban melampaui batas ayat/huruf yang diminta |
| **Total** | **704** | Dikeluarkan dari kandidat v1, bukan klaim bahwa Q&A sumber salah |

Baris yang dikecualikan tidak otomatis dibuang dari sumber. Sebagian dapat dipertimbangkan kembali setelah dukungan multi-chunk, schema/runtime, atau pengemasan panjang ditangani secara eksplisit dan diuji. Test split berisi 131 record, tetapi tetap bukan benchmark evaluasi independen.

## Perubahan sumber dan provenance

File sumber memuat lima koreksi yang diterapkan pada repo dataset sumber lalu disalin ke repo LLM: baris 1682–1685 (Pasal 479) dan 1954 (Pasal 622). Rincian sebelum/sesudah dan sumber ada di audit/qna_import/source_revisions_2026-12-16.md serta audit/qna_source_revisions/2026-12-16 pada repo dataset asal. Koreksi belum dicatat sebagai review independen tim untuk SFT.

Empat pemetaan multi-chunk yang dikenal pada audit impor tidak dimasukkan ke kandidat v1 karena keseluruhan jawabannya belum dapat dipasangkan secara aman dengan satu chunk yang locatornya cukup tepat. Lihat audit/qna_import/known_mapping_findings_2026-12-16.jsonl.

## Batas dan keputusan penggunaan

1. Kandidat saat ini hanya mengajarkan lookup bunyi pasal/ayat/huruf. Ragam penjelasan bahasa awam, perbandingan, penerapan kasus, klarifikasi fakta, pertanyaan di luar cakupan, aturan antarwaktu, dan efek putusan belum terwakili secara memadai.
2. Delapan contoh perilaku adalah draf, bukan jawaban hukum yang disahkan; semuanya perlu ditinjau dan mungkin perlu ditambah berdasarkan benchmark.
3. PASS mesin bukan persetujuan hukum atau review manusia. Setiap contoh yang akan masuk data final tetap harus diperiksa dan diberi reviewer.
4. Test split SFT bukan benchmark evaluasi before/after yang independen.
5. Lisensi raw source belum ditetapkan; cek sebelum distribusi publik.
6. VRAM 8 GB belum diuji untuk fine-tuning QLoRA pada max_length 1.024. Kenaikan batas token menambah pemakaian memori; keberhasilan training belum dapat dijamin.
7. Tidak ada model weights yang dimuat, aplikasi yang dijalankan, atau training yang dilakukan saat membangun kandidat ini.

Paket ini siap untuk review manusia, belum siap disebut dataset final atau dipakai training.

## Langkah berikutnya

1. Review seluruh 1.308 contoh melalui empat worklist, lalu catat approve/revise/reject, reviewer, tanggal, dan alasan.
2. Review delapan draf perilaku; koreksi, setujui, atau tolak dengan alasan.
3. Tinjau 704 pengecualian untuk kemungkinan penanganan yang aman. Jangan melemahkan guard atau memotong jawaban otomatis demi menaikkan jumlah.
4. Promosikan hanya record yang disetujui ke folder final setelah validator final lulus.
5. Setelah benchmark beku dan baseline tercatat, uji satu batch training sesuai instruksi dan ukur VRAM sebelum melanjutkan training penuh.

## Artefak

- Kandidat: data/sft/candidate/v1/
- Validator kandidat: scripts/validate_sft_candidate.py
- Generator deterministik kandidat: scripts/build_sft_candidate.py
- Pembangun worklist review: scripts/build_sft_review_batches.py
- Hasil validator mesin: audit/sft_curation_v1/validation.json
- Ringkasan seleksi: audit/sft_curation_v1/selection_report.json
- Ledger pengecualian: audit/sft_curation_v1/excluded_source_rows.jsonl
- Empat worklist review: audit/sft_curation_v1/review_batches/
- Petunjuk kandidat: data/sft/candidate/v1/README.md
- Gate proyek: PRE_FINETUNING_READINESS.md
