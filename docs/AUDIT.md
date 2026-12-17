# Audit dan register bukti website

**Pembaruan:** 17 Desember 2026.

**Cakupan:** paket dokumentasi dan kesiapan implementasi website.

**Status website:** Implementasi lokal (React/TypeScript/Vite, FastAPI, SQLite) dan bukti browser/model sebelumnya tercatat di bawah. Pada merge gabungan tanggal 17 Desember, 73/73 tes Python serta frontend typecheck, lint, dan build lulus; npm ci melaporkan 0 kerentanan. Working tree kini menggunakan `chat-v8`; 20 tes chat, 28 tes guardrail, serta typecheck, lint, dan build lulus. Smoke Qwen v8 menunjukkan routing percakapan dan retrieval multi-turn, tetapi masih mencatat ringkasan unsur hukum yang terlalu padat; batas dan rincian ada di Bagian 22. Ini bukan benchmark dan tidak mengganti bukti E-15/E-17 yang berasal dari lingkungan RTX 4050 6 GB serta snapshot lama 1.928 chunk.

Dokumen ini tidak mengganti [audit korpus historis](../audit/INDEX.md), [validasi snapshot](../data/rag/v2/validation.json), atau penilaian hukum manusia. PASS pada validator paket sumber adalah bukti historis artefak tersebut, bukan hasil pengujian jawaban atau website.

## 1. Aturan pencatatan

Status temuan: open, planned, in_progress, resolved, accepted_limit. Status pemeriksaan: PASS, FAIL, BLOCKED, NOT_RUN. resolved memerlukan bukti perbaikan dan verifikasi, bukan sekadar rencana.

Severity: tinggi untuk kebocoran data/sitasi palsu atau kegagalan guardrail; sedang untuk kegagalan alur inti atau klaim kesiapan keliru; rendah untuk ketidakjelasan dokumentasi yang tidak mengubah perilaku. Fitur yang memang belum dibangun dicatat sebagai pekerjaan planned, bukan kerentanan aktif pada endpoint yang belum ada.

Setiap hasil baru mencatat tanggal, commit/working tree, lingkungan, prosedur/perintah, hasil, artefak dan batas klaim. Jangan mencatat isi chat nyata, rahasia, prompt mentah atau path pribadi ke laporan.

## 2. Inventaris bukti

| ID | Sumber yang diperiksa | Hasil dan batas |
| --- | --- | --- |
| E-01 | app.py | Kode Gradio dan render jawaban/sumber ada; input satu pertanyaan, bukan riwayat chat. Tidak dijalankan pada pekerjaan dokumentasi. |
| E-02 | src/kuhp_assistant/snapshot_engine.py dan model.py | Orkestrasi snapshot serta generator base/adaptor ada; ask menerima satu pertanyaan dan mode. Integrasi model nyata belum diuji pada checkout ini. |
| E-03 | src/kuhp_assistant/engine.py dan rag_snapshot.py | Status domain, validator dan Evidence ada. Serializer lama belum memuat metadata lengkap DTO website. |
| E-04 | data/rag/v2/manifest.json, validation.json dan index/manifest.json | Paket menyatakan snapshot 2026-12-15, 1.928 chunk dan validator PASS. Angka lain mengikuti kartu dataset. Tidak menjalankan ulang validator atau verifikasi hukum. |
| E-05 | Struktur root dan requirements.txt | Tidak ada web, modul backend web, .venv atau .models pada saat inspeksi. Runtime/dependensi tidak disiapkan sebagai bagian tugas dokumen. |
| E-06 | tests/test_guardrails.py | Kode tes guardrail/pipeline ada; bukan bukti tes tersebut telah dijalankan pada sesi ini. |
| E-07 | git status sebelum perubahan awal | Working tree bersih sebelum penulisan paket panduan pada baseline commit ac25961; riwayat pemeriksaan awal sebelum pemindahan ke `docs/`. |
| E-08 | Working tree pasca-penataan `docs/` (16 Des 2026) | 15 dokumen berada di `docs/` (termasuk `docs/AGENTS.md`), `README.md` dan penunjuk `AGENTS.md` di root, serta dokumen domain di `data/` dan `audit/`. `python --version` pada PATH terbaca `Python 3.11.15`; `.venv/` dan `.models/` tetap belum tersedia. |
| E-09 | Fondasi website, `.venv`, dan `web/` (16 Des 2026) | `.venv` (`Python 3.12.13`) terpasang dengan `99` paket (`requirements.lock`); `web/` (`Node 24.18.0`, `web/package-lock.json`) lulus `typecheck`, `lint`, `build`; `tests/test_web_foundation.py` (`7/7`), `tests/test_guardrails.py` (`17/17`), serta uji server langsung `python -m kuhp_assistant.web --source-only` dan proxy Vite lulus. `.models/` tetap belum tersedia dan model tidak dimuat. |
| E-10 | Persistensi SQLite & API conversation (16 Des 2026) | `src/kuhp_assistant/web/repository.py`, `schemas.py`, `service.py`, `app.py`, serta `tests/test_web_conversations.py` (`12/12`) lulus dengan SQLite sementara (skema v1, WAL, FK, indeks, backup pra-migrasi, penolakan `user_version > 1`, replay idempoten, cursor pagination, cascade delete + `409 conversation_busy`, judul 60 code point, rollback, koneksi per operasi lintas thread). Alur turn/worker belum dibangun. |
| E-11 | Alur turn & worker slot tunggal (16 Des 2026) | `src/kuhp_assistant/web/worker.py`, `repository.py`, `service.py`, `app.py`, serta `tests/test_web_turns.py` (`8/8`) lulus dengan processor palsu via DI dan DB sementara: `POST /conversations/{id}/turns`, `GET /turns/{id}`, `active_turn`, 2 permintaan serentak (`202` vs `409 inference_busy`), replay/konflik (`409 request_conflict`), timeout dengan worker belum berhenti + buang hasil terlambat, restart recovery `interrupted`, balapan kirim/hapus, rollback & kegagalan storage (`database="error"`), serta `health` responsif (`200`). Aplikasi nyata tanpa DI tetap `ready=false` (`503`). |
| E-12 | Layanan chat multi-turn & `SourceDTO` (16 Des 2026) | `src/kuhp_assistant/chat_engine.py`, `rag_snapshot.py` (`effective_from`), `model.py` (`count_chat_tokens`/`generate_messages`), `web/service.py`, `web/app.py`, serta `tests/test_chat_engine.py` (`7/7`) lulus dengan fixture retriever/generator/tokenizer; `tests/test_guardrails.py` (`17/17`) tanpa regresi. `.models/` belum tersedia sehingga E5/Qwen3-4B nyata berstatus `BLOCKED`. |
| E-13 | Integrasi snapshot RAG v2 + E5 nyata (`source_only`) (16 Des 2026) | `.models/multilingual-e5-small` (revisi `614241f622f53c4eeff9890bdc4f31cfecc418b3`) diunduh; `model.safetensors` SHA-256 `1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477` cocok dengan `data/rag/v2/index/manifest.json`. `tests/test_web_source_only_real.py` (`3/3`) dan uji live `python -m kuhp_assistant.web --source-only` lulus: pemuatan sekali per lifecycle, LLM tidak dimuat, `health` melaporkan `ready=true` & `available_modes=["source_only"]`, simpan `SourceDTO` lengkap, Pasal 999 `out_of_scope`, pemulihan error, dan penolakan hash rusak. Hasilnya kandidat sumber, bukan jawaban AI. |
| E-14 | Perombakan editorial + Liquid Glass & uji browser Chromium (16 Des 2026) | Antarmuka disesuaikan ke sistem `DESIGN.md Pro` + Liquid Glass monokrom (`@fontsource/inter` lokal bebas CDN, `Icons.tsx` tanpa emoji, layar kosong terpusat + `category-chip`, CTA tunggal pada search-pill kaca mengambang, header kaca `64px`, balasan tanpa bingkai kotak berlapis, serta kartu sumber `research-card` datar). `npm run typecheck`, `npm run lint`, `npm run build`, `54/54` tes Python, dan Chromium Playwright (`PASS_A_REAL_SOURCE_ONLY=OK` terhadap `--source-only` + `PASS_B_SYNTHETIC_STATES=OK` terhadap server DI sintetis, kedua tema, `1440/1024/768/390 px`, zoom `200%`, `backdrop-filter`, kontras ≥ 4,5:1, focus ring, reduced motion) lulus dengan `7` screenshot bukti terbaru di `audit/ui_evidence/01..07*.png`. |
| E-15 | Integrasi & smoke test nyata `Qwen/Qwen3-4B` (`base`) (16 Des 2026) | `.models/Qwen3-4B` revision `1cfa9a7208912126459214e8b04321603b3df60c` diunduh (3 shard ~7,67 GB; `use_kernels=False` pada `transformers==5.27.1` Windows agar bebas ketergantungan `triton`). Pada GPU RTX 4050 Laptop 6 GB (`6141 MiB`, `torch 2.9.0+cu129`): load NF4 4-bit `26,81 s` (`allocated 2553,53 MB`, puncak `max_allocated 2854,08 MB`, total VRAM `4520–5575 MiB`). Pengamanan deadline/cancel (`StoppingCriteria`) + pemisahan OOM/`generation_failed` teruji; server nyata tanpa `--adapter` mengekspos `["base", "source_only"]` saja. Smoke test nyata (API + UI Chromium `08-live-qwen3-base-light.png`) mencatat `health` tetap `200` (`inference_busy=true`, maks `7,51 ms`), persistensi DB/reload lulus, `out_of_scope`/`unsupported_time`/`clarification_origin="application"` lulus, sedangkan `Qwen3-4B` base ditahan aman sebagai `validation_failed` pada Pasal 492/skenario karena menulis angka pidana atau melewatkan `needs_facts`. |
| E-16 | Penguatan & audit keamanan website (Tahap 4 / `T-11`, 16 Des 2026) | Perbaikan `security.py`, `app.py`, `service.py`, dan `worker.py` (penolakan `Sec-Fetch-Site: cross-site` pada mutasi, batas streaming chunked 16 KiB tanpa bergantung `Content-Length`, redaksi route log menjadi template, normalisasi multi-pass `unquote` pada aset `web/dist/`, serta penghapusan `logger.exception` dari modul web). Regresi `tests/test_web_security.py` (`6/6`), uji lengkap Python (`62/62`), audit statis `web/src/` + `web/dist/`, dan uji HTTP/TCP chunked langsung terhadap `python -m kuhp_assistant.web --source-only --port 8000` (menyajikan `web/dist/`) lulus. |
| E-17 | Penerimaan integrasi akhir satu origin, cold start/p95 & audit matriks `T-01`..`T-17` (16 Des 2026) | Pengujian end-to-end langsung pada hasil build `web/dist/` satu origin `http://127.0.0.1:8000` (`--dev` mati, SQLite sementara `var_exists=False`) menggunakan server nyata `.models/multilingual-e5-small` + `.models/Qwen3-4B` (`base` 4-bit NF4, tanpa `--adapter`) dan Chromium Playwright `149.0.7827.55`: cold start HTTP `13,904–14,145 s`, retrieval `17,982–18,445 s`, penuh `ready=true` `41,139–41,287 s`; retrieval `source_only` (`N=5`): median `0,372 s` (`p95` `0,386 s` interp / `0,389 s` rank); inferensi `base` LLM (`N=5`): median `27,724 s` (`p95` `33,444 s` interp / `33,571 s` rank; `supported` pada beda pencurian/penggelapan, `out_of_scope` pada Perda sungai, `validation_failed` aman pada Pasal 492 & follow-up/pembunuhan); `health` selama inferensi aktif `159/159` `200` (median `1,75 ms`, maks `3,77 ms`); Playwright fase 1 & 2 memverifikasi mode selector, follow-up, sumber & `noopener noreferrer`, salin, XSS `window.__xss=null`, responsif `1440..390 px`, hapus konfirmasi, persistensi lintas restart & 2 browser dengan tema independen (`dark`/`light`), log server terredaksi, serta screenshot baru [09-final-acceptance-dark.png](../audit/ui_evidence/09-final-acceptance-dark.png). `ML-01` & `LEGAL-01` tetap terbuka. |
| E-18 | Penyempurnaan Liquid Glass & dropdown `Select` bebas CSP inline-style (17 Des 2026) | Penyempurnaan CSS murni (tanpa dependensi baru) pada `web/src/index.css` dan 7 berkas CSS Modules (`App`, `Composer`, `Sidebar`, `Dialogs`, `MessageList`, `SourcePanel`, `Select`): latar ambient pearl/charcoal statis, token kaca bertingkat + sorotan spekular, perbaikan urutan `-webkit-backdrop-filter` sebelum `backdrop-filter` (agar tidak dihapus LightningCSS Vite 8), area baca & kartu sumber solid (`--bg-reading-card`), jarak gulir `scroll-padding` (`494 px` clearance), serta fallback solid penuh (`prefers-reduced-transparency: reduce`). `typecheck`, `lint`, `build` (`36 modules`, `586 ms`) dan Chromium Playwright (`127.0.0.1:8011`, DB sementara, `0` error konsol/CSP, `1440/1024/768/390 px` + zoom `200%`, kontras `≥ 6,53:1` light & `≥ 6,66:1` dark) lulus dengan 8 screenshot baru di `audit/ui_evidence/liquid-glass/` tanpa menimpa baseline. |
| E-19 | Penyempurnaan Liquid Glass v2 — lensa jernih dua zona & rim anisotropik (17 Des 2026) | Iterasi material dimulai dari composer (4 putaran pembuktian close-up 2× light/dark) lalu diterapkan ke header, pemilih mode, chip, dialog, dan drawer mobile sambil menenangkan sidebar desktop (`--glass-surface` `0.82` tanpa kaca-di-dalam-kaca). Percobaan SVG `feDisplacementMap` di `backdrop-filter: url(#...)` dibatalkan setelah inspeksi close-up Chromium memperlihatkan clipping tepi bawah ~12 px oleh Skia, lalu diganti bevel optik dua zona CSS murni (`.lensLayer` `0.30` + `.lensBevel` perimeter `5px` + `::before` rim anisotropik diagonal `1.5px` tanpa sheen lebar) dan dark ambient netral bebas semu biru. `typecheck`, `lint`, `build` (`36 modules`, `606 ms`) dan Chromium Playwright (`127.0.0.1:8011` `--source-only`, DB sementara, `0` error konsol/CSP, `1440/1024/768/390 px` + zoom `200%`, kontras `≥ 6,41:1` light & `≥ 6,73:1` dark, fallback solid `reduced-transparency` + `reduced-motion`, `clearancePx: 501`) lulus dengan `12` screenshot penuh & close-up di `audit/ui_evidence/liquid-glass-v2/`. |

