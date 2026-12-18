# Audit data SFT behavior v2 dan kegagalan A/B

**Tanggal:** 18 Desember 2026. **Run yang ditinjau:** `776c2996-f250-4229-8543-0b542ceebb82`. **Cakupan:** pemeriksaan struktur dataset, konteks training dibanding konteks evaluasi, hasil raw dua kasus behavior, metrik citation heldout, dan cara pemilihan adapter. **Perubahan data/training:** tidak ada.

## Kesimpulan audit

Dataset final v2 **lulus validasi deterministik dan keterikatan bukti**, tetapi itu tidak membuktikan target hukumnya telah ditinjau ahli. Audit ini tidak menemukan alasan untuk mengubah seluruh QnA sumber atau mengulang training sekarang. Audit menemukan satu ketidakselarasan nyata antara bentuk konteks training dan inferensi: hampir semua record SFT berisi satu chunk, sedangkan evaluator dan runtime mengambil lima chunk. Pada kasus `out_of_scope` yang gagal, lima distractor hasil retrieval tidak pernah dipakai sebagai konteks distractor pada contoh OOS train maupun validation.

Kasus `needs_facts` yang gagal pada base dan adapter menunjukkan pola kekurangan fakta penting yang belum digeneralisasi. Penurunan citation recall heldout juga banyak berasal dari model memilih ID bukti lain untuk nomor pasal yang sama; kecocokan hukumnya belum ditinjau manual. Jadi temuan saat ini mendukung **audit manusia dan, jika memang ada run baru, revisi terarah ke v3**, bukan penambahan acak atau penggandaan seluruh QnA.

## Bukti dataset dan batas validasi

| Pemeriksaan | Hasil |
| --- | --- |
| Manifest final v2 | SHA-256 `a3c0031dcd0606145935e66fee52e22a8de888aa39e5dedf05d7bcb760f3af55` |
| Train / validation | 1.165 / 161 record; train hash `4b2f5c6292158a725d6af4eab5c04cea2ad68f47d87cdc8a2e39c5b00a26ca60`; validation hash `564c03fe650a52aa41653f7675157901f970cf6080f8f3fa2e8b27691d9df591` |
| Validator v2 yang tersimpan | `audit/sft_behavior_v2/validation.json`: `PASS`, error 0, max 1.024 token, duplicate question 0, train/validation article overlap 0, semua target lolos schema/runtime validator dan ID bukti cocok dengan snapshot aktif |
| Sumber train | 965 `supported` hasil transformasi QnA v1, 100 sintetis `needs_facts`, 100 sintetis `out_of_scope`; 233 record v1 dikeluarkan karena melebihi budget token setelah prompt diperbarui |
| Provenance review | `owner_delegated_ai`; manifest menyatakan review manusia dan ahli hukum tidak dilakukan. Informasi lisensi distribusi QnA sumber masih unresolved. |

PASS di atas mencakup hash, schema, evidence ID, template/tokenizer, dan pemisahan pasal. Validator tidak memeriksa secara semantik apakah skenario/target merupakan penafsiran hukum yang tepat.

## Temuan 1 — panjang dan ragam konteks training tidak cocok dengan top-5 runtime

| Kategori | Train | Validation |
| --- | --- | --- |
| `supported` | 965/965 memakai 1 chunk | 131/131 memakai 1 chunk |
| `needs_facts` sintetis | 100/100 memakai 1 chunk bukti | 10/10 memakai 1 chunk bukti |
| `out_of_scope` sintetis | 80 memakai 1 distractor; 20 tanpa konteks | 10 memakai 1 distractor; 10 tanpa konteks |

