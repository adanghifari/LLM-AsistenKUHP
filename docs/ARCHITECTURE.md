# Arsitektur website Asisten KUHP

**Status:** rancangan target; modul website dan database belum tersedia.

**Pembaruan:** 16 Desember 2026.

**Acuan:** [PRD.md](PRD.md), [DECISIONS.md](DECISIONS.md).

## 1. Keadaan sekarang dan tujuan

Kode sekarang: `app.py` menyediakan Gradio satu pertanyaan; `SnapshotAssistant.ask(question, mode)` mengatur retrieval dan validasi; `HFGenerator` menjalankan model dasar/adaptor. Tidak ada API percakapan, database riwayat, frontend React, atau konteks lintas pesan. Serializer `Answer.as_dict()` belum memuat semua metadata Evidence untuk UI website.

Website menambahkan lapisan percakapan di atas mesin tersebut. Korpus aktif tetap snapshot `data/rag/v2/`. Jalur pilot delapan pasal bukan default dan bukan pengganti snapshot dalam pengujian website.

~~~mermaid
flowchart TD
    U[Browser: React / TypeScript] -->|JSON, satu origin| API[FastAPI /api/v1]
    API --> C[Layanan percakapan dan turn]
    C <--> DB[(SQLite lokal)]
    C -->|satu pekerjaan aktif| W[Worker inferensi dalam proses]
    W --> P[Resolusi konteks dan budget token]
    P --> R[HybridRetriever dan snapshot terverifikasi]
    R --> L[HFGenerator base / adapter]
    L --> V[Validator dan serializer sumber]
    V -->|transaksi final| DB
    API -->|GET status turn| U
    S[Build frontend statis] --> U
~~~

## 2. Batas komponen

| Bagian | Tanggung jawab | Batas |
| --- | --- | --- |
| Frontend | Sidebar, pesan, composer, tema, polling, dialog | Tidak menyusun sumber hukum, prompt, atau riwayat terpercaya untuk backend. |
| API | Validasi request, origin/host, respons DTO/error | Tidak mengirim stack trace, prompt mentah atau path model. |
| Layanan percakapan | CRUD, deduplikasi, urutan turn, lifecycle pekerjaan | Transaksi singkat; tidak memegang transaksi selama inferensi. |
| Konteks AI | Memuat riwayat sendiri, resolusi rujukan, token budget | Tidak mengambil chat lain atau percaya jawaban lama sebagai sumber hukum. |
| Mesin snapshot | Retrieval, generator, guardrail | Pertahankan perilaku single-turn/CLI lama dengan parameter baru opsional. |
| Serializer website | DTO lengkap dari Evidence dan Answer | Jangan gunakan HTML hasil render Gradio atau URL yang ditulis model. |
| Repository SQLite | Migrasi skema, query terparameter, transaksi | Koneksi per operasi/worker; tidak berbagi koneksi request ke thread lain. |

Lokasi target: frontend pada `web/`; backend web pada `src/kuhp_assistant/web/` dengan modul app, schemas, service, repository dan worker; orkestrasi chat pada `src/kuhp_assistant/chat_engine.py`. Lokasi tersebut belum dibuat. Gunakan CSS Modules dan state React lokal; tidak perlu router atau global state library untuk v1. SQLite memakai modul standar Python, bukan layanan database terpisah.

## 3. Startup, hosting dan eksekusi