## 3. Register temuan dan pekerjaan

| ID | Dampak | Status | Temuan / tindak lanjut | Bukti penutupan |
| --- | --- | --- | --- | --- |
| DOC-01 | Sedang | resolved | README lama menganggap bobot tersedia. README dan PRD kini membedakan catatan lama dari checkout sekarang. | E-05 dan inspeksi diff dokumentasi; tidak menyatakan dokumen persiapan lama membuktikan ketersediaan sekarang. |
| DOC-02 | Sedang | resolved | Pemindahan dokumentasi ke `docs/` dan penggantian `docs/DESIGN.md` dengan berkas `getdesign.md` memutus tautan relatif serta menimbulkan konflik kontrak (`D-01` tanpa login, `D-02` satu route, `D-06` tema gelap/terang, font CSP, aturan judul 60 code point, serta spesifikasi composer/sumber/dialog). | Penunjuk `AGENTS.md` root dibuat, seluruh tautan relatif aktif diperbaiki (`116` tautan, `0` rusak), `docs/DESIGN.md` diselaraskan melalui `D-14`, dan cakupan audit di `TESTING.md`/`AUDIT.md` diperbarui. |
| WEB-01 | Sedang | resolved | Website chat satu halaman (`web/src/`), backend API/SQLite/worker, integrasi `source_only` nyata, serta pengalaman pengguna sesuai `DESIGN.md` telah dibangun dan diverifikasi di Chromium nyata + build statis (`E-09`–`E-14`). Penerimaan lintas lapisan akhir (`T-11` & gerbang demo Tahap 4) dilacak di `SEC-01`/`ML-01`. | `npm run typecheck`/`lint`/`build`, `54/54` tes Python, Playwright Chromium (`PASS_A_REAL_SOURCE_ONLY=OK`, `PASS_B_SYNTHETIC_STATES=OK`), dan screenshot `audit/ui_evidence/`. |
| AI-01 | Sedang | resolved | Layanan chat multi-turn (`chat_engine.py`), resolusi rujukan/klarifikasi aplikasi vs model, pemeriksaan waktu lintas pesan (termasuk `2026-01-01`), budget tokenizer 4.096/1.024, dan validasi terhadap `included_evidence` terbukti pada fixture DI (`T-02`, `T-03`, `T-12`, `T-13`). Pembuktian kualitas pada model nyata tetap dilacak di `ML-01`. | `tests/test_chat_engine.py` (`7/7`) dan `tests/test_guardrails.py` (`17/17`). |
| API-01 | Sedang | resolved | Serializer `SourceDTO` lengkap (`serialize_source` dengan `locator_label`, `legal_status`, `related_legal_effects`, sanitasi URL `https`) dan provenance `AnswerDTO` (`prompt_version`, `context_truncated`, `clarification_origin`) diwujudkan di `chat_engine.py`; rendering UI menunggu Tahap 3 (`T-07`). | `tests/test_chat_engine.py` (`test_source_dto_serialization_and_url_sanitization`, `test_end_to_end_chat_isolation_and_context_budget_error_via_web_api`). |
| SEC-01 | Tinggi | resolved | Penguatan batas mutasi (`Host`, `Origin`, `Sec-Fetch-Site`, `application/json` termasuk `DELETE`, streaming 16 KiB), traversal multi-encoded `web/dist/`, CSP demo, sanitasi URL `https`, redaksi log template route, penghapusan traceback `logger.exception`, serta pengujian `T-11` (`tests/test_web_security.py`) telah diselesaikan dan diuji pada server demo langsung. Pemeriksaan ulang DOM live via Chrome DevTools pada sesi akhir terblokir `DevToolsActivePort` (`ENOENT`), sementara kode `web/src/`, bundel `web/dist/`, dan API server langsung terverifikasi. | `E-16`, `tests/test_web_security.py` (`6/6`), seluruh suite Python (`62/62`), inspeksi `web/dist/`, serta uji HTTP/TCP langsung ke `127.0.0.1:8000`. |
| OPS-01 | Sedang | resolved | Worker slot tunggal, deduplikasi `client_request_id`, konflik payload, timeout (slot tetap terkunci sampai worker selesai), recovery `pending -> interrupted`, balapan kirim/hapus, rollback, dan kegagalan storage sudah diuji pada resource palsu via DI & DB sementara. | `tests/test_web_conversations.py` (`12/12`) & `tests/test_web_turns.py` (`8/8`) mencakup `T-05`, `T-09`, `T-14`, `T-15` (lapisan backend/worker palsu); integrasi mesin AI nyata tetap menunggu Tahap 2. |
| ML-01 | Sedang | in_progress | Embedding lokal `multilingual-e5-small` (`E-13`) dan integrasi model dasar lokal `.models/Qwen3-4B` (`base`, `E-15`) sudah aktif dan diuji smoke test pada GPU RTX 4050 6 GB. Benchmark independen `T-16`, kepatuhan guardrail jawaban `Qwen3-4B` tanpa angka pidana/skenario (`validation_failed` pada base), serta adapter QLoRA belum diselesaikan. | `E-13`, `E-15`; benchmark independen & A/B adapter (`T-16`) tetap menunggu tahap SFT terpisah. |
| PRIV-01 | Sedang | accepted_limit | Tidak ada enkripsi DB/isolasi akun/secure erase v1; akses OS adalah batas kepercayaan. | Batas dijelaskan pada SECURITY, DATA_MODEL dan PRD; bukan klaim pengujian keamanan. |
| LEGAL-01 | Tinggi | open | Review sumber single-pass dan evaluasi jawaban belum membuktikan kebenaran semua tafsir. | Review independen dan evaluasi manusia sesuai PRD; validator mekanis tidak menutup temuan ini. |

## 4. Pemeriksaan paket dokumentasi

Pemeriksaan dilakukan pada working tree tanggal 16 Desember 2026 setelah penataan ke `docs/` dan penyelarasan kontrak, terhadap **17 Markdown aktif** (`README.md`, `AGENTS.md` di root, dan `15` berkas di `docs/`) serta **5 dokumen rujukan** (`data/DATASET_CARD.md`, `data/rag/v2/README.md`, `data/rag/v2/SCHEMA.md`, `data/sft/final/v1/README.md`, `audit/INDEX.md`). Checker ad hoc Python memakai pustaka standar tanpa menulis artefak; pemeriksaan berikut tidak menjalankan aplikasi/model. Tautan eksternal dan arsip beku `dataset_readiness_update/` tidak diuji/diubah (arsip menyimpan 2 tautan historis ke `audit/tesseract_ind_pilot/REPORT.md` dari repo dataset asal).

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Kelengkapan dokumen & penunjuk root | PASS | `README.md`, `AGENTS.md` (penunjuk singkat), dan `15` berkas di `docs/` lengkap; seluruh file ditemukan. |
| Tautan relatif Markdown aktif & rujukan | PASS | `116` tautan relatif pada 17 berkas aktif + 5 berkas rujukan diperiksa dan `0` rusak. Tidak memeriksa ketersediaan URL eksternal. |
| Pagar code block, tabel dan contoh JSON | PASS | Semua pagar tertutup (`0` unclosed fence); `289` baris tabel konsisten; `3` blok JSON pada `docs/API.md` dan `docs/RAG_DATASET.md` tervalidasi. Bukan audit tampilan pada renderer/browser. |
| Keterlacakan ID kebutuhan–pengujian | PASS | Seluruh `21` ID (`FR-01`..`FR-10` dan `WEB-01`..`WEB-11`) pada `docs/PRD.md` dirujuk di `docs/TESTING.md`; ini pemetaan rencana, bukan hasil tes skenario. |
| Konsistensi kontrak dan status | PASS | `docs/DESIGN.md` diselaraskan (`D-14`) dengan `D-01`, `D-02`, `D-06`, CSP `SECURITY.md`, aturan judul 60 code point `API.md`/`DATA_MODEL.md`, label `AI_BEHAVIOR.md`, dan matriks `TESTING.md`. Runtime belum dibuktikan. |
| `git diff --check` dan batas perubahan | PASS | Diff berkas tracked bersih (`0` conflict/whitespace error); seluruh berkas untracked baru lolos pemeriksaan trailing whitespace; hanya dokumentasi yang berubah (tidak ada perubahan kode Python, korpus, indeks, atau SFT). |
| Unit/API/UI/keamanan/inferensi website | NOT_RUN | Website belum dibuat; tidak termasuk pekerjaan Tahap 0. |
| Guardrail lama dengan model/retrieval | NOT_RUN | Tidak dijalankan dalam pekerjaan Tahap 0. |

