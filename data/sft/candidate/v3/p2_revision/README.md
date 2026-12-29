# Pengecualian P1 dan review P2 — 19 Desember 2026

Kandidat virtual setelah review: **1.868 record** (train 1.506, validation 177, test_candidate 185). Masih draft dan `training_ready: false`.

| Keputusan | Jumlah |
|---|---:|
| Hold P1 dikeluarkan | 99 |
| P2 diperiksa | 265 |
| P2 direvisi | 67 |
| P2 dipertahankan | 188 |
| P2 dikeluarkan | 10 |
| Konsumen sumber bermasalah lainnya dikeluarkan | 23 |
| Total dikeluarkan dari 2.000 record | 132 |

Sepuluh pengecualian P2 terdiri dari delapan record yang bergantung pada sumber bermasalah dan dua penjelasan Pasal 408/409 tanpa konteks pengecualian relevan Pasal 410. Pemeriksaan dependensi menyeluruh juga mengeluarkan 23 konsumen lain dari sembilan chunk bermasalah yang telah diidentifikasi pada P1. Ini merupakan penelusuran dependensi, bukan klaim review semantik ulang seluruh record di luar P1/P2.

Revisi P2 memperjelas pertanyaan dan unsur pembatas, memperbaiki dua klarifikasi periode penerbangan, mempersempit empat daftar sitasi kutipan pada chunk yang benar-benar dikutip, serta menyelaraskan dua permintaan kutipan dengan seluruh ayat yang ada pada jawaban. Sumber pendamping tetap berada dalam konteks, dengan peran non-gold ketika tidak dikutip. Metadata `source_articles` dipertahankan sebagai provenance/pengelompokan split; bukan klaim bahwa semua pasal tersebut dikutip jawaban.

Kesamaan sumber saja bukan alasan menghapus record: definisi, batas penerapan, hipotesis, dan permintaan klarifikasi dapat melatih perilaku berbeda. Pencarian duplikasi kutipan mensyaratkan jawaban literal dan konteks identik; tidak ditemukan pasangan yang memenuhi seluruh syarat tersebut. Contoh `needs_facts` tetap dipertahankan bila dasar hukumnya memadai dan pertanyaan klarifikasinya relevan. Dua blocker P2 historis diperiksa pada versi hasil perbaikan P1 dan masuk hitungan 265, bukan blocker baru.

## Artefak dan penerapan

- `review_ledger.jsonl`: keputusan individual untuk semua 265 record P2.
- `field_patch.jsonl`: 67 perubahan dengan fingerprint sebelum/sesudah.
- `exclusions.jsonl`: 132 tombstone; tidak menghapus arsip historis.
- `plans.psv`: keputusan editorial; referensi batch menggunakan indeks baris mulai nol.
- `summary.json`, `manifest.json`: jumlah, batas pemeriksaan, dan hash.
- `candidate.py`: pembaca virtual, memverifikasi hash parent dan artefak anak.
- `review.py`: reproduksi keputusan dan pemeriksaan; `python -B data/sft/candidate/v3/p2_revision/review.py`.

Urutan: parent P1 beserta overlay/field patch → patch P2 → keluarkan tombstone → rebase hash snapshot. Untuk pembacaan dengan fingerprint historis, gunakan `candidate()`. Untuk record dengan hash snapshot sumber koreksi yang konsisten, gunakan `candidate(rebase_snapshot=True)`; rebase selalu dilakukan setelah verifikasi fingerprint, tidak sebelumnya. Tidak ada split penuh yang ditulis, snapshot RAG aktif diubah, indeks dibangun, atau dataset final dipromosikan.

Pemeriksaan yang lulus: kelengkapan keputusan, replay seluruh patch, hash/isi konteks dalam prompt, kesesuaian kutipan P2, keunikan pertanyaan, isolasi pasal antar-split, record lain yang bertahan tidak berubah, dan tidak ada dependensi pada daftar chunk bermasalah yang diketahui. Pemeriksaan ini tidak membuktikan seluruh sumber bebas kesalahan.

Review ini didelegasikan kepada AI oleh pemilik. Review hukum independen, validasi budget token, evaluasi retrieval/runtime, dan penyelesaian overlap benchmark lama belum selesai. Tidak menjalankan model, training, instalasi atau unduhan. Ukuran artefak bukan pengukuran write fisik SSD maupun write amplification.