Evaluator A/B mengambil `top_k=5`. Karena itu model diuji dengan lima potongan konteks untuk pertanyaan OOS, tetapi tidak pernah mendapat lima distractor sekaligus dalam data OOS v2. Ragam distractor juga sempit: 80 contoh train OOS memakai hanya 8 ID bukti berbeda (masing-masing 10 kali); 10 contoh validation noisy memakai 5 ID berbeda (masing-masing 2 kali). Lima ID yang terambil untuk `behavior-v2-oos-008` tidak muncul sebagai distractor di train/validation OOS.

Pertanyaannya adalah permintaan kreatif singkat (“Buatkan ucapan terima kasih singkat untuk guru musik.”). Train sudah berisi permintaan kreatif lain seperti pantun dan ide judul cerita; validation memuat ucapan ulang tahun. Jadi jenis tugas kreatifnya ada. Perbedaan yang lebih jelas adalah **lima distractor hukum sekaligus**. Adapter mengeluarkan status `out_of_scope`, tetapi menambahkan alasan Pasal 157 dan tiga ID bukti, padahal target v2 menetapkan evidence kosong untuk OOS. Runtime validator lalu menolak jawaban dengan `Out-of-scope answer must not cite irrelevant evidence`. Ini kegagalan mengikuti kontrak pada konteks yang lebih padat, bukan bukti bahwa label OOS pada record training keliru.

**Arah perbaikan bila disetujui untuk eksperimen baru:** bentuk record dengan campuran konteks top-5 yang realistis, termasuk beberapa bukti yang tidak relevan dan posisi distractor yang berubah-ubah; pertahankan target OOS tanpa citation. Jangan menambahkan kasus `behavior-v2-oos-008` mentah ke train; buat permintaan baru untuk benchmark independen.

## Temuan 2 — contoh `needs_facts` terbatas pada sedikit pola

100 contoh train `needs_facts` dibangun dari 10 kelompok pasal: dua skenario fakta belum lengkap per pasal dan lima rumusan pertanyaan untuk tiap skenario. Validation memakai lima kelompok pasal lain dan dua skenario per pasal. Semua contoh memakai satu chunk dan target meminta dua fakta yang hilang.

Kasus `behavior-v2-needs-006` menguji Pasal 589 pada kelompok pasal heldout, sehingga memang tidak seharusnya muncul di train. Base dan adapter sama-sama menjawab `supported`; keduanya mengutip evidence yang benar, tetapi menyimpulkan fakta yang diberikan sudah cukup. Teks resminya mensyaratkan keterangan yang diketahui palsu serta bahaya terhadap keselamatan pesawat dalam penerbangan. Pertanyaan menyebut informasi belakangan diketahui tidak benar, tetapi tidak menyatakan bahwa pemberi tahu sudah mengetahui kepalsuan itu atau bahwa keselamatan penerbangan terancam. Dengan demikian target `needs_facts` tampak konsisten dengan unsur yang tertulis, meski target benchmark sendiri belum direview ahli. [Naskah resmi BPK, UU 1/2023 Pasal 589](https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=230).

Reason model menyebut dua unsur tersebut, sementara status/summary tetap menyatakan `supported` dan fakta cukup. Ini menunjukkan model dapat mengambil unsur dari evidence tanpa menggunakannya untuk mengecek kelengkapan fakta dalam pertanyaan. Kegagalan yang sama pada base dan adapter berarti satu kasus ini belum menunjukkan bahwa fine-tuning merusak perilaku; ia menunjukkan target v2 belum mengubah generalisasi pola tersebut.

**Arah perbaikan bila ada v3:** perluas jenis unsur yang hilang (misalnya pengetahuan/maksud, akibat, status pelaku, dan kondisi perbuatan), variasikan jumlah serta bentuk pertanyaan, dan nilai kategori `needs_facts` secara terpisah. Jangan menyalin test article 589 ke training; gunakan kasus baru yang dibuat dan direview manusia.

## Temuan 3 — citation recall heldout memakai pencocokan ID persis