## 5. Pemeriksaan fondasi website (Tahap 1 — fondasi)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah penyiapan `.venv` (`Python 3.12.13`), `requirements.lock`, `web/` (`Node 24.18.0`), `src/kuhp_assistant/web/`, dan `tests/test_web_foundation.py`. Tidak ada model LLM yang dimuat dan tidak ada data chat pengguna.

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Frontend `npm run typecheck`, `npm run lint`, `npm run build` | PASS | `tsc -b --noEmit`, `eslint .`, dan `vite build` (`vite v8.4.4`) menghasilkan `web/dist/` (`index.html`, `assets/*.css`, `assets/*.js`) dalam 726 ms. |
| Unit fondasi backend & batas keamanan | PASS | `.\.venv\Scripts\python.exe -m unittest tests/test_web_foundation.py -v` (`7/7` skenario: loopback host, CLI parser, `health` jujur `ready=false`, host/origin/media-type/16 KiB, JSON 404 `/api/*`, proteksi traversal `web/dist/` dan CSP). |
| Server backend langsung & dev proxy Vite | PASS | `python -m kuhp_assistant.web --source-only` (`127.0.0.1:8000`) menyajikan `GET /api/v1/health` (`ready: false`, `available_modes: []`), aset `web/dist/`, JSON 404 pada `/api/v1/unknown`, penolakan traversal `/%2e%2e/requirements.txt` (404), dan `Host` palsu (403); `npm run dev` (`127.0.0.1:5173`) mem-proxy `/api/v1/health` dan `POST /api/v1/unknown` ke `--dev` backend. |
| Guardrail & kompatibilitas Gradio lama | PASS | `.\.venv\Scripts\python.exe -m unittest tests/test_guardrails.py -v` (`17/17` OK) dan `.\.venv\Scripts\python.exe app.py --help` berjalan bersih. |
| SQLite/CRUD/worker/UI chat penuh/model nyata | NOT_RUN | Belum termasuk cakupan fondasi; `.models/` belum tersedia pada checkout ini. |

## 6. Pemeriksaan persistensi SQLite & API conversation (Tahap 1 — persistensi)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah implementasi [repository.py](../src/kuhp_assistant/web/repository.py), [schemas.py](../src/kuhp_assistant/web/schemas.py), [service.py](../src/kuhp_assistant/web/service.py), [app.py](../src/kuhp_assistant/web/app.py), dan [tests/test_web_conversations.py](../tests/test_web_conversations.py). Semua pengujian memakai direktori sementara (`var/` tidak dibuat atau disentuh).

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Persistensi SQLite, migrasi, rollback & API conversation | PASS | `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` (`36/36` OK, termasuk `12/12` di `test_web_conversations.py`): skema v1/WAL/FK/indeks, backup pra-migrasi & abort saat backup gagal, penolakan `user_version=99` tanpa menghapus data, pembuatan chat idempoten (`201`/`200`), persistensi setelah buka ulang DB + recovery `pending -> interrupted`, pagination cursor + penolakan cursor rusak (`422 invalid_cursor`), delete cascade + `409 conversation_busy`, judul 60 code point (termasuk emoji astral), rollback transaksi, toleransi `answer_json` rusak, dan operasi thread terisolasi. |
| Fondasi keamanan & guardrail lama | PASS | `7/7` tes `test_web_foundation.py` (memakai DB sementara dan `health` jujur `database="ready"`, `ready=false`) dan `17/17` tes `test_guardrails.py` tetap lulus. |
| Alur turn, worker slot tunggal, retrieval web & model nyata | NOT_RUN | Endpoint `POST /conversations/{id}/turns`, `GET /turns/{id}`, dan worker belum diimplementasikan pada tahap ini. |

## 7. Pemeriksaan worker & alur turn (Tahap 1 selesai pada resource palsu)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah penambahan [worker.py](../src/kuhp_assistant/web/worker.py), endpoint turn di [app.py](../src/kuhp_assistant/web/app.py), dan [tests/test_web_turns.py](../tests/test_web_turns.py). Seluruh uji turn memakai `TurnProcessor` palsu melalui dependency injection dan SQLite sementara (`var/` tidak dibuat atau disentuh).

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Seluruh test suite Python (`discover -s tests -v`) | PASS | `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` (`44/44` OK dalam `6.133s`: `8` `WebTurnsWorkerTests`, `12` `WebConversationsTests`, `7` `WebFoundationTests`, `17` `test_guardrails.py`). |
| Skenario worker, slot tunggal, timeout, recovery & rollback | PASS (fixture DI) | `WebTurnsWorkerTests` memverifikasi: aplikasi nyata tanpa DI menolak turn (`503 service_not_ready`) tanpa menyimpan pesan; validasi input (`1000` code point lulus, `1001`/kosong ditolak `422`); mode tidak siap ditolak (`503 mode_unavailable`); 2 permintaan serentak (`202` + `409 inference_busy`); replay (`202`/`200`) & konflik (`409 request_conflict`); `GET /health` tetap `200` (`inference_busy=true`) saat worker aktif; timeout menandai `failed/timeout` sambil menahan slot sampai worker selesai lalu membuang hasil terlambat; restart recovery (`pending -> failed/interrupted`); balapan kirim/hapus (`(202, 409)` / `(404, 204)`); serta rollback penerimaan & kegagalan storage finalisasi (`components.database="error"`, `503`). |
| Integrasi `SnapshotAssistant`, konteks multi-turn, UI chat penuh & model nyata | NOT_RUN | Belum dikerjakan; termasuk cakupan Tahap 2–4 dan menunggu `.models/`. |

## 8. Pemeriksaan layanan chat multi-turn (Tahap 2 — fixture & kompatibilitas)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah penambahan [chat_engine.py](../src/kuhp_assistant/chat_engine.py), pembaruan [rag_snapshot.py](../src/kuhp_assistant/rag_snapshot.py), [model.py](../src/kuhp_assistant/model.py), [repository.py](../src/kuhp_assistant/web/repository.py), [service.py](../src/kuhp_assistant/web/service.py), [app.py](../src/kuhp_assistant/web/app.py), dan [tests/test_chat_engine.py](../tests/test_chat_engine.py).

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Layanan chat multi-turn, budget, waktu & `SourceDTO` | PASS (fixture DI) | `tests/test_chat_engine.py` (`7/7`): membaca `effective_from=2026-01-02` dari `data/rag/v2/manifest.json`; serialisasi `SourceDTO` penuh + sanitasi URL; rujukan jelas, ganti pasal eksplisit, klarifikasi ambigu `clarification_origin="application"` vs `"model"`, dan isolasi chat via DB sementara; pemeriksaan waktu lintas pesan (tahun UU diabaikan, `1 Januari 2026` ditolak, follow-up mempertahankan fakta lama, konflik tanggal diklarifikasi, koreksi eksplisit mengganti tanggal); pemotongan riwayat 4 pasangan/token (`context_truncated`) dan drop evidence utuh serta `context_budget_exceeded`; penolakan sitasi dropped/unselected dan URL palsu di prosa. |
| Regresi guardrail & worker/persistensi/fondasi | PASS | `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` (`51/51` OK dalam `5.290s`: `7` `ChatEngineTests`, `17` `test_guardrails.py`, `8` `WebTurnsWorkerTests`, `12` `WebConversationsTests`, `7` `WebFoundationTests`); `var/` tidak dibuat. |
| Jalur lama Gradio & CLI | PASS | `.\.venv\Scripts\python.exe app.py --help` dan `.\.venv\Scripts\python.exe scripts/ask_rag_v2.py --help` berjalan bersih; signature `SnapshotAssistant.ask` dan `HFGenerator.__call__` dipertahankan. |
| Retrieval E5 `source_only` nyata & model lokal Qwen3-4B | BLOCKED | Direktori `.models/` (`.models/multilingual-e5-small` dan `.models/Qwen3-4B`) belum tersedia pada checkout ini sehingga tidak dapat dibuktikan di mesin sekarang. |

## 9. Pemeriksaan integrasi snapshot RAG v2 & E5 nyata (`source_only`, Tahap 2)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah penyiapan `.models/multilingual-e5-small` (revisi `614241f622f53c4eeff9890bdc4f31cfecc418b3`, tanpa mengubah korpus atau membangun ulang indeks) dan pembaruan [service.py](../src/kuhp_assistant/web/service.py), [app.py](../src/kuhp_assistant/web/app.py), serta [tests/test_web_source_only_real.py](../tests/test_web_source_only_real.py). Semua pengujian menggunakan DB sementara (`var/` tidak dibuat). **Catatan batas:** mode `source_only` mengembalikan kandidat sumber hasil retrieval, bukan jawaban LLM yang telah dinilai relevansinya.

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Kecocokan hash embedding & indeks snapshot v2 | PASS | `model.safetensors` SHA-256 `1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477` cocok dengan `data/rag/v2/index/manifest.json`; `load_snapshot()` memuat 1.928 chunk (`snapshot_date=2026-12-15`) dan `HybridRetriever` tanpa rebuild. |
| Integrasi API `source_only` nyata & pemulihan kegagalan | PASS (`source_only` nyata) | `tests/test_web_source_only_real.py` (`3/3`) & `discover -s tests -v` (`54/54` OK): `HybridRetriever` dimuat sekali per lifecycle, `kuhp_assistant.model` tidak diimpor/dimuat, `GET /health` melaporkan `model="disabled"` & `available_modes=["source_only"]`, query Pasal 492 & topik pembunuhan menyimpan `SourceDTO` lengkap ke SQLite, Pasal 999 mengembalikan `out_of_scope` kosong, mode `base` ditolak `503 mode_unavailable`, kegagalan indeks memblokir turn (`503`) dan pulih lewat `reload_runtime()`, serta hash indeks rusak ditolak. |
| Uji server langsung `python -m kuhp_assistant.web --source-only` | PASS (`source_only` nyata) | Server loopback `127.0.0.1:8000` dengan `KUHP_CHAT_DB` sementara mencapai `ready=true` (`available_modes=["source_only"]`) dan menyelesaikan turn `Apa isi Pasal 492?` dengan 2 `SourceDTO` Pasal 492. |
| Model lokal `Qwen3-4B` (`base` / `finetuned`) nyata | BLOCKED | `.models/Qwen3-4B` belum tersedia pada checkout ini. |

