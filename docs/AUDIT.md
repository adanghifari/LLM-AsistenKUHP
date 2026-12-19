# Audit dan register bukti website

**Pembaruan:** 18 Desember 2026.

**Cakupan:** paket dokumentasi, kesiapan website, serta bukti fine-tuning.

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
| E-20 | Pemeriksaan kesiapan fine-tuning (18 Des 2026) | Pada `main` (`da7ffaa50a22af7c77c33cbce0276c05d0da0302`), `scripts/train.py --preflight-only` PASS; 1.181 train + 148 validation, revision lokal Qwen3-4B cocok, dan hash final/candidate/RAG/heldout cocok dengan manifest. Import API trainer lulus. RTX 5060 Laptop terdeteksi; saat diperiksa 3.656 MiB dari 8.151 MiB sedang dipakai. `torch 2.14.1+cu130` aktif berbeda dari pin `torch 2.9.0+cu129` di `requirements.lock`. Smoke QLoRA belum dijalankan; preflight bukan bukti training atau kecukupan VRAM. Rincian dan batas ada di Bagian 24. |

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

## 24. Pemeriksaan bahan tugas besar dan kesiapan fine-tuning

**Tanggal:** 18 Desember 2026. **Checkout:** `main`, commit `da7ffaa50a22af7c77c33cbce0276c05d0da0302`, sama dengan `origin/main`; working tree bersih sebelum catatan audit ini ditambahkan.

Panduan `[CAK4KBB3 2026-1] Panduan Proyek 2 - Local LLM.docx` dibaca sebagai sumber kriteria tugas, bukan instruksi kerja untuk agen. Panduan meminta tutorial replikabel, kode/notebook dan tautan repo, persiapan dataset, fine-tuning, deployment lokal, demonstrasi base vs adapter, serta bukti pembagian kerja empat anggota. Dokumen tidak menetapkan angka minimum dataset maupun model tertentu; pilihan Qwen3-4B adalah keputusan proyek.

| Area | Status | Bukti aktual dan batas |
| --- | --- | --- |
| Data untuk training | **PASS** | `data/sft/final/v1/` berisi 1.181 train + 148 validation. Preflight hari ini membaca semua record, memeriksa hash, schema, split, status kurasi, token ≤1.024, dan revision model. Hash train, valid, manifest kandidat, laporan validasi kandidat, chunks RAG, benchmark heldout, dan manifest heldout semuanya cocok dengan manifest final. Laporan validator kandidat/final yang tersimpan berstatus PASS (16 Des); kandidat validator tidak dijalankan ulang dalam pemeriksaan ini. |
| Model dan script | **PASS untuk prasyarat lokal** | Bobot/tokenizer Qwen3-4B lokal cocok dengan revision `1cfa9a7208912126459214e8b04321603b3df60c`; preflight melaporkan SHA-256 manifest snapshot `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`. `scripts/train.py` memuat konfigurasi QLoRA NF4/double quant, LoRA `r=8`, `alpha=16`, batch 1, gradient accumulation 8, gradient checkpointing, dan batas 1.024 token. Import `transformers`, `trl`, `peft`, dan `bitsandbytes` lulus. Ini belum menguji forward/backward atau trainer berjalan di GPU. |
| Data evaluasi dan baseline | **PASS sebagai bahan A/B** | Benchmark utama heldout 148 kasus/55 pasal dan baseline base+RAG 143/148 tersedia beserta run/metrics. Evaluator mendukung `--adapter` dan jalur website mendukung `--adapter` lokal. Tidak ada hasil adapter atau perbandingan sesudah fine-tuning. |
| GPU dan kompatibilitas runtime | **PARTIAL** | CUDA aktif dan RTX 5060 Laptop terdeteksi (8.151 MiB). Saat pemeriksaan, penggunaan tercatat 3.656 MiB; sisa yang benar-benar dapat dialokasikan untuk training berubah-ubah. `.venv` memakai `torch 2.14.1+cu130`, sedangkan `requirements.lock` dan panduan instalasi mematok `torch 2.9.0+cu129`. Preflight dan import lulus pada runtime aktif, tetapi reproduksibilitas terhadap lock dan kecocokan QLoRA belum dibuktikan. |
| Smoke QLoRA | **NOT_RUN** | `scripts/train.py --preflight-only` lulus dan melaporkan `training_started=false`. Smoke dua langkah yang mengukur pemakaian VRAM belum dijalankan; belum ada checkpoint/adapter, training log, kurva loss, atau hasil adapter. |
| Tutorial, demo akhir, kontribusi tim | **PARTIAL / belum selesai** | README/docs, diagram, script training/evaluasi, dan screenshot UI tersedia. Panduan langkah demi langkah untuk training aktual, log/kurva, hasil sebelum-sesudah, serta screenshot demo adapter baru dapat dilengkapi setelah training. PRD belum memuat nama, peran, dan bukti kontribusi semua empat anggota. Link URL repo tidak tercantum di tutorial; remote `origin` ada. |

**Batas bukti pemeriksaan:** perintah yang dijalankan adalah `.venv\Scripts\python.exe scripts\train.py --preflight-only`, import API trainer, pembandingan hash manifest, pemeriksaan versi paket, dan `nvidia-smi`. `git diff --check` lulus; tautan relatif pada tiga dokumen yang diubah tidak rusak dan code fence seimbang. Tidak ada test suite, smoke training, atau fine-tuning penuh yang dijalankan. Hasil preflight membuktikan data final dan model lokal cocok, bukan trainer QLoRA dapat berjalan atau muat di memori.

**Tindak lanjut sebelum training penuh:** lakukan smoke QLoRA dua langkah, tetapkan apakah runtime akan mengikuti `requirements.lock` atau lock akan diselaraskan dengan environment yang dipakai, dan pastikan catatan run memuat revision/hash model-data, versi library, perangkat, pemakaian VRAM puncak, seed, konfigurasi, loss, serta waktu. `run_config.json` yang dibuat `scripts/train.py` saat ini hanya menyimpan argumen CLI; provenance runtime tersebut perlu direkam terpisah atau ditambahkan ke script.

**Kesiapan saat ini:** bahan data, model, trainer, benchmark, dan baseline tersedia untuk memasuki smoke run. Kriteria rubrik yang baru dapat dibuktikan setelah training dan bukti kontribusi empat anggota tetap belum tersedia. Dataset terpilih hanya mengajarkan lookup pasal langsung; review data memakai `owner_delegated_ai`, bukan review manusia/ahli hukum, dan lisensi Q&A sumber untuk distribusi publik belum dipastikan. Pernyataan status dataset di `docs/AGENTS.md` telah diselaraskan dengan manifest final; aturan untuk tidak memulai training hanya dari permintaan audit/preflight tetap berlaku.

## 25. Smoke QLoRA dan training penuh (`qwen3-4b`, 18 Desember 2026)

**Tujuan:** menjalankan fine-tuning pada data final yang telah lulus gate, mempertahankan heldout, dan menyiapkan jejak replikasi untuk keluaran tugas besar. Ini memperbarui status tahap sebelumnya; bagian 24 tetap menjadi catatan historis preflight sebelum training.

