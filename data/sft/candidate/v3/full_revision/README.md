# Full candidate V3 — revisi rujukan dan semantik

**Tanggal:** 19 Desember 2026. **Status:** `draft_pending_semantic_token_review`, bukan `final/v3`. Revisi mengikuti persetujuan pemilik. Baseline [full](../full/README.md), pilot, snapshot, benchmark dan final V1/V2 tidak ditimpa.

## Hasil

| Split | Record | Flag awal | Tersisa (statis) | Q&A berubah |
| --- | ---: | ---: | ---: | ---: |
| Train | 1.600 | 157 | 0 | 363 |
| Validation | 200 | 10 | 0 | 44 |
| Test candidate | 200 | 99 | 0 | 110 |
| **Total** | **2.000** | **266** | **0** | **517** |

Jumlah dan ID setiap split, serta distribusi tujuh kategori, tetap sama. Sebanyak 19 record mempertahankan pertanyaan dan kutipan serta menambahkan bukti rujukan eksplisit yang kompatibel; 247 record diganti dengan unit atau pasangan sumber dalam split yang sama. Tidak menghapus rujukan silang dari kutipan untuk meloloskan pemeriksaan. Sebanyak 251 record tambahan mendapat revisi semantik. Dari 517 record yang berubah, metode akhir terdiri atas 86 record dari 25 kartu semantik yang disusun secara individual, 182 penjelasan klausa sumber yang dibatasi secara deterministik, 230 pemilihan ulang kutipan sumber, dan 19 penambahan bukti. Kartu dipakai ulang untuk kategori berbeda; 86 bukan jumlah kartu unik. Pilot asli tetap utuh dan 140 salinan pilot mempertahankan target; prompt sistem salinannya diseragamkan dengan kandidat yang telah diklarifikasi.

## Artefak

- `train.jsonl`, `validation.jsonl`, `test_candidate.jsonl`: revisi lengkap, sekitar 22,1 MB total.
- `repairs.jsonl`: ledger perubahan 517 ID, metode, gold sebelum/sesudah, serta penanda flag awal.
- `semantic_cards.jsonl`: 25 kartu pertanyaan, penjelasan, skenario dan kebutuhan fakta, berlandaskan unit snapshot.
- `manifest.json`: jumlah, checksum, distribusi, dan status. Assignment kelompok mewarisi `../full/split_groups.json`.
- `revise_candidate.ps1`: materializer data saja; menolak menimpa artefak yang sudah ada. Tidak perlu dijalankan kembali untuk membaca hasil.

## Pemeriksaan dan trade-off

- **PASS statis:** readback 2.000 JSONL dan target JSON; 2.000 ID dan pertanyaan unik exact; semua checksum file utama cocok; tidak ada ID yang berpindah split; konteks dan gold sesuai assignment; kutipan exact lookup tetap persis dari unit sumber; 266 flag awal dan tidak ada flag baru menurut replika regex; semua target masih berstatus pending review dan token count null. Ini bukan hasil validator resmi proyek.
- **Perbaikan semantik parsial:** 268 record menggunakan kartu semantik atau penjelasan klausa sumber; kartu menjadikan unsur, fakta yang hilang, dan skenario lebih spesifik. Klausa otomatis dapat mengulang sebagian isi pertanyaan; jawaban kutipan dan pasangan sumber yang dipilih berdasarkan kemiripan istilah masih perlu dibaca reviewer. Sebanyak 1.483 record mempertahankan Q&A baseline (termasuk pilot). Kualitas 2.000 record tidak dapat disimpulkan dari nol flag.
- **Trade-off:** jumlah kelompok gold train/validation/test turun dari 264/53/57 menjadi 249/52/40. Jumlah plain-language yang menyebut Pasal naik dari 25 menjadi 86 pada train dan dari 18 menjadi 26 pada test; penggantian sumber mengutamakan kompatibilitas rujukan, bukan keragaman bahasa. Exact duplicate question nol tidak menjamin bebas duplikasi makna. Distractor simulasi tidak membuktikan relevansi retrieval aktual.
- **Prompt:** satu versi system prompt kandidat; runtime tidak diubah dan kontrak keseluruhan belum diuji. Target pilot tidak direvisi selain system prompt salinan. Template user-message dan instruksi tetap perlu diperiksa sebelum promosi.
- **Token dan evaluasi:** 2.000 token count belum diukur. Test candidate belum dibekukan; kemiripan semantik dengan benchmark lama belum dinilai. Review manusia/ahli hukum, lisensi sumber, target semantik, token budget 1.024, dan validator resmi belum selesai. Jangan memakai test candidate untuk memilih checkpoint.

Materialisasi dilakukan sekali dengan PowerShell data-only, disertai pembacaan file untuk verifikasi. Tidak ada aplikasi, model, tokenizer, instalasi, retrieval, validator resmi, training, test proyek, atau build dijalankan. Tidak ada pengukuran SMART/TBW, sehingga ukuran file bukan pengukuran total write SSD.

**Keputusan:** kandidat revisi siap untuk review lanjutan, belum siap dipromosikan atau dilatih. Prioritaskan pemeriksaan 230 penggantian kutipan, pola berulang/tautologis, kebutuhan fakta spesifik, cakupan kelompok gold, dan penjelasan bahasa awam. Lakukan validasi tokenizer/runtime hanya setelah izin pemilik dengan lingkungan yang disepakati.