## 10. Pemeriksaan antarmuka satu halaman & UX (Tahap 3)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah pembaruan [web/src/](../web/src/App.tsx) (`DESIGN.md Pro` monokrom + Liquid Glass pada header `64px`/search-pill composer/chip saran/dialog/drawer, `@fontsource/inter` lokal, `Icons.tsx`, `research-card` tanpa kotak bersarang, `parseValidAnswer`, catatan `related_legal_effects`, label salin `official_urls` lengkap, `color-scheme` light/dark, focus ring tunggal pada pill composer, reset `nearBottomRef` per percakapan, serta `inert` + pemulihan fokus drawer mobile) sesuai [DESIGN.md](DESIGN.md), [API.md](API.md), dan [TESTING.md](TESTING.md).

| Pemeriksaan | Status | Bukti |
| --- | --- | --- |
| Frontend `npm run typecheck`, `npm run lint`, `npm run build` | PASS | `tsc -b --noEmit`, `eslint .`, dan `vite build` (`34 modules` termasuk `@fontsource/inter`, menghasilkan `web/dist/` dalam `609 ms`). |
| Test suite backend & integrasi (`discover -s tests -v`) | PASS | `54/54` OK; `var/chat.sqlite3` tidak dibuat (`var_exists=False`). |
| Uji browser Chromium: alur `source_only` nyata & Liquid Glass (`T-01`, `T-04`, `T-05`, `T-06`, `T-08`, `T-10`) | PASS (`source_only` nyata) | Chromium Playwright (`127.0.0.1:8000`, DB sementara): verifikasi `backdrop-filter: blur(...)` pada header & pill composer, nol emoji UI mentah, CTA tunggal hitam solid, chip saran mengisi draft, `/` tidak membuat chat sebelum kirim, validasi spasi/IME `229`/`Shift+Enter`/1.000 vs 1.001 code point emoji, Pasal 492 & Pasal 338 via `Enter`, reload mempertahankan `?chat=<id>`, konfirmasi hapus + `Escape` mengembalikan fokus, `Salin` teks biasa + penolakan clipboard, dialog `Pengaturan & Info`, tema `system`/`light`/`dark`, kontras ≥ 4,5:1, ukuran `1440`, `1024`, `768`, `390 px`, drawer mobile `inert` + `Escape`, zoom `200%` (`720x450` @ 2x), dan `prefers-reduced-motion: reduce`. |
| Uji browser Chromium: skenario kaya sintetis (`T-07`, `T-12`, `T-15`) | PASS (fixture DI sintetis) | Chromium Playwright (`127.0.0.1:8001`, processor DI & DB sementara): badge `supported`/`needs_facts`/`validation_failed`/gagal; status hukum `in_force` vs `not_in_force`; `pdf_pages: []` ("tidak berlaku"); `related_legal_effects`; filter hanya URL `https://`; banner `context_truncated` & snapshot arsip `2025-01-01`; payload rusak (`"Jawaban tersimpan tidak dapat dibaca"`); auto-scroll menghormati posisi pembaca (`scrollTop = 0`); dan draft tetap utuh saat `503`. |
| Screenshot bukti UI tanpa data pribadi | PASS | Tersimpan `7` PNG di [audit/ui_evidence/](../audit/ui_evidence/01-empty-1440-light.png) (`01-empty-1440-light.png`, `02-source-only-1440-light.png`, `03-source-only-1440-dark.png`, `04-mobile-390-drawer-dark.png`, `05-mobile-390-chat-dark.png`, `06-zoom-200-light.png`, `07-rich-sources-effects-light.png`). |
| Model lokal `Qwen3-4B` (`base` / `finetuned`) nyata & Tahap 4 (`T-11`) | `base` aktif (lihat Bagian 11); `finetuned` / `T-11` NOT_RUN | Integrasi `Qwen3-4B` (`base`) dicatat pada Bagian 11 di bawah; adapter belum ada; uji keamanan menyeluruh `T-11` dan demo akhir menunggu Tahap 4. |

## 11. Aktivasi & smoke test model dasar lokal (`Qwen/Qwen3-4B`, `base`)

Dilakukan pada 16 Desember 2026 terhadap working tree setelah penyiapan `.models/Qwen3-4B` (revision `1cfa9a7208912126459214e8b04321603b3df60c`, tanpa adapter) dan pembaruan [model.py](../src/kuhp_assistant/model.py) (`use_kernels=False`, `StoppingCriteria` batas deadline/cancel, pembersihan cache CUDA saat OOM), [chat_engine.py](../src/kuhp_assistant/chat_engine.py) (`GenerationExecutionError`, `TurnTimeoutError`, `TurnCancelledError`, `RetrievalExecutionError` terpisah dari `validation_failed`), serta [service.py](../src/kuhp_assistant/web/service.py). Semua uji memakai SQLite sementara (`var/` tidak disentuh).

| Pemeriksaan | Konfigurasi / Lingkungan | Hasil & Bukti |
| --- | --- | --- |
| Pemuatan & VRAM GPU | RTX 4050 Laptop 6 GB (`6141 MiB`), Driver `551.76`, CUDA `12.4`, `torch 2.9.0+cu129`, `transformers==5.27.1`, `bitsandbytes==0.51.0` (NF4 4-bit + double quant, `use_kernels=False`), `E5` pada CPU | Load `26,81 s`; `max_context_tokens=40960` (dibatasi `ChatEngine` menjadi `4096` total / `320` cadangan); VRAM alokasi `2553,53 MB` (puncak `2854,08 MB`); total GPU sistem `4520 MiB` pasca-load dan puncak `5575 MiB / 6141 MiB` saat inferensi 5 bukti (tanpa OOM bila proses GPU lain dibatasi). |
| Integrasi worker, deadline & `--adapter` | Unit tes `tests/` (`56/56` sesudah pembaruan) | `test_generation_error_oom_and_deadline_map_to_failed_turns` memverifikasi error generasi/OOM menjadi `failed/generation_failed` dan deadline menjadi `failed/timeout`; `test_missing_adapter_keeps_model_error_and_disables_finetuned_mode` memastikan `--adapter` tak ada menahan `finetuned`. |
| Smoke test nyata API (`python -m kuhp_assistant.web --port 8000`) | `mode="base"`, `available_modes=["base", "source_only"]` | `health` melapor `model="loading"` lalu `"ready"`; selama inferensi aktif `health` tetap `200` (`inference_busy=true`, maks `7,51 ms`) & `/conversations` tetap `200`. Pasal 999 (`0,42 s`) & topik luar sungai (`21,67 s`) -> `out_of_scope`; kejadian 2024 (`0,42 s`) -> `unsupported_time`; rujukan tanpa konteks -> `needs_facts` (`application`); Pasal 492 (`30,76 s`), lanjutan (`17,66 s`), & skenario individu (`24,58 s`) -> `completed` dengan `status="validation_failed"` (ditahan aman karena `Qwen3-4B` base menulis `"4 tahun"` / tidak menyetel `needs_facts`) + sumber lengkap tersimpan & dibuka ulang. |
| Smoke test UI Chromium (`mode="base"`) | Chromium Playwright (`127.0.0.1:8000`) | Mengirim pertanyaan pencurian/penggelapan pada mode `base`, membuka dialog `Pengaturan & Info` saat `inference_busy=true`, dan memuat ulang (`reload`) hasil `Mode base` dari SQLite; screenshot bukti tersimpan di [08-live-qwen3-base-light.png](../audit/ui_evidence/08-live-qwen3-base-light.png). |

## 12. Audit keamanan dan penerimaan demo (Tahap 4)

Dilakukan pada 16 Desember 2026 terhadap [security.py](../src/kuhp_assistant/web/security.py), [app.py](../src/kuhp_assistant/web/app.py), [service.py](../src/kuhp_assistant/web/service.py), [worker.py](../src/kuhp_assistant/web/worker.py), [tests/test_web_security.py](../tests/test_web_security.py), serta hasil build produksi [web/dist/](../web/dist/index.html) yang disajikan backend loopback `127.0.0.1:8000` dengan SQLite sementara (`var/` tidak disentuh).

