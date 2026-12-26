# Keamanan dan privasi website lokal

**Status:** spesifikasi keamanan v1; kontrol utama website sudah diimplementasikan dan diuji. Bukti, cakupan tes, dan batas yang tersisa dicatat di [AUDIT.md](AUDIT.md), termasuk batas produk tanpa autentikasi atau enkripsi database.

**Pembaruan:** 17 Desember 2026.

**Acuan:** [PRD.md](PRD.md), [API.md](API.md), [DATA_MODEL.md](DATA_MODEL.md).

**Temuan dan bukti:** [AUDIT.md](AUDIT.md).

## 1. Model kepercayaan

Aset yang dilindungi: isi chat, riwayat, korpus/metadata terverifikasi, file model/adaptor, dan ketersediaan GPU. Ancaman utama: situs lain mengakses layanan localhost, injection pada input/sumber, HTML/URL berbahaya, traversal aset, generasi ganda, dan kebocoran lewat log atau Git.

Pengguna/administrator OS dan proses lokal dengan akses file berada dalam batas kepercayaan. Produk v1 tidak memiliki akun, enkripsi database, autentikasi jaringan, atau isolasi antarbrowser. Semua browser yang dapat mengakses backend lokal melihat riwayat yang sama. Loopback dan pembatasan browser tidak melindungi dari malware/proses lokal atau pengguna akun OS yang sama.

Penggunaan LAN/internet memerlukan autentikasi, transport, isolasi data dan pembatasan beban. `scripts/start_ngrok_web.ps1` memakai HTTPS di ngrok, batas request per IP, dan meneruskan ke backend loopback dengan `Host`/`Origin` kanonis. Basic Auth aktif secara default. Mode `-NoAuth` membuka URL langsung kepada siapa pun yang memilikinya; semua pengunjung dapat melihat dan mengubah riwayat SQLite demo yang sama serta memakai satu slot inferensi. Jangan mengubah bind menjadi 0.0.0.0. Untuk demo tanpa login, gunakan database demo khusus dan skenario sintetis, lalu hentikan tunnel setelah sesi berbagi selesai.

Request melewati edge ngrok yang mengakhiri TLS. Skrip mematikan inspector lokal ngrok karena antarmuka itu dapat menampilkan payload request/response. Inspector cloud secara default menyimpan metadata; jika Full Capture akun aktif, konten body dapat ikut tersimpan di ngrok. Pastikan Full Capture nonaktif dan jangan gunakan percakapan yang memuat data pribadi atau perkara nyata.

## 2. Akses HTTP dan file

- URL kanonis demo `http://127.0.0.1:8000`; bind hanya `127.0.0.1`. Host yang diterima backend hanya `127.0.0.1:8000`. Uji validasi termasuk Host palsu untuk mencegah DNS rebinding.
- Mutasi hanya menerima Origin kanonis. Dalam mode development saja, izinkan tambahan `http://127.0.0.1:5173` untuk proxy Vite. Origin hilang, null, wildcard, dan origin lain ditolak pada mutasi.
- Mutasi harus application/json; tolak form-urlencoded, multipart dan text/plain. DELETE tetap wajib header ini walau body kosong. Tidak menggunakan wildcard CORS atau credentials.
- GET API dari browser cross-site ditolak berdasarkan Origin bila ada dan Sec-Fetch-Site bila tersedia; tidak menambahkan header CORS yang memberi izin situs lain membaca riwayat. Origin palsu dari proses lokal tetap bukan batas autentikasi.
- Aset hanya dari hasil build `web/dist/`; normalisasi path dan tolak traversal/encoded traversal. Database, .env, .git, src, audit, PDF lokal, dan model tidak dilayani sebagai aset.
- Respons API Cache-Control no-store. Nonaktifkan dokumentasi API interaktif pada mode demo; aktifkan hanya development. Missing API route tetap error JSON.

Header demo: Content-Security-Policy dengan default-src 'self', script-src 'self', style-src 'self', img-src 'self' data:, connect-src 'self', object-src 'none', base-uri 'none', frame-ancestors 'none'; X-Content-Type-Options nosniff; Referrer-Policy no-referrer. Gunakan stylesheet build untuk menghindari kebutuhan inline script/style. Kebijakan dev yang memerlukan koneksi HMR dipisahkan dan tidak terbawa demo.

## 3. Input, keluaran dan model

