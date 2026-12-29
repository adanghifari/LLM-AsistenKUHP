# Full candidate SFT V3 — 2.000 Q&A

**Tanggal:** 19 Desember 2026. **Status:** `draft_pending_semantic_token_review`, tidak siap training, test belum dibekukan untuk klaim independen. Dibuat atas persetujuan pemilik. Pilot asli, snapshot, final V1/V2, dan benchmark lama tetap utuh.

## Artefak

| File | Jumlah | Peran |
| --- | ---: | --- |
| `train.jsonl` | 1.600 | Calon train, termasuk salinan 140 pilot |
| `validation.jsonl` | 200 | Calon validation |
| `test_candidate.jsonl` | 200 | Calon test untuk review dan pembekuan sebelum training |
| `split_groups.json` | | Penetapan kelompok pasal sebelum materialisasi |
| `manifest.json` | | Checksum, jumlah, distribusi, provenance dan batas |
| `review_flags.jsonl` | 266 | Kandidat yang memerlukan review rujukan silang menurut replika regex validator |
| `build_candidate.ps1` | | Materializer deterministik, menolak menimpa dataset yang sudah ada |

Script dijalankan sekali untuk membuat artefak data melalui PowerShell, bukan untuk menjalankan aplikasi, model, atau pipeline proyek. Tidak perlu menjalankannya kembali untuk membaca dataset. Jumlah file JSONL utama sekitar 22,24 MB. Tidak ada bobot model, cache, dependensi, kompilasi, training atau evaluasi yang dibuat.

## Distribusi sesuai target

| Kategori | Train | Validation | Test candidate | Total |
| --- | ---: | ---: | ---: | ---: |
| Exact article lookup | 400 | 50 | 50 | 500 |
| Plain language (draft) | 350 | 44 | 44 | 438 |
| Conceptual explanation (draft) | 200 | 25 | 25 | 250 |
| Article comparison | 100 | 13 | 13 | 126 |
| Hypothetical scenario | 150 | 18 | 18 | 186 |
| Incomplete facts | 250 | 31 | 31 | 312 |
| Insufficient evidence | 150 | 19 | 19 | 188 |
| **Total** | **1.600** | **200** | **200** | **2.000** |

Status: 1.500 supported, 312 needs_facts, 188 out_of_scope. Berdasarkan readback terdapat 264/60/78 kelompok artikel berbeda dalam konteks atau anchor train/validation/test; gold source masing-masing 264/53/57 kelompok, termasuk 151/36/37 kelompok Buku Kedua. Train needs_facts menggunakan 233 kelompok sumber berbeda. Semua anchor dan blok konteks mengikuti assignment split, termasuk contoh hard negative dan distractor. Test mengambil kelompok benchmark lama yang tetap tidak dipakai train/validation, dengan pertanyaan baru secara exact string; kemiripan semantik dengan benchmark lama belum dinilai. Jangan menyatakan test sepenuhnya independen sebelum review dan pembekuan.

Distribusi chunk keseluruhan 0/1/2/3/4/5: 38/536/345/410/374/297 record (5.437 blok). Definisi sumber `verified_source`, in-force, retrieval eligible; 140 pilot berasal dari kelompok train lama, 1.860 template baru memakai filter topik konservatif dan kutipan dari snapshot. Ini bukan cakupan seluruh KUHP. Context method adalah simulasi leksikal, bukan hasil BM25/E5 aktual.

## Pemeriksaan aktual dan blocker

- **PASS subset struktural:** 2.000 ID dan pertanyaan unik secara exact; seluruh JSONL dan target JSON dapat diparse; hash berkas cocok; status, evidence, metadata sumber, dan blok konteks cocok; assignment kelompok article sesuai split; `training_ready=false` dan token belum diukur. Materializer juga menolak exact question duplicate dengan data V1/V2 dan benchmark input lama. Tidak ada eksekusi validator resmi proyek.
- **BLOCKED kontrak rujukan silang:** 266 record mengandung referensi pasal di prosa yang tidak ada pada selected evidence (157 train, 10 validation, 99 test candidate). Logika regex serupa validator chat yang ada. Flag tidak menyatakan kutipan resmi keliru; jangan menghapus rujukan dari kutipan agar tes lulus. Reviewer harus memilih bukti kompatibel dalam split atau mengganti record dengan ketentuan yang lebih sesuai dan mengulang validasi. Baca `review_flags.jsonl` (SHA-256 `89079cf34927d4f0df9badb195ae080ff979d1d94c68fee757208e61bfe27e3c`).
- **BLOCKED kualitas semantik:** 1.860 record baru merupakan draf template source-anchored, bukan Q&A yang masing-masing telah diparafrase dan direview. Jawaban banyak menggunakan kutipan; kategori plain-language dan conceptual belum memenuhi target kualitas bahasa awam secara substantif (25/350 plain train dan 18/44 plain test bahkan masih menyebut nomor pasal). Scenario, comparison, missing facts dan OOS perlu review konteks, relevansi serta duplikasi makna. Jumlah 233 kelompok pada needs_facts adalah proxy keragaman sumber, bukan bukti 233 skenario substantif unik.
- **BLOCKED prompt:** 140 salinan pilot memakai prompt asli chat-v8, 1.860 draf memakai perbaikan satu aturan prioritas (exact lookup vs penerapan konkret). Prompt runtime tidak diubah. Selaraskan prompt dan review target sebelum training; ini bukan perubahan kontrak yang sudah diuji.
- **BLOCKED token:** `target_token_count=null` pada semua record. Rata-rata karakter pesan train/validation/test 7.428/7.427/7.301, maksimum 11.433/9.360/10.166; karakter bukan token. Batas 1.024 belum terbukti. Hitung memakai tokenizer di environment yang disetujui; jangan memotong norma di tengah. Tidak ada review manusia/ahli hukum; lisensi sumber masih belum diselesaikan.

Full candidate memenuhi target kuantitas, **bukan kualitas final**. Prioritas berikutnya adalah review flag silang, revisi plain/conceptual/skenario, pemisahan semantik test, token budget, dan validasi dengan izin pemilik. Jangan langsung mengimpor ke `final/v3`, memulai training, atau memakai test candidate untuk pemilihan checkpoint.
