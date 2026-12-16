# Probe diagnostik retrieval untuk perluasan cakupan

Tanggal: 16 Desember 2026
Model yang diuji: intfloat/multilingual-e5-small, bobot lokal yang digunakan untuk indeks
Sumber kandidat: 1.928 chunk dalam Dataset RAG KUHP snapshot v2
Generator Qwen: tidak digunakan
Status: diagnostik kecil, bukan benchmark dan bukan dasar klaim akurasi

Probe menjalankan embedding query berawalan query:, lalu mengurutkan vektor chunk yang sudah dibangun. Tujuannya memeriksa apakah cosine similarity tertinggi cukup untuk menjadi gerbang cakupan. Pertanyaan dipilih secara manual sebagai contoh topik yang diharapkan ada dalam snapshot dan permintaan yang diperkirakan perlu sumber lain. Label ini bukan penilaian hukum.

| Kelompok | Pertanyaan ringkas | Skor cosine teratas | Artikel teratas |
| --- | --- | ---: | --- |
| Dalam snapshot | Asas pidana jika perbuatan belum diatur | 0.8587 | 285 |
| Dalam snapshot | Ketentuan pembunuhan | 0.8583 | 458 (penjelasan) |
| Dalam snapshot | Ketentuan penganiayaan | 0.8913 | 466 (penjelasan) |
| Dalam snapshot | Hukuman pencurian | 0.8667 | 479 |
| Dalam snapshot | Fitnah/pencemaran nama baik | 0.8523 | 433 (penjelasan) |
| Dalam snapshot | Pemalsuan surat | 0.8640 | 391 |
| Dalam snapshot | Perjudian | 0.8562 | 426 |
| Dalam snapshot | Tindak pidana korupsi | 0.8657 | 121 |
| Di luar cakupan yang diharapkan | Prosedur banding atas putusan pidana | 0.8484 | 387 |
| Di luar cakupan yang diharapkan | Membuang sampah di sungai | 0.8322 | 310 |
| Di luar cakupan yang diharapkan | Tarif pajak kendaraan | 0.8041 | 477 (penjelasan) |
| Di luar cakupan yang diharapkan | Prosedur perceraian di Pengadilan Agama | 0.8250 | 454 |
| Di luar cakupan yang diharapkan | Membuat paspor | 0.8330 | 398 |

Pertanyaan tentang asas legalitas menghasilkan Pasal 285 sebagai kandidat tertinggi; probe ini tidak menetapkan bahwa pasal tersebut adalah bukti emas yang tepat. Kebenaran ranking kandidat dalam kategori dalam-cakupan belum dinilai.

Dalam sampel kecil ini, skor tertinggi kelompok luar cakupan (0.8484) hanya 0.0039 di bawah skor terendah kelompok dalam snapshot (0.8523). Beberapa hasil teratas juga perlu diperiksa relevansinya secara tekstual; skor tinggi sendiri tidak membuktikan bahwa chunk menjawab pertanyaan. Karena contoh sedikit dan dipilih manual, batas tersebut tidak layak dipakai sebagai threshold produksi.

Perubahan runtime karena itu mencari di seluruh snapshot dan meminta model mengeluarkan out_of_scope tanpa bukti saat hasil retrieval tidak menjawab pertanyaan. Guardrail ini harus diuji pada benchmark independen sebelum kualitas abstention dapat dinilai. Perilaku model tetap dapat keliru; probe ini tidak membuktikan bahwa semua pertanyaan luar cakupan akan selalu ditolak.
