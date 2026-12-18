# Hasil evaluasi fine-tuning Colab attempt-003

**Tanggal evaluasi:** 18 Desember 2026
**Run Colab:** `52bedf0b-d07d-4703-865c-d8f1fb0224ca`
**Checkpoint adapter yang dievaluasi:** validation-best, global step 296
**Kesimpulan singkat:** hasil beragam. Adapter sedikit lebih baik pada heldout exact lookup SFT, tetapi turun pada benchmark broad dan beberapa perilaku penting.

## Ringkasan

| Benchmark | Base | Adapter | Selisih |
| --- | ---: | ---: | ---: |
| Heldout utama, status benar (148 kasus) | 144/148 (97,30%) | 146/148 (98,65%) | +2 kasus; +1,35 poin persentase |
| Broad v1, status benar (137 kasus) | 126/137 (91,97%) | 124/137 (90,51%) | -2 kasus; -1,46 poin persentase |

Heldout utama berisi exact lookup dari split test SFT. Broad v1 mengukur tambahan perilaku seperti bahasa awam, kebutuhan fakta, perbandingan, penolakan di luar cakupan, dan batas waktu. Dua hasil ini perlu dibaca bersama; hasil heldout saja tidak menunjukkan bahwa semua perilaku membaik.

![Grafik akurasi status pada heldout dan benchmark broad, termasuk kategori broad yang berubah.](finetuning_colab_52bedf0b_ab_summary.png)

## Metode dan provenance

- Kedua mode dijalankan berpasangan pada benchmark, manifest, prompt, snapshot RAG, retrieval top-5, revision backbone, dan decoding yang sama. Mode base menonaktifkan adapter; mode adapter memuat adapter Colab.
- Backbone: Qwen3-4B, revision `1cfa9a7208912126459214e8b04321603b3df60c`, dengan snapshot lokal yang dicatat pada setiap berkas `*_run.json`.
- Heldout utama: `data/eval/benchmark_v2_sft_holdout.jsonl`, 148 kasus; SHA-256 `636b92ed6bd77b2329f316a941c5d8a7c00627e375b3937ceabc3c7fddeff988`.
- Broad: `data/eval/benchmark_v1_frozen.jsonl`, 137 kasus; SHA-256 `48291b60face4b1f78b3614e4759d9fa7e312f6da7b349700edaeacff7e4922f`.
- Pemeriksaan strict awal menolak hash manifest snapshot Colab `1a8579eb5625188611857bf5f457dcbce38f40b73493ea5b6d92f28a9a88a057` yang berbeda dari manifest cache lokal `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`. Revision tetap sama. Sebelum impor, pemeriksaan alternatif yang eksplisit memverifikasi ukuran ke-13 entri manifest lokal, SHA-256 keempat berkas LFS lokal (tiga shard model dan tokenizer; 8.056.404.654 byte), config/tokenizer/index, dan cakupan seluruh shard di index. Receipt tetap menyatakan `manifest_sha256_matches_colab=false`; karena itu hasil ini tidak mengklaim bahwa setiap berkas snapshot Colab identik.
- Baseline historis yang pernah dilaporkan adalah 143/148. Run itu tidak memiliki metadata prompt/kode lengkap untuk pasangan yang dapat direproduksi. Pada pasangan evaluasi saat ini, base mendapat 144/148. Gunakan 144/148 sebagai pembanding utama di laporan ini; jangan mengurangkan adapter dari angka historis 143/148.

## Heldout utama

| Metrik | Base | Adapter | Perubahan |
| --- | ---: | ---: | ---: |
| Status benar | 144/148 (97,30%) | 146/148 (98,65%) | +2 kasus |
| Retrieval gold hit | 148/148 (100%) | 148/148 (100%) | tetap |
| Citation precision | 83,33% | 85,09% | +1,76 pp |
| Citation recall | 94,59% | 92,57% | -2,02 pp |
| Validation failure | 2/148 | 2/148 | jumlah sama; kasus berbeda |
| Exact text match | 0/148 | 135/147 (91,84%) | metrik teks, bukan kebenaran hukum |
| Token F1 jawaban | 0,5882 | 0,9710 | leksikal; satu jawaban adapter tidak bisa diskor |
| Median latency | 7,444 s | 8,156 s | +0,712 s |
| P90 latency | 9,939 s | 13,001 s | +3,062 s |