Temuan yang diperbaiki dalam tahap ini:
1. Permintaan mutasi `POST`/`DELETE` kini juga menolak `Sec-Fetch-Site` lintas situs (`403 forbidden_origin`), bukan hanya GET.
2. Pembacaan payload mutasi mengganti `await request.body()` tak berbatas dengan pembacaan bertahap (`request.stream()`) yang memotong seketika saat melampaui `16 KiB` (`413 payload_too_large`), termasuk untuk request chunked tanpa `Content-Length`.
3. Log permintaan middleware menyamarkan path mentah menjadi template route (`/{conversation_id}`, `/api/*`, `/static/*`), dan `_resolve_dist_asset` menormalkan `unquote` berlapis (maks. 3 pass) sambil memblokir `%`, `\`, `:`, null byte, dan dotfile.
4. Seluruh 10 panggilan `logger.exception` di modul web (`app.py`, `service.py`, `worker.py`) diganti ke `logger.error(..., exc_type=...)` agar traceback, prompt, isi chat, atau path file lokal tidak tercetak ke log.

| Pemeriksaan | Status | Bukti & Batas |
| --- | --- | --- |
| Regresi keamanan (`tests/test_web_security.py`) & seluruh suite Python (`discover -s tests -v`) | PASS | `tests/test_web_security.py` (`6/6`) dan seluruh suite Python (`62/62` sesudah perbaikan terakhir) lulus dengan SQLite sementara + data sintetis (`Host` palsu, `Origin` hilang/`null`/`127.0.0.1:5173`, `Sec-Fetch-Site: cross-site`, `form`/`multipart`/`text/plain` -> `415`, `DELETE` tanpa `Content-Type` -> `415`, body `>16 KiB` biasa & streamed -> `413`, traversal/dotfile -> `404`, penolakan URL berbahaya/prosa model, redaksi sentinel log/error 422/500/worker, konkurensi `409 inference_busy`, deduplikasi & konflik `409`, `409 conversation_busy`, cascade delete, serta recovery `pending -> interrupted`). |
| Audit bundel produksi `web/dist/` & kode sumber `web/src/` | PASS | `npm run typecheck`, `npm run lint`, `npm run build` lulus. Pemindaian `web/dist/` dan `web/src/` mengonfirmasi nol referensi `127.0.0.1:5173`/`@vite`/CDN/`fonts.googleapis`, nol pemakaian `dangerouslySetInnerHTML`/`innerHTML`/`eval` di kode aplikasi, filter `https:` tanpa kredensial di klien & `serialize_source`, serta `rel="noopener noreferrer"` pada tautan [SourcePanel.tsx](../web/src/components/SourcePanel.tsx). |
| Uji server demo langsung (`python -m kuhp_assistant.web --source-only --port 8000` menyajikan `web/dist/`) | PASS (`source_only` nyata) | Probe HTTP/TCP langsung memverifikasi `health` (`available_modes=["source_only"]`), CSP demo pada `/`, `/api/docs` & `/api/openapi.json` -> `404` (`Cache-Control: no-store`), `Host` palsu/`Origin: null`/`127.0.0.1:5173`/`cross-site` -> `403`, form -> `415`, payload `17 KB` dengan `Content-Length` maupun raw TCP `Transfer-Encoding: chunked` -> `413`, traversal `/%2e%2e/README.md` & `/.git/HEAD` -> `404`, siklus API XSS literal + E5 Pasal 492 + hapus cascade -> `204`, dan log server langsung hanya mencetak template route tanpa teks prompt/path DB. |
| Pemeriksaan ulang DOM live Chrome DevTools pasca-hardening | BLOCKED (alat Chrome DevTools) | Subagen peramban gagal terhubung ke Chrome (`Could not find DevToolsActivePort ... ENOENT` karena remote debugging Chrome tidak aktif saat sesi audit). Perilaku XSS DOM tidak mengandalkan tebakan: secara statis `web/src/` bebas HTML injection, `DEMO_CSP` (`script-src 'self'`) aktif di header `/`, dan bundel visual dasar `web/dist/` sudah teruji di Chromium pada `E-14`/`E-15`. |
| Batas yang tetap terbuka (`LEGAL-01`, `ML-01`, `PRIV-01`) | Tetap terbuka / `accepted_limit` | Lulusnya uji keamanan **tidak** menutup `LEGAL-01` (validasi tafsir hukum oleh manusia), `ML-01` (benchmark independen `T-16`, angka pidana/kepatuhan `Qwen3-4B` base yang memicu `validation_failed`, serta adapter `--adapter`), atau batas enkripsi/OS `PRIV-01`; pengukuran formal median/p95 beban berkelanjutan belum dijalankan (baru catatan latensi smoke test tunggal di Bagian 11). |

## 13. Penerimaan akhir website, pengukuran cold start/latensi, dan audit matriks (`T-01`–`T-17`)

Dilakukan pada 16 Desember 2026 terhadap build produksi satu origin [web/dist/](../web/dist/index.html) yang disajikan backend `python -m kuhp_assistant.web --port 8000` (`127.0.0.1:8000`, tanpa `--dev`, tanpa `--adapter`, memakai SQLite sementara sehingga `var/chat.sqlite3` tetap tidak dibuat) serta Chromium Playwright headless (`v149.0.7827.55`).

### 13.1 Pemisahan status empat kategori gerbang

| Kategori | Status | Penjelasan & batas terukur |
| --- | --- | --- |
| **1. Kelulusan aplikasi website (WEB-01–WEB-11)** | **PASS pada regresi merge** | Seluruh suite Python pada working tree gabungan lulus 73/73; frontend typecheck/lint/build juga lulus. Bukti browser Playwright lintas restart dan dua browser tetap berasal dari E-17 (16 Des), bukan dijalankan ulang pada merge ini. |
| **2. Keberhasilan retrieval lokal (source_only + E5 + Snapshot v2)** | **PASS pada tes integrasi** | Suite gabungan mencakup tes source_only dengan snapshot aktif 1.929 chunk dan embedding E5 lokal; hash aktif tercatat di data/rag/v2/manifest.json. Pengukuran latensi 0,372 s dan laporan 1.928 chunk pada E-13/E-17 adalah hasil snapshot lama, bukan metrik snapshot aktif. source_only tetap hanya menampilkan kandidat retrieval tanpa penilaian relevansi LLM. |
| **3. Inferensi model dasar lokal (Qwen/Qwen3-4B, base)** | **PASS smoke test runtime pasca-merge** | Satu giliran chat nyata diproses melalui API website dengan Qwen3-4B tanpa adapter pada GPU RTX 5060 Laptop dan snapshot aktif 1.929 chunk. Detail, hash, sumber, dan batas sampel ada di Bagian 18. Ini bukan benchmark kualitas atau fine-tuning. E-15/E-17 tetap bukti historis pada mesin/snapshot sebelumnya. |
| **4. Evaluasi kualitas hukum dan perbandingan adapter (ML-01 / T-16, LEGAL-01)** | **Persiapan baseline selesai; fine-tuning terbuka** | Dataset final berisi 1.181 train + 148 validation; heldout 148 terpisah. Validator final dan trainer preflight PASS. Baseline heldout base+RAG 143/148 status benar tercatat di laporan evaluasi. Training QLoRA, adapter, dan evaluasi A/B sesudah fine-tuning belum dilakukan; review ahli hukum tetap terbuka. |

### 13.2 Pengukuran cold start dan latensi (`E-17`)

Prosedur: memulai server `.\.venv\Scripts\python.exe -m kuhp_assistant.web --port 8000` dengan `KUHP_CHAT_DB` sementara pada Windows (RTX 4050 Laptop 6 GB, 921 MiB terpakai awal; E5 pada CPU; `Qwen3-4B` NF4 4-bit `use_kernels=False` pada CUDA) dan mengukur dari waktu start hingga siap, lalu mengukur permintaan HTTP penuh (`POST .../turns` sampai `GET /turns/{id}` berstatus `completed`) pada kondisi warm:

| Pengukuran | Prosedur & Sampel | Hasil terukur |
| --- | --- | --- |
| **Cold start proses 1** | 1 kali start dingin penuh dari `Popen` | HTTP `200`: `13,904 s` · Retrieval `ready`: `17,982 s` · Model `base` `ready=true`: `41,287 s` (selama `loading`, request `base` ditolak `503 mode_unavailable`). |
| **Cold start proses 2 (restart)** | 1 kali restart penuh pasca-terminasi pada DB sama | HTTP `200`: `14,145 s` · Retrieval `ready`: `18,445 s` · Model `base` `ready=true`: `41,139 s`. |
| **Retrieval `source_only` (warm)** | `N = 5` kueri (`Pasal 492`, pembunuhan, pencurian vs penggelapan, Pasal 1000, penganiayaan ringan) | Sampel: `0,389`, `0,356`, `0,351`, `0,372`, `0,374 s` · Min `0,351 s` · **Median `0,372 s`** · **p95 `0,386 s`** (interpolasi linier) / `0,389 s` (nearest-rank) · Maks `0,389 s`. |
| **Inferensi `Qwen3-4B` `base` (warm LLM)** | `N = 5` kueri yang benar-benar memanggil LLM (Pasal 492, follow-up `Jelaskan pasal itu`, pencurian vs penggelapan, pembunuhan, Perda sungai) | Sampel: `26,294`, `23,405`, `32,938`, `33,571`, `27,724 s` · Min `23,405 s` · **Median `27,724 s`** · **p95 `33,444 s`** (interpolasi linier) / `33,571 s` (nearest-rank) · Maks `33,571 s`. |
| **Penjaga pra-LLM (`mode="base"`)** | `N = 2` (tahun `2024`, rujukan ambigu tanpa konteks) | `unsupported_time`: `0,368 s` · `needs_facts` (`application`): `0,356 s` (tanpa menyentuh GPU/LLM). |
| **Endpoint `GET /api/v1/health` saat inferensi aktif** | `N = 159` polling saat `Qwen3-4B` memproses giliran | `159/159` HTTP `200` (`inference_busy=true` teramati) · Median `1,75 ms` · Maks `3,77 ms`. |

### 13.3 Pelacakan matriks penerimaan `T-01`–`T-17`

| ID | Kebutuhan | Status saat ini | Bukti & batasan |
| --- | --- | --- | --- |
| `T-01` | `WEB-01`, `WEB-04` | **PASS** | `E-10`, `E-14`, `E-17` (route `/` tunggal, baru membuat record saat kirim pertama, judul dari pesan pertama). |
| `T-02` | `WEB-02`, `FR-03` | **PASS (konteks aplikasi); kualitas model terbuka** | `test_chat_engine.py` (fixture multi-turn, ganti pasal, klarifikasi dua calon) + `E-17` follow-up `Jelaskan pasal itu` pada `base` nyata mempertahankan bukti Pasal 492. |
| `T-03` | `WEB-02`, `FR-03` | **PASS** | `test_chat_engine.py`, `test_guardrails.py`, `E-15`, `E-17` (`tahun 2024` ditahan `unsupported_time` pra-LLM, tahun nama UU tidak memicu blokir, chat baru terisolasi). |
| `T-04` | `WEB-03` | **PASS** | `test_web_conversations.py` + `E-17` Playwright fase 2: restart server mempertahankan isi/urutan di DB sama dan browser kedua membaca riwayat sama dengan tema independen (`dark` vs `light`). |
| `T-05` | `WEB-04` | **PASS** | `test_web_conversations.py` (`12/12`), `test_web_security.py`, & `E-17` (urutan aktivitas, cursor valid/rusak, `409 conversation_busy`, hapus + konfirmasi UI). |
| `T-06` | `WEB-05` | **PASS** | `E-14` (`Enter`/`Shift+Enter`/IME `229`/spasi/1.000 vs 1.001 code point/penolakan clipboard) & `E-17` (`Salin` -> `Tersalin` pada build akhir). |
| `T-07` | `WEB-06`, `FR-04`, `FR-05` | **PASS** | `test_chat_engine.py` (`serialize_source`), `E-14` (`07-rich-sources-effects-light.png`), & `E-17` (tampilan sumber/status/halaman/tautan `https://` `noopener noreferrer` pada build akhir). |
| `T-08` | `WEB-07`, `WEB-11` | **PASS** | `E-14` (kontras ≥ 4,5:1, zoom `200%`, `Escape`, keyboard/fokus, `aria-live`, `reduced motion`, `01..06*.png`) & `E-17` (tema terang/gelap, 0 overflow `1440/1024/768/390 px`, drawer `Escape`, `09-final-acceptance-dark.png`). |
| `T-09` | `WEB-08` | **PASS** | `test_web_turns.py` (`8/8`), `test_web_security.py`, `E-17` (idempoten, recovery refresh/restart `interrupted`, pindah chat tidak memutus worker). |
| `T-10` | `WEB-08`, `WEB-10` | **PASS** | `E-15` & `E-17`: `health` `159/159` `200` saat loading/inferensi; `mode="base"` saat loading ditolak `503` tanpa tersimpan; `finetuned` tidak muncul karena `--adapter` tidak ada; `source_only` berlabel jelas. |
| `T-11` | `WEB-09` | **PASS** | `test_web_foundation.py` (`7/7`), `test_web_security.py` (`6/6`), probe HTTP/TCP chunked live pada server `web/dist/`, Playwright `window.__xss=null`, serta `server_proc*.log` bebas isi prompt/path DB (`E-16`, `E-17`). |
| `T-12` | `FR-05`, `FR-06` | **PASS (guardrail); kepatuhan model terbuka** | `test_guardrails.py` (`17/17`), `test_chat_engine.py`, `E-15`, `E-17` (`validation_failed` menahan aman keluaran `base` Pasal 492/pembunuhan tanpa bocor ke DOM). |
| `T-13` | `WEB-02`, `WEB-08` | **PASS** | `test_chat_engine.py` (`4` pasangan, budget token 4.096/1.024, `context_truncated`, dan `context_budget_exceeded` -> `failed`). |
| `T-14` | `WEB-08`, `WEB-09` | **PASS** | `test_web_turns.py` & `test_web_security.py` (serentak `202`/`409 inference_busy`, `409 request_conflict`, balapan send/delete, timeout tahan slot). |
| `T-15` | `WEB-03`, `WEB-08` | **PASS** | `test_web_conversations.py` & `test_web_turns.py` (rollback, gagal finalisasi, JSON jawaban rusak ditangani aman, penolakan `user_version > 1`). |
| T-16 | FR-07, FR-08, FR-09 | **PARTIAL (baseline selesai; adapter belum ada)** | Website lokal dan jejak run tersedia; baseline utama heldout 148 sudah direkam. Belum ada training QLoRA, adapter, atau pasangan evaluasi base-vs-adapter. Kualitas hukum/LEGAL-01 tetap terbuka. |
| `T-17` | `FR-01`, `FR-02`, `FR-10` | **PASS (loader/hash/guard); audit hukum terbuka** | `test_web_source_only_real.py` (hash cocok & tolak hash rusak tanpa rebuild) + `test_guardrails.py`; review korpus tetap single-pass (`LEGAL-01`). |