| Pemeriksaan/run | Status | Bukti aktual dan batas |
| --- | --- | --- |
| Dataset, model, dan isolasi test | **PASS** | Run memeriksa hash manifest/train/valid, revision lokal Qwen3-4B, template, RAG, dan benchmark heldout sebelum memuat model. Trainer membaca 1.181 train dan 148 validation saja; 148 test disimpan untuk evaluasi setelah training. Hash aktual lengkap ada pada metadata tiap run. Tidak ada perubahan data atau benchmark pada sesi training. |
| Penyesuaian script | **PASS** | Cache HF default dipindahkan ke `.hf-cache/` repo; argumen `warmup_ratio` diganti `warmup_steps` sesuai signature TRL lokal; smoke menonaktifkan validasi/penyimpanan per langkah dan memakai akumulasi gradien 1, sedangkan training penuh tetap 8. `run_config.json` dan `training_log.json` ditulis ke folder audit yang dilacak Git, sementara adapter/checkpoint tetap di `checkpoints/`. |
| Smoke awal cache | **FAIL sebelum optimizer** | `audit/sft_training_runs/kuhp-sft-final-v1-smoke-2026-12-18/`: pemuatan dataset gagal karena cache mengarah ke profil pengguna yang tidak dapat ditulis. Tidak ada optimizer step. Error disanitasi sebelum dicatat. |
| Smoke retry API | **FAIL sebelum optimizer** | `.../kuhp-sft-final-v1-smoke-retry-2026-12-18/`: versi TRL yang terpasang menolak parameter `warmup_ratio`; API diperiksa dan script disesuaikan ke `warmup_steps`. |
| Smoke evaluasi per langkah | **INTERRUPTED** | `.../kuhp-sft-final-v1-smoke-final-2026-12-18/`: konfigurasi saat itu mengevaluasi 148 validation pada setiap langkah dan tidak menghasilkan log/checkpoint yang dapat ditemukan. Run dihentikan; jumlah optimizer step yang selesai tidak diketahui. |
| Smoke akumulasi 8 | **INTERRUPTED** | `.../kuhp-sft-final-v1-smoke2-2026-12-18/`: setelah lebih dari enam menit tidak ada loss/log tersimpan, sementara `nvidia-smi` melaporkan sekitar 7.849/8.151 MiB terpakai dan GPU 100%. Tidak ditemukan adapter/checkpoint; optimizer global step tidak diketahui. Smoke berikutnya memakai akumulasi 1. |
| Smoke dua optimizer step | **PASS terbatas** | [`run_config.json`](../audit/sft_training_runs/kuhp-sft-final-v1-smoke3-2026-12-18/run_config.json) dan `training_log.json`: global step 2; loss `1.5555356`, `0.7905`, train loss `1.1729942`; runtime 145,53 detik; peak allocator PyTorch 4.738.843.136 byte. Adapter tersimpan di folder checkpoint lokal. Pengamatan `nvidia-smi` selama run berkisar 7.849–7.859 MiB dari 8.151 MiB (sekitar 7,67 GiB dari 7,96 GiB). Smoke memverifikasi jalur forward/backward serta simpan adapter pada dua batch, bukan mutu model atau semua panjang sequence. |
| Training penuh dua epoch | **IN_PROGRESS pada pencatatan ini** | [`run_config.json`](../audit/sft_training_runs/kuhp-sft-final-v1-full-2026-12-18/run_config.json) dan `training_log.json` mencatat run mulai 18 Desember 2026, 1.181 train, 148 validation, akumulasi 8, estimasi 296 langkah, validasi per epoch, seed 42. Langkah pertama selesai (loss `0.929375`) dalam 806,44 detik; proyeksi awal sekitar 66 jam sebelum validasi. Belum ada hasil akhir/adapter final pada waktu catatan ini; jangan mengutip run sebagai selesai sampai status berubah menjadi `completed`. |
| Runtime dan reproduksibilitas | **PARTIAL** | Windows 11, Python 3.12.13, RTX 5060 Laptop 8 GB, PyTorch `2.14.1+cu130`, Transformers `5.27.1`, Datasets `5.2.0`, TRL `1.20.0`, PEFT `0.22.0`, Accelerate `1.16.0`, bitsandbytes `0.51.0`. Lock proyek masih mematok PyTorch `2.9.0+cu129`; smoke pada environment aktif lulus, tetapi environment lock belum dijalankan ulang. |

Konfigurasi run penuh: QLoRA NF4 dengan double quantization, bfloat16, LoRA `r=8`, `alpha=16`, dropout `0.05`, target `q_proj`/`v_proj`, assistant-only loss, max length 1.024, batch 1, gradient accumulation 8, gradient checkpointing, learning rate `1e-4`, warmup 15 langkah, AdamW fused, linear scheduler, dua epoch, seed 42; validation/save di akhir epoch, checkpoint terbaik berdasarkan `eval_loss`. Nilai efektif run tersimpan di metadata dan mengikat script/data/model dengan hash.

**Evaluasi selanjutnya:** setelah training penuh selesai, plot loss; evaluasi adapter dan base secara berpasangan pada `benchmark_v2_sft_holdout.jsonl` dengan prompt/retrieval/decoding/revision yang sama; lakukan broad v1 sebagai regresi tambahan; buat grafik A/B dan dokumentasikan hasil per kategori serta latensi. Heldout tidak digunakan untuk mengubah prompt atau memilih checkpoint. Uji demo adapter dan bukti kontribusi tim masih perlu dilengkapi untuk laporan tugas besar.

**Batas klaim:** loss smoke yang turun pada dua batch bukan bukti peningkatan generalisasi. Validator otomatis, metrik, dan kecocokan sitasi tidak menggantikan review ahli hukum. Run penuh memakai environment yang berbeda dari pin PyTorch di lock; perbedaan ini wajib dicantumkan pada tutorial dan laporan eksperimen. Rincian metode dan run ada di [`docs/FINETUNING_EXPERIMENT.md`](FINETUNING_EXPERIMENT.md).

## 26. Migrasi run QLoRA ke Colab (18 Desember 2026)

**Tujuan:** menghentikan run penuh lokal sesuai instruksi pengguna dan menyiapkan artefak yang dapat dibawa ke runtime Colab, tanpa mengubah dataset final atau benchmark.

| Pemeriksaan/artefak | Status | Bukti aktual dan batas |
| --- | --- | --- |
| Run lokal penuh | **INTERRUPTED** | Run `kuhp-sft-final-v1-full-2026-12-18` dihentikan setelah 3/296 optimizer step; loss terakhir yang tercatat `0.954575777053833`. Folder output/audit tidak mempunyai `trainer_state.json`, optimizer, atau adapter. Tiga update lokal tidak dapat di-resume. Catatan lengkap ada pada `run_config.json` dan `training_log.json` run tersebut. |
| Kondisi GPU lokal | **IDLE setelah stop** | Pengamatan sesudah proses berhenti: RTX 5060 Laptop, 3.656/8.151 MiB terpakai, utilisasi 0%, suhu 50 °C. Tidak ada proses training lokal yang dilanjutkan. |
| Jalur checkpoint/resume | **DIIMPLEMENTASIKAN, BELUM DIJALANKAN** | `scripts/train.py` menerima `--save-steps` dan `--resume-from-checkpoint`. Mode Colab menyimpan setiap 4 step, mempertahankan log/config per langkah, memeriksa hash data/model serta konfigurasi ketika resume, dan menyimpan adapter dengan validation loss terbaik secara terpisah. Verifikasi perilaku saat runtime Colab belum dilakukan. |
| Bundle dan notebook | **DIPERSIAPKAN** | `scripts/package_colab_bundle.py` menghasilkan `colab/kuhp_colab_training_bundle.zip` beserta sidecar manifest/hash; notebook `colab/colab_finetune_qwen3_4b.ipynb` memeriksa bundle, GPU, PyTorch, revision model, preflight, menyimpan run ke Google Drive dan memilih checkpoint lengkap untuk resume. Bundle mengecualikan model/checkpoint lokal, secret, `.git`, cache, dan data aplikasi. |
| Handoff Colab ke lokal | **DIIMPLEMENTASIKAN, BELUM DIUJI DENGAN RUN NYATA** | Notebook mengekspor adapter validation-terbaik, log, run config, dan manifest hash ke ZIP handoff lalu memicu browser download. `scripts/import_colab_handoff.py` akan memverifikasi semua file, source bundle, revision base Qwen lokal, serta hash final SFT/RAG/heldout sebelum menyalin ke `checkpoints/` dan `audit/sft_training_runs/`. Tanpa output Colab nyata, pemeriksaan akhir adapter dan alur import belum dapat dilakukan. |
| Integritas data final dan heldout | **DIPERTAHANKAN** | Tidak ada perubahan yang dimaksud pada `data/sft/final/v1/`, benchmark heldout, atau snapshot RAG. Bundle mengemas file yang diizinkan dan memuat SHA-256 per file; notebook memverifikasi hash sebelum training. |
| Eksekusi Colab | **BELUM DIMULAI** | Tidak ada akun Google/Colab yang diakses, runtime GPU yang dipilih, atau training baru yang dijalankan. Run Colab akan mulai dari base Qwen3-4B revision `1cfa9a7208912126459214e8b04321603b3df60c`, bukan dari 3 langkah lokal. Tipe GPU, durasi, serta kelancaran penyimpanan Drive baru dapat dicatat setelah pengguna menjalankan notebook. |

**Batas estimasi:** langkah penuh lokal yang diukur sebelumnya memakan 806,44 detik. Proyeksi kasar sekitar 66 jam untuk 296 langkah lokal tidak dapat dipindahkan menjadi estimasi Colab. FAQ resmi Google menyatakan GPU dan batas runtime bergantung ketersediaan; runtime umum umumnya dibatasi sekitar 12 jam dan Colab Pro+ dapat berjalan hingga 24 jam jika compute units mencukupi. Notebook menyimpan tiap 4 langkah agar dapat dilanjutkan; beberapa langkah setelah checkpoint terakhir dapat terulang, dan log dari langkah yang diulang dicatat dalam `resume_events`. Pemeriksaan notebook memakai pagar konservatif 12 GiB total/10 GiB bebas; angka ini bukan ambang minimum yang telah diuji di Colab.