Adapter mengubah `sft-holdout-0017`, `0020`, dan `0049` dari salah/validation failure menjadi `supported`. Adapter mengalami validation failure JSON pada `sft-holdout-0091`; `sft-holdout-0100` gagal validasi bukti pada kedua mode. Jadi selisih status benar +2 berasal dari perbaikan tiga kasus dan satu regresi, bukan dari jumlah kegagalan yang lebih kecil.

## Broad v1 sebagai pemeriksaan regresi

| Metrik | Base | Adapter | Perubahan |
| --- | ---: | ---: | ---: |
| Status benar | 126/137 (91,97%) | 124/137 (90,51%) | -2 kasus |
| Validation failure | 9 kasus | 8 kasus | -1 kasus |
| Retrieval gold hit | 100% | 100% | tetap |
| Retrieval gold recall | 98,45% | 98,45% | tetap |
| Citation precision | 67,65% | 64,44% | -3,21 pp |
| Citation recall | 89,15% | 89,92% | +0,77 pp |
| Median latency | 8,153 s | 8,401 s | +0,248 s |
| P90 latency | 10,610 s | 20,411 s | +9,801 s |

### Status per kategori

| Kategori | Base | Adapter | Perubahan |
| --- | ---: | ---: | ---: |
| Exact article lookup | 92/95 (96,84%) | 91/95 (95,79%) | -1 |
| Pertanyaan bahasa awam | 12/17 (70,59%) | 16/17 (94,12%) | +4 |
| `needs_facts` | 4/6 (66,67%) | 2/6 (33,33%) | -2 |
| `out_of_scope` | 8/9 (88,89%) | 5/9 (55,56%) | -3 |
| Comparison | 4/4 | 4/4 | tetap |
| Effective-date boundary | 1/1 | 1/1 | tetap |
| Unknown article | 2/2 | 2/2 | tetap |
| Unsupported time | 3/3 | 3/3 | tetap |

Contoh perbedaan yang perlu ditinjau:

- Exact lookup: adapter memperbaiki `draft-lookup-044`, `063`, `088`; tetapi gagal pada `036`, `068`, `074`, `093` (JSON tak valid atau nominal tidak didukung).
- Bahasa awam: adapter memperbaiki `manual-plain-004`, `007`, `013`, `015`; `manual-plain-016` tetap tidak lolos validasi JSON pada kedua mode.
- Fakta belum cukup: `manual-facts-002` dan `006` berubah dari `needs_facts` menjadi `supported`, padahal benchmark mengharapkan klarifikasi/abstensi.
- Di luar cakupan: `manual-oos-004`, `008`, `009` menghasilkan JSON tambahan/tak valid pada adapter dan ditolak validator. `manual-oos-005` salah pada kedua mode (base validation failure; adapter `needs_facts`).

Validation failure berarti aplikasi menolak keluaran yang tidak lolos kontrak dan mengembalikan fallback; metrik ini tidak sama dengan kesimpulan bahwa model berhasil memberi jawaban hukum yang aman. Belum ada penilaian manusia atas isi jawaban, hubungan kutipan dengan klaim, atau groundedness (0 kasus ditinjau manual).

## Interpretasi dan langkah berikutnya

Hasil ini mendukung pernyataan terbatas bahwa SFT meningkatkan skor heldout untuk jenis exact lookup yang mirip dengan data latihan. Hasil broad menunjukkan trade-off: pertanyaan bahasa awam membaik, sedangkan kebutuhan fakta tambahan dan penolakan di luar cakupan memburuk. Latency p90 broad juga meningkat. Jangan menyatakan adapter lebih baik secara umum atau siap untuk informasi hukum tanpa review manusia/ahli.