- Batas body 16 KiB, pesan 1.000 code point, query parameter bertipe, UUID tervalidasi, SQL terparameter, unknown field ditolak.
- Browser tidak mengirim system prompt, riwayat otoritatif, evidence, path file atau model ID. Backend memuat riwayat dan konfigurasi.
- Tampilkan prosa sebagai teks/elemen terstruktur; tidak merender HTML mentah model atau memakai dangerouslySetInnerHTML. V1 tidak membutuhkan renderer Markdown bebas.
- URL sitasi hanya dari metadata sumber dengan skema https; tolak javascript:, data:, file: dan kredensial URL. Buka link resmi dengan rel noopener noreferrer dan pemberitahuan akses jaringan. Jangan auto-fetch URL pengguna atau model.
- Sumber dan riwayat adalah data di dalam prompt; prompt injection tidak boleh mengubah status verifikasi, memilih path, mengabaikan validator, atau membocorkan instruksi internal.
- Keluaran mentah yang gagal tidak ditampilkan/disimpan dalam riwayat. Guardrail tetap diuji terpisah dari penilaian kualitas hukum.

## 4. Privasi dan penyimpanan

Riwayat otomatis disimpan lokal di lokasi pada DATA_MODEL; sampaikan hal ini di pengaturan dan keterangan sidebar. Jangan meminta nama, NIK, alamat, kontak, atau berkas perkara pribadi. Gunakan skenario sintetis untuk demo dan pengujian.

Database tidak terenkripsi aplikasi. Gunakan akun OS yang sesuai, izin folder yang terbatas pada pengguna, dan proteksi disk/OS bila diperlukan. Chat tersimpan dapat berisi informasi pribadi walaupun produk tidak membuat profil identitas.

Hapus conversation menghapus turn, pesan, payload sumber dan cache UI terkait. Tidak ada soft delete atau analitik isi. Jangan menjanjikan penghapusan forensik; backup/WAL/disk dapat menyimpan sisa. Hentikan server sebelum reset seluruh database. Jangan memasukkan database atau backup ke Git/artifact demo.

localStorage hanya untuk tema. Draft tidak dipersistenkan ke browser; jangan mengirim isi chat ke analytics, error reporting eksternal atau provider lain. Operasi jawaban tidak mengunduh model otomatis; persiapan model/dependensi dilakukan terpisah. Membuka tautan resmi dapat memakai internet atas tindakan pengguna.

## 5. Beban, log dan pemulihan

Satu inferensi aktif; operasi yang baru saat busy ditolak sebelum pesan baru disimpan. Identitas request mencegah klik ganda/retry membuat generasi ganda. Deadline default CLI 180 detik, dapat diatur lewat `--turn-timeout` dengan integer positif; launcher demo V6 memakai 600 detik atas persetujuan pemilik. Tidak ada antrean tanpa batas. Slot tidak dilepas sampai worker berhenti walau turn telah timeout; mekanisme ada di ARCHITECTURE.

Log default hanya timestamp, correlation request_id, route template, tahap, code error, status HTTP dan durasi. Jangan mencatat body/query chat, judul, prompt, teks bukti, keluaran mentah, nilai field validasi, token atau path absolut. Matikan access log default yang membocorkan parameter; gunakan logger yang meredaksi. Traceback lengkap bukan respons pengguna dan tidak dicatat secara default bila berpotensi membawa isi prompt.

Evaluasi riset yang menyimpan input/output adalah alur eksplisit terpisah dengan skenario terkontrol, lokasi terabaikan Git dan retensi terdokumentasi; tidak mengambil chat pengguna sebagai dataset secara otomatis.

Jika ditemukan kebocoran: hentikan akses layanan, identifikasi artefak terdampak tanpa menyalin isinya ke laporan, perbaiki kontrol, tambahkan skenario regresi, dan catat bukti di AUDIT. Jangan menghapus data pengguna atau merotasi konfigurasi secara massal tanpa instruksi.

## 6. Gerbang penerimaan

Penerimaan yang sudah dijalankan mencakup host/origin palsu dan null, form POST, cross-site GET, traversal aset, HTML/script dalam user/model/sumber, skema URL terlarang, mutasi berulang, restart pending dan penghapusan cascade; lihat `T-11`, `E-16`, dan `E-17` pada [AUDIT.md](AUDIT.md). Pemeriksaan DOM live terbaru tidak diulang untuk `chat-v8`; kontrol lain yang belum diuji dan batas keamanan produk tetap dicatat di sana. Perubahan keamanan harus menjalankan kembali skenario yang terdampak.