**Perubahan artefak yang dicatat:** `scripts/train.py`, `scripts/package_colab_bundle.py`, `scripts/import_colab_handoff.py`, `requirements-colab.txt`, `colab/README.md`, notebook Colab, ringkasan README, readiness dan laporan eksperimen. Bundle hash mencatat bahwa source checkout berasal dari commit `8fd6fdb34bc677a4e4ea04dec9b9996e48a9a6a0` dengan working tree dirty; hash file di manifest mengikat isi aktual yang diunggah, sehingga commit saja tidak dianggap menggambarkan perubahan yang belum di-commit.

**Dokumentasi library:** Context7 tidak tersedia pada sesi ini. Dokumentasi resmi yang diperiksa: [Google Colab FAQ](https://research.google.com/colaboratory/faq.html), [TRL SFTTrainer](https://huggingface.co/docs/trl/sft_trainer), [Transformers Trainer](https://huggingface.co/docs/transformers/main_classes/trainer), dan [TrainerCallback](https://huggingface.co/docs/transformers/main_classes/callback). Status ini mencatat persiapan; bukan bukti bahwa run Colab atau evaluasi pasca-training berhasil.

**Cross-check handoff (18 Desember 2026):** `py_compile` untuk script training, pembuat bundle, dan importer lulus; JSON notebook dan sintaks 7 sel kode (setelah baris magic/shell dikeluarkan dari parser Python) lulus; `import_colab_handoff.py --help` tampil; `scripts/train.py --preflight-only` PASS pada 1.181 train, 148 validation, revision dan hash model yang dipatok; ZIP Colab berisi 35 file dan seluruh SHA-256 internal cocok (arsip `ada127a8efec9975b1da39b0d005504194f9dbf1ee53a8a5c0082f708a187563`); tautan relatif/fence Markdown pada lima dokumen lulus. `git diff --check` tidak melaporkan whitespace error (Git memberi peringatan normalisasi CRLF untuk `docs/AUDIT.md`). Karena belum ada hasil Colab nyata, pengunduhan handoff dan impor adapter belum dapat diuji ujung-ke-ujung.

**Percobaan awal membuka notebook:** Drive berhasil ter-mount, lalu sel setup gagal membaca `COLAB_BUNDLE.json` karena ZIP diekstrak ke `/content` sementara notebook mencari root proyek `/content/LLM-AsistenKUHP`. Tidak ada preflight atau training yang dimulai. Notebook dikoreksi untuk membuat folder proyek dan mengekstrak isi ZIP langsung ke folder tersebut; ekstraksi parsial akan meminta restart runtime alih-alih menimpa file yang tidak dikenal. JSON notebook dan sintaks 7 sel kode pada versi koreksi telah lulus pemeriksaan statis; sel tersebut belum diulang di Colab.

## 27. Kegagalan dtype BF16 pada Colab T4 dan perbaikan

**Tanggal:** 18 Desember 2026. **Sumber bukti run:** output Colab yang dilaporkan pengguna. **Status perbaikan:** diterapkan pada checkout lokal dan bundle dibangun ulang; eksekusi ulang di Colab belum diverifikasi.

| Pemeriksaan/run | Status | Bukti dan batas |
| --- | --- | --- |
| Colab `attempt-001` | **FAILED sebelum optimizer update** | Output menyatakan `training_started=True`, `global_step=0`, error GEMM bahwa input BFloat16/output float hanya didukung CUDA compute capability 8.0+, `training_log=[]`, dan tidak ada folder checkpoint. `training_started=True` berasal dari flag yang ditulis tepat sebelum `trainer.train()`; itu tidak membuktikan optimizer update. Run berhenti pada langkah 0 dan tidak bisa di-resume. |
| Diagnosis runtime | **KOMPATIBILITAS DTYPE** | Runtime yang dipilih pada notebook adalah NVIDIA T4. Tabel NVIDIA menyatakan T4 compute capability 7.5; BF16 untuk GEMM pada pesan error mensyaratkan compute capability 8.0+. Hasil ini tidak menunjukkan masalah autentikasi/sesi Drive, kerusakan dataset, atau pemakaian GPU VRAM yang kurang. PyTorch `torch.cuda.is_bf16_supported()` sendiri dapat melaporkan dukungan BF16 tensor; pemilihan dtype sebelumnya tidak mensyaratkan dukungan math native dari arsitektur GPU. |
| `scripts/train.py` | **DIPERBAIKI; BELUM DICOBA DI COLAB** | Pemilihan kini memakai BF16 hanya bila compute capability sekurangnya `(8, 0)` dan PyTorch juga melaporkan dukungan; selainnya memakai FP16. Metadata run mencatat nama GPU, compute capability, hasil laporan BF16, dukungan native, dtype terpilih dan alasan fallback. Pada T4 (7.5) hasil pilihan diharapkan FP16; hal itu belum diamati dari run baru. |
| Preservasi attempt dan data | **TERJAGA** | Tidak mengubah atau menghapus folder Drive `attempt-001`, dataset final, benchmark heldout, atau model revision. Notebook memilih attempt baru dari base model saat audit ada tetapi tidak ada checkpoint lengkap. Bundle hash baru harus diunggah untuk mengganti file lama di Drive dan runtime harus di-restart agar folder ekstraksi `/content/LLM-AsistenKUHP` tidak memakai skrip sebelumnya. |

**Pemeriksaan lokal perbaikan (18 Desember 2026):** `py_compile` untuk `scripts/train.py`, pembuat bundle, dan importer lulus. Uji pemilihan dtype dengan kondisi tiruan lulus untuk T4 7.5 (fallback FP16 walau laporan BF16 positif), CC 8.0 tanpa dukungan BF16 (fallback), serta CC 8.0/9.0 dengan dukungan (BF16). `scripts/train.py --preflight-only` PASS pada 1.181 train, 148 validation dan revision model yang dipatok; metadata menyatakan `training_started=false`. Bundle dibangun ulang, berisi 35 file; SHA-256 seluruh file internal dan kesamaan manifest ZIP/sidecar diverifikasi. SHA-256 ZIP baru `a0884f2d7c01d0c247e104d5bcee10366cf16dbf51a02addbd8ff95886e68d1a`; hash `scripts/train.py` dalam bundle `b7e257cdedc91fa891ccba5576abf6fb097c1f02623fc61e1c7f14e11f910f10`. JSON notebook, pagar code block dan tautan lokal pada lima dokumen aktif lulus pemeriksaan; `git diff --check` lulus dengan peringatan normalisasi CRLF pada `docs/AUDIT.md`. Tidak menjalankan training lokal atau Colab. Referensi: [NVIDIA GPU Compute Capability](https://developer.nvidia.com/cuda/gpus) (T4 CC 7.5) dan [PyTorch `torch.cuda.is_bf16_supported`](https://docs.pytorch.org/docs/stable/generated/torch.cuda.is_bf16_supported.html). Context7 MCP tidak tersedia.

## 28. BF16 masih muncul di backward TRL; override dtype model

**Tanggal:** 18 Desember 2026. **Sumber bukti attempt-002:** traceback Colab yang ditempel pengguna. **Status perbaikan:** script/notebook lokal sudah diperbarui; runtime T4 belum menguji perbaikan baru.

| Pemeriksaan/run | Status | Bukti dan batas |
| --- | --- | --- |
| Colab `attempt-002` | **FAILED, 0/296** | Model memuat semua 398 weight shards, lalu Trainer gagal saat backward melalui `trl/kernels/chunked_logprob.py::_addmm_fp32`; pesan tetap menyebut operand BFloat16 dan output float pada GEMM GPU CC 8.0+. Progress bar masih `0/296`, sehingga tidak ada optimizer update yang tercatat. Tidak ada checkpoint lengkap yang ditampilkan. Log yang ditempel tidak memuat `run_config.json`, jadi hash script, dtype config, dan dtype bobot aktual pada attempt ini belum terkonfirmasi. |
| Penyebab tambahan yang ditemukan | **CONFIG MODEL DEFAULT BF16** | Config Qwen3-4B pada revision proyek (`1cfa9a7208912126459214e8b04321603b3df60c`) menetapkan `torch_dtype: bfloat16`. Koreksi pertama hanya memilih dtype untuk compute 4-bit; pemanggilan `from_pretrained` belum mengoverride dtype bobot model. Dokumentasi Transformers v5.27.0 menyatakan `dtype` mengoverride dtype dari config. Ini menjelaskan jalur BF16 yang masih mungkin dipakai, tetapi tanpa run_config attempt-002 tidak dapat dipastikan apakah bundle/script yang baru benar-benar aktif. |
| `scripts/train.py` | **DIPERBAIKI; T4 BELUM DICOBA** | `AutoModelForCausalLM.from_pretrained` sekarang menerima `dtype=compute_dtype`, selain `bnb_4bit_compute_dtype`. Metadata menyimpan dtype model, dtype output head sebelum/sesudah `prepare_model_for_kbit_training`, compute capability, serta flag BF16. Jika model atau output head masih BF16 pada GPU pra-Ampere, script gagal dengan pesan pemeriksaan yang jelas sebelum `Trainer.train()`. |
| Notebook Colab | **DIPERBAIKI; T4 BELUM DICOBA** | Sel setup memastikan hash trainer cocok dengan ZIP, membandingkan manifest Drive dengan bundle yang diekstrak, dan meminta restart bila berbeda. Untuk run baru tanpa checkpoint, notebook menjalankan smoke dua optimizer step pada direktori audit tersendiri. Full 296-step run hanya berjalan bila smoke menyelesaikan dua step, dtype yang diminta `torch.float16`, dan dtype model/output head aktual tidak BF16 pada GPU CC < 8.0. Smoke terpisah dari full run dan tidak dihitung dalam hasil eksperimen penuh. |
| Preservasi attempt | **TERJAGA** | Attempt-001 dan attempt-002 tidak dihapus atau diubah. Tanpa checkpoint lengkap, sel notebook membuat attempt baru dari base model; smoke baru disimpan di subfolder `compatibility_smoke` dari attempt tersebut. |

**Pemeriksaan lokal perbaikan (18 Desember 2026):** `py_compile` untuk trainer, bundle builder, dan importer lulus. Uji helper pemilihan dtype lulus untuk CC 7.5, 8.0, 9.0 dan flag dukungan BF16. `scripts/train.py --preflight-only` PASS pada 1.181 train, 148 validation, dan revision model terkunci; tidak memulai training. JSON notebook dan tujuh sel Python lulus parsing setelah baris magic/shell diabaikan. Bundle berisi 35 file; SHA-256 semua entri cocok dengan manifest dan ZIP/sidecar cocok. SHA-256 bundle `14505a2fb509c78f8e601894ee2f09c886cf666080b2f56e177aa3a4da15edc7`; SHA-256 script trainer dalam bundle `9f40401fd7e6ac07cdd465fe6cf31fc4f3fa91115058cfe4094214590851db76`. Tautan lokal/fence pada lima dokumen aktif dan `git diff --check` lulus; Git memberi peringatan normalisasi CRLF/LF pada dua file teks. Tidak menjalankan training lokal atau mengakses Colab. Referensi: [config Qwen3-4B pada revision terkunci](https://huggingface.co/Qwen/Qwen3-4B/blob/1cfa9a7208912126459214e8b04321603b3df60c/config.json) (dtype BF16) dan [API `from_pretrained` Transformers v5.27.0](https://huggingface.co/docs/transformers/v5.27.0/en/main_classes/model) (`dtype` mengoverride config). Context7 MCP tidak tersedia.

## 29. Log training Colab per langkah

**Tanggal:** 18 Desember 2026. **Sumber status runtime:** output Colab yang dilaporkan pengguna. **Status perubahan log:** ditulis pada notebook lokal; belum dijalankan di Colab.

Bagian ini mencatat pembaruan tampilan log awal yang hanya mengubah notebook. Perbaikan trainer dan bundle setelah traceback resume dicatat terpisah pada bagian 31.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Colab `attempt-003` | **DIMULAI menurut laporan pengguna** | Pengguna melaporkan compatibility smoke lulus 2 optimizer step dan full run dimulai dari base model pada folder `attempt-003`. Pesan ini membuktikan bahwa sel mencapai perintah training penuh, bukan hasil step pertama, kelulusan run, atau tersimpannya checkpoint. Status sesudahnya belum tersedia dari Drive pada pemeriksaan ini. |
| Log per-step | **DITAMBAHKAN KE NOTEBOOK; BELUM DICOBA** | Sel training diganti agar memonitor `audit/training_log.json` selama subprocess berjalan. Output menampilkan timestamp, step/epoch, loss, grad norm, learning rate, token accuracy, durasi langkah teramati, rata-rata bergerak, ETA sementara, checkpoint lengkap, serta telemetri `nvidia-smi` tiap 30 detik. Trainer saat ini sudah menulis JSON log pada setiap `on_log`; tidak ada perubahan pada `scripts/train.py`. |
| Resume dan artefak | **LOGIKA TRAINER TETAP** | Hash trainer yang diperiksa notebook, ZIP bundle, konfigurasi training, dataset, model, dan checkpoint/resume tidak diubah. Sel memilih checkpoint lengkap terbaru; bila tidak ada, attempt sebelumnya dipertahankan dan attempt baru memakai base model. Sel juga mengirim SIGINT kepada subprocess dan menunggu hingga 60 detik agar metadata/log mendapat kesempatan disimpan ketika pengguna menginterupsi sel baru. |
| Tampilan ETA/telemetri | **PERKIRAAN** | ETA mulai dihitung saat run_config menunjukkan fase training dan mengikuti interval log yang diamati notebook, termasuk latensi polling. Evaluasi/penyimpanan tidak dimodelkan terpisah, sehingga durasi aktual bisa lebih panjang. Telemetri GPU bergantung pada ketersediaan `nvidia-smi`. Nilai di `run_config.json` dan `training_log.json` tetap menjadi catatan utama. |
| Perubahan fokus eksperimen | **TIDAK BERUBAH** | Perubahan hanya menyentuh sel notebook untuk tampilan progres dan orkestrasi proses. Dataset train/validation, heldout, prompt, loss, hyperparameter, QLoRA, evaluasi, dan tujuan base-vs-adapter tidak diubah. Bundle ZIP tidak perlu dibangun ulang; notebook baru perlu diunggah/dibuka setelah sel Colab aktif di-interrupt. |

**Pemeriksaan lokal:** JSON notebook dibaca dan ditulis melalui parser JSON. Parsing sintaks kode sel training dan `git diff --check` dijalankan setelah perubahan; ini pemeriksaan statis, bukan runtime Colab atau training test. Tidak ada file Drive/Colab yang diakses atau diubah oleh perubahan lokal ini. Pengguna menyatakan akan menginterupsi sel aktif sebelum memakai notebook yang diperbarui.

## 30. Resume attempt-003 berhenti dengan exit code 1

**Tanggal:** 18 Desember 2026. **Sumber bukti:** traceback dan output Colab yang dilaporkan pengguna. **Penyebab:** urutan inisialisasi variabel pada jalur resume.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Resume checkpoint | **GAGAL; PENYEBAB DITEMUKAN** | Pengguna menjalankan resume dari `checkpoint-44`; stderr menampilkan `UnboundLocalError` pada baris 451 ketika kode membentuk `uncheckpointed_history` dari `existing_history` sebelum variabel tersebut diinisialisasi. Error terjadi sebelum blok try/except trainer, sehingga `run_config` tetap `status=training`, `global_step=46`, `failure=null`. |
| Baris step 45/46 | **BUKAN BUKTI UPDATE BARU YANG TERVERIFIKASI** | Monitor pertama menampilkan metrik untuk step 45 dan 46, tetapi percobaan terbaru hanya menampilkan traceback dan tidak mengulang angka itu. Step tersebut bisa berasal dari log sesi lama; tidak dipakai sebagai bukti optimizer update tambahan. |
| ETA | **FORMAT DIPERBAIKI** | Formatter sebelumnya membulatkan waktu di bawah satu detik menjadi `0s`. Versi terbaru menampilkan pecahan detik dan memakai `n/a` bila belum cukup interval observasi untuk menghitung laju. |
| Diagnosis proses anak | **DITAMBAHKAN; DICOBA** | Output attempt gagal menampilkan traceback subprocess penuh setelah perubahan monitor. Status cell juga menampilkan failure dan metrik log terakhir. |
| Isolasi sesi resume | **DITAMBAHKAN; DICOBA SAAT GAGAL** | Pembacaan progres menunggu session ID baru; output kini tidak menampilkan step 45/46 dari log lama pada percobaan gagal tersebut. |

**Diagnosis:** traceback menunjukkan bug urutan inisialisasi resume. Perbaikannya dan migrasi provenance terbatas dicatat di bagian 31; attempt-003/checkpoint-44 tetap dipertahankan. Bundle baru dan notebook pasangannya perlu diunggah sebelum resume.

Pembacaan metadata oleh pengguna sebelum traceback:

```python
import json
from pathlib import Path
p = Path('/content/drive/MyDrive/kuhp_sft_experiments/qwen3_4b_final_v1/attempt-003/audit/run_config.json')
config = json.loads(p.read_text(encoding='utf-8'))
print(json.dumps({
    'status': config.get('status'),
    'global_step': config.get('trainer', {}).get('global_step'),
    'failure': config.get('failure'),
}, ensure_ascii=False, indent=2))
```

**Pemeriksaan yang dilakukan saat insiden:** pengguna membaca `run_config.json` dan melaporkan `status=training`, `global_step=46`, `failure=null`; kemudian traceback stdout/stderr mengidentifikasi bug secara langsung. Tidak ada akses langsung ke Drive dari checkout lokal.

## 31. Perbaikan resume checkpoint-44

**Tanggal:** 18 Desember 2026. **Sumber bukti:** traceback Colab yang dilaporkan pengguna. **Status:** kode diperbaiki dan bundle/notebook dibangun ulang; resume di Colab belum dijalankan ulang.

| Perubahan | Bukti dan batas |
| --- | --- |
| Inisialisasi log resume | `scripts/train.py` kini membaca dan memvalidasi `audit/training_log.json` sebelum membangun `uncheckpointed_history`. Ini memperbaiki `UnboundLocalError` pada checkpoint-44. |
| Migrasi provenance terbatas | `scripts/resume_compatibility.json` mengizinkan satu transisi hash yang tercatat dari trainer/bundle lama attempt-003 ke trainer baru yang hanya memperbaiki inisialisasi log resume. Migrasi hanya berlaku bila hash pasangan asal cocok, bundle baru memuat hash trainer aktif, requirements lock, data/model, dan pengaturan training cocok. Riwayat transisi dicatat di `source_migrations` dan `resume_events`, kemudian provenance aktif diperbarui agar handoff tetap dapat diverifikasi terhadap bundle baru. |
| Data dan eksperimen | Dataset, split, heldout, QLoRA, hyperparameter, model revision, objective, dan evaluasi tidak diubah. Checkpoint Drive lama tidak disentuh. |
| Paket Colab terbaru | ZIP SHA-256 `8293861a69761a8a050e4fa158dffbc5950ffc18feec44bd5c3042abaf44c75a`; manifest di dalam ZIP SHA-256 `0b4ab33a19f192258bf63af113e6e6ce229a732e87b85950498f153904b747d4`; berisi 36 file, dibuat dari commit `45c44d83634b8bdc41603dd932910a812a2a06ae` dengan working tree bersih. SHA-256 trainer `5a5f276aaae4f3a772e6fe735d566145a87d65a83c4c20317e27598990bc681c`. Notebook memeriksa hash tersebut. |

**Pemeriksaan lokal:** parser Python untuk `scripts/train.py` dan sel notebook, kesesuaian hash trainer di bundle/notebook, sidecar-manifest dan SHA-256 berkas bundle, serta `git diff --check`. Tidak menjalankan training lokal/Colab. Untuk mencoba kembali, unggah ZIP dan notebook terbaru, restart runtime supaya `/content/LLM-AsistenKUHP` mengambil versi baru, lalu jalankan notebook dari atas. Sel seharusnya memilih checkpoint lengkap tertinggi (saat laporan checkpoint-44); jika hash attempt berbeda, sel trainer menampilkan sebab penolakan tanpa menghapus attempt lama.

## 32. Resume attempt-003 berjalan

**Tanggal:** 18 Desember 2026. **Sumber bukti:** output Colab yang dilaporkan pengguna. **Status saat laporan:** training berlangsung, belum selesai.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Titik resume | **CHECKPOINT-44** | Sel notebook melanjutkan attempt-003 dari checkpoint lengkap step 44. Full attempt-003 sebelumnya dimulai dari base Qwen3-4B setelah compatibility smoke dua step yang terpisah; resume ini tidak berasal dari run lokal 3-step dan bukan run baru dari step 0. |
| Step teramati | **48/296** | Output pengguna mencatat optimizer step 45–48 setelah resume. Checkpoint menyimpan state hingga step 44; langkah setelahnya yang belum tersimpan dapat diulang setelah interrupt. Log tersebut belum mengonfirmasi checkpoint-48 tersimpan. |
| GPU dan dtype | **T4 / FP16** | GPU Tesla T4, compute capability 7.5; compute dtype FP16. Pada 08:30 UTC log menunjukkan utilisasi 100%, VRAM 4.383/15.360 MiB dan suhu 60 °C. Ini menunjukkan proses training aktif pada saat sampel, bukan hasil selesai atau jaminan stabilitas jangka panjang. |
| Loss dan laju | **OBSERVASI AWAL** | Step 45–48 mencatat loss 0.0163, 0.0307, 0.0275, 0.0267. Waktu langkah yang ditampilkan berkisar 10.1–22.1 s; ETA monitor pada step 48 sekitar 1j 5m untuk optimizer steps, tidak memasukkan evaluasi/penyimpanan secara terpisah. Loss awal ini bukan bukti peningkatan generalisasi atau kualitas hukum. |
| Evaluasi dan handoff | **BELUM ADA** | Belum ada status `completed`, adapter terbaik terverifikasi, benchmark heldout sesudah fine-tuning, atau perbandingan A/B. |

**Kesimpulan:** penggunaan checkpoint-44 sesuai prosedur resume. Attempt-003 full run asal dimulai dari base model; karena itu tidak perlu memulai ulang dari step 0. Angka ini dicatat dari output pengguna dan belum diverifikasi langsung pada Drive.

## 33. Handoff Colab attempt-003 selesai

**Catatan snapshot awal handoff:** bagian ini merekam keadaan saat ZIP pertama diperiksa; status impor/evaluasi terbaru dicatat di Bagian 34–35.

**Tanggal:** 18 Desember 2026. **Sumber bukti:** ZIP handoff yang diberikan pengguna. **Status saat pemeriksaan awal:** training selesai; impor dan evaluasi adapter masih tertahan.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Run penuh | **COMPLETED, 296/296** | `run_config.json`: `run_kind=full`, `status=completed`, `trainer.global_step=296`, epoch 2, `failure=null`, checkpoint terakhir 296. Riwayat sesi menunjukkan sesi awal dari base model dan sesi kedua resume dari checkpoint-44. |
| Validation | **TERCATAT** | Eval loss step 148 `0.0028360866`; step 296 `0.0019725389`, validation-best step 296. Mean token accuracy tercatat `0.99945` dan `0.99961`. Ini metrik token pada split validation, bukan status accuracy atau review kebenaran hukum. |
| Adapter | **ADA DI HANDOFF** | `best_adapter/adapter_model.safetensors` berukuran 11.815.504 byte, LoRA `r=8`, `alpha=16`, target `q_proj`/`v_proj`; semua file adapter cocok dengan hash di run config dan HANDOFF. Model card PEFT masih berisi placeholder. |
| Integritas ZIP | **PASS INTERNAL** | ZIP SHA-256 `cd09d22afbd8e67ae3497e68bb278803bc569dbf18ee9813cd0157f2d72a8d54`; 10 entri total termasuk `HANDOFF.json`, 9 file inventoried cocok ukuran dan SHA-256. Data, benchmark, dan RAG provenance yang dibandingkan importer cocok. |
| Backbone lokal | **REVISION COCOK; MANIFEST MISMATCH** | Revision lokal dan Colab sama: `1cfa9a7208912126459214e8b04321603b3df60c`. Hash manifest Colab `1a8579eb...`, lokal `074d9213...`; `--check-only` berhenti pada perbedaan tersebut. Hash LFS lokal untuk tiga shard model dan tokenizer cocok dengan manifest cache lokal; vocab tokenizer adapter sama dengan base. Ini belum membuktikan seluruh manifest Colab-identik. |
| Evaluasi heldout/A-B | **BELUM DILAKUKAN** | Tidak ada output evaluator adapter dalam ZIP. Baseline sebelum SFT adalah 143/148 status benar; belum ada angka adapter yang dapat dibandingkan. Jangan menyatakan model membaik dari loss. |
| Timestamp | **OFFSET DIPERTAHANKAN** | Beberapa field bernama `*_utc` tersimpan dengan offset `+07:00`; nilai itu tidak diubah atau ditafsirkan sebagai UTC. |

**Kesimpulan:** training QLoRA teknis selesai dan menghasilkan adapter handoff. Kualitas jawaban setelah fine-tuning belum diketahui sampai adapter lolos impor provenance dan dijalankan pada benchmark heldout yang sama dengan baseline. Importer `--check-only` belum lulus karena hash manifest snapshot backbone lokal berbeda; pemeriksaan tidak dilewati.

## 34. Handoff Colab diimpor; bundle sumber yang dipindahkan berbeda

**Tanggal:** 18 Desember 2026. **Run:** `52bedf0b-d07d-4703-865c-d8f1fb0224ca`. **Status:** adapter tersedia lokal; ada mismatch hash manifest snapshot yang dipertahankan sebagai batas provenance.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Handoff | **DIIMPOR** | ZIP `kuhp-sft-colab-handoff-52bedf0b.zip`, SHA-256 `cd09d22afbd8e67ae3497e68bb278803bc569dbf18ee9813cd0157f2d72a8d54`. Semua 9 berkas yang tercantum di `HANDOFF.json` lulus pemeriksaan ukuran dan SHA-256. Run `completed`, 296 step, adapter validation-best step 296 dengan validation loss `0.001972538884729147`. |
| Lokasi lokal | **TERSEDIA** | Adapter: `checkpoints/kuhp-sft-final-v1-colab-52bedf0b/best_adapter/`. Config, log, dan receipt: `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/`; receipt mencatat `status=imported_and_verified`. |
| Snapshot backbone | **REVISION COCOK; MANIFEST HASH BERBEDA** | Revision Colab dan lokal `1cfa9a7208912126459214e8b04321603b3df60c`. Hash manifest Colab `1a8579eb5625188611857bf5f457dcbce38f40b73493ea5b6d92f28a9a88a057`, lokal `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`. Pemeriksaan alternatif mengecek ukuran ke-13 entri lokal, SHA-256 empat berkas LFS lokal (tiga shard dan tokenizer; 8.056.404.654 byte), config/tokenizer/index, serta bahwa setiap shard di index tercakup. Receipt tetap menyimpan `manifest_sha256_matches_colab=false`; kesamaan seluruh snapshot tidak diklaim. |
| ZIP training bundle yang dipindahkan | **REVISI BERBEDA; TIDAK DIPAKAI UNTUK RUN INI** | Path yang diberikan pengguna: `D:\Project\GenAI\kuhp_colab_training_bundle.zip`, SHA-256 `ada127a8efec9975b1da39b0d005504194f9dbf1ee53a8a5c0082f708a187563`; manifest internal `e50be7f59af48fcd2c501182135f91596e6f6eb51094b460a0ae43aad4d21f8f`, trainer `5541aea42bd00c957c68469997f711c703304f6eee116d98fe6229423194c78c`. Manifest/trainer handoff attempt-003 adalah `0b4ab33a19f192258bf63af113e6e6ce229a732e87b85950498f153904b747d4` / `5a5f276aaae4f3a772e6fe735d566145a87d65a83c4c20317e27598990bc681c`. Ini bundle kode/data untuk menyiapkan training, bukan hasil fine-tuning; tidak perlu diunggah ulang untuk evaluasi yang telah selesai. |

Pemeriksaan `--check-only` standar awal berhenti pada perbedaan manifest. Importer telah ditambah opsi eksplisit untuk kasus mismatch manifest yang terikat pada revision yang dipatok; pemeriksaan itu menuntut file wajib dan ukuran lengkap, verifikasi semua hash LFS yang tersedia, kelengkapan shard/index, dan mencatat mismatch di receipt. Opsi default tetap ketat. Pemeriksaan serta receipt tidak menyatakan bahwa metadata non-LFS dari dua manifest identik.

## 35. Evaluasi base-versus-adapter selesai

**Tanggal:** 18 Desember 2026. **Status:** heldout dan broad dievaluasi dengan pasangan konfigurasi; review manual belum dilakukan.

| Benchmark/metrik | Base | Adapter | Delta |
| --- | ---: | ---: | ---: |
| Heldout utama status benar (148) | 144/148 (97,30%) | 146/148 (98,65%) | +2 kasus / +1,35 pp |
| Heldout citation precision / recall | 83,33% / 94,59% | 85,09% / 92,57% | +1,76 / -2,02 pp |
| Heldout validation failures | 2 | 2 | jumlah sama; kasus berbeda |
| Broad v1 status benar (137) | 126/137 (91,97%) | 124/137 (90,51%) | -2 kasus / -1,46 pp |
| Broad citation precision / recall | 67,65% / 89,15% | 64,44% / 89,92% | -3,21 / +0,77 pp |
| Broad validation failures | 9 | 8 | -1 |

**Per kategori broad:** exact lookup 92/95 → 91/95; bahasa awam 12/17 → 16/17; `needs_facts` 4/6 → 2/6; `out_of_scope` 8/9 → 5/9. Comparison, batas tanggal efektif, artikel tak dikenal, dan waktu yang tidak didukung tetap. Regresi yang menonjol adalah dua kasus `needs_facts` berubah ke `supported` serta tiga keluaran `out_of_scope` menjadi JSON tak valid yang ditolak validator. Median latency 8,153 → 8,401 detik; p90 10,610 → 20,411 detik.

**Interpretasi:** hasil menunjukkan perbaikan kecil pada benchmark exact lookup yang sejenis dengan data SFT dan trade-off di suite perilaku broad. Hal ini tidak membuktikan semua jawaban hukum lebih benar. Groundedness/citation correctness belum ditinjau manual (0 kasus); review ahli hukum dan demo UI dengan adapter tetap terbuka. Historical base heldout 143/148 berasal dari run tanpa metadata lengkap yang setara; hasil perbandingan utama memakai base 144/148 yang dijalankan berpasangan dengan adapter. Jangan memakai heldout untuk tuning.

Laporan konsolidasi dan batas perbandingan: `results/evaluation/finetuning_colab_52bedf0b_ab_report.md`. Artefak raw/metrics/run tersimpan sebagai `benchmark_v2_sft_holdout_qwen3_4b_finetuned.*` dan `benchmark_v1_broad_regression_qwen3_4b_finetuned.*`; checksum ada dalam laporan. Pemeriksaan integritas hasil heldout mengonfirmasi masing-masing 148 ID per mode dan metrics yang dihitung ulang cocok dengan file metrics; benchmark broad memuat 137 ID per mode. Plot loss ada di `audit/sft_training_runs/kuhp-sft-colab-52bedf0b/training_loss.png`.

**Langkah berikut untuk tugas besar:** tinjau contoh raw yang berubah/gagal, jalankan aplikasi lokal dengan adapter dan simpan screenshot demo, minta review manusia/ahli hukum atas sampel jawaban dan sitasi, lalu catat kontribusi anggota tim berdasarkan bukti. Bila perilaku broad digunakan untuk memperbaiki model/prompt, buat evaluasi independen versi baru dan pertahankan heldout utama tetap tertutup.

## 36. Dataset behavior v2 dan paket Colab baru

**Tanggal:** 18 Desember 2026. **Basis Git:** `07ba0c5f46c10b7d2fe2baab52f2f338a15cfe21`; seluruh persiapan bagian ini belum dikomit/push. **Status:** data dan paket terverifikasi; training v2 belum dimulai.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Alasan versi data | **DIDOKUMENTASIKAN** | Evaluasi A/B v1 menunjukkan kategori broad `needs_facts` 4/6 → 2/6 dan `out_of_scope` 8/9 → 5/9. SFT v1 berisi lookup `supported`; akar penyebab tidak dapat dipastikan dari satu run. Prompt v1 juga berbeda dari prompt runtime aktif. |
| Dataset final v2 | **PASS VALIDATOR** | 1.165 train (965 `supported`, 100 `needs_facts`, 100 `out_of_scope`) dan 161 validation (131, 10, 20). Seluruh contoh memakai system prompt aktif. Ada 233 contoh v1 yang melebihi 1.024 token setelah prompt diselaraskan; ID dan jumlah token dicatat di `audit/sft_behavior_v2/excluded_over_budget.json`. Sebelas contoh dasar dipindahkan ke validation agar kelompok pasal tidak bocor. V1 tidak diubah. |
| Validasi data | **PASS** | `scripts/validate_sft_behavior_v2.py`: 1.165/161 record, max 1.024 token, assistant-only loss mask dan schema/runtime target valid, overlap kelompok pasal train/validation nol, error nol. Estimasi dua epoch pada batch 1/akumulasi 8 adalah 292 optimizer step. |
| Preflight trainer lokal | **PASS; TIDAK TRAINING** | `scripts/train.py --preflight-only --model .models/Qwen3-4B`: model revision `1cfa9a7208912126459214e8b04321603b3df60c`, final manifest SHA-256 `a3c0031dcd0606145935e66fee52e22a8de888aa39e5dedf05d7bcb760f3af55`, 1.165 train/161 validation, `training_started=false`. Preflight tidak memuat bobot atau melakukan optimizer update. |
| Behavior holdout v2 | **FROZEN; SUPPLEMENTAL** | 30 kasus: 10 `needs_facts` dan 20 `out_of_scope`; hash kasus `c26a2c3b8055effbb9a6e4ef25bf8c51042bc2060a3880bad45df029d4ba70bd`. Tumpang tindih kelompok pasal dengan train/validation v2 nol dan 10/10 gold evidence `needs_facts` ditemukan retrieval top-k. Pertanyaan baru; 10 kasus memakai kelompok pasal dari exact-lookup heldout. Ukuran suite kecil dan tidak ada review manusia/ahli hukum. |
| Immutability | **PASS** | Builder SFT dan benchmark dijalankan ulang dalam mode verifikasi; keduanya menemukan hash/manifest yang cocok dan tidak menulis ulang artefak. Builder akan berhenti jika output parsial, hash berubah, prompt berubah, atau benchmark frozen berbeda. Untuk perubahan isi berikutnya gunakan versi dataset/benchmark baru. |
| Bundle dan notebook | **PASS PAIRING** | ZIP `colab/kuhp_colab_training_bundle.zip`, 46 file, 907.325 byte, SHA-256 `1a701cc5668b3968ce0a4e6241084e8006f0bc03d037aca60114f87290af9805`; manifest internal/sidecar SHA-256 `391dbc5a10bc184c659d753d81a3aaad8af9359e40a3d7ffec71f781329049f7`. Seluruh file hash dan ukuran cocok. Notebook SHA-256 `21d361a7408c60a04dada46c2f659d6c186f8c90bb26aa2a1fbff092f1ed4e4e`; pemeriksaan bundle ID serta hash `scripts/train.py` cocok. Tujuh sel Python notebook lolos parse setelah baris magic Colab dikeluarkan. |
| Pemeriksaan implementasi | **PASS** | `py_compile` enam script perubahan; `scripts/import_colab_handoff.py --help`; `git diff --check`. Tidak menjalankan smoke, training, atau evaluasi model pada bagian ini. |

**Batas dan rencana pada saat catatan ini dibuat:** seluruh contoh sintetis berstatus owner-delegated AI, bukan hasil pemeriksaan manusia atau ahli hukum; data menargetkan regresi kategori, bukan jaminan peningkatan model. Pada waktu bagian 36 ditulis, paket belum dijalankan. Pelaksanaan, hasil, dan langkah lanjutan dicatat pada bagian 37.

## 37. Handoff behavior v2 dan evaluasi A/B

**Tanggal:** 18 Desember 2026. **Basis Git:** `07ba0c5f46c10b7d2fe2baab52f2f338a15cfe21`; catatan run, hasil, dan pembaruan dokumentasi ini berada di working tree lokal, belum dikomit/push. **Status:** full run selesai, handoff diperiksa dan diimpor, dua benchmark A/B selesai.

| Area | Status | Bukti dan batas |
| --- | --- | --- |
| Handoff | **IMPORTED AND VERIFIED** | ZIP `kuhp-sft-colab-handoff-776c2996.zip`, SHA-256 `c0fae07cfcc4998f8242fc9b483358c5d7d7de73f24695c4256c8372a91643a7`; run ID `776c2996-f250-4229-8543-0b542ceebb82`; receipt `audit/sft_training_runs/kuhp-sft-colab-776c2996/IMPORT_RECEIPT.json`. Handoff/data/source bundle hashes cocok. |
| Snapshot backbone | **REVISION COCOK; MANIFEST HASH BERBEDA** | Revision Qwen3-4B `1cfa9a7208912126459214e8b04321603b3df60c`. Hash manifest Colab `1a8579eb5625188611857bf5f457dcbce38f40b73493ea5b6d92f28a9a88a057`, lokal `074d92135ba1c02561df48534929e26674e15a68d4e64581f2fea928d6fda062`. Check-only standar berhenti pada mismatch; opsi eksplisit pinned-revision mismatch dipakai setelahnya. Receipt menyebut verifikasi ukuran 13 entri, empat berkas LFS/8.056.404.654 byte, tiga shard, config/tokenizer/index. Tidak diklaim bahwa seluruh manifest identik. |
| Training | **COMPLETED** | `run_config.status=completed`, `run_kind=full`, `failure=null`, `global_step=292`, 2 epoch; dataset `kuhp_sft_final_v2_behavior` 1.165 train/161 validation; best adapter step 292; validation loss `0.03148806467652321`; train loss `0.13037334838387724`. Tesla T4 CC 7.5, model/load dan compute FP16, output head FP32 setelah prepare-k-bit. Runtime trainer 5.288 detik; environment mencatat Python 3.13.18 dan Torch 2.14.1+cu130 (lock lokal mematok 2.9.0+cu129). Loss bukan akurasi hukum. |
| Heldout exact-lookup, 148 kasus | **ADAPTER LEBIH TINGGI PADA STATUS; TRADE-OFF SITASI** | Base 144/148 (97,30%), adapter 148/148 (100%); validation failure 2→0; retrieval gold hit/recall/MRR tetap 100%. Citation precision 83,33%→83,12%, recall 94,59%→86,49%. Exact text match 0%→92,57%, token F1 58,82%→96,69%; ini skor teks otomatis. |
| Behavior holdout v2, 30 kasus | **HASIL TURUN SATU KASUS** | Base 29/30 (96,67%), adapter 28/30 (93,33%). `needs_facts` 9/10 di kedua mode; `out_of_scope` 20/20→19/20. Validation failure 0→1 akibat adapter menyertakan evidence tak relevan pada `behavior-v2-oos-008`; validator menolak jawaban itu. `behavior-v2-needs-006` tetap salah sebagai `supported` pada kedua mode. |
| Pemeriksaan paired output | **PASS** | Heldout: 148 ID unik per mode; behavior: 30 ID unik per mode; set ID base/adapter identik dan tidak ada duplikasi. Kedua mode memakai revision, RAG hash, top-5, max 512 token, dan greedy decoding yang sama. `manual_groundedness_reviewed=0`. |
| Laporan dan grafik | **TERSEDIA** | [Laporan A/B v2](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md); raw JSONL, metrics, run metadata, dan plot di `results/evaluation/colab_behavior_v2_776c2996/`; loss plot di `audit/sft_training_runs/kuhp-sft-colab-776c2996/training_loss.png`. SHA-256 artefak utama dicatat dalam laporan. |

Interpretasi terbatas: adapter v2 membaik pada status benchmark exact-lookup, tetapi kehilangan citation recall dan turun pada behavior holdout tambahan. Benchmark behavior berisi 30 kasus buatan untuk menargetkan perilaku; bukan evaluasi statistik luas dan tidak ditinjau ahli. Belum ada review groundedness manusia/ahli atau demo UI menggunakan adapter. Adapter v2 tidak dinyatakan sebagai model default.

## 38. Audit terarah dataset behavior v2 setelah A/B

**Tanggal:** 18 Desember 2026. **Run yang ditinjau:** `776c2996-f250-4229-8543-0b542ceebb82`. **Status:** audit read-only selesai; dataset dan kode training tidak diubah, training tidak dijalankan.

| Area | Temuan | Batas |
| --- | --- | --- |
| Validasi final v2 | **PASS STRUKTURAL** | 1.165 train dan 161 validation; manifest SHA-256 `a3c0031dcd0606145935e66fee52e22a8de888aa39e5dedf05d7bcb760f3af55`. Validator mencatat nol error, nol duplikasi pertanyaan, batas 1.024 token terpenuhi, dan tidak ada overlap kelompok pasal train/validation. Ini bukan pemeriksaan semantik hukum atau review lisensi. |
| Kepadatan konteks OOS | **TIDAK SESUAI TOP-5** | Seluruh 80 contoh OOS train dengan distractor dan 10 contoh validation noisy hanya berisi satu chunk; 20 contoh train dan 10 contoh validation sisanya tidak berisi konteks. Evaluator memakai top-5. Lima distractor pada `behavior-v2-oos-008` tidak pernah muncul bersama di contoh OOS train/validation. |
| Kasus OOS yang gagal | **BUKTI KEGAGALAN KONTRAK** | Adapter memberi status `out_of_scope` pada permintaan ucapan terima kasih, tetapi ikut menulis alasan hukum dan tiga citation dari konteks yang tidak relevan. Runtime menolak jawaban karena OOS harus tanpa evidence. Temuan ini konsisten dengan mismatch kepadatan konteks; tidak membuktikan label target dataset salah. |
| Cakupan `needs_facts` | **POLA TERBATAS** | 100 contoh train berasal dari 10 kelompok pasal (dua skenario per pasal, masing-masing lima variasi pertanyaan); 10 validation berasal dari lima kelompok pasal lain. Pada `behavior-v2-needs-006` (Pasal 589), base dan adapter sama-sama menjawab `supported` walau pertanyaan tidak menyatakan bahwa pemberi tahu mengetahui kepalsuan atau bahwa keselamatan penerbangan terancam. Unsur tersebut tercantum dalam teks Pasal 589 di [naskah resmi BPK](https://peraturan.bpk.go.id/Download/287456/UU%20Nomor%201%20Tahun%202023.pdf#page=230). Target benchmark tampak selaras dengan teks yang diperiksa, tetapi belum direview ahli hukum. |
| Recall citation heldout | **PERLU REVIEW SEMANTIK** | Metrik mencocokkan evidence ID secara persis. Dalam 20 kasus adapter yang tidak cocok ke ID gold tetapi lolos validasi, adapter memakai ID alternatif dengan nomor pasal sama (19 chunk penjelasan, satu legal-effect); semua alternatif ada di top-5. Kebenaran dukungan alternatif belum diperiksa manual, jadi penurunan recall ID adalah sinyal, bukan vonis bahwa semua citation itu salah. |
| Pemilihan checkpoint | **LOSS GABUNGAN** | Adapter step 292 dipilih karena `eval_loss` gabungan terendah pada validation 161 contoh. Pemilihan tidak memakai metrik status, citation, atau validation failure per kategori; loss bukan ukuran terpisah untuk mutu ketiga perilaku. |

**Keputusan audit:** belum ada dasar untuk mengulang fine-tune atau mengganti seluruh QnA sekarang. Minta review manusia/ahli atas target hukum dan citation alternatif terlebih dahulu. Jika eksperimen baru memang dipilih, buat versi data dan benchmark baru: OOS dengan campuran konteks top-5 yang realistis dan distractor bervariasi, lebih banyak pola fakta hilang untuk `needs_facts`, serta metrik per kategori dan aturan checkpoint yang ditetapkan sebelum training. Jangan memasukkan prompt benchmark yang sudah dibuka sebagai test independen ke train.

Rincian hash, pembacaan raw output, distribusi contoh, dan metode ada di [laporan audit dataset behavior v2](../results/evaluation/colab_behavior_v2_776c2996_dataset_audit.md). Lisensi sumber QnA masih unresolved; dataset sintetis dan target hukum belum mendapat review manusia/ahli. Status UU 1/2023 yang diubah oleh UU 1/2026 tercatat pada [halaman resmi BPK](https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023); audit tidak melakukan analisis dampak amendemen secara menyeluruh.

## 39. Handoff fine-tune v3 dan benchmark A/B lokal

**Tanggal:** 20 Desember 2026. **Run ID:** `132d6a58-18aa-45fe-82ba-0e05b72d366d`. **Status:** integritas handoff lulus; exact-lookup 148 kasus dan behavior 30 kasus selesai pada base dan adapter.

| Area | Hasil | Batas |
| --- | --- | --- |
| Handoff | `kuhp-sft-colab-handoff-132d6a58.zip`, SHA-256 `377859CB5B790B98E3D207C47A520198CDAF87A71DA1028DDA15E0100B8FF27A`; 16 file yang terdaftar di `HANDOFF.json` cocok ukuran dan SHA-256. | Source commit training tidak tersedia. Adapter diekstrak lokal ke `checkpoints/kuhp-sft-v3-reviewed-colab-132d6a58/best_adapter/`; notebook dan bundle training tidak diperlukan untuk inferensi. |
| Training | `full`, `completed`, 372/372 optimizer step, 2 epoch; best step 372, `eval_loss=0.4755029082298279`; dataset v3 1.488 train/177 validation. | Loss Trainer bukan akurasi jawaban hukum. |
| Exact-lookup 148 | Status benar 144/148 (97,30%) → 146/148 (98,65%); precision/recall citation 83,33%/94,59% → 89,81%/95,27%; token F1 0,5882 → 0,7994; validation failure 2 → 1. Retrieval gold tetap 148/148. | Benchmark lama, diperlakukan sebagai regresi. Median latensi turun 9,111 → 7,532 detik, tetapi p90 naik 11,583 → 15,978 detik. |
| Behavior 30 | Status benar 29/30 (96,67%) → 30/30 (100%); `needs_facts` 9/10 → 10/10; `out_of_scope` tetap 20/20; validation failure tetap 0. | Citation precision 55,56% → 64,29%; recall turun 100% → 90%. Benchmark kecil, sintetis, owner-delegated AI. |
| Integritas evaluasi | Tiap mode memiliki 148/148 dan 30/30 ID unik; tidak ada pasangan hilang atau duplikat. Kedua mode menggunakan snapshot Qwen3-4B revision yang sama, RAG v2, runtime prompt, top-k 5, greedy decoding, dan max 512 token. | Prompt saat training (`f1964a0b…`) berbeda dari runtime lokal (`91777ef…`); training memakai RAG v3, inferensi lokal RAG v2. A/B mencerminkan perilaku adapter di stack lokal dan tidak mengisolasi seluruh perbedaan training. |
| Review kualitas | `manual_groundedness_reviewed=0`; tidak ada review ahli hukum. | Skor otomatis bukan jaminan kebenaran atau kelayakan hukum. |

Base/adapter dipasangkan pada kasus yang sama. `sft-holdout-0020` membaik dari `out_of_scope` menjadi `supported`; `sft-holdout-0049` tidak lagi gagal karena nomor artikel rekaan; `sft-holdout-0100` tetap validation failure akibat evidence ID yang tidak terverifikasi. Pada behavior, `behavior-v2-needs-006` berubah dari `supported` menjadi `needs_facts` sesuai label.

Angka lengkap, hash benchmark, caveat prompt/RAG, dan JSONL mentah serta metrics ada di [laporan A/B handoff v3](../results/evaluation/colab_v3_132d6a58_ab_report.md). Tidak ada dataset beku atau kode trainer yang diubah dan tidak ada training ulang pada evaluasi ini.

## 40. Sintesis A/B tiga fine-tune terhadap baseline

**Tanggal:** 20 Desember 2026. **Status:** sintesis read-only atas laporan dan metrics v1 `52bedf0b`, v2 `776c2996`, v3 `132d6a58`; tidak ada inferensi/training tambahan pada langkah sintesis ini.

| Metrik exact-lookup 148 kasus | Baseline | V1 | V2 | V3 | Interpretasi |
| --- | ---: | ---: | ---: | ---: | --- |
| Status benar | 144/148 | 146/148 | **148/148** | 146/148 | V2 tertinggi pada tugas lookup sempit. |
| Citation precision / recall | 83,33% / 94,59% | 85,09% / 92,57% | 83,12% / 86,49% | **89,81% / 95,27%** | V3 tertinggi pada kedua metrik sitasi. |
| Exact text match | 0% | 91,84%* | **92,57%** | 43,92% | Skor teks otomatis, bukan akurasi hukum. |
| Token F1 | 58,82% | **97,10%*** | 96,69% | 79,94% | *V1 hanya dapat diskor pada 147 jawaban. |
| Validation failure | 2 | 2 | **0** | 1 | V2 terendah pada heldout utama. |

| Suite tambahan per run | Base | Adapter | Catatan |
| --- | ---: | ---: | --- |
| V1 broad v1 (137) | 126/137 (91,97%) | 124/137 (90,51%) | Regresi 2 kasus; `needs_facts` dan `out_of_scope` turun. |
| V2 behavior v2 (30) | 29/30 (96,67%) | 28/30 (93,33%) | Regresi 1 kasus; ada 1 validation failure adapter. |
| V3 behavior v2 (30) | 29/30 (96,67%) | 30/30 (100%) | Naik 1; `needs_facts` 9/10→10/10; tanpa validation failure. |

**Kesimpulan terbatas:** V3 adalah kandidat paling seimbang dari bukti yang ada untuk dicoba lebih lanjut pada stack lokal; V2 paling baik untuk exact lookup saja. Pada 10 kasus behavior `needs_facts`, citation recall V3 turun 100%→90%. V1 tidak menunjukkan peningkatan menyeluruh karena broad v1 turun. Suite tambahan tidak sama untuk V1 dibanding V2/V3, jadi angka lintas baris tersebut tidak membentuk leaderboard langsung.

Tiga benchmark menggunakan skor otomatis; review groundedness manual dan ahli hukum belum dilakukan. Heldout 148 kasus telah dibuka pada eksperimen terdahulu. V3 juga dilatih dengan snapshot RAG dan hash system prompt berbeda dari runtime lokal; hasilnya menunjukkan kompatibilitas pada stack yang diuji, bukan isolasi efek fine-tuning atau validasi hukum. [Laporan sintesis dan grafik A/B](../results/evaluation/three_finetune_comparison.md) memuat angka, suite, caveat, [PNG](../results/evaluation/three_finetunes_vs_baseline.png), dan [CSV](../results/evaluation/three_finetunes_vs_baseline.csv).