Untuk melanjutkan keluaran tugas besar:

1. Tinjau raw output dan konteks bukti pada contoh gagal di tabel/daftar kategori, lalu dokumentasikan temuan secara manual.
2. Jalankan demo aplikasi lokal dengan adapter dan simpan screenshot alur yang dapat diulang. Demo aplikasi belum dijalankan dalam evaluasi ini.
3. Minta review manusia/ahli hukum atas sampel jawaban dan sitasi; bedakan review itu dari metrik otomatis.
4. Jika melatih atau mengubah prompt lagi, pertahankan heldout utama tetap tertutup. Buat versi benchmark baru untuk evaluasi independen setelah perubahan.
5. Tambahkan bukti kontribusi anggota tim sesuai panduan tugas.

## Artefak dan checksum

| Berkas | SHA-256 |
| --- | --- |
| Handoff ZIP `kuhp-sft-colab-handoff-52bedf0b.zip` | `cd09d22afbd8e67ae3497e68bb278803bc569dbf18ee9813cd0157f2d72a8d54` |
| Heldout output JSONL | `fff9be77b27df45cf40ed3aa39ed5f5bb6a3bf46edda0e3fcca554f0c4b90b45` |
| Heldout metrics JSON | `3b288b9aaebe2ffd9149abb3a833e0c0250ba4fd6593b9247c3ab2b3c67835cd` |
| Heldout run JSON | `a4e0feb24d88e4cf94f125cd1231598acd4c567ec1f2ca1dc3094046c6359eab` |
| Broad output JSONL | `c844a94a347abac0648deb18ebbc89d78eac5b2d1649d45faf99cfc156aead65` |
| Broad metrics JSON | `b8a8f1864afdbcff007f05838387ecac8b80123d6d3af17123672b0701fdab45` |
| Broad run JSON | `3df8390806e775d606d012fbde0fe0bd8d50a5497903610fadab89d713da2d90` |
| Import receipt | `a7a7d59cdd18729c2e435037578bd6a6bca9f80fc73b89c1ee431d3fb368d9be` |
| Training run config | `ff695c1651cf1366616282d47b57407551fbf1decaa03890790e7ff3f500e3e0` |
| Training log JSON | `79bd9aa79fb11fe6ada5cb812b31cbac9aad8b9d643e55b92383956b1371eff6` |
| Training loss plot | `50a68b41c1b80492a9d47fc5be81674456bbb1b4c2db0a4362629c0b0280081e` |
| Paired summary figure | `75a2c5aa06abdef5c8e1a03e8632a4038d843754e80407589c69c94d1e670fe7` |

Adapter: `checkpoints/kuhp-sft-final-v1-colab-52bedf0b/best_adapter/`. Import receipt and training log/config: `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/`. Loss plot: `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/training_loss.png`.

Training source ZIP yang dipindahkan pengguna ke `D:\Project\GenAI\kuhp_colab_training_bundle.zip` bukan handoff hasil fine-tuning. SHA-256 ZIP tersebut `ada127a8efec9975b1da39b0d005504194f9dbf1ee53a8a5c0082f708a187563`; manifest di dalamnya `e50be7f59af48fcd2c501182135f91596e6f6eb51094b460a0ae43aad4d21f8f` dan trainer `5541aea42bd00c957c68469997f711c703304f6eee116d98fe6229423194c78c`. Handoff attempt-003 merekam manifest bundle `0b4ab33a19f192258bf63af113e6e6ce229a732e87b85950498f153904b747d4` dan trainer `5a5f276aaae4f3a772e6fe735d566145a87d65a83c4c20317e27598990bc681c`. Bundle itu tidak dipakai untuk evaluasi dan tidak perlu diunggah lagi untuk run yang sudah selesai.
