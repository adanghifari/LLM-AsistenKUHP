# Kartu data — Dataset RAG KUHP

**Nama tampilan:** Dataset RAG KUHP
**Versi teknis:** snapshot v2
**Status:** tersedia sebagai korpus runtime aplikasi di data/rag/v2/.

## Ringkasan isi

Snapshot memuat 623 record pasal, 937 record penjelasan, 5 efek hukum, dan 1.929 chunk retrieval. Hash chunks aktif: 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe. Validator paket sumber mencatat PASS. Seluruh 1.759 target dalam scope v2 tercatat verified_source.

## Sumber dan provenance

Paket runtime berasal dari repo KUHP_RAG_Dataset, commit 52d50f14eeb37723d68b4823086869054aaa2fe2. Snapshot, manifest, validation, skema, dan indeks lokal berada di data/rag/v2/. PDF sumber, kandidat OCR, ledger audit utama, gambar bukti visual, dan bahan rebuild tetap berada di repo dataset sumber. Repo ini hanya menyimpan ringkasan adjudikasi visual terpilih di audit/full_corpus_v1/visual_review_v3/, tanpa gambar sumber dan tanpa promosi status.

Di luar paket RAG ini masih ada berkas prototipe lama (8 pasal curated, 33 kandidat, dan 12 pertanyaan diagnostik). Berkas tersebut tidak dimuat oleh aplikasi default dan bukan bagian dari snapshot v2.

## Kegunaan

Dataset dipakai aplikasi untuk mencari pasal dan menyediakan bukti kepada model saat menjawab. Isinya bukan dataset Q&A untuk fine-tuning dan tidak melatih bobot model.

Dataset Q&A final tersedia untuk tahap training: 1.181 train dan 148 validation. Heldout 148 kasus tetap pada benchmark A/B dan tidak ada test.jsonl di folder trainer. Kurasi memakai owner_delegated_ai; bukan review manusia/ahli hukum. Training belum dijalankan.

## Batas dan penggunaan

- Snapshot bertanggal dan cakupannya bukan seluruh hukum pidana Indonesia.
- Review sumber pada paket tercatat single-pass; status PASS validator memeriksa integritas/provenance/paket, bukan jaminan bebas seluruh kesalahan ekstraksi atau tafsir.
- Dua pasal dan lima unit Penjelasan Pasal 240 ditandai tidak mempunyai kekuatan hukum mengikat sesuai catatan paket.
- Tinjau README paket, manifest, validation, dan skema pada data/rag/v2/ sebelum memakai atau memperbarui snapshot.

Panduan status dan urutan proyek ada di ../docs/PRE_FINETUNING_READINESS.md.
