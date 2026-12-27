# Rencana pengujian dan penerimaan

**Status:** spesifikasi dan prosedur pengujian website. Hasil aktual, commit, dan batas verifikasi dicatat terpisah di [AUDIT.md](AUDIT.md).

**Pembaruan:** 27 Desember 2026.

**Kebutuhan otoritatif:** [PRD.md](PRD.md).

**Bukti aktual:** [AUDIT.md](AUDIT.md).

## 1. Lapisan pengujian

| Lapisan | Strategi |
| --- | --- |
| Unit bisnis | unittest Python, generator/retriever palsu, DB SQLite sementara; resolver konteks, budget, status, serializer sumber, dan transaksi. |
| Kontrak API | Backend test client dengan resource palsu; payload, status HTTP, error envelope, origin/host, deduplikasi dan pemulihan. |
| Antarmuka | Pemeriksaan TypeScript, build, dan pengujian browser atas perilaku pengguna; jangan menulis tes yang hanya menyalin struktur komponen. |
| Integrasi lokal | SQLite nyata sementara, snapshot v2 bundel, embedding lokal, lalu generator lokal bila tersedia. |
| Evaluasi AI | Benchmark independen dan penilaian manusia sesuai PRD; terpisah dari keberhasilan UI/API. |

Semua test menggunakan skenario sintetis dan lokasi DB sementara yang eksplisit. Jangan memakai var/chat.sqlite3 pengguna, menjalankan training, mengubah korpus atau membangun ulang indeks sebagai efek samping tes.

Generator palsu membuktikan integrasi dan penanganan error, bukan kualitas model. Mode source_only dengan embedding nyata membuktikan jalur retrieval; tidak membuktikan inferensi LLM.

## 2. Matriks penerimaan