## 14. Penyempurnaan Liquid Glass & verifikasi presentasi (`E-18`)

Dilakukan pada 17 Desember 2026 dengan pendekatan perubahan minimal (CSS bawaan tanpa dependensi baru, tanpa menyentuh backend/API/DB/model/korpus) terhadap [index.css](../web/src/index.css), [App.module.css](../web/src/App.module.css), [Composer.module.css](../web/src/components/Composer.module.css), [Sidebar.module.css](../web/src/components/Sidebar.module.css), [Dialogs.module.css](../web/src/components/Dialogs.module.css), [MessageList.module.css](../web/src/components/MessageList.module.css), [SourcePanel.module.css](../web/src/components/SourcePanel.module.css), dan [Select.module.css](../web/src/components/ui/Select.module.css).

Temuan teknis yang diperbaiki selama verifikasi browser:
1. **Minifikasi CSS Vite 8 (LightningCSS):** penulisan `backdrop-filter` sebelum `-webkit-backdrop-filter` menyebabkan properti standar `backdrop-filter` terhapus saat build (`backdropFilter: "none"` di Chromium). Penukaran urutan menjadi `-webkit-backdrop-filter` lebih dulu memulihkan efek kaca pada seluruh krom.
2. **Keterbacaan petunjuk bawah composer & strip header:** penyesuaian gradasi `--glass-fade-bottom` (area tepat di bawah teks petunjuk lebih pekat, sementara area di balik search-pill tetap transparan) dan `--glass-bg` (`0.72`) mencegah tabrakan teks saat percakapan panjang digulir.

| Pemeriksaan | Status | Bukti aktual |
| --- | --- | --- |
| `npm --prefix web run typecheck`, `lint`, `build` | **PASS** | `tsc -b --noEmit`, `eslint .`, dan `vite build` (`36 modules`, `586 ms`) bersih tanpa error/peringatan. |
| Efek `backdrop-filter` aktif & ambient netral | **PASS** | Terukur di Chromium (`127.0.0.1:8011` `--source-only`, DB sementara): header (`blur(18px) saturate(1.6)`), sidebar (`blur(18px) saturate(1.6)`), search-pill composer (`blur(22px) saturate(1.75)`), chip (`blur(12px) saturate(1.5)`), dialog, dan drawer seluler. |
| Fallback solid (`prefers-reduced-transparency: reduce`) | **PASS** | Emulasi CDP membuktikan header, composer pill, dan sidebar beralih ke `backdropFilter: "none"` dan warna latar solid penuh (`rgb(...)`). |
| Kontras terburuk pada titik ambient puncak | **PASS** | Light (`primary 18,2:1`, `secondary 11,58:1`, `muted 7,88:1`, `caption 6,53:1`); Dark (`primary 15,49:1`, `secondary 11,71:1`, `muted 7,26:1`, `caption 6,66:1`) — seluruhnya di atas `4,5:1`. |
| Responsif, zoom `200%`, & jarak gulir | **PASS** | Nol overflow horizontal pada `1440`, `1024`, `768`, `390 px` (light & dark) dan zoom `200%` (`720/720`); kartu sumber terakhir dapat digulir utuh di atas composer (`clearancePx: 494`); `0` error konsol/CSP/halaman. |
| Screenshot sebelum/sesudah (tanpa menimpa baseline) | **PASS** | Tersimpan `8` berkas baru di [audit/ui_evidence/liquid-glass/](../audit/ui_evidence/liquid-glass/01-empty-1440-light.png) (`01-empty-1440-light.png`, `02-empty-1440-dark.png`, `03-chat-sources-1440-light.png`, `04-chat-sources-1440-dark.png`, `05-dialog-dropdown-1440-dark.png`, `06-mobile-390-drawer-light.png`, `07-mobile-390-chat-dark.png`, `08-zoom-200-light.png`). Baseline lama di `audit/ui_evidence/01..09*.png` tetap utuh. |

## 15. Penyempurnaan Liquid Glass v2 — material lensa optik & rim anisotropik (`E-19`)

Dilakukan pada 17 Desember 2026 untuk menggantikan tampilan v1 (`E-18`) yang masih menyerupai pill susu/abu opaque dengan sheen lebar dan bayangan empuk. Perubahan tetap dibatasi pada presentasi frontend (tanpa dependensi baru, tanpa WebGL/canvas, tanpa melonggarkan CSP, dan tanpa menyentuh backend/API/DB/model/retrieval/guardrail/korpus) pada [index.css](../web/src/index.css), [Composer.tsx](../web/src/components/Composer.tsx), [Composer.module.css](../web/src/components/Composer.module.css), [App.module.css](../web/src/App.module.css), [Sidebar.module.css](../web/src/components/Sidebar.module.css), [Dialogs.module.css](../web/src/components/Dialogs.module.css), [Select.module.css](../web/src/components/ui/Select.module.css), dan [MessageList.module.css](../web/src/components/MessageList.module.css).

Keputusan teknik yang diverifikasi melalui pembuktian close-up 2× pada composer sebelum diterapkan ke komponen lain:
1. **Penghapusan SVG `feDisplacementMap` di `backdrop-filter: url(#...)`:** diuji langsung di Chromium `149.0.7827.55` tanpa pelanggaran CSP, namun inspeksi close-up 2× DPR memperlihatkan Skia memotong ~12 px bagian bawah output backdrop sehingga teks tajam bocor di strip bawah pill. Filter SVG tersebut dicabut penuh dan tidak diklaim aktif.
2. **Struktur lensa dua zona CSS murni + rim anisotropik:** inti lensa (`.lensLayer`, tint `0.30` + blur terkontrol `8–9px`), pita bevel perimeter `5px` (`.lensBevel` dengan `mask-composite: exclude` / `-webkit-mask-composite: xor` dan `blur(2.5px)` + kontras/kecerahan tepi), serta rim spekular anisotropik `1.5px` (`::before` dengan dua sorotan bahu melengkung diagonal, menggantikan `conic-gradient` yang menimbulkan sambungan pada pill lebar dan menghapus `--glass-sheen` lebar).
3. **Penetralan tema gelap & pemisahan material sidebar:** ambient tema gelap dinetralkan ke gradasi charcoal/perak tanpa semu biru dan saturasi bevel diturunkan (`135%`) agar tepi kaca gelap tetap netral; sidebar desktop ditenangkan (`--glass-surface` `0.82`) dengan tombol/item aktif solid (`--bg-reading-card`) untuk mencegah kaca-di-dalam-kaca, sementara area baca dan kartu sumber tetap solid.

| Pemeriksaan | Status | Bukti aktual |
| --- | --- | --- |
| `npm --prefix web run typecheck`, `lint`, `build` | **PASS** | `tsc -b --noEmit`, `eslint .`, dan `vite build` (`36 modules`, `606 ms`) bersih tanpa error/peringatan. |
| Pembuktian material composer & pemisahan latar | **PASS** | Close-up 2× pada latar ambient dan di atas kartu sumber/teks berlatar gelap-terang (`01..04`) membuktikan pusat kaca bening, bevel tepi melengkung, rim anisotropik, bayangan rapat, serta teks/ikon/caret tetap tajam. |
| Status composer (kosong/terisi/fokus) & kontrol aktif | **PASS** | Terukur di Chromium (`127.0.0.1:8011` `--source-only`, DB sementara): `emptyDisabled: true`, `filledEnabled: true`, header (`blur(14px) saturate(1.6)`), sidebar (`blur(14px)` pada `0.82`), `.lensLayer` (`blur(8px) saturate(1.95) brightness(1.02) contrast(1.04)` pada `0.30`), `.lensBevel` (`blur(2.5px) saturate(2.1) brightness(1.1) contrast(1.1)`), chip (`blur(8px) saturate(1.75)`). |
| Fallback solid (`reduced-transparency` + `reduced-motion`) | **PASS** | Emulasi CDP membuktikan header, composer, dan sidebar beralih ke `backdropFilter: "none"` + warna solid `rgb(...)`, dan durasi transisi jatuh ke `0.01ms`. |
| Kontras terburuk pada titik ambient puncak | **PASS** | Light (`primary 17,88:1`, `secondary 11,38:1`, `muted 7,74:1`, `caption 6,41:1`); Dark (`primary 15,65:1`, `secondary 11,83:1`, `muted 7,33:1`, `caption 6,73:1`) — seluruhnya di atas `4,5:1`. |
| Responsif, zoom `200%`, & jarak gulir | **PASS** | Nol overflow horizontal pada `1440`, `1024`, `768`, `390 px` (light & dark) dan zoom `200%` (`720/720`); kartu sumber terakhir dapat digulir utuh di atas composer (`clearancePx: 501`); `0` error konsol/CSP/halaman. |
| Screenshot penuh & close-up v2 (tanpa menimpa v1/baseline) | **PASS** | Tersimpan `12` berkas baru di [audit/ui_evidence/liquid-glass-v2/](../audit/ui_evidence/liquid-glass-v2/01-composer-closeup-light.png) (`01-composer-closeup-light.png`, `02-composer-closeup-dark.png`, `03-composer-refraction-light.png`, `04-composer-refraction-dark.png`, `05-empty-1440-light.png`, `06-empty-1440-dark.png`, `07-chat-sources-1440-light.png`, `08-chat-sources-1440-dark.png`, `09-dialog-dropdown-1440-dark.png`, `10-mobile-390-drawer-light.png`, `11-mobile-390-chat-dark.png`, `12-zoom-200-light.png`). Bukti lama di `audit/ui_evidence/` dan `audit/ui_evidence/liquid-glass/` tetap utuh. |

Keterbatasan browser yang dicatat jujur:
- Pengujian visual dan metrik dijalankan pada Chromium `149.0.7827.55` di Windows; Safari/WebKit dan Firefox tidak tersedia pada lingkungan ini (meskipun prefiks `-webkit-backdrop-filter` dan `-webkit-mask-composite: xor` sudah disertakan).
- Bevel optik dua zona CSS murni memberikan pemisahan kecerahan/ketebalan tepi tanpa distorsi teks, namun tidak melakukan pembelokan sinar fisik GPU seperti renderer native Apple Liquid Glass.

## 16. Pembaruan berikutnya

Instruksi ini berlaku untuk perubahan setelah audit merge berikut: tambahkan bukti baru tanpa menimpa hasil historis atau menaikkan status gate tanpa pemeriksaan. Browser E2E, inferensi Qwen, evaluasi A/B, dan review hukum adalah gerbang terpisah.

