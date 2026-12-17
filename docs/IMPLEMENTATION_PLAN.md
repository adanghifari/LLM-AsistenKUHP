# Tahapan implementasi website

**Status (17 Desember 2026):** Tahap 0, Tahap 1, Tahap 2 (fixture + `source_only` nyata + model dasar lokal `.models/Qwen3-4B` `base`), Tahap 3 (antarmuka chat satu halaman + Liquid Glass), dan Tahap 4 (audit keamanan `T-11` & penerimaan akhir website satu origin `web/dist/` dengan pengukuran cold start/latensi `E-17`) telah diselesaikan dan lulus untuk versi yang diuji. Routing model-led `chat-v8` juga lulus 20 tes chat, 28 tes guardrail, typecheck, lint, build, dan smoke Qwen terbatas; submit UI browser belum diulang dan kualitas ringkasan hukum masih memiliki batas. **Jalur ML terpisah** (`ML-01`: dataset SFT final, training QLoRA/`--adapter`, benchmark independen `T-16`, serta peninjauan hukum `LEGAL-01`) tetap terbuka.

**Pembaruan:** 17 Desember 2026.

**Kebutuhan:** [PRD.md](PRD.md). **Penerimaan:** [TESTING.md](TESTING.md).

## Tahap 0 — Acuan dan kontrak

Hasil: PRD, desain, arsitektur, API, data, perilaku AI, keamanan, pengujian, operasi, dan keputusan terhubung melalui README di `docs/`, dengan [AGENTS.md](../AGENTS.md) di root sebagai penunjuk tunggal ke [docs/AGENTS.md](AGENTS.md). AUDIT memisahkan pemeriksaan dokumentasi dari kesiapan website/model.

Syarat selesai: seluruh tautan lokal aktif valid, instruksi agen dapat ditemukan dari root, kontrak selaras (termasuk [DESIGN.md](DESIGN.md) vs `D-01`/`D-02`/`D-06`), bukti pemeriksaan dokumentasi dicatat di [AUDIT.md](AUDIT.md). Tidak mengubah dataset, indeks, training, atau kode aplikasi pada tahap ini.

## Tahap 1 — Fondasi frontend, backend dan persistensi

Dependensi: tahap 0. Seluruh cakupan Tahap 1 sudah diwujudkan dan teruji pada resource palsu via DI serta SQLite sementara: `web/` (React/TypeScript/Vite + CSS Modules, `dev`/`build`/`typecheck`/`lint`, `.node-version`, `web/package-lock.json`), `.venv` Python 3.12 + `requirements.lock`, `src/kuhp_assistant/web/` (`__main__.py`, `app.py`, `config.py`, `repository.py`, `schemas.py`, `service.py`, `security.py`, `worker.py`), `GET /api/v1/health` jujur, dev proxy `127.0.0.1:5173`, penyajian build `web/dist/` satu origin, batas loopback/host/origin/aset, skema SQLite v1 (WAL, FK, indeks, backup pra-migrasi, penolakan versi lebih baru), CRUD `/api/v1/conversations`, `POST /api/v1/conversations/{id}/turns` + `GET /api/v1/turns/{id}`, deduplikasi & konflik payload, worker slot tunggal non-blocking dengan timeout + buang hasil terlambat, recovery `interrupted`, serta bukti backend/worker untuk `T-01`, `T-04`, `T-05`, `T-09`, `T-14`, `T-15` (bagian UI/lintas browser menunggu Tahap 3). Aplikasi nyata tetap melaporkan `ready=false` tanpa membuat jawaban AI palsu.

Syarat selesai: T-01, T-04, T-05, T-09, T-14, T-15 lulus pada resource palsu; DB pengguna tidak tersentuh; health tetap merespons selama worker uji berjalan.

## Tahap 2 — Konteks dan mesin snapshot

Dependensi: tahap 1. Sudah diwujudkan dan teruji: `src/kuhp_assistant/chat_engine.py`, `rag_snapshot.py` (`effective_from`), `model.py` (`format_messages`/`count_chat_tokens`/`generate_messages`) tanpa merusak signature `SnapshotAssistant.ask` dan `HFGenerator.__call__`, loader riwayat otoritatif DB per percakapan (`repository.get_completed_history`), resolver rujukan lanjutan & klarifikasi aplikasi vs model, pemeriksaan waktu lintas pesan (`effective_from`), budget tokenizer (4.096 / 1.024 / 4 pasangan / evidence utuh), serializer `SourceDTO` lengkap + sanitasi URL, serta integrasi nyata snapshot RAG v2 + `.models/multilingual-e5-small` (revisi `614241f622f53c4eeff9890bdc4f31cfecc418b3`, SHA-256 cocok) dalam mode `source_only` (`54/54` tes lulus, LLM tidak dimuat).

