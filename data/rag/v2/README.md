# Dataset RAG KUHP — Snapshot v2

Tanggal hukum snapshot: 15 Desember 2026.
Tanggal paket ini disalin dan diperiksa: 17 Desember 2026.

## Provenance sumber

Paket ini dibuat dari repo KUHP_RAG_Dataset pada HEAD 18a561d29f7b640f2e0f6ba317eb3b8efa969dfe, ditambah perubahan lokal yang belum di-commit saat snapshot dibangun. Perubahan itu mencakup overlay koreksi visual Pasal 474 dan rebuild snapshot. Karena itu, HEAD tersebut saja belum cukup untuk membangun ulang hash paket ini. Koreksi append-only tercatat di audit/recuration_v2/rag_snapshot_v2/PASAL_474_CORRECTION_ADDENDUM_2026-12-17.md dan ledger visual correction pada repo sumber. Sinkronkan commit koreksi dari repo dataset sebelum mengklaim rebuild dari riwayat Git.

## Fungsi dan cakupan

Paket ini adalah korpus yang dibaca aplikasi Asisten KUHP Lokal. Snapshot mencakup UU No. 1 Tahun 2023, hanya perubahan UU No. 1 Tahun 2026 yang mengubah KUHP, tiga putusan final MK yang ditelaah, dan dua pemberitahuan penghapusan pasal. Cakupan hukum dan tanggal berlaku dirinci di manifest.json. Sumber resmi: [UU No. 1 Tahun 2023 di BPK](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023) dan [UU No. 1 Tahun 2026 di BPK](https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026).

Paket berisi 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.929 chunk retrieval. Sebanyak 1.759 target dalam scope v2 tercatat verified_source. Dua pasal dan lima unit Penjelasan Pasal 240 ditandai tidak mempunyai kekuatan hukum mengikat. Validator sumber berstatus PASS dengan 26 pemeriksaan.

Koreksi visual Pasal 474 didasarkan pada halaman PDF 165–166 sumber resmi BPK. Tiga koreksi lokal diterapkan: kata “mengakibatkan” pada ayat (1), penanda ayat (2), dan kata “mengakibatkan” pada ayat (3). Koreksi memakai overlay append-only; sumber dan review historis tidak ditimpa. Rincian, hash bukti visual, dan hasil validasi ada di addendum pada repo dataset asal.

Snapshot bukan korpus seluruh hukum pidana Indonesia atau sertifikasi nasihat hukum. Review sumber tercatat single-pass. Validator memeriksa integritas, provenance, konsolidasi, dan cakupan artefak; validator tidak membuktikan seluruh hasil ekstraksi atau tafsir bebas kesalahan.

## Isi paket

- chunks.jsonl: potongan retrieval dengan sitasi, status hukum, provenance, dan relasi efek.
- current_articles.jsonl dan current_explanations.jsonl: record induk.
- legal_effects.jsonl: catatan putusan/penghapusan yang ditautkan ke chunk.
- manifest.json: scope, sumber, tanggal, jumlah, hash, dan batas snapshot.
- validation.json: hasil validator sumber.
- SCHEMA.md: skema field dan aturan ingest.
- index/vectors.npy dan index/manifest.json: embedding semantik yang dipakai bersama BM25.

PDF, bukti visual, ledger review lengkap, dan bahan rebuild tetap di repo dataset asal. Aplikasi runtime tidak membutuhkannya.

## Integritas

- SHA-256 chunks.jsonl: 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe.
- SHA-256 index/vectors.npy: 4573b695a660e5f9d492e2779dd4ee0cc9b2f52231b807c73e6c834716e2ad5c.
- Indeks berisi 1.929 vektor berdimensi 384 dan menunjuk hash korpus serta bobot embedding yang benar.

Jangan edit output snapshot langsung. Untuk rebuild, sinkronkan dulu perubahan yang tercatat di repo dataset asal, jalankan builder dan validator sumber, bangun indeks aplikasi, lalu cocokkan hash paket dan manifest.

## Model untuk clone baru

Data hukum dan indeks sudah ada di repo LLM ini. Bobot embedding tidak ikut Git; unduh intfloat/multilingual-e5-small pada revisi 614241f622f53c4eeff9890bdc4f31cfecc418b3 ke .models/multilingual-e5-small. Hash bobot yang cocok dengan indeks dicatat pada index/manifest.json. Qwen3-4B juga terpisah dari paket data; revisi yang dipakai proyek tercatat di PRD.md. Bobot model tidak dimuat atau dijalankan sebagai bagian dari audit snapshot ini.

## Redistribusi

Status lisensi dataset belum ditetapkan di repo sumber. Tinjau lisensi sebelum menerbitkan paket secara publik. Sumber resmi dan hash PDF tercatat di manifest.json.
