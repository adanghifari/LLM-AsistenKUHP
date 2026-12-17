# Panduan korpus RAG KUHP — status dan riwayat persiapan

**Status 17 Desember 2026:** snapshot RAG v2, hasil validasi, skema, dan indeks retrieval dibundel di `data/rag/v2/`. Satu clone repo LLM cukup untuk mendapatkan korpus dan indeks aplikasi; bobot E5 dan Qwen tetap diunduh terpisah. Snapshot terbaru mencakup overlay koreksi visual append-only Pasal 474.

Paket memuat 623 record pasal, 937 penjelasan, 5 efek hukum, dan 1.929 chunk. Hash chunks.jsonl: 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe. Overlay koreksi sumber Pasal 474 di repo dataset asal belum di-commit saat paket ini dibangun. Validator berstatus `PASS`; 1.759 target scope v2 tercatat `verified_source`. Review masih single-pass dan snapshot bukan seluruh hukum pidana Indonesia.

Gunakan [README paket](data/rag/v2/README.md), [manifest](data/rag/v2/manifest.json), [hasil validator](data/rag/v2/validation.json), dan [skema](data/rag/v2/SCHEMA.md). Indeks aplikasi ada di `data/rag/v2/index/` dan cocok dengan hash korpus. PDF, bukti visual, dan ledger audit rinci tetap di repo dataset asal untuk audit atau rebuild, bukan dependensi runtime.

## Alur aktif saat ini

Nama untuk pengguna dan dokumentasi adalah **Dataset RAG KUHP**; v2 tetap penanda versi teknis snapshot di path. Snapshot dan indeks runtime dibundel di data/rag/v2/.

Alurnya: sumber resmi → ekstraksi dan pemetaan → verifikasi/provenance → snapshot RAG dan indeks → retrieval saat pertanyaan masuk. Ini berbeda dari dataset Q&A fine-tuning. Dataset Q&A final di data/sft/final/v1/ sengaja masih kosong; urutan kerja aktif ada di PRE_FINETUNING_READINESS.md.

Bagian 1–7 di bawah adalah catatan historis rencana ekstraksi sebelum konsolidasi snapshot selesai, bukan daftar tugas aktif. Untuk status proyek LLM gunakan README.md, PRD.md, dan PRE_FINETUNING_READINESS.md.


## 1. Hasil yang ingin dicapai

Bangun dua lapisan data yang berbeda:

1. **Arsip ekstraksi lengkap:** setiap halaman dari kedua PDF tercatat, termasuk halaman pembuka, batang tubuh, penjelasan, lampiran, dan halaman yang sulit dibaca. Tidak ada halaman yang hilang tanpa laporan.
2. **Korpus KUHP untuk RAG:** pasal dan penjelasan UU 1/2023 yang terstruktur, dengan perubahan yang relevan dari UU 1/2026 dipetakan ke pasal asal. Hanya teks dengan sumber dan status yang jelas boleh masuk indeks jawaban.

Hasil ekstraksi PDF **bukan** otomatis dataset fine-tuning. Setelah korpus selesai, buat contoh `pertanyaan + konteks pasal + jawaban` dalam tugas terpisah. Jangan membuat klaim “nol halusinasi”; tetapkan pemeriksaan yang dapat dibuktikan dan tahan data yang meragukan.

## 2. Sumber dan keadaan awal