## 17. Verifikasi merge web-app ke main

**Tanggal:** 17 Desember 2026. **Basis:** main 899e1e712b132f1422553f767b15a81b7101ec60 digabung dengan web-app 0a943519ee84290174dd32682a8ee1df0fdbc83f. Pemeriksaan dilakukan pada working tree hasil merge sebelum commit.

| Pemeriksaan | Status | Hasil dan batas |
| --- | --- | --- |
| Instalasi frontend terkunci | PASS | npm ci menambahkan 161 paket; 162 paket diaudit dan 0 kerentanan dilaporkan. |
| Frontend typecheck, lint, dan build | PASS | npm run typecheck, npm run lint, dan npm run build lulus; Vite memproses 36 modul. |
| Suite Python gabungan | PASS | 73 tes lulus dalam 14,6 detik, termasuk API, guardrail, persistensi, keamanan, turn worker, serta tes source_only yang memuat snapshot dan E5 lokal. |
| Pemeriksaan dokumentasi & diff | PASS | 22 Markdown diperiksa; 0 tautan lokal rusak, 0 pagar kode terbuka, 21/21 ID kebutuhan terpetakan; git diff --check bersih. |
| Inferensi Qwen, Playwright E2E baru, dan training | NOT_RUN pada verifikasi merge | Inferensi Qwen dijalankan kemudian sebagai smoke test pasca-merge; lihat Bagian 18. Playwright E2E baru dan training tetap tidak dijalankan. |
| Snapshot RAG aktif | PASS pada tes sumber | Paket aktif berisi 1.929 chunk dengan hash 701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe. Hasil browser/latensi lama yang menggunakan 1.928 chunk/hash 472a45b6 tidak dipakai sebagai bukti untuk snapshot terbaru. |

Tidak ada PDF, bobot model, dataset hukum, atau berkas SFT yang diubah oleh merge. Dataset final dan hasil baseline tetap dari main. Review manusia/ahli hukum, training QLoRA, dan evaluasi model setelah fine-tuning tetap belum dilakukan.

## 18. Smoke test integrasi Qwen3-4B base pada snapshot aktif

**Tanggal:** 17 Desember 2026. **Checkout:** `main`, commit `96163788ad9a460dcd60955b35e38ad6628b619e` (merge `web-app`). Ini uji runtime sesudah pemeriksaan merge pada Bagian 17, bukan perubahan atau pengujian ulang benchmark.

| Pemeriksaan | Status | Bukti aktual |
| --- | --- | --- |
| Model dan mode | **PASS** | Qwen3-4B revision `1cfa9a7208912126459214e8b04321603b3df60c` berhasil dimuat lokal pada `cuda:0`; `has_adapter=false`; mode tersedia `base` dan `source_only`. Embedding E5 diarahkan ke CPU. Tidak ada unduhan model, adapter, atau training. |
| Health dan website | **PASS** | `GET /api/v1/health` HTTP 200, `ready=true`, seluruh komponen berstatus ready; `GET /` HTTP 200 menyajikan frontend production build. Server berjalan lokal di port 8000. |
| Satu giliran chat melalui API | **PASS** | Pembuatan conversation HTTP 201, pengiriman turn HTTP 202, lalu polling mencapai `completed`. Pertanyaan uji: “Apa perbedaan pencurian dan penggelapan menurut KUHP?” Hasil `supported`, `model_mode=base`, revision model tercatat. |
| Bukti dan versi korpus | **PASS untuk sampel ini** | Jawaban menyitir `UU No. 1 Tahun 2023 tentang KUHP, Penjelasan Pasal 486`, `record_type=statute_explanation`, `review_status=verified_source`. `snapshot_date=2026-12-15`; 1.929 chunk; SHA-256 `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`. Teks sumber mendukung pembedaan kepemilikan/penguasaan yang dijawab. |
| Isolasi dan penghentian | **PASS** | Database percakapan diarahkan ke berkas SQLite sementara terpisah dari riwayat pengguna. Server uji dihentikan; setelahnya port 8000 tidak memiliki listener dan pemakaian VRAM kembali `0 MiB`. |

**Batas kesimpulan:** ini smoke test satu pertanyaan pada level server/API: UI production build berhasil disajikan dan endpoint chat memproses permintaan hingga Qwen3-4B `base` menghasilkan respons tervalidasi dari retrieval/sumber. Pengiriman melalui interaksi browser (mengetik lalu klik/kirim) belum diuji pada sesi ini. Ini tidak membuktikan kualitas hukum umum, stabilitas banyak percakapan, atau performa benchmark; browser automation/Playwright lintas browser belum diulang. Upaya follow-up untuk menguji submit UI via browser terblokir karena helper `@oai/sky` mewarisi working directory `D:\Project\GenAI\LLM` yang tidak ada; repo juga tidak memiliki paket Playwright dan tidak ada dependensi baru yang dipasang. Karena itu sesi ini tidak mengklaim pengiriman chat melalui UI browser lulus. Fine-tuning dan adapter belum tersedia; perbandingan sebelum/sesudah fine-tuning belum bisa dijalankan.

## 19. Sapaan mandiri dijawab oleh Qwen (`WEB-12`)

**Tanggal:** 17 Desember 2026. **Checkout:** `main` pada commit `96163788ad9a460dcd60955b35e38ad6628b619e` dengan perubahan working tree untuk fitur ini. Jalur legal `chat-v1` tidak diubah; sapaan memakai prompt terpisah `chat-smalltalk-v1` agar baseline legal yang sudah dicatat tidak berubah.

| Pemeriksaan | Status | Bukti aktual |
| --- | --- | --- |
| Qwen nyata melalui API lokal | **PASS** | FastAPI `TestClient`, mode `base`, Qwen3-4B revision `1cfa9a7208912126459214e8b04321603b3df60c`, input sintetis `Halo!`; turn `completed`, status `small_talk`, jawaban `Halo! Ada yang bisa saya bantu?`, sumber `0`, model revision tercatat. Snapshot hash tetap `701e005823489aba3ca8d9a376f3368cccd684f2fa4e1175da57de01e7fd9ffe`. Runtime offline, database SQLite sementara, tidak memakai riwayat pengguna. |
| Koreksi prompt berdasarkan keluaran nyata | **PASS setelah revisi** | Iterasi pertama menghasilkan JSON dengan `summary` kosong dan ditahan validator. Prompt sapaan diperjelas agar `summary` wajib terisi serta diberi contoh JSON; validator tetap sama ketat. Uji Qwen berikutnya menghasilkan balasan di atas dengan status `small_talk`. |
| Sampel di luar cakupan melalui API | **PASS untuk sampel ini** | Pertanyaan sintetis “Bagaimana cara membuat nasi goreng yang enak?” menghasilkan turn `completed`, status `out_of_scope`, dan sumber `0`; label UI yang dipetakan untuk status ini adalah “Bukti dalam snapshot belum cukup”. Ini membuktikan satu jalur respons, bukan deteksi sempurna untuk semua pertanyaan luar konteks. |
| Validasi batas | **PASS** | Sapaan mandiri memanggil model tanpa retrieval; validator mensyaratkan status `small_talk`, ringkasan singkat, tanpa sumber, klarifikasi, nomor pasal, URL, atau klaim hukum terlarang. Uji sapaan yang diikuti pertanyaan Pasal tetap masuk ke jalur hukum/RAG; turn sapaan tidak mengganti antecedent hukum sebelumnya. `source_only` tetap tidak menjalankan LLM. |
| Unit dan regresi Python | **PASS** | `test_chat_engine.py`: 13/13 lulus; suite lengkap: 78 tes lulus. |
| Frontend | **PASS** | `npm --prefix web run typecheck`, `lint`, dan `build` lulus; Vite membangun 36 modul. UI memberi label `Obrolan singkat`, menandai model yang menjawab, dan tidak menampilkan sumber hukum untuk sapaan. |
| Klik langsung di browser | **NOT_RUN** | Smoke test Qwen memakai API in-process; tidak menguji pengetikan dan pengiriman dari browser. Setelah kode diperbarui, server lama perlu dimulai ulang sebelum mencoba UI. |

**Batas:** hanya satu sapaan diuji dengan Qwen nyata; ini bukan ukuran kualitas percakapan umum atau benchmark hukum. Mode `source_only` sengaja tidak menjawab dengan LLM. Fine-tuning dan adapter belum dijalankan.

## 20. Penghapusan gate kata pemicu untuk skenario hukum

**Tanggal:** 17 Desember 2026. **Status checkout:** main dengan perubahan working tree yang sudah ada; bagian ini mencatat perubahan lokal, bukan commit yang dipublikasikan.

Perubahan yang dibuat:

- Validator tidak lagi memaksa needs_facts atau out_of_scope hanya karena pesan memuat kata seperti “saya”, “teman”, “seseorang”, “kalau”, atau “jika”.
- Prompt hukum chat-v2 meminta LLM menilai maksud berdasarkan pesan dan konteks penuh: penjelasan umum/hipotetis dapat dijawab supported jika sumber cukup; permintaan penerapan pada kejadian konkret meminta fakta relevan jika belum tersedia.
- Pemeriksaan deterministik untuk struktur keluaran dan keterlacakan bukti tetap aktif.
- Benchmark base sebelumnya memakai chat-v1; angkanya tidak membuktikan perilaku chat-v2. Baseline baru belum dijalankan.

| Pemeriksaan | Status | Bukti dan batas |
| --- | --- | --- |
| Pemeriksaan statis | PASS | git diff --check exit code 0; pencarian source tidak menemukan scenario_like atau gate Individual scenario. Git hanya mengeluarkan peringatan normalisasi CRLF/LF. |
| Tes perilaku, Qwen, aplikasi, dan benchmark | NOT_RUN | Tidak dijalankan pada iterasi ini; perilaku runtime belum dinyatakan lulus. |
| Evaluasi model chat-v2 | NOT_RUN | Belum diuji dengan Qwen; belum ada bukti bahwa contoh hipotetis atau kasus konkret bekerja konsisten. |
| Baseline dan perbandingan fine-tuning | BELUM TERSEDIA UNTUK chat-v2 | Baseline historis chat-v1 tetap diarsipkan dan tidak dibandingkan langsung dengan hasil chat-v2. |

## 21. Prompt satu generasi untuk percakapan dan hukum (`chat-v3`)

**Tanggal:** 17 Desember 2026. **Status checkout:** perubahan lokal di atas chat-v2; belum dipublikasikan.

Sapaan dan pertanyaan tentang identitas/kemampuan asisten kini diputuskan model dari pesan dan konteks penuh dalam generasi yang sama dengan jalur hukum. Gate exact-match dan prompt sapaan terpisah dihapus dari website. Keluaran `small_talk`/`assistant_info` harus bebas evidence ID, alasan hukum, klarifikasi fakta hukum, dan sumber yang ditampilkan; `assistant_info` dibatasi pada profil produk dari backend. Permintaan campuran yang mengandung pertanyaan hukum diarahkan oleh instruksi prompt untuk tetap memakai bukti RAG. Mode `source_only` tetap hanya menampilkan kandidat retrieval tanpa menjalankan LLM. Perubahan prompt/orkestrasi diberi versi `chat-v3`; prompt dasar yang dipakai persiapan SFT tidak diubah pada iterasi ini.