- Demo: browser membuka `http://127.0.0.1:8000/`; API pada `/api/v1` dan aset dari `web/dist/`. Layani hanya hasil build, bukan root repo. Route API yang tidak dikenal tetap JSON 404, tidak tertelan fallback HTML.
- Pengembangan: frontend `http://127.0.0.1:5173` mem-proxy `/api` ke port 8000 tanpa membuang prefix. Origin dev hanya diizinkan saat mode development.
- Satu proses server, satu worker inferensi. Jangan gunakan beberapa worker server atau menjalankan Gradio bermodel bersamaan pada GPU demo.
- Saat startup, buka/migrasikan DB, tandai turn pending dari proses lama sebagai failed/interrupted, lalu mulai loader resource. Health dan riwayat harus tersedia selama model loading.
- Resource retrieval dan model dimuat sekali per lifecycle, tidak per request. Jalankan load dan inferensi blocking di thread worker, bukan event loop. Jika retrieval gagal, tidak ada mode siap. Jika LLM gagal tetapi retrieval siap, source_only tetap dapat dipilih secara eksplisit.
- Satu slot proses melindungi retrieval, generation, serta disable/enable adapter dari request paralel. Tidak ada antrean v1; request berbeda saat busy mendapat 409 tanpa menyimpan pesan baru.
- Saat shutdown, berhenti menerima turn baru; tunggu pekerjaan aktif sampai grace period 30 detik. Jika harus berhenti lebih awal, recovery startup menangani pending; tidak mengulang generasi otomatis.

Dasar: [lifespan FastAPI](https://fastapi.tiangolo.com/advanced/events/), [frontend statis](https://fastapi.tiangolo.com/tutorial/frontend/), [Vite backend integration](https://vite.dev/guide/backend-integration.html). API library final disesuaikan versi terkunci saat implementasi, bukan diasumsikan tersedia pada dependensi lama.

## 4. Alur turn dan pemulihan

1. Frontend memuat health dan daftar chat. Chat baru belum punya record; saat kirim pertama, buat conversation, lalu kirim turn dengan client_request_id UUID yang sama untuk setiap retry penerimaan.
2. API memeriksa deduplikasi sebelum busy/readiness. Permintaan identik untuk turn yang sudah diterima mengembalikan turn lama. Perbedaan isi/mode pada ID sama ditolak.
3. Dalam bagian kritis slot: periksa readiness dan chat, simpan turn pending beserta pesan pengguna satu kali dalam transaksi, lalu jadwalkan worker. Jika penjadwalan gagal, tandai failed dan lepaskan slot.
4. Worker memuat hanya turn selesai sebelum turn ini, membangun konteks menurut [AI_BEHAVIOR.md](AI_BEHAVIOR.md), mencari bukti, menghasilkan/menahan jawaban, dan memvalidasi.
5. Transaksi final memasukkan satu pesan asisten dan menandai completed. Kegagalan teknis menandai failed tanpa menyimpan keluaran model mentah; slot dilepas dalam semua jalur.
6. Frontend polling status setiap 1 detik dan berhenti pada status terminal; pindah chat menghentikan polling UI, pekerjaan server tetap berjalan. Refresh memuat active_turn dari detail chat dan meneruskan polling.

Batas pemrosesan awal 180 detik (termasuk retrieval/generasi setelah diterima). Worker memeriksa deadline antar tahap dan kondisi berhenti generasi. Jika operasi native belum berhenti pada deadline, UI dapat melihat failed/timeout tetapi slot tetap dikunci sampai worker benar-benar selesai; hasil terlambat dibuang. API menolak inferensi baru selama busy. Pembatalan request HTTP bukan pembatalan GPU.

Penghapusan conversation dengan turn pending atau worker aktif pada conversation itu ditolak. Gunakan pengecekan atomik yang sama dengan penerimaan turn untuk mencegah balapan hapus/kirim. Health tetap responsif saat worker sibuk.

## 5. Kompatibilitas dan batas bukti

UI Gradio, CLI, skema snapshot, dan arsip audit tetap tersedia. Jangan mengubah dataset untuk menyelesaikan kebutuhan tampilan. Konteks dan DTO baru harus diuji terhadap jalur snapshot, bukan hanya pilot. Perubahan prompt untuk multi-turn dicatat versinya; evaluasi A/B tetap memakai prompt/konteks yang sama pada kedua model.

Riwayat menyimpan salinan bukti jawaban agar tampilan lama stabil. Memilih chat lama tidak memuat model atau korpus lamanya secara otomatis. Pesan berikutnya memakai konfigurasi aktif dengan tanggal snapshot baru terlihat pada jawaban. Detail persistensi ada di [DATA_MODEL.md](DATA_MODEL.md); mitigasi akses lokal ada di [SECURITY.md](SECURITY.md).