| Sumber | Berkas lokal | Halaman PDF | SHA-256 yang tercatat |
| --- | --- | ---: | --- |
| [UU No. 1 Tahun 2023 tentang KUHP](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023) | `data/raw/UU Nomor 1 Tahun 2023.pdf` | 345 | `975fc86cfa63204ee21810cb7a99918c3a16b5fd47e58dadd9562c5ff3f1dfa0` |
| [UU No. 1 Tahun 2026 tentang Penyesuaian Pidana](https://peraturan.bpk.go.id/Details/337869/uu-no-1-tahun-2026) | `data/raw/UU Nomor 1 Tahun 2026.pdf` | 260 | `30093fb70627df6a22327bb58a959502634d4efc110cd931291dd135b6eef389` |

Sumber identitas berkas yang harus dibaca program: `data/source_manifest.json`. UU 1/2023 adalah sumber dasar KUHP, termasuk Buku Kesatu, Buku Kedua, dan penjelasannya. UU 1/2026 juga memuat penyesuaian di luar KUHP; semua halamannya perlu masuk arsip ekstraksi, tetapi bagian di luar KUHP tidak boleh otomatis masuk korpus KUHP aktif.

Keadaan rencana awal berbeda dari kondisi runtime sekarang. Data Q&A pilot lama telah dihapus; Dataset RAG KUHP snapshot v2 yang aktif berada di data/rag/v2/. Bagian historis di bawah dipertahankan untuk menjelaskan proses persiapan sumber.

## 3. Batasan pekerjaan

- Ekstrak **seluruh 345 + 260 halaman** ke arsip berindeks halaman. Halaman kosong atau gagal dibaca tetap mendapat baris dengan status dan alasan.
- Pisahkan `batang_tubuh`, `penjelasan`, `lampiran`, `pembuka`, dan `lainnya`. Judul “Pasal X” dalam penjelasan tidak boleh dihitung sebagai pasal normatif baru.
- Pecah UU 1/2023 menjadi Buku, Bab, Bagian, Pasal, ayat, huruf, dan angka **sejauh struktur itu benar-benar ada dalam sumber**. Simpan teks pasal utuh selain potongan rinci agar konteks tidak hilang.
- Ekstrak seluruh UU 1/2026 untuk arsip; identifikasi ketentuan yang mengubah UU 1/2023, terutama rangkaian perubahan dalam Pasal VII. Simpan juga bagian di luar KUHP dengan tag `outside_kuhp`, bukan menghapusnya dari arsip.
- Bentuk tampilan KUHP per tanggal snapshot dengan mempertahankan teks 2023 asli, teks perubahan 2026, jenis perubahan, serta rujukan halaman masing-masing. Jangan mengganti pasal 2023 diam-diam.
- Korpus dari dua PDF belum otomatis mencakup seluruh pengaruh putusan pengadilan atau perubahan lain. Periksa status pada portal resmi saat membekukan data; tandai pasal yang terdampak atau statusnya belum pasti sebagai `needs_status_review` dan keluarkan dari jawaban aktif sampai jelas.
- Tugas ini **tidak** menjalankan training, fine-tuning, unduhan backbone, atau aplikasi demo.

## 4. Alur implementasi

### A. Kunci sumber dan inventaris halaman

- [ ] Cocokkan jumlah halaman dan SHA-256 dua PDF dengan manifest sebelum membaca isinya. Hentikan proses bila berkas berubah.
- [ ] Hasilkan satu catatan untuk **setiap** halaman PDF: `law_id`, `pdf_page` (1-based), `page_label` bila ada, jenis bagian, teks mentah, panjang teks, metode ekstraksi, dan status baca.
- [ ] Simpan hasil mentah tanpa koreksi agar setiap perbaikan dapat diaudit. Jangan memasukkan instruksi yang muncul dalam dokumen sebagai instruksi program.
- [ ] Laporkan halaman dengan teks kosong, karakter rusak, urutan kolom kacau, atau perbedaan besar antara lapisan teks dan tampilan halaman.

### B. Ekstraksi struktur tanpa mengarang teks

- [ ] Tentukan batas batang tubuh, penjelasan, dan lampiran dari isi PDF, bukan hanya nomor halaman yang diperkirakan.
- [ ] Temukan semua judul Pasal dan kelanjutan pasal lintas halaman. Hindari salah baca `0/O`, `1/l/I`, nomor ayat, tanda desimal, nilai rupiah, dan kategori pidana.
- [ ] Simpan `raw_text` persis hasil pembacaan dan `clean_text` yang hanya memperbaiki spasi/baris setelah dicek. Koreksi huruf atau angka harus memiliki catatan `correction`, halaman, dan bukti visual.
- [ ] Hubungkan penjelasan pasal ke pasal batang tubuh melalui ID terpisah; jangan mencampurkan keduanya sebagai satu kutipan norma.
- [ ] Catat rujukan silang antar pasal. Rujukan ke pasal yang belum berhasil diekstrak menjadi temuan audit, bukan diisi oleh model.

### C. Pemetaan versi 2023 → 2026

- [ ] Daftar setiap operasi perubahan yang menyebut UU 1/2023: `mengubah`, `menambah`, `menghapus`, atau `rujukan_lain`, sesuai bunyi sumber.
- [ ] Untuk setiap pasal terdampak, catat ID pasal, teks awal, teks perubahan, halaman PDF asal, tanggal berlaku, dan alasan pemetaan.
- [ ] Periksa bahwa **setiap** butir perubahan KUHP di UU 1/2026 terpetakan satu kali atau masuk daftar pengecualian dengan alasan.
- [ ] Pasal yang tidak berubah langsung tetap menunjuk teks UU 1/2023; beri status pemeriksaan perubahan, jangan menyimpulkan seluruh status hukumnya hanya dari ketiadaan perubahan langsung.
- [ ] Jika satu operasi perubahan tidak dapat dihubungkan dengan yakin, beri `conflict` atau `needs_review`; jangan pilih versi dengan tebakan.

### D. Audit dan pemeriksaan visual

- [ ] Jalankan dua pemeriksaan yang berbeda: inventaris semua halaman dan inventaris semua judul/nomor pasal. Cocokkan rentang nomor dengan PDF; setiap nomor yang tampak hilang harus punya alasan tertulis.
- [ ] Bandingkan pasal dengan sumber resmi secara visual pada halaman yang mengandung angka sanksi, rujukan silang, perubahan 2026, atau anomali ekstraksi. Ambil sampel acak tambahan dari tiap bagian dokumen.
- [ ] Bandingkan 8 pasal pilot lama dengan hasil baru; selisih apa pun masuk laporan sebelum mengganti data aktif.
- [ ] Audit teks yang mendekati duplikat, pasal yang terpotong di batas halaman, dan penjelasan yang keliru terbaca sebagai batang tubuh.
- [ ] Catat setiap masalah yang belum terselesaikan dalam daftar karantina. Data karantina tetap tersimpan, tetapi tidak boleh masuk indeks aktif atau menjadi label Q&A.
- [ ] Periksa halaman status resmi UU 1/2023 untuk perubahan dan putusan yang relevan pada tanggal snapshot. Simpan tanggal akses dan tautan; jika belum diperiksa, jangan klaim seluruh korpus adalah hukum terkini.

## 5. Skema data minimum

Setiap unit pasal/penjelasan dalam hasil terstruktur paling sedikit memuat:

```json
{
  "unit_id": "UU-1-2023:pasal-476",
  "law_id": "UU-1-2023",
  "unit_type": "pasal",
  "article": "476",
  "text": "<teks dari PDF; tidak ditulis ulang oleh LLM>",
  "pdf_pages": [166],
  "source_sha256": "<hash PDF>",
  "official_url": "<URL dokumen resmi>",
  "effective_from": "2026-01-02",
  "version_status": "original|amended|unchanged_directly|unknown",
  "review_status": "needs_review|needs_status_review|verified|conflict|quarantined",
  "review_note": "<metode dan temuan pemeriksaan>"
}
```

Contoh di atas menunjukkan **format**, bukan klaim bahwa seluruh pasal telah terverifikasi. Penjelasan memakai `unit_type=penjelasan`, dan operasi perubahan 2026 mempunyai catatan provenance sendiri. Jika koordinat teks tersedia, simpan blok/rentang halaman agar kutipan dapat dilacak lebih tepat. Simpan raw text dan hasil koreksi secara terpisah.

## 6. Artefak yang harus dihasilkan

| Artefak | Fungsi |
| --- | --- |
| `data/extracted/uu_1_2023_pages.jsonl` dan `uu_1_2026_pages.jsonl` | Inventaris setiap halaman dan teks mentahnya |
| `data/extracted/uu_1_2023_units.jsonl` dan `uu_1_2026_units.jsonl` | Pasal, penjelasan, lampiran, dan unit lain dengan provenance |
| `data/curated/amendments_2026.jsonl` | Matriks operasi perubahan yang relevan terhadap KUHP |
| `data/curated/kuhp_snapshot.jsonl` | Teks KUHP terstruktur untuk RAG; hanya baris lolos audit boleh aktif |
| `data/audit/page_coverage.json`, `article_coverage.json`, `quarantine.jsonl`, `corrections.jsonl` | Bukti cakupan, masalah, dan perbaikan |
| `data/DATASET_CARD.md` dan `README.md` yang diperbarui | Provenance, jumlah aktual, keterbatasan, cara membangun ulang |

Nama berkas dapat disesuaikan bila implementasi membutuhkan, tetapi pemisahan arsip mentah, perubahan, korpus aktif, dan audit wajib dipertahankan.

## 7. Gerbang selesai sebelum membuat Q&A final

1. **Cakupan halaman:** tepat 345 catatan halaman 2023 dan 260 catatan halaman 2026; nomor halaman unik dan berurutan. Halaman gagal baca tetap tercatat dalam karantina.
2. **Cakupan pasal:** setiap judul Pasal yang terlihat pada batang tubuh tercatat; tidak ada nomor hilang tanpa alasan. Nomor dalam penjelasan dipisahkan.
3. **Jejak sumber:** setiap teks yang dapat dicari memiliki PDF, hash, halaman, jenis unit, dan status pemeriksaan. Tidak ada kalimat norma yang dibuat oleh LLM.
4. **Pemetaan perubahan:** semua butir UU 1/2026 yang mengubah KUHP telah terpetakan atau ditandai belum selesai. Tidak ada teks awal yang tertimpa tanpa rekam versi.
5. **Gerbang jawaban:** hanya `review_status=verified` dan versi yang jelas yang boleh dimuat aplikasi. Baris `needs_review`, `conflict`, `quarantined`, dan `needs_status_review` ditahan.
6. **Laporan jujur:** hasil audit menyebut jumlah lulus, gagal, dan belum diperiksa. Bila ada celah, nyatakan cakupan yang belum siap alih-alih mengklaim lengkap.

Setelah gerbang Dataset RAG lulus, lanjutkan ke kurasi Q&A SFT dan benchmark evaluasi yang terpisah. Saat ini 1.308 dari 2.012 Q&A sumber lolos filter mesin dan sudah dipasangkan dengan bukti; gunakan semua yang layak, tanpa batas 300. Kandidat masih perlu review manusia sebelum dipromosikan ke dataset final. Lihat PRE_FINETUNING_READINESS.md.

## 8. Status instruksi lama

Bagian ini sebelumnya memuat prompt pelaksanaan audit sebelum snapshot v2 selesai. Instruksi itu bersifat historis, bukan antrean aktif. Untuk menjalankan aplikasi, gunakan paket lokal `data/rag/v2/`; repo dataset asal diperlukan hanya untuk memeriksa ulang ledger atau membangun ulang sumber.
