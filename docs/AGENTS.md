# Panduan agen — Asisten KUHP

**Status:** panduan kerja aktif; website lokal telah dibangun, dan spesifikasi di dokumen terkait menjadi acuan perilaku serta penerimaan.

**Pembaruan:** 18 Desember 2026.

## 1. Tujuan dan urutan membaca

Bangun dan rawat Asisten KUHP sesuai permintaan pengguna dan kebutuhan [PRD.md](PRD.md). Website target adalah chat satu halaman, lokal, tanpa login; jangan menambahkan fitur di luar cakupan sebagai bagian dari “penyempurnaan”.

Mulai dari [README.md](../README.md) untuk status aktual, kemudian PRD dan dokumen relevan:

- UI: [DESIGN.md](DESIGN.md), [API.md](API.md).
- Backend: [ARCHITECTURE.md](ARCHITECTURE.md), API, [DATA_MODEL.md](DATA_MODEL.md).
- AI/RAG: [AI_BEHAVIOR.md](AI_BEHAVIOR.md), [PRE_FINETUNING_READINESS.md](PRE_FINETUNING_READINESS.md), [keterangan snapshot](../data/rag/v2/README.md).
- Semua perubahan: [SECURITY.md](SECURITY.md), [TESTING.md](TESTING.md), [DEVELOPMENT.md](DEVELOPMENT.md), [DECISIONS.md](DECISIONS.md).
- Tahapan dan bukti: [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), [AUDIT.md](AUDIT.md).

Tidak perlu membaca arsip audit seluruhnya untuk setiap tugas. Pilih sumber yang memiliki fakta terkait. Periksa kode, git status dan lingkungan saat ini; catatan keberhasilan lama bukan bukti kondisi checkout sekarang.

## 2. Pemilik kebenaran dan perubahan

PRD memiliki kebutuhan/ID penerimaan; DESIGN memiliki interaksi/token; API memiliki wire contract; DATA_MODEL memiliki skema; AI_BEHAVIOR memiliki konteks/validasi; SECURITY memiliki kontrol; AUDIT memiliki bukti pemeriksaan. README hanya merangkum dan menautkan.

Bedakan **sudah tersedia dalam kode**, **direncanakan**, dan **belum diverifikasi saat runtime**. Jangan menyebut endpoint, perintah, model atau hasil tes tersedia sebelum ada artefak dan bukti. Jika mengubah kontrak, selaraskan seluruh dokumen pemilik yang terdampak dan catat alasan di DECISIONS. Detail aturan hanya dimiliki `docs/AGENTS.md`; [AGENTS.md](../AGENTS.md) di root hanya penunjuk singkat agar aturan tidak terduplikasi.

Kerjakan perubahan yang diotorisasi sampai selesai. Tidak perlu meminta persetujuan ulang untuk langkah rutin yang sudah tercakup instruksi pengguna. Untuk kebutuhan baru di luar cakupan, jelaskan dampak sebelum melakukannya. Jangan menghapus/mengganti pekerjaan pengguna, reset Git, atau membuat commit/publish tanpa instruksi.

## 3. Context7

Gunakan Context7 MCP untuk dokumentasi terkini saat membahas/menggunakan library, framework, SDK, API eksternal, CLI tool atau cloud service, termasuk sintaks, konfigurasi, setup, migrasi dan debugging khusus library. Ini berlaku meski library sudah dikenal.

1. Mulai dengan resolve-library-id berisi nama library dan kebutuhan dokumentasi, kecuali pengguna memberi ID persis /org/project.
2. Pilih kecocokan berdasarkan nama, relevansi, reputasi, cakupan snippet dan benchmark; gunakan versi spesifik bila disebutkan.
3. query-docs dengan ID terpilih dan satu konsep per query. Pisahkan routing/auth/cache kecuali pertanyaannya memang interaksi konsep.
4. Gunakan hasilnya; catat tautan resmi dan keterbatasan bila dokumentasi gagal diakses.

Tidak diperlukan untuk konsep pemrograman umum, refactor, script bahasa standar, review kode, atau debugging logika bisnis yang tidak membutuhkan API library baru. Jangan mengirim rahasia, isi chat, atau kode privat ke query dokumentasi.

## 4. Standar implementasi

- Gunakan rg untuk penelusuran. Baca implementasi sebelum mengganti pola. Pertahankan entrypoint Gradio/CLI lama selama migrasi.
- Default target: React/TypeScript/Vite dengan CSS Modules, FastAPI, SQLite; satu proses dan satu inferensi aktif. Jangan menambahkan backend model/provider kedua tanpa kebutuhan.
- Semua source DTO berasal dari Evidence backend. Tidak menyusun nomor pasal/URL/sanksi di frontend, tidak merender HTML mentah model, tidak menampilkan token sebelum validasi.
- Riwayat otoritatif berada di database; localStorage hanya tema. Tidak ada pencatatan isi chat default, data nyata pada fixture, atau DB/model/backup dalam Git.
- Pisahkan klarifikasi aplikasi, status domain jawaban dan status pekerjaan. Kesalahan teknis tidak menjadi respons hukum spekulatif.
- Konfigurasi/path ditentukan server. Batasi loopback dan origin/host; jangan memakai wildcard CORS atau mengubah bind menjadi publik.

## 5. Batas data dan eksperimen

Website tidak mengizinkan perubahan korpus, review_status, metadata hukum, indeks/hash, dataset SFT, benchmark beku, atau arsip audit secara diam-diam. Jangan mengubah angka/teks hukum agar tes lulus. Kerusakan artefak harus dilaporkan dengan bukti.

Dataset Q&A final v1 telah disiapkan dan manifest-nya berstatus `ready_for_training`; status ini hanya menyatakan kesiapan data. Jangan mengubah korpus, `review_status`, metadata hukum, indeks/hash, dataset SFT, benchmark beku, atau arsip audit secara diam-diam. Jangan mengklaim adapter berhasil sebelum ada training dan evaluasi aktual. Jalankan smoke run atau training penuh hanya ketika pengguna menginstruksikan pelaksanaan training dan gerbang persiapan terkait terpenuhi. Permintaan audit/preflight saja tidak memulai training.

## 6. Verifikasi dan pelaporan

Pilih pemeriksaan berdasarkan TESTING. Perubahan dokumentasi cukup dengan validasi tautan, kontrak, contoh JSON, pagar code block dan git diff --check. Perubahan logika membutuhkan tes perilaku yang relevan; jangan menulis tes hanya untuk membuktikan struktur implementasi.

Gunakan DB sementara dan resource palsu untuk tes isolasi. Jangan memakai riwayat pengguna, memuat/download model besar atau menjalankan training sebagai efek samping tes. Bila dependensi/bobot tidak tersedia, catat blocked; tidak memalsukan pass.

Sebelum selesai, periksa diff dan pastikan file yang berubah sesuai cakupan. Laporkan hasil konkret, pemeriksaan yang benar-benar dijalankan, serta batas yang material. Update AUDIT dengan tanggal, bukti dan status; laporan audit historis tidak diganti statusnya oleh hasil pengujian website.
