# Model data percakapan

**Status:** skema SQLite v1 telah diimplementasikan dalam repository website; pembuatan/migrasi skema serta persistensi memiliki bukti tes di [AUDIT.md](AUDIT.md). Batas retensi dan penghapusan tetap seperti di bawah.

**Pembaruan:** 17 Desember 2026.

**Acuan:** [API.md](API.md), [SECURITY.md](SECURITY.md).

## 1. Lokasi dan format

`Turn.progress_phase` pada API adalah metadata operasional sementara di memori worker. Ini bukan kolom SQLite dan tidak memerlukan migrasi skema. Selesai/gagal/restart menghilangkan tahap aktif; state turn dan pemulihan pending tetap mengikuti transaksi di bawah. Timer UI dihitung dari `started_at`, atau `created_at` bila worker belum mulai; timer tidak ditulis tiap detik ke database.

Database SQLite default `var/chat.sqlite3` relatif terhadap root proyek, bukan working directory terminal. Pengaturan server `KUHP_CHAT_DB` boleh menunjuk lokasi lokal lain; browser tidak dapat memilihnya. Folder var, file SQLite beserta -wal/-shm, log, dan backup diabaikan Git dan tidak disajikan sebagai aset.

Gunakan UUID untuk ID, TEXT untuk timestamp UTC, INTEGER untuk urutan/durasi, serta JSON UTF-8 pada TEXT untuk payload jawaban. Skema JSON memiliki `answer_schema_version=1`. Migrasi skema database memakai `PRAGMA user_version`; database baru dimulai versi 1. Versi yang lebih baru dari aplikasi ditolak tanpa menghapus data. Sebelum migrasi database berisi data, buat backup konsisten saat tidak ada worker aktif; jika backup gagal, jangan lanjut migrasi.

## 2. Tabel

| Tabel | Kolom |
| --- | --- |
| conversations | id TEXT PK; creation_request_id TEXT UNIQUE NOT NULL; title TEXT NOT NULL; created_at TEXT NOT NULL; updated_at TEXT NOT NULL |
| turns | id TEXT PK; conversation_id TEXT FK NOT NULL; client_request_id TEXT UNIQUE NOT NULL; input_content TEXT NOT NULL; mode TEXT NOT NULL; state TEXT NOT NULL; error_code TEXT NULL; error_message TEXT NULL; created_at TEXT NOT NULL; started_at TEXT NULL; finished_at TEXT NULL |
| messages | id TEXT PK; conversation_id TEXT FK NOT NULL; turn_id TEXT FK NOT NULL; sequence INTEGER NOT NULL; role TEXT NOT NULL; content TEXT NULL; answer_json TEXT NULL; answer_schema_version INTEGER NULL; created_at TEXT NOT NULL |

Foreign key conversation pada turns/messages dan turn pada messages menggunakan ON DELETE CASCADE. Aktifkan foreign_keys pada setiap koneksi. Gunakan CHECK untuk role/mode/state, sequence > 0, dan pasangan content/answer sesuai role. UNIQUE(conversation_id, sequence) serta UNIQUE(turn_id, role) memastikan paling banyak satu pesan user dan satu asisten per turn.

Tambahkan UNIQUE(id, conversation_id) pada turns dan FK komposit messages(turn_id, conversation_id) → turns(id, conversation_id) untuk mencegah pesan terhubung ke chat yang berbeda. Indeks daftar: conversations(updated_at, id); indeks riwayat: messages(conversation_id, sequence); indeks pemulihan: turns(state).

Relasi tidak menyimpan user/profile karena produk satu pengguna. Theme disimpan per browser dan tidak masuk database. Turn.input_content merupakan payload kanonis deduplikasi dan ikut dihapus bersama chat, bukan log terpisah.

## 3. Lifecycle dan transaksi

~~~mermaid
stateDiagram-v2
    [*] --> pending: simpan turn dan pesan user
    pending --> completed: simpan jawaban tervalidasi
    pending --> failed: error / timeout / restart
    completed --> [*]
    failed --> [*]
~~~

- Pembuatan chat idempoten berdasarkan creation_request_id. Judul awal “Chat baru”; pengiriman pertama mengisi judul sesuai DESIGN.
- Penerimaan turn: di bawah lock penerimaan proses, cek replay dahulu, cek slot/readiness dan chat, lalu masukkan turn dan pesan user serta perbarui updated_at dalam satu transaksi. Rollback jika salah satu gagal.
- Alokasi sequence dilakukan dalam transaksi write yang sama, bukan hitung di frontend. Jawaban selesai mendapat sequence berikutnya dalam conversation.
- Finalisasi: satu transaksi menyimpan pesan asisten, mengubah pending → completed, mengisi finished_at, dan memperbarui updated_at. Status domain tersimpan di answer_json.
- Kegagalan teknis: ubah pending → failed beserta pesan error aman, tanpa pesan asisten palsu; perbarui updated_at. Abaikan hasil terlambat jika state sudah terminal.
- Startup: tandai semua pending lama failed/interrupted. Pesan user tetap tersimpan, prosa model parsial tidak disimpan.
- Hapus chat: periksa tidak ada pending/worker aktif secara atomik terhadap penerimaan, lalu delete conversation dan cascade seluruh turn/pesan. Tidak memakai soft delete.

SQLite memakai WAL, busy_timeout 5.000 ms dan transaksi singkat; tidak memegang write lock selama retrieval/inferensi. Koneksi tidak dibagikan lintas thread. Pembacaan tetap tersedia selama pekerjaan AI berlangsung. Hanya satu proses server boleh menggunakan lifecycle worker ini.

## 4. Isi jawaban dan provenance

answer_json menyimpan seluruh AnswerDTO dari [API.md](API.md), termasuk salinan teks dan metadata bukti yang ditampilkan, efek terkait, tanggal snapshot, hash chunk, identitas model/adaptor, prompt_version dan context_truncated. Simpan sumber yang ditampilkan pada jawaban itu, bukan seluruh korpus.

Tidak menyimpan prompt lengkap, raw JSON model yang ditolak, tensor, token stream, atau riwayat hasil retrieval yang tidak ditampilkan sebagai bagian riwayat chat. Artefak evaluasi terkontrol memiliki jalur sendiri sesuai PRD dan tidak dihasilkan otomatis dari chat pengguna.

Jawaban lama dirender dari payload tersimpan, tidak diambil ulang dari korpus aktif. Bila tanggal/hash berbeda, UI memberi label snapshot jawaban lama. Payload rusak/versi tidak dikenal ditampilkan sebagai “Jawaban tersimpan tidak dapat dibaca”, tanpa menjalankan model atau menghapus record; catat temuan aman untuk pemulihan.

## 5. Retensi dan operasi

Riwayat disimpan sampai pengguna menghapus chat. Tidak ada ekspor, sinkronisasi, penghapusan massal, atau retensi otomatis v1. Browser berbeda pada server yang sama melihat database yang sama; browser pada laptop lain tidak dapat mengaksesnya karena loopback.

Hapus chat menjamin penghapusan logis record aplikasi dan cache UI. SQLite WAL, backup, dan disk dapat menyisakan data; tidak ada klaim secure erase. Reset manual seluruh riwayat hanya dilakukan setelah server berhenti dan target database beserta sidecar dipastikan, dengan izin eksplisit untuk penghapusan data. Petunjuk operasi ada di [DEVELOPMENT.md](DEVELOPMENT.md).
