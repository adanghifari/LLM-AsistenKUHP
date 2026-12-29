# Persiapan Colab V3

Child stage dari manifest P2 yang dipin: 1.868 record, termasuk 1.506 train, 177 validation dan 185 diagnostik. Tidak memodifikasi arsip P1/P2.

`field_patch.jsonl` memperbaiki tujuh target yang ditolak validator produksi: empat daftar evidence dipulihkan agar mencakup pasal rujukan dalam kutipan literal; dua alasan menghapus batas usia dari pasal yang tidak tersedia; satu nominal kerugian dipertahankan dengan tanda baca yang tidak terbaca sebagai bagian nominal. Pertanyaan, kutipan sumber dan pembagian split tidak berubah. Before/after fingerprint serta alasan tersimpan per ID.

`validation.json` mencatat kedua fungsi validator produksi lulus pada seluruh 1.868 record, melalui ekstraksi AST fungsi asli tanpa mengimpor dependensi retrieval/model. Ini pemeriksaan kontrak target, bukan inferensi LLM atau bukti groundedness hukum independen. `diagnostic_routing.jsonl` menahan seluruh test_candidate dari penggunaan training/pemilihan checkpoint.

Kandidat hasil patch diekspor langsung ke ZIP terkompresi, tanpa menulis ulang split penuh lokal. Pembentukan file final, tokenisasi dan smoke/training dilakukan oleh pengguna di Colab. Manifest lokal tetap `training_ready: false` sampai gate yang ditentukan dijalankan di Colab. Lihat [panduan eksekusi](../../../../../colab/V3_RUN_GUIDE.md).
