# Panduan training V6 di Google Colab

Panduan ini untuk orang yang menjalankan training di akun Colab Pro miliknya. Training berjalan di Colab, bukan di laptop. Perkiraan waktu: **2–2,5 jam di A100**, atau 4–5 jam di L4. Perkiraan biaya total: **±25–35 unit Colab di A100** atau ±20–25 unit di L4. Tarif unit per jam bisa berubah; cek tarif terkini di Colab sebelum mulai.

## Yang dibutuhkan

- Akun Google dengan Colab Pro dan **ruang kosong Google Drive minimal 10 GB** (checkpoint disimpan ke Drive).
- Checkpoint lama yang dihapus otomatis selama training masuk ke **Sampah Drive dan tetap memakan kuota** sampai Sampah dikosongkan. Bila Colab atau Drive menampilkan error kuota/penyimpanan penuh, buka Drive → **Sampah → Kosongkan sampah**, lalu jalankan ulang sel dari atas (training melanjutkan dari checkpoint terakhir).
- Dua file dari pemilik proyek: `kuhp_colab_v6_bundle.zip` dan `colab_finetune_qwen3_4b_v6.ipynb`.

## Persiapan

1. Unggah `kuhp_colab_v6_bundle.zip` ke **folder utama Drive Anda sendiri** (`My Drive`), dengan nama persis `kuhp_colab_v6_bundle.zip`. Shortcut atau file di "Dibagikan kepada saya" tidak cukup. Jika Drive memberi nama "Copy of …" atau menambah "(1)", ubah namanya dulu.
2. Buka [colab.research.google.com](https://colab.research.google.com) → **File → Upload notebook** → pilih `colab_finetune_qwen3_4b_v6.ipynb`.
3. **Runtime → Change runtime type** → pilih **A100 GPU**. Jika A100 tidak tersedia, pilih **L4 GPU**. **Jangan pilih T4**; notebook berhenti sendiri bila T4 terpilih. Biarkan **High-RAM mati**.

## Menjalankan sel

Jalankan sel kode satu per satu dari atas (Shift+Enter). **Berhenti dan hubungi pemilik proyek bila ada sel yang menampilkan error merah, atau tidak menampilkan hasil seperti di tabel ini.**

| Sel | Yang Anda lakukan | Hasil yang harus terlihat |
|---|---|---|
| Mount & verifikasi bundle | Jalankan, izinkan akses Drive | `Bundle terverifikasi: … file` |
| Cek GPU | Jalankan | Nama GPU A100 atau L4, VRAM ≥ 12 GiB |
| Pasang library | Jalankan (±2–3 menit) | Daftar versi library; PyTorch tidak berubah |
| Unduh base model | Jalankan (±3–5 menit) | `Downloaded pinned model: Qwen/Qwen3-4B …` |
| Validasi data & preflight | Ubah `OWNER_ACCEPTS_AI_REVIEW = False` menjadi `True` **hanya bila pemilik proyek sudah mengizinkan**, lalu jalankan | `PASS: data V6 dan preflight lulus.` |
| Training | Ubah `RUN_TRAINING = False` menjadi `True`, lalu jalankan | Uji singkat 2 step lulus (`[SMOKE     ] PASS: …`), lalu baris seperti `[TRAIN     ] step 12/… (1.5%) | …` muncul terus |
| Cek status | Jalankan setelah training selesai | `full run status: completed` |
| Ekspor hasil | Jalankan | `ZIP hasil di Drive: /content/drive/MyDrive/kuhp-sft-v6-colab-handoff-….zip` dan kode `SHA-256` |

Selama training:

- **Biarkan tab browser tetap terbuka** dan laptop tidak tidur. Log menampilkan langkah, loss, dan perkiraan sisa waktu.
- Checkpoint disimpan ke Drive tiap 50 step, dan validation dihitung tiap 100 step. Training bisa berhenti sendiri lebih awal bila validation tidak membaik 3 kali berturut-turut; itu normal.

## Bila runtime putus di tengah training

1. Sambungkan lagi dengan **jenis GPU yang sama** seperti sebelumnya.
2. Jalankan ulang semua sel dari atas, termasuk kedua saklar `True`.
3. Sel training otomatis melanjutkan dari checkpoint terakhir yang lengkap di Drive. Sekitar 50 step terakhir mungkin diulang.

Jangan menghapus folder `My Drive/kuhp_sft_experiments/` sebelum training selesai.

## Setelah selesai

Bila sel ekspor berhenti dengan error (misalnya kuota Drive penuh), kosongkan Sampah Drive lalu jalankan sel ekspor lagi; ZIP yang belum selesai ditulis tidak dipakai.


1. Sel ekspor menyimpan `kuhp-sft-v6-colab-handoff-xxxxxxxx.zip` (±350 MB) di `My Drive`, lalu **runtime GPU dilepas otomatis** agar unit tidak terbuang.
2. Bagikan ZIP itu ke pemilik proyek lewat Google Drive (klik kanan → Bagikan → email pemilik), dan **kirim juga kode SHA-256** yang tercetak di sel ekspor.
3. Setelah pemilik proyek memastikan ZIP diterima utuh, hapus folder `My Drive/kuhp_sft_experiments/qwen3_4b_v6_lay/` dan ZIP-nya, lalu **kosongkan Sampah Drive** agar ruang Drive kembali.

## Catatan

- Data V6 dibuat dengan bantuan AI dan aturan tetap, lalu diperiksa dengan validator aplikasi. Data ini **bukan hasil review ahli hukum**. Saklar `OWNER_ACCEPTS_AI_REVIEW` adalah persetujuan pemilik proyek atas hal itu.
- Paket tidak berisi kata sandi, token, atau data pribadi. Bobot base model diunduh langsung dari Hugging Face di dalam Colab.