| ID | Kebutuhan | Skenario dan hasil yang harus terlihat |
| --- | --- | --- |
| T-01 | WEB-01, WEB-04 | Route / saja; chat baru tidak membuat record sampai kirim; kirim pertama membuat satu chat berjudul dari pesan pertama; sumber/pengaturan tetap di halaman yang sama. |
| T-02 | WEB-02, FR-03 | “Apa isi Pasal 492?” → “Jelaskan pasal itu”; rujukan pasal dipertahankan. Pasal eksplisit baru mengganti rujukan lama. Dua calon rujukan meminta klarifikasi tanpa klaim hukum. |
| T-03 | WEB-02, FR-03 | Fakta waktu kejadian pada pesan sebelumnya tetap membatasi follow-up; tahun nama UU tidak dianggap tahun kejadian; tanggal sebelum awal cakupan ditahan. Chat baru tidak mewarisi fakta. |
| T-04 | WEB-03 | Refresh, tutup/buka browser dan restart server mempertahankan isi/urutan; browser kedua melihat chat yang sama; tema browser boleh berbeda. |
| T-05 | WEB-04 | Daftar berdasarkan aktivitas terbaru; cursor valid/rusak; hapus dengan konfirmasi menghilangkan chat, turn, pesan, dan cache; percakapan lain tetap ada; hapus pending ditolak. |
| T-06 | WEB-05 | Enter, Shift+Enter, IME, spasi kosong, emoji di batas 1.000 code point, dua klik kirim, dan clipboard gagal. Tidak ada pesan ganda. |
| T-07 | WEB-06, FR-04, FR-05 | Sumber menampilkan citation/locator/teks/status/efek/halaman/URL lengkap; jawaban lama tetap memakai snapshot tersimpan; teks tidak mengikat berlabel. |
| T-08 | WEB-07, WEB-11 | Kedua tema pada 1440, 1024, 768 dan 390 px; zoom 200%; keyboard, fokus dialog/drawer, Escape, label, aria-live, reduced motion, kontras. |
| T-09 | WEB-08 | Penerimaan POST timeout di jaringan lalu replay ID sama menghasilkan satu turn; refresh pending melanjutkan polling; pindah chat tidak membatalkan worker; restart pending menjadi failed/interrupted. |
| T-10 | WEB-08, WEB-10 | Health/riwayat terbaca saat loading dan inferensi; mode tidak tersedia mendapat 503 tanpa pesan tersimpan; adapter hanya tampil bila siap; source_only berlabel. |
| T-11 | WEB-09 | Host/origin palsu, origin null/hilang pada mutasi, form POST, body berlebih, cross-site GET, traversal dan file privat ditolak; log tidak mengandung isi sintetis yang dikirim. |
| T-12 | FR-05, FR-06 | ID/nomor pasal/URL buatan, angka sanksi dalam prosa, JSON rusak dan instruksi berbahaya menghasilkan respons aman; raw model tidak ada di DOM/DB. |
| T-13 | WEB-02, WEB-08 | Batas empat pasangan dan budget token dihormati; sumber/efek utuh; konteks terpotong diberi flag; sumber minimum tidak muat → failed, tanpa generasi spekulatif. |
| T-14 | WEB-08, WEB-09 | Dua tab mengirim serentak: satu diterima, satu busy tanpa pesan tambahan; replay ID dengan payload berbeda conflict; balapan delete/kirim konsisten; timeout tidak melepas slot worker lebih awal. |
| T-15 | WEB-03, WEB-08 | DB gagal saat penerimaan rollback; gagal finalisasi tidak menjadi jawaban sukses; payload jawaban rusak dapat ditampilkan sebagai gagal dibaca tanpa dihapus; versi DB lebih baru ditolak. |
| T-16 | FR-07, FR-08, FR-09 | Jalankan pertanyaan independen pada snapshot + model dasar; simpan provenance/latensi; adapter dievaluasi pada bukti/prompt yang sama setelah siap. Tidak memakai benchmark diagnostik sebagai hasil final. |
| T-17 | FR-01, FR-02, FR-10 | Loader menolak status/hash tidak sesuai, pasal eksplisit ditemukan atau dinyatakan tidak ada tanpa mengganti pasal. Fixture perubahan snapshot menolak indeks lama dan mensyaratkan pasangan versi yang cocok; tidak mengubah atau mempromosikan data bundel dalam tes. |
| T-18 | WEB-12 | Uji parafrasa sapaan dan pertanyaan identitas/kemampuan dengan generator model: hasil percakapan tidak punya evidence ID/sumber dan tidak memanggil retrieval; penolakan luar cakupan dan keluaran router yang tidak terbaca hanya diteruskan bila skor sumber mencapai ambang; pesan campuran yang meminta penjelasan hukum tetap memakai bukti. `source_only` tetap tanpa LLM. Penentuan maksud tidak memakai daftar kata pemicu. |
| T-19 | FR-11, WEB-02 | Pertanyaan hukum umum/hipotetis dengan variasi parafrasa, termasuk kata “kalau/jika/misalnya”, dapat dijawab supported bila bukti cukup; permintaan penerapan kasus nyata dengan fakta penting yang hilang menghasilkan needs_facts; follow-up luas memakai konteks hukum sebelumnya dan dapat mencari ketentuan terkait. Kategori ditentukan model dari konteks penuh, bukan satu kata. |
| T-20 | FR-05, FR-06 | Keluaran `supported`/`out_of_scope` yang menghilangkan kolom `missing_facts` boleh dinormalisasi menjadi daftar kosong tanpa melonggarkan validasi bukti. Keluaran `needs_facts` yang menghilangkan pertanyaan klarifikasi tetap ditahan. Nomor pasal dari query rewrite model tidak boleh memicu exact lookup bila pengguna tidak menyebut pasal dan backend tidak menyelesaikan rujukan riwayat. |
| T-21 | FR-05, FR-06 | Jawaban yang gagal validasi mendapat tepat satu percobaan ulang; angka pidana/denda harus ada pada bukti yang dikutip; `legal_basis` disalin dari teks sumber; pasal yang tidak ada menghasilkan sumber kosong. |
| T-22 | FR-07, FR-08, FR-09 | Set pertanyaan awam beku `lay_dev_v1` (51 kasus, untuk penyetelan dan pemilihan checkpoint) dan `lay_final_v1` (101 kasus, hanya perbandingan akhir) dijalankan dengan `scripts/evaluate_lay.py`. Soal dan pemeriksaannya dibuat AI; belum ditinjau manusia atau ahli hukum. |
| T-23 | FR-07, FR-08 | Data V6 (`scripts/validate_sft_v6.py`): setiap baris lolos validator aplikasi; tidak ada soal tes awam, soal benchmark lama (termasuk yang mirip kata ≥ 0,6), atau pasal benchmark lama di luar daftar D-26; tidak ada pasal di train dan validation sekaligus; tidak ada filler V5; semua baris muat 3.584 token. `tests/test_sft_v6.py` menguji aturan konversi tabel tim (penempatan rujukan, kalimat delik, jawaban "tergantung"), pemilihan chunk yang dikutip, kueri router, dan notebook V6 (cek checkpoint lengkap, ZIP sementara) tanpa model. |
| T-24 | WEB-08, FR-05, FR-06 | Indikator proses aktual (`tests/test_turn_progress.py`): enum allowlist `progress_phase` tampil saat `pending`, hilang saat terminal, dan mencakup percobaan ulang perbaikan `chat-v11`. Flag `--turn-timeout` dan launcher V6 (`tests/test_web_foundation.py`, `tests/test_start_v6_web.py`): nilai positif diteruskan, nilai `≤ 0` ditolak, handoff/RAG terverifikasi. Rujukan silang di teks bukti terpilih diizinkan dan `statute_quotes` terisi verbatim saat diminta bunyi pasal (`tests/test_answer_flow.py`); pertanyaan daftar pasal memprioritaskan pasal berbeda (`tests/test_search_many.py`). |

