# Catatan revisi sumber Q&A KUHP — 16 Desember 2026

## Ringkasan

Lima dari 2.012 baris pada `data/qna/qna_kuhp_2012.jsonl` dikoreksi setelah pemeriksaan batas pertanyaan dan pencocokan bukti. Perubahan hanya menyentuh baris 1682–1685 dan 1954.

- Hash sebelum rangkaian koreksi: `6668fd85c57e12215934455641366b6273de921f4c48f5999dc18c5aa7a9bb7c`
- Hash berkas final saat ini: `b283de67bbe16e6d1f5a1e4de6aefadc92fbc245620b7bfa3726644aa5fafe23`
- Empat locator Pasal 479 dibetulkan; jawaban huruf d juga dipangkas dari materi ayat selanjutnya.
- Satu jawaban Pasal 622 huruf z dipangkas agar tidak mencakup huruf aa–cc.
- File Q&A tetap merupakan **kandidat sumber mentah**, bukan data fine-tuning siap pakai.
- Status pemeriksaan bukan review hukum menyeluruh atau persetujuan reviewer independen.

## Perubahan

| Baris | Sebelum | Sesudah | Alasan dan bukti |
|---:|---|---|---|
| 1682–1685 | Seluruh pertanyaan menyebut Pasal 479 ayat (1) huruf a–d. Jawaban huruf d juga berlanjut ke ayat (3), ayat (4), dan marker OCR. | Pertanyaan diubah ke Pasal 479 ayat (2) huruf a–d. Tiap jawaban hanya memuat klausa huruf yang ditanyakan. | PDF resmi UU 1/2023 diperiksa visual pada halaman tercetak 168: huruf a–d berada di bawah ayat (2); ayat (3) dan (4) terpisah. Hash PDF dan teks sebelum/sesudah per baris tersimpan di `corrections.jsonl`. |
| 1954 | Jawaban untuk Pasal 622 ayat (1) huruf z berlanjut dengan huruf aa, bb, dan cc. | Jawaban berakhir tepat setelah teks huruf z. | Dicocokkan dengan `rag-v2:article:622:ayat-1-huruf-z:part-27` pada snapshot 2026-12-15. |

## Temuan pemetaan chunk yang belum diselesaikan

Empat baris lain tetap cocok dengan teks pasal induk pada snapshot, sehingga tidak diubah pada Q&A sumber. Namun, validator tidak menemukan satu chunk yang memuat seluruh jawaban:

- Baris 1540 (Pasal 422 ayat (2)): jawaban terbelah antara chunk part-2 dan part-3; part-3 memuat kelanjutan ayat (2) tetapi locator-nya tertulis ayat (1).
- Baris 1796 (Pasal 577 ayat (2)): jawaban terbelah antara part-2 dan part-3; part-3 memuat kelanjutan ayat (2) tetapi locator-nya tertulis ayat (1).
- Baris 1797 (Pasal 577 ayat (3)): jawaban terbelah antara part-4 dan part-5; part-5 memuat kelanjutan ayat (3) tetapi locator-nya tertulis ayat (1).
- Baris 1908 (Pasal 622 ayat (1)): jawaban cocok dengan teks pasal induk, tetapi membentang pada 30 chunk (preamble dan huruf a–cc).

Temuan ini adalah masalah pemetaan/retrieval, bukan dasar untuk mengubah bunyi Q&A. ID chunk dan observasi dicatat pada `known_mapping_findings.jsonl`. Pemetaan evidence multi-chunk harus diselesaikan sebelum konversi ke SFT; empat baris itu belum dinyatakan lolos review manusia.

## Validasi dan batas

- Koreksi diterapkan hanya jika pertanyaan pada baris sumber cocok persis dengan nilai yang diaudit.
- Baris lain tidak diubah; file tetap JSONL UTF-8.
- Rincian teks sebelum/sesudah dan referensi bukti ada pada `corrections.jsonl`.
- Seluruh file masih memerlukan review manusia untuk cakupan, mutu jawaban, status hukum, deduplikasi tematik, evidence IDs, dan split sebelum dipakai untuk SFT.
- Baris 1682–1685 diperiksa visual dari PDF. Batas huruf z pada baris 1954 dicocokkan terhadap chunk RAG snapshot; minta reviewer independen mengonfirmasi sebelum promosi ke data final.

## Provenance

Repo: `KUHP_RAG_Dataset`; berkas sumber: `data/qna/qna_kuhp_2012.jsonl`. Perubahan ini belum di-commit.