Pada metrik evaluator, base menghasilkan 168 citation dengan 140 ID gold cocok; adapter menghasilkan 154 citation dengan 128 ID gold cocok. Precision hampir sama (83,33% vs 83,12%), sedangkan recall turun (94,59% vs 86,49%). Pemeriksaan pasangan raw menemukan 20 kasus adapter yang tidak mencantumkan ID gold persis tetapi mengutip ID retrieved lain dengan nomor pasal yang sama: 19 berupa chunk penjelasan dan satu berupa chunk legal-effect. Semua ID alternatif ada di konteks top-5. Metric evaluator membandingkan ID secara persis (`cited_evidence_ids` dengan `expected_evidence_ids`); ia tidak memutuskan apakah chunk alternatif itu mendukung jawaban.

Karena itu penurunan recall adalah sinyal audit sitasi, tetapi belum membuktikan 20 citation tersebut salah secara substantif. Reviewer perlu membandingkan teks chunk alternatif dengan pertanyaan dan jawaban, lalu menentukan apakah gold benchmark harus menerima daftar ID pendukung lain pada benchmark versi baru. Jangan melonggarkan validator aplikasi atau mengubah benchmark v2 secara retroaktif.

## Temuan 4 — checkpoint dipilih dari loss gabungan, tanpa skor per perilaku

`SFTTrainer` mengevaluasi seluruh 161 validation record pada akhir epoch. Callback menyimpan adapter terbaik berdasarkan `eval_loss` gabungan; tidak ada metrik status/citation per kategori untuk pemilihan checkpoint. Validation terdiri dari 131 `supported`, 10 `needs_facts`, dan 20 `out_of_scope`. Best adapter step 292 berarti loss gabungan validation terendah pada run, bukan bukti bahwa ketiga perilaku sama-sama membaik.

Untuk run berikutnya, laporkan status accuracy dan validation failure untuk tiap kategori sebagai evaluasi model yang terpisah dari loss. Jika kebijakan checkpoint hendak berubah, tetapkan aturan pemilihan sebelum membuka benchmark test baru.

## Sumber dan batas audit

- Run/raw/metrics: `results/evaluation/colab_behavior_v2_776c2996/`.
- Dataset validation/build audit: `audit/sft_behavior_v2/`.
- RAG chunks: `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`; manifest RAG menyatakan snapshot 2026-12-15 mengonsolidasikan perubahan KUHP terkait UU 1/2026. JDIH BPK juga mencatat UU 1/2023 diubah dengan UU 1/2026: [halaman resmi BPK](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023).
- Scope ini menilai struktur, pola konteks, label yang dipakai benchmark, dan metadata run; bukan review hukum penuh atas 1.165 contoh train atau audit lisensi lengkap.
- Benchmark 148 kasus dan behavior 30 kasus kini sudah dievaluasi dan dibuka untuk diagnosis. Pertahankan file frozen, tetapi untuk klaim perbandingan independen pada training berikutnya buat benchmark fresh; jangan memasukkan exact test prompts ke train.

## Rekomendasi

1. **Belum perlu mengulang fine-tune sekarang.** Pertama minta review manusia/ahli atas status `needs_facts` artikel 589, contoh OOS dengan lima distractor, dan 20 sitasi alternatif yang tidak cocok ID gold.
2. Jika review mengonfirmasi pola yang memang harus diperbaiki, susun `final-v3` terpisah: samakan jumlah/keragaman konteks dengan top-5 runtime, perluas pola missing-fact, dan pastikan output OOS tanpa citations pada beberapa konteks tak relevan. Pertahankan v2 sebagai arsip.
3. Buat validation dan benchmark behavior baru sebelum run; jangan gunakan kasus behavior-v2 yang sudah dibuka sebagai test independen. Pilih checkpoint berdasarkan aturan kategori yang ditetapkan di muka, bukan hanya token loss gabungan.
4. Jangan ubah QnA legal atau menyatakan target hukum “benar” tanpa review sumber manusia/ahli.