Syarat selesai: `T-02`, `T-03`, `T-07` (lapisan DTO/provenance), `T-12`, `T-13`, guardrail lama, API `source_only` nyata, serta integrasi nyata `.models/Qwen3-4B` (`base`, revision `1cfa9a7208912126459214e8b04321603b3df60c`, NF4 4-bit pada RTX 4050 6 GB) lulus uji smoke test (`E-15`); model `base` yang ditahan oleh guardrail pada beberapa kasus (`validation_failed`) dan ketiadaan adapter `--adapter` dicatat jujur di [AUDIT.md](AUDIT.md). Tidak mengklaim kualitas jawaban atau `finetuned` lulus tanpa evaluasi independen.

## Tahap 3 — Antarmuka satu halaman

Dependensi: kontrak tahap 1 stabil. Antarmuka chat satu halaman dan pengalaman pengguna telah disesuaikan ke sistem monokrom editorial `DESIGN.md Pro` + Liquid Glass monokrom pada `web/src/` (`Icons.tsx`, `Sidebar`, `MessageList`, `SourcePanel`, `Composer`, `ConfirmDeleteDialog`, `SettingsDialog`, `theme.ts`, `api/client.ts`, `utils/format.ts`, dengan `@fontsource/inter` lokal bebas CDN) lengkap dengan layar kosong terpusat + `category-chip`, header kaca `64px` & search-pill kaca mengambang, CTA primer tunggal, balasan tanpa kotak bersarang, kartu sumber `research-card` datar, pemilihan chat via query `?chat=<id>`, pembuatan chat pada kirim pertama, identitas request stabil, polling 1 detik + backoff jaringan, pemeliharaan draft saat gagal, pilihan mode dari `/health`, detail sumber/status hukum/efek putusan/`https://`, salin teks biasa, auto-scroll menghormati pembaca, validasi runtime payload rusak, tema terang/gelap/sistem (`kuhp.theme`), drawer responsif + `inert` + fokus keyboard/`aria-live`/`prefers-reduced-motion`, serta tanpa landing/login/upload/edit/regenerate/streaming.

Status selesai Tahap 3: **selesai** — `typecheck`, `lint`, `vite build`, dan pengujian browser headless Chromium Playwright terhadap backend `--source-only` nyata serta skenario sintetis (`T-01`, `T-04`–`T-08`, `T-10`, `T-15` tampilan UI) lulus pada kedua tema, viewport target (`1440`, `1024`, `768`, `390 px`), dan zoom `200%`, dengan `7` screenshot bukti tanpa data pribadi di [audit/ui_evidence/](../audit/ui_evidence/01-empty-1440-light.png).

## Tahap 4 — Pengamanan dan penerimaan demo

Dependensi: tahap 2 dan 3. Seluruh pengujian penerimaan website (`T-01`–`T-15`, `T-17` sisi loader/guardrail) pada hasil build satu origin `http://127.0.0.1:8000` ([web/dist/](../web/dist/index.html)) telah lulus pada 16 Desember 2026 ([AUDIT.md](AUDIT.md) Bagian 12 & 13, [README.md](../README.md), [DEVELOPMENT.md](DEVELOPMENT.md)):
- **Website & keamanan (`62/62` Python + Playwright Chromium + HTTP/TCP probes):** lulus end-to-end pra-restart & pasca-restart pada DB sementara, multi-browser tema terpisah, responsif `1440..390 px`, `9` screenshot bukti (`audit/ui_evidence/01..09*.png`), dan redaksi log terverifikasi.
- **Retrieval nyata (`source_only`, `E5` CPU + Snapshot v2):** `N=5` warm median `0,372 s` (`p95` `0,386 s` interp / `0,389 s` rank); menampilkan kandidat sumber tanpa klaim evaluasi relevansi LLM.
- **Model dasar lokal (`Qwen/Qwen3-4B` `base` 4-bit NF4, RTX 4050 6 GB):** cold start penuh `41,14–41,29 s`, warm `N=5` LLM median `27,724 s` (`p95` `33,444 s` interp / `33,571 s` rank; `health` tetap `200` `1,75 ms` median). Sebagian keluaran `base` masih ditahan aman ke `validation_failed`, sedangkan `supported` (pencurian vs penggelapan) dan `out_of_scope` (Perda sungai) berjalan nyata.
- **Yang belum selesai / tetap dipisahkan:** mode `finetuned` (`--adapter`), benchmark independen `T-16`, dan evaluasi kualitas hukum manusia (`LEGAL-01`). Pengujian website tidak pernah dinyatakan sebagai kelulusan fine-tuning maupun kualitas hukum.

## Jalur ML terpisah

Selesainya website tidak menyelesaikan tugas fine-tuning. Benchmark independen → baseline → Q&A terkurasi → validasi/smoke test → training → perbandingan tetap mengikuti [PRE_FINETUNING_READINESS.md](PRE_FINETUNING_READINESS.md). Jangan membuat dataset SFT final atau menjalankan training tanpa instruksi tahap tersebut. A/B model harus memakai snapshot, konteks, prompt dan parameter yang sama.

Gradio dipertahankan selama migrasi dan baru dapat dipensiunkan melalui keputusan terpisah setelah website diterima. Setiap tahap memperbarui bukti/status, tanpa otomatis membuat commit, menerbitkan layanan, atau mengubah konfigurasi mesin di luar kebutuhan yang diotorisasi.
