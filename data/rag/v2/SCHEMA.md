# Skema data — KUHP RAG Snapshot v2

**Versi format:** 2
**Snapshot:** 2026-12-15
**Encoding:** UTF-8 JSON Lines; satu objek JSON per baris.

Gunakan `chunks.jsonl` untuk retrieval/embedding. `current_articles.jsonl`, `current_explanations.jsonl`, dan `legal_effects.jsonl` adalah record induk/pendukung untuk audit dan tampilan detail.

## File dan hubungan record

| File | Record | Kunci utama | Hubungan |
| --- | --- | --- | --- |
| `current_articles.jsonl` | Bunyi pasal snapshot | `document_id` | Satu atau lebih chunk ber-ID `document_id` sama. |
| `current_explanations.jsonl` | Bunyi penjelasan snapshot | `document_id` | Satu atau lebih chunk ber-ID `document_id` sama. |
| `legal_effects.jsonl` | Dampak putusan/penghapusan | `effect_id` | Chunk pasal/penjelasan menautkan efek melalui `related_legal_effect_ids`. |
| `chunks.jsonl` | Unit retrieval | `chunk_id` | Chunk efek memakai `effect_id` sebagai `document_id`. |

## Field inti

### Pasal dan penjelasan

| Field | Makna |
| --- | --- |
| `document_id` | ID stabil record, mis. `KUHP:current:pasal-599A`. |
| `record_type` | `statute_article` atau `statute_explanation`. |
| `law_id` | Identitas korpus hukum, umumnya `UU-1-2023`. |
| `article` | Nomor pasal sebagai string; dapat berakhiran huruf seperti `599A`. |
| `text` | Bunyi sumber yang disusun untuk snapshot setelah normalisasi dalam manifest. |
| `text_sha256` | SHA-256 UTF-8 atas `text`. |
| `review_status` | Status pemeriksaan teks. Record paket v2 berstatus `verified_source`; ini bukan jaminan bebas kesalahan. |
| `legal_status` | Status berlaku per tanggal snapshot. `in_force_as_of_snapshot` untuk norma yang tercatat berlaku; `not_in_force_as_of_snapshot` untuk teks yang tidak mempunyai kekuatan hukum mengikat. Status parsial/bersyarat juga dapat disertai melalui efek hukum terkait. |
| `source_law_id` / `source_sha256` | Identitas dan hash PDF sumber bunyi. Dapat berbeda dari `law_id` untuk pasal yang diubah. |
| `source_pdf_pages` | Nomor halaman PDF 1-based, bukan nomor cetak pada halaman. |
| `source_unit_id` | ID unit sumber data kurasi. |
| `source_evidence_ref` | Referensi repo-relatif ke ledger dan ID review. |
| `citation_label` / `citation_urls` | Label sitasi dan URL resmi sumber. |
| `amendment_item` | Metadata butir perubahan UU 1/2026 atau `null`. |
| `context` | Konteks pasal/ayat/huruf untuk penjelasan. |
| `context_mapping_status` | Status pemetaan penjelasan ke norma. |
| `manual_visual_correction_id` | ID overlay koreksi manual jika diterapkan. |

### Efek hukum

`record_type` adalah `constitutional_court_effect` atau `repeal_notice`. Record memuat `effect_id`, `article_ref`, opsional `affected_provisions`, `legal_effect`, `legal_status`, `text`, `review_status`, `official_sources`, dan label sitasi. `legal_status` pada record efek menerangkan status catatan efek tersebut; status norma sumber tetap dibaca dari record/chunk pasal dan `affected_provisions`. Putusan dapat membatalkan seluruh norma, membatalkan sebagian, atau memberi tafsir bersyarat. Jangan menyimpulkan satu jenis efek dari teks pasal saja.

### Chunk retrieval

| Field | Makna |
| --- | --- |
| `chunk_id` | ID unik potongan retrieval. |
| `document_id`, `record_type`, `law_id`, `article` | Identitas unit hukum dan tipenya. |
| `retrieval_eligible` | Boolean kelayakan teknis retrieval. Tidak menggantikan pemeriksaan `legal_status`. |
| `locator` | Posisi, mis. `type`, `paragraph` (ayat), `letter` (huruf), dan bagian. |
| `text` | Teks embedding; memuat label, kutipan, dan bila perlu catatan efek hukum. |
| `source_excerpt` | Bunyi sumber pada rentang chunk, tanpa prefiks sitasi/catatan overlay. |
| `source_char_start` / `source_char_end` | Rentang 0-based half-open JavaScript `String.slice` (UTF-16 code units). |
| `source_text_sha256` | Hash teks induk dasar offset/excerpt. |
| `citation` | `label`, `official_urls`, `pdf_pages`, `source_law_id`, dan `source_sha256`. |
| `source_evidence_ref` | Referensi audit bunyi chunk; bisa `null` untuk efek hukum tertentu. |
| `review_status` / `legal_status` | Status pemeriksaan sumber dan keberlakuan pada snapshot; jangan digabung atau dibuang. |
| `related_legal_effect_ids` | ID efek hukum terkait. Pertahankan pada ingest, prompt, dan UI. |

## Aturan ingest

1. Gunakan `text` untuk retrieval dan simpan semua metadata termasuk `legal_status` serta `related_legal_effect_ids`.
2. Tampilkan sitasi hanya dari metadata `citation`; jangan mengarang nomor pasal, URL, atau halaman.
3. Jika `legal_status` bernilai `not_in_force_as_of_snapshot`, jangan sajikan bunyi sumbernya sebagai norma berlaku. Untuk efek parsial/bersyarat, tampilkan catatan putusan terkait.
4. Jangan menghapus atau menggabungkan provenance saat mengubah chunking.
5. Jika chunk berubah, bangun ulang indeks dan cocokkan hash chunk di manifest indeks dengan manifest snapshot.
6. Untuk perubahan format, ubah builder dan validator bersama, naikkan `format_version`, dokumentasikan migrasi, dan pertahankan backward compatibility yang diperlukan.

JSON Schema machine-readable belum disediakan. Kontrak saat ini dinyatakan di builder, validator, dan dokumen ini; pembuatan JSON Schema menjadi pekerjaan integrasi berikutnya.
