# Kandidat V3 — revisi semantik 331 record P0

**Tanggal:** 19 Desember 2026. **Status:** `draft_blocked_pending_semantic_and_source_review`; `training_ready=false`. Jangan gunakan split draf ini untuk training atau pemilihan checkpoint.

Iterasi ini mengikuti review semantik tujuh batch terhadap [`p0_rewrite`](../p0_rewrite/README.md). Pekerjaan terbatas pada 331 ID pada ledger P0. Kandidat sebelumnya, RAG, benchmark, serta dataset final tidak ditimpa.

## Hasil revisi

| Kategori | Dinilai | Target direvisi | Ditahan tanpa perubahan |
| --- | ---: | ---: | ---: |
| conceptual_explanation | 144 | 139 | 5 |
| incomplete_facts | 183 | 176 | 7 |
| plain_language | 4 | 4 | 0 |
| **Total** | **331** | **319** | **12** |

- 202 pertanyaan berubah; target summary dan reason berubah pada semua 319 record yang direvisi. 117 pertanyaan dipertahankan karena tidak membutuhkan rewrite tambahan.
- 176 kasus `needs_facts` yang direvisi memakai skenario sintetis dengan pertanyaan penerapan norma, disertai pertanyaan fakta khusus. Bukan daftar fakta yang sudah dibocorkan dalam pertanyaan.
- Empat pemotongan yang teridentifikasi (record 162, 188, 210, 256) dihilangkan dengan mengganti pertanyaan dan target fakta. Pada record 263, batas kerugian di summary menjadi Rp500.000,00 sesuai bukti, bukan Rp500; pertanyaan tidak membocorkan nilai batas.
- Record 292 diperbaiki agar unsur pejabat berwenang tidak salah dilekatkan kepada komandan.
- Dari 319 target yang direvisi, empat (119, 236, 261, 267) masih memiliki *source hold* karena terdapat judul bagian berikutnya pada chunk kanonis. Target tidak meneruskan judul itu; chunk tidak diubah.

## Hold eksplisit

Total 16 record tidak boleh dianggap diselesaikan: 12 dipertahankan tanpa perubahan dan empat diperbaiki targetnya tetapi sumbernya masih ditahan. Daftar lengkap beserta alasan dan ID ada dalam [`hold_worklist.jsonl`](hold_worklist.jsonl). Kelompoknya mencakup redaksi ambigu (105); evidence Pasal 422 tidak utuh (121, 238); rujukan ayat/huruf yang belum lengkap (122, 130, 135, 239, 247, 252, 281); pengecualian yang belum tercakup (249); norma umum tidak cukup untuk menilai kasus konkret (266); serta empat kontaminasi judul bagian.

Record hold tetap berada dalam split *draft* untuk mempertahankan ID dan distribusi asli; bukan persetujuan untuk melatih dengan record tersebut. Perbaikan evidence/overlay sumber dan kemungkinan perubahan jenis pertanyaan harus dilakukan sebelum promosi.

## Artefak dan pemeriksaan

- [`semantic_changes.jsonl`](semantic_changes.jsonl): ledger 331 keputusan, ordinal lama, ID, before/after pertanyaan dan target, evidence ID dan disposition.
- [`concepts.psv`](concepts.psv), [`additional_rules.psv`](additional_rules.psv), [`cases.psv`](cases.psv), [`questions.psv`](questions.psv): kartu kurasi individual berdasarkan kutipan sumber, bukan keluaran model lokal.
- [`materialize.py`](materialize.py): materializer Python standar dari root repo, tanpa dependensi proyek, model atau jaringan. Membaca input terpin hash dan memeriksa cakupan sebelum menulis. Jalankan hanya jika memang ingin membuat ulang split draf.
- [`manifest.json`](manifest.json): hash split, ledger, dan hold list; 1.600 train, 200 validation, 200 test candidate.

Pemeriksaan data-only: 2.000 record dapat diparse; tepat 319 record berubah, 12 hold tidak berubah, 1.669 non-P0 identik secara objek; ID, urutan, split, label, konteks, evidence ID, system prompt, metadata dan field selain pertanyaan/target tidak berubah. Nol pertanyaan duplikat identik. SHA-256 input, snapshot dan output cocok. Seluruh target revisi memiliki summary dan reason yang berbeda dari versi sebelumnya; `needs_facts` memiliki pertanyaan klarifikasi, `supported` tidak. Pemeriksaan semantik/legal independen, kualitas paraphrase secara menyeluruh, token, retrieval aktual dan validator runtime belum dijalankan.

## Batas berikutnya

1. Selesaikan 16 hold berdasarkan sumber yang sah; review perubahan 319 record kembali secara independen.
2. Tinjau 1.100 flag non-P0 dan duplikasi semantik. Nol duplikasi identik tidak membuktikan nol duplikasi semantik.
3. Pertahankan test candidate sebagai draf yang belum dibekukan. Overlap benchmark lama dari audit sebelumnya belum diselesaikan.
4. Validasi token, retrieval dan schema runtime sebelum mempertimbangkan promosi. Tidak menjalankan aplikasi, tokenizer, model, retrieval, build, instalasi atau training dalam iterasi ini. Tidak ada persetujuan manusia/ahli hukum yang diklaim.