Tes model-output guardrail harus meliputi semua status Answer dan membedakan needs_facts aplikasi tanpa evidence dari needs_facts model yang wajib evidence. Tunjukkan bahwa sumber yang dicantumkan ada pada prompt, bukan hanya kandidat retrieval yang dikeluarkan karena budget.

## 3. Pemeriksaan yang dapat dijalankan sekarang

Suite Python mencakup guardrail, retrieval, chat engine, API, persistensi, keamanan, dan alur turn website. Perintah dari root dengan interpreter yang telah dipasangi dependensi:

~~~powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

Perintah ini dapat memakai bobot embedding untuk tes retrieval lama; lingkungan checkout mungkin belum siap. Gagal karena dependensi/bobot tidak ada dicatat sebagai blocked, bukan kelulusan atau regresi aplikasi. Paket dan bobot tidak diunduh hanya untuk menyusun dokumen.

Untuk perubahan dokumentasi saja: periksa target tautan relatif seluruh Markdown aktif (`README.md`, `AGENTS.md`, `docs/*.md`, serta dokumen rujukan di `data/` dan `audit/`), pagar code block, contoh JSON, referensi ID kebutuhan, konsistensi endpoint/enum/default lintas dokumen, `git diff --check` dan daftar file berubah. Tidak perlu menjalankan model atau tes UI yang belum ada.

## 4. Urutan gerbang dan bukti

1. **Dokumen:** tautan/kontrak konsisten; pemilik persyaratan jelas; status rencana terpisah dari fakta.
2. **API/DB:** T-01, T-04, T-05, T-09, T-14, T-15 dengan resource palsu.
3. **AI integrasi:** T-02, T-03, T-07, T-12, T-13; guardrail lama tidak regresi.
4. **UI/keamanan:** T-06, T-08, T-10, T-11 dan pengulangan end-to-end alur inti.
5. **Demo nyata:** T-16, source_only dan LLM nyata, pengukuran cold start terpisah dari median/p95 setelah siap; target performa PRD tetap target sampai terukur.

Tiap bukti mencatat tanggal, commit, lingkungan, mode, versi/hash korpus, model/adaptor bila dipakai, perintah/prosedur, hasil, keterbatasan dan lokasi artefak. Hasil pass memakai generator palsu tidak menutup gerbang model nyata. Jika ada sitasi palsu, klaim sanksi salah, kebocoran riwayat atau salah versi, rilis demo ditahan sampai perbaikan dan regresi lulus.