| Pemeriksaan | Status | Bukti dan batas |
| --- | --- | --- |
| Tes chat dan kontrak keluaran | **PASS** | `PYTHONPATH=src .venv/Scripts/python.exe -m unittest discover -s tests -p test_chat_engine.py -v`: 15/15. Menggunakan generator/retriever palsu dan fixture SQLite sementara; membuktikan kontrak aplikasi, bukan mutu jawaban Qwen. |
| Regresi guardrail dan interpretasi skenario | **PASS** | Perintah unittest yang sama dengan pola `test_guardrails.py`: 28/28. Kasus maksud hipotetis/kasus konkret diwakili oleh keluaran generator palsu; hasil ini tidak membuktikan klasifikasi model nyata. |
| Frontend | **PASS** | Dari `web/`: `npm run typecheck`, `npm run lint`, `npm run build`; Vite membangun 36 modul. |
| Pemeriksaan diff | **PASS** | `git diff --check` lulus; Git mengeluarkan peringatan normalisasi akhir baris CRLF/LF pada working tree. |
| Qwen nyata pada prompt chat-v3 | **PARTIAL** | Uji API in-process memakai Qwen3-4B base dan E5 lokal dengan `local_files_only=True`, database sementara, dan tanpa riwayat pengguna. Sampel awal: `halo` → `small_talk`, jawaban natural, sumber 0; `kamu siapa` → isi identitas benar tetapi status `small_talk`; pertanyaan pencurian → `supported`, Pasal 477/479; “membohongi orang lain” → `supported` dengan Penjelasan Pasal 438/496; permintaan resep nasi goreng → keliru `small_talk`. Setelah prompt diperjelas, uji ulang menghasilkan `kamu siapa` tetap `small_talk` tanpa sumber, jawaban kebohongan yang lebih bersyarat dengan Penjelasan Pasal 438/Pasal 20, dan resep nasi goreng `out_of_scope` tanpa sumber. Respons sekitar 2,9–11,0 detik per turn pada run ini. Ini hanya smoke test sejumlah kecil pertanyaan, bukan benchmark atau review hukum. |
| Pemeriksaan ranking retrieval untuk kebohongan | **ISSUE TERKONFIRMASI** | Pada kueri `bagaimana jika seseorang membohongi orang lain?`, `HybridRetriever` menaruh Penjelasan Pasal 438 dan 496 pada peringkat 1–2; Pasal 492 ada di peringkat 17. Prompt yang diperjelas membantu model memberi jawaban bersyarat, tetapi tidak memperbaiki ranking ini. Penjelasan/Pasal lain yang tampil sebagai sumber tetap harus diperiksa relevansinya. |
| Browser UI dan benchmark baru | **NOT_RUN** | Uji Qwen memakai TestClient API in-process; tidak menguji pengetikan/kirim pada browser. Tidak menjalankan evaluasi broad atau heldout untuk `chat-v3`; angka historis `chat-v1`/`chat-v2` tidak mewakili prompt baru. |
| Fine-tuning | **NOT_RUN** | Tidak memuat bobot untuk training dan tidak mengubah dataset; adapter serta evaluasi base-vs-adapter tetap gerbang terpisah. |

**Batas desain yang perlu diuji:** untuk mempertahankan satu generasi model, kandidat retrieval masih disiapkan sebelum generasi dan ikut berada dalam konteks; prompt meminta model mengabaikannya untuk balasan sosial/identitas, lalu validator memastikan balasan itu tidak menampilkan sumber. Pengaruh kandidat yang tidak relevan pada respons dan latensi perlu diukur dengan Qwen nyata. Pengujian berikut yang paling informatif adalah pasangan parafrasa percakapan, pertanyaan hukum, serta pesan campuran pada `base`; setelah itu prompt dibekukan ulang sebelum benchmark/A-B.

## 22. Routing semantik dan query rewrite LLM (`chat-v8`)

**Tanggal:** 17 Desember 2026. **Status saat smoke test:** perubahan masih lokal dan belum dipublikasikan ketika pengujian dilakukan. Perubahan ini menggantikan pendekatan satu generasi `chat-v3` yang tercatat di Bagian 21.

Generasi pertama model kini menilai maksud dari pesan dan konteks aktif sekaligus menulis query retrieval. Sapaan, pertanyaan identitas/kemampuan, dan permintaan jelas di luar cakupan selesai tanpa retrieval. Pertanyaan hukum memakai query hasil rewrite, pencarian snapshot, lalu generasi kedua untuk jawaban berbukti. Tidak ada daftar kata/fungsi gate untuk menentukan small talk atau topik hukum. Backend mempertahankan pemeriksaan waktu, rujukan pasal eksplisit, provenance bukti, dan batas klaim yang dapat diverifikasi. Nomor pasal yang hanya muncul dari ingatan/query rewrite model tidak mengunci retrieval ke satu pasal; nomor eksplisit pengguna dan rujukan yang diselesaikan backend tetap dipakai. Parser hanya mengisi `missing_facts: []` bila kolom kosong itu hilang pada status `supported`/`out_of_scope`; `needs_facts` tetap wajib meminta fakta.

| Pemeriksaan | Status | Bukti dan batas |
| --- | --- | --- |
| Tes perilaku chat | **PASS** | `PYTHONPATH=src .venv/Scripts/python.exe -m unittest discover -s tests -p test_chat_engine.py -v`: 20/20. Generator/retriever palsu dan SQLite sementara; cakupan mencakup percakapan tanpa retrieval, route/query rewrite, rujukan eksplisit dan multi-turn, exact-lookup provenance, normalisasi field kosong, serta validasi jawaban akhir. Tidak membuktikan mutu keputusan Qwen. |
| Regresi guardrail | **PASS** | `PYTHONPATH=src .venv/Scripts/python.exe -m unittest discover -s tests -p test_guardrails.py -v`: 28/28. Fokus pada bukti, sitasi, waktu, nilai pidana, dan pemisahan pertanyaan umum vs fakta kasus; ini bukan penilaian hukum independen. |
| Frontend | **PASS** | Dari `web/`, `npm run typecheck`, `npm run lint`, dan `npm run build`; Vite membangun 36 modul. Tidak ada perubahan frontend dalam iterasi chat-v8 ini. |
| Smoke Qwen v7, percakapan/meta/luar-cakupan | **PASS TERBATAS** | Qwen3-4B base lokal, model dan E5 `local_files_only=True`, snapshot aktif; pertanyaan sintetis `Halo!` menghasilkan `small_talk` tanpa sumber, `Kamu siapa?` menghasilkan `assistant_info` tanpa sumber, dan permintaan resep nasi goreng menjadi `out_of_scope` tanpa retrieval/sumber. Respons masing-masing sekitar 2,7–2,8 detik untuk sapaan/identitas dan 1,3 detik untuk luar-cakupan. Ini dijalankan pada iterasi router v7; v8 tidak mengubah prompt routing tersebut. |
| Smoke Qwen v8, pertanyaan hukum dan follow-up | **PARTIAL** | Qwen3-4B base lokal dan E5 pada snapshot/hash aktif, tanpa riwayat pengguna atau DB chat. Pertanyaan tentang pengambilan barang menghasilkan `supported` dengan Pasal 476 dan Pasal 486; follow-up `Ada apa saja situasinya?` memakai konteks dan mengambil Pasal 479 ayat (1) serta Pasal 486. Query rewrite mengandung nomor pasal lama, tetapi nomor model itu dibuang sehingga retrieval melakukan pencarian konsep. Pertanyaan tentang kebohongan menghasilkan `supported` dengan Pasal 492 dan Pasal 12 ayat (2); jawabannya masih belum merangkum semua unsur pembatas Pasal 492 secara lengkap. Relevansi sumber tambahan dan kelengkapan tafsir belum lulus penilaian manusia. Latensi legal yang tercatat sekitar 10,7–14,4 detik per turn. Sampel ini menunjukkan alur dan bukan benchmark atau jaminan kualitas hukum. |
| Pemeriksaan diff dan dokumen | **PASS** | `git diff --check` exit 0. Pemeriksaan tautan relatif dan pasangan pagar kode lulus pada 16 file Markdown aktif; seluruh 23 ID kebutuhan pada PRD dirujuk di TESTING. Git hanya menampilkan peringatan normalisasi akhir baris CRLF/LF. |
| Browser E2E, benchmark chat-v8, fine-tuning | **NOT_RUN** | Smoke dilakukan langsung melalui `ChatEngine`, bukan submit via browser. Tidak menjalankan benchmark baru, training, atau perubahan dataset. |

**Batas yang tersisa:** perbaikan percakapan natural dan query retrieval tidak mengajari Qwen3-4B untuk selalu merangkum setiap unsur delik. Keluaran `supported` masih memerlukan evaluasi semantik terpisah; status sumber dan lolos validator mekanis bukan pengganti penilaian hukum. Fine-tuning belum dilakukan, sesuai batas tahap proyek saat ini.

## 23. Penyiapan tunnel demo ngrok

**Tanggal:** 17 Desember 2026. **Status:** tunnel sementara aktif tanpa Basic Auth sesuai permintaan pengguna; URL tidak disimpan dalam repository.

`scripts/start_ngrok_web.ps1 -NoAuth` memerlukan backend aktif pada loopback, menonaktifkan Basic Auth, tetap membatasi 600 request/menit per IP, mengubah Host/Origin ke nilai lokal yang diizinkan, mematikan inspector lokal, serta menghapus file policy sementara setelah ngrok berhenti. Backend memakai database demo terpisah; siapa pun yang memiliki URL dapat mengubah riwayat bersama dan memakai satu slot inferensi.

| Pemeriksaan | Status | Bukti dan batas |
| --- | --- | --- |
| CLI ngrok | **PASS** | Ngrok `3.39.10` terhubung dan melaporkan status `online` pada region Asia Pacific. Token dipakai sebagai environment variable proses saja, tidak disimpan ke konfigurasi atau repository. |
| Backend dan endpoint | **PASS** | Backend base Qwen3-4B berjalan di `127.0.0.1:8001` dengan DB terpisah `var/ngrok_demo.sqlite3`; endpoint health melaporkan `ready=true`. Port `8000` gagal bind dengan WinError 10048, sehingga demo dipindah ke `8001`. |
| Policy dan URL forwarding | **PASS TERBATAS** | Ngrok menerima Traffic Policy tanpa Basic Auth, batas 600 request/menit/IP, rewrite Host/Origin loopback, dan inspector lokal nonaktif. URL forwarding ditampilkan oleh agent dan tidak dicatat di repository. |
| Akses publik tanpa login | **PASS** | Domain `ngrok-free.dev` dari API agent terselesaikan DNS. GET root tanpa header Authorization memperoleh HTTP 200 dan `text/html`. |

**Batas:** tanpa Basic Auth siapa pun yang mendapat URL dapat melihat/menghapus percakapan demo dan menggunakan slot inferensi. Tidak ada akun atau isolasi per pengguna. Ngrok mengakhiri TLS di edge; gunakan data sintetis dan pastikan Full Capture akun ngrok nonaktif. Tool Context7 tidak tersedia pada sesi ini; sintaks mengacu pada dokumentasi resmi ngrok yang diperiksa melalui web.
