# Dataset RAG KUHP — Snapshot v2

**Tanggal snapshot hukum:** 15 Desember 2026
**Sumber paket:** repo `KUHP_RAG_Dataset`, commit `52d50f14eeb37723d68b4823086869054aaa2fe2`.

## Fungsi dan cakupan

Paket ini adalah korpus yang dibaca aplikasi Asisten KUHP Lokal. Snapshot mencakup UU No. 1 Tahun 2023, perubahan UU No. 1 Tahun 2026 yang mengubah KUHP, tiga putusan final MK yang diperiksa, serta dua pemberitahuan penghapusan pasal. Detail sumber dan tanggal berlaku ada di `manifest.json`.

Paket memuat 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.928 chunk retrieval. Seluruh 1.759 target pada scope v2 tercatat `verified_source`. Dua pasal dan lima unit Penjelasan Pasal 240 ditandai tidak mempunyai kekuatan hukum mengikat.

Snapshot bukan korpus seluruh hukum pidana Indonesia atau sertifikasi nasihat hukum. Review sumber tercatat single-pass. Validator paket memeriksa integritas, provenance, konsolidasi, dan cakupan artefak; validator tidak membuktikan bebas seluruh salah ekstraksi atau tafsir hukum.

## Isi folder

- `chunks.jsonl`: potongan retrieval dengan sitasi, status hukum, provenance, dan relasi efek; dipakai langsung saat pencarian.
- `current_articles.jsonl` dan `current_explanations.jsonl`: record induk untuk menelusuri bunyi pasal dan penjelasan.
- `legal_effects.jsonl`: catatan putusan/penghapusan yang ditautkan oleh chunk.
- `manifest.json`: scope, sumber, tanggal, jumlah, hash, dan batas snapshot.
- `validation.json`: hasil validator paket sumber; status `PASS`.
- `SCHEMA.md`: skema field dan aturan ingest.
- `index/vectors.npy` dan `index/manifest.json`: matriks semantik yang cocok dengan hash chunk dan dipakai aplikasi bersama BM25.

PDF, kandidat OCR, ledger review lengkap, dan bukti visual tidak disalin. Semua itu tetap di repo dataset asal untuk audit atau membangun ulang snapshot; runtime aplikasi tidak membutuhkannya.

## Integritas

- SHA-256 `chunks.jsonl`: `472a45b62382e7d57ac747139c5402fc933b3474b520eeeb18abccfb9100b40a`.
- SHA-256 `index/vectors.npy`: `965be2ee72ba7b9cf6c9a55178faf62392078c1052d6aa37142f4e836b299126`.
- Indeks berisi 1.928 vektor berdimensi 384 dan mencatat hash snapshot serta hash bobot embedding.

Jangan edit berkas output langsung. Untuk snapshot baru, perbarui paket dari repo dataset asal, jalankan validator sumber di sana, bangun ulang indeks aplikasi, lalu cocokkan hash sebelum mengganti bundle ini.

## Clone dan bobot model

Data hukum dan indeks sudah ada di repo LLM ini. Bobot model tidak ikut Git karena ukurannya besar dan diabaikan oleh `.gitignore`. Untuk memakai indeks ini, unduh embedding model yang sama ke `.models/multilingual-e5-small`:

```powershell
hf download intfloat/multilingual-e5-small --revision 614241f622f53c4eeff9890bdc4f31cfecc418b3 --local-dir .models/multilingual-e5-small
```

Qwen3-4B juga perlu diunduh untuk demo LLM. Gunakan revisi `1cfa9a7208912126459214e8b04321603b3df60c` agar baseline model dapat direproduksi. Bobot kedua model disimpan lokal, bukan di repo.

## Redistribusi

README paket sumber menyatakan lisensi dataset belum ditetapkan. Tinjau status lisensi sebelum menerbitkan repo ini secara publik. Sumber resmi dan hash PDF tercatat di `manifest.json`.
