# Review 16 hold P0 — overlay terpisah

**19 Desember 2026. Status:** `draft_blocked_source_corrections_and_independent_review`. P1/P2 tidak dikerjakan. `training_ready=false`.

Input: [semantic_revision](../semantic_revision/README.md) dengan manifest dan worklist terpin SHA-256. Semua 16 ID ditelaah; 12 mendapat record pengganti, empat mempertahankan target yang sebelumnya sudah bersih. Overlay, bukan split mandiri, dipilih untuk menghindari penulisan ulang sekitar 22 MB dan menjaga versi asal. Tidak mengubah snapshot kanonis, indeks, benchmark, dataset final, atau split asal.

| Hasil telaah | Jumlah | Ordinal |
|---|---:|---|
| Rujukan/kelengkapan diperbaiki (pending review independen) | 8 | 122, 130, 135, 239, 247, 249, 252, 266 |
| Pertanyaan dipersempit dan evidence memadai (pending review independen) | 3 | 105, 121, 238 |
| Hold sumber, belum tertutup | 5 | 119, 236, 261, 267, 281 |

### Keputusan penting

- 105: salinan resmi [BPK halaman 121](https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=121) memiliki redaksi ayat (2) yang sama ambigu. Tidak menebak interpretasi; Q&A diganti menjadi ayat (1) saja. Pertanyaan pengecualian lama tidak dipertahankan.
- 121/238: `ayat-1:part-3` adalah lanjutan ayat (2), bukan ayat (1). Gold diganti ke `ayat-1:part-1` utuh. Cacat locator/segmentasi chunk lama tetap perlu audit RAG; tidak dipakai sebagai gold kedua record ini.
- 122/239, 130/247, 135/252, 249, 266: ayat yang dirujuk ditambahkan dari snapshot yang sama, termasuk pengecualian dan batas relevan. Dua record 477 kehilangan masing-masing satu konteks non-gold terakhir agar maksimum lima konteks tetap dipertahankan; daftar ID tercatat di ledger.
- 119/236, 261, 267: judul bagian berikutnya bukan norma pasal; target sudah mengecualikannya. Sumber masih memuat judul tersebut. BPK [halaman 140](https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=140) dan [184](https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=184) mengonfirmasi batas 410 dan 530 melalui hasil pencarian salinan resmi; untuk 519 konteks lokal [halaman 180–181] dan [salinan sekunder DDTC](https://perpajakan.ddtc.co.id/id/sumber-hukum/peraturan-pusat/undang-undang-1-tahun-2023) cocok, tetapi halaman PDF BPK tidak dapat dibuka langsung. Verifikasi visual masih diperlukan sebelum patch kanonis.
- 281: ayat (1) ditambahkan; salinan resmi [BPK halaman 194](https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=194) dan JDIH Setneg menunjukkan `Kapal`, bukan `Ikpal`. Koreksi diusulkan, tidak diterapkan ke chunk. Lima hold tetap memblokir promosi.

### Artefak

- [`record_overlay.jsonl`](record_overlay.jsonl): 12 record utuh, key `id`; bukan dataset training. Empat hold lain tetap identik.
- [`review_ledger.jsonl`](review_ledger.jsonl): keputusan 16 ID, pertanyaan/target/evidence sebelum-sesudah.
- [`source_correction_proposals.jsonl`](source_correction_proposals.jsonl): empat usulan chunk untuk lima hold, belum diterapkan. Perubahan canonical memerlukan verifikasi ledger/offset/hash, rebuild indeks serta validasi downstream; tidak cukup mengedit teks JSONL.
- [`remaining_source_holds.jsonl`](remaining_source_holds.jsonl): lima record yang menunggu sumber.
- [`manifest.json`](manifest.json), [`review.py`](review.py): hash, hitungan, materialisasi overlay data-only.

Verifikasi statis: input hash cocok, 2.000 ID unik, 12 record pengganti tepat dalam train, 1.988 tidak diganti, distribusi split tetap 1.600/200/200, nol duplikasi pertanyaan identik; status/ID/split dan system prompt dipertahankan, gold tambahan dari artikel/snapshot yang sama. Tidak dilakukan pemeriksaan semantik/legal independen, tokenizer, retrieval, aplikasi, training, atau validasi runtime. Jangan gunakan overlay sebagai split training. Tahap P1/P2 ditahan.

## Tindak lanjut yang disetujui (19 Desember 2026)

[Final source patch](final_source_patch/README.md) menyimpan koreksi visual empat chunk dalam snapshot draf terpisah dan menyelaraskan evidence seluruh 16 hold. **Hold sumber draf 0/16**, snapshot aktif masih memiliki lima hold sumber; indeks tidak dibangun ulang. Sembilan flag target di luar worklist dicatat untuk tahap berikutnya, bukan direvisi. Manifest historis dan worklist di folder ini dipertahankan untuk reproduksibilitas.
