# Penutupan hold P0 - snapshot koreksi terisolasi

**Tanggal:** 19 Desember 2026. **Status:** `corrected_draft_not_active_index_rebuild_and_upstream_sync_pending`. `training_ready=false`.

Pemilik menyetujui empat koreksi pada 16 ID hold P0. Versi ini menutup lima hold sumber **di draf**, bukan pada snapshot yang dipakai aplikasi. Snapshot aktif dan indeks lama harus tetap berpasangan; tidak ada perubahan ke `data/rag/v2/`, repo sumber, benchmark, atau dataset final. Repo sumber tersedia untuk dibaca tetapi berada di luar workspace tulis; builder dan ledger sumber harus disinkronkan sebelum promosi. Tidak ada P1/P2 semantic review.

## Bukti koreksi

PDF `KUHP_RAG_Dataset/sources/UU Nomor 1 Tahun 2023.pdf` mempunyai SHA-256 `975fc86cfa63204ee21810cb7a99918c3a16b5fd47e58dadd9562c5ff3f1dfa0`, cocok dengan manifest snapshot. Lima render 200 DPI dari `audit/full_corpus_v1/drafts/session_02_evidence/` ditinjau visual; hash setiap image cocok dengan ledger review sumber yang tercatat. Review ini ditargetkan pada koreksi, bukan review hukum independen seluruh pasal.

| Pasal | Halaman PDF | Koreksi | Ordinal |
|---|---|---|---|
| 410 | 140 | Hapus judul bagian berikutnya dari akhir ayat (3) | 119, 236 |
| 519 | 180-181 | Hapus judul bagian berikutnya; kembalikan titik pada penanda huruf `b.` sesuai gambar p.181 (tambahan kecil pada chunk yang sama) | 261 |
| 530 | 184 | Hapus judul bagian berikutnya dari akhir norma | 267 |
| 562 | 194 | `Ikpal` menjadi `Kapal` | 281 |

Ledger [source_patch_ledger.jsonl](source_patch_ledger.jsonl) memuat referensi audit lama, hash before/after, operasi spesifik, dan hash bukti gambar. Koreksi pada empat record induk mengharuskan tujuh record chunk berubah, tetapi hanya empat teks embedding yang berubah; tiga lainnya hanya menyesuaikan hash/provenance induk. Offset UTF-16 diverifikasi terhadap teks induk baru. ID, locator, sitasi, halaman, status hukum, dan tanggal snapshot dipertahankan. Tidak ada perubahan angka sanksi. Semua baris chunk dan artikel lain identik byte-for-byte.

## Hasil SFT

| Pemeriksaan | Hasil |
|---|---:|
| Hold P0 ditelaah | 16 |
| Hold sumber tersisa pada draf terkoreksi | 0 |
| Hold sumber pada snapshot aktif yang belum dikoreksi | 5 |
| Record dengan context yang perlu rebase | 56 |
| Overlay total | 67 |
| Record di luar 16 hold: hanya mekanis context/hash | 51 |
| Target di luar hold yang terindikasi masih memuat artefak sumber lama | 9 (ditunda) |
| Jumlah virtual train/validation/test_candidate | 1600/200/200 |
| Duplikasi pertanyaan identik | 0 |

Overlay merupakan pengganti record berdasarkan ID pada `semantic_revision`, bukan split mandiri. Draf virtual memakai SHA-256 chunk baru pada **semua** 2.000 record; untuk menghemat write, hanya 67 record pengganti ditulis. 1.933 lainnya hanya perlu rebase field `snapshot_chunks_sha256` saat materialisasi yang disetujui nanti. SHA-256 split virtual dihitung tanpa menulis split. Pertanyaan, target, label, system prompt, dan split di luar 16 hold tidak diubah. Sembilan flag non-hold dicatat tanpa rewrite pada [deferred_target_flags.jsonl](deferred_target_flags.jsonl).

## Artefak

- [current_articles.corrected.jsonl](current_articles.corrected.jsonl) dan [chunks.corrected.jsonl](chunks.corrected.jsonl): dua file kandidat sumber lengkap (623/1929 record). File penjelasan dan efek tidak berubah; hash tertaut pada manifest. Ini **bukan** paket runtime siap pakai.
- [source_patch_ledger.jsonl](source_patch_ledger.jsonl): empat operasi koreksi induk append-only.
- [record_overlay.corrected.jsonl](record_overlay.corrected.jsonl): 67 record pengganti dengan context dan prompt konsisten.
- [hold_closure_ledger.jsonl](hold_closure_ledger.jsonl): 16 keputusan; lima `resolved_in_corrected_draft`, sebelas keputusan sebelumnya tetap berlaku.
- [manifest.json](manifest.json): hash input dan output, rebase rule, hitungan, status rilis.
- [apply.py](apply.py): materializer stdlib, tanpa model, jaringan, atau indeks; tulis hanya draf. Jalankan kembali hanya bila perlu.

**Gerbang:** verifikasi statis lulus (hash sumber dan gambar, offset/provenance, ID, split, prompt/context/gold, hash output, duplikasi). Review semantik/legal independen, sinkronisasi builder/ledger upstream, rebuild indeks, validator sumber/runtime, token, dan review P1/P2 belum dilakukan. Indeks lama menunjuk SHA-256 snapshot lama dan tidak boleh dipasangkan dengan chunk baru. Jangan training atau memakai draf ini untuk runtime, checkpoint selection, atau benchmark. P1/P2 belum dimulai.
