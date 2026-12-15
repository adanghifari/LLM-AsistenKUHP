# Audit agreement full-corpus v1

## Ringkasan

| Pemeriksaan | Baseline | Candidate |
| --- | ---: | ---: |
| Unit divisualkan | 30/30 | 30/30 |
| PyMuPDF cocok dengan transkripsi visual | 30/30 | 30/30 |
| Tesseract `ind` cocok dengan transkripsi visual | 30/30 | 30/30 |
| Keduanya cocok dan diklasifikasikan `machine_agreement` | 30/30 | 30/30 |
| False agreement teramati di sampel | 0 | 0 |

Hasil yang tepat untuk diklaim adalah **tidak ditemukan false agreement pada 30 unit sampel ini**. Ini bukan bukti akurasi seluruh korpus dan tidak meluluskan gate 25% queue reduction.

## Pemilihan sampel

- `selection.json` dibekukan sebelum visual review, seed `2026121403`.
- 30 unit pada 30 halaman berbeda; semua kandidat `machine_agreement`, status awal `needs_review`.
- Stratifikasi: 10 artikel satu halaman, 3 butir perubahan UU 1/2026, 9 penjelasan pendek (<60 karakter), dan 8 penjelasan substantif (>=60 karakter).
- Pemilihan mengecualikan ID yang sudah ada di gold visual/holdout sebelumnya. Halaman yang pernah dipakai OCR diagnostik boleh muncul; ID gold sebelumnya tidak.
- Pool pasca pengecualian: artikel 140, butir perubahan 3, penjelasan pendek 586, penjelasan substantif 49.
- Hanya 3 unit perubahan tersedia pada pool strata tersebut; hasil strata perubahan tidak mewakili semua 55 butir.

## Metode

1. Sampel dibekukan dan hash pilihan disimpan.
2. Halaman PDF dirender 200 dpi. Hash dari seluruh 30 gambar dicocokkan dengan manifest seleksi.
3. Transkripsi dilakukan dengan membaca gambar sumber sebelum membuka teks kandidat.
4. `visual_gold.jsonl` dibekukan dan SHA-256 ditulis di `visual_gold_manifest.json`.
5. Setelah pembekuan, `compare_visual_gold.py` membandingkan teks normalisasi kedua mesin pada mode baseline dan candidate. Normalisasi hanya merapatkan whitespace; pada butir perubahan, nomor item awal dihapus karena nomor itu sudah direpresentasikan oleh `unit_id`. Angka, huruf, tanda baca, dan kata substantif lain tidak diubah.

## Kualifikasi dan batasan

- Transkripsi visual adalah single-pass oleh assistant dan berstatus `provisional_single_pass`; bukan adjudikasi hukum atau second-review manusia.
- Sampel berstrata dengan alokasi berbeda per kelas, bukan simple random sample. Jangan hitung hasil 30/30 sebagai estimasi tingkat kesalahan populasi.
- Sampel tidak mencakup seluruh mode kegagalan, struktur lintas halaman, atau semua butir perubahan. Audit konflik PDF tetap wajib.
- Tidak ada status dataset yang diubah. Semua hasil hanya mengukur teks hasil ekstraksi relatif terhadap referensi visual sementara.
- Walaupun 0/30 false agreement diamati, run full-corpus gagal gate pra-evaluasi karena antrean turun 0,86% (927 menjadi 919; ambang 25%). Tidak ada batch yang boleh dinaikkan ke `machine_agreement` atas dasar audit ini.

## Rekaman dan reproduksi

Repo LLM ini hanya membundel ringkasan ini. selection.json, transkripsi visual, manifest gambar, dan perbandingan rinci berada di repo KUHP_RAG_Dataset; gambar bukti tidak ikut disalin. Catatan ini bukan prosedur yang dapat direproduksi dari clone LLM saja. Gunakan artefak dan lingkungan repo dataset sumber bila audit rinci diperlukan. Tidak ada status yang dinaikkan berdasarkan sampel ini.
