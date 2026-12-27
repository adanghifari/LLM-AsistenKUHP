# Kontrak API website v1

**Status:** kontrak endpoint dan DTO dipakai oleh website lokal. Orkestrasi aktif adalah `chat-v11`, yang menambah field `legal_basis` pada AnswerDTO ([D-25](DECISIONS.md)). Sebelumnya, orkestrasi diperbarui ke `chat-v10` (`max_new_tokens=512`, `out_of_scope` alami tervalidasi, multi-pasal exact lookup, metadata pasal di riwayat chat, perbaikan RRF zero-score) tanpa mengubah skema endpoint maupun DTO v1; hasil audit V4 dan persiapan V5 tercatat di [AUDIT.md](AUDIT.md#persiapan-eksperimen-v5-final-chat-v10-lora-opsi-b-20-desember-2026).

**Pembaruan:** 20 Desember 2026.

**Acuan:** [ARCHITECTURE.md](ARCHITECTURE.md), [DATA_MODEL.md](DATA_MODEL.md), [AI_BEHAVIOR.md](AI_BEHAVIOR.md).

## 1. Konvensi

Base URL demo `http://127.0.0.1:8000/api/v1`. JSON UTF-8; timestamp UTC ISO 8601 dengan suffix Z; UUID sebagai string; unknown field request ditolak. UI memakai waktu lokal untuk tampilan saja. Semua respons API memakai Cache-Control: no-store. Tidak ada endpoint unggah, login, edit, regenerate atau streaming.

Request mutasi wajib Content-Type application/json dan Origin tepat sesuai [SECURITY.md](SECURITY.md), termasuk DELETE dengan body kosong. Tidak ada field messages, system_prompt, evidence, filesystem_path atau model_id dari browser. Model pilihan dibatasi enum mode yang siap.

Input pesan di-trim; 1–1.000 Unicode code point. Validasi backend adalah otoritas; jangan menyamakan hitungan UTF-16 JavaScript dengan code point. Body maksimal 16 KiB, melewati batas mendapat 413 sebelum parsing lengkap.

## 2. Endpoint

| Method dan path | Request | Respons |
| --- | --- | --- |
| GET /health | Tidak ada | 200 Health; backend hidup walau model belum siap. |
| GET /conversations | `limit` default 30, 1–100; `cursor` opsional | 200 {items: ConversationSummary[], next_cursor: string atau null}. |
| POST /conversations | {client_request_id: UUID} | 201 ConversationSummary; replay ID sama 200 record yang sama. |
| GET /conversations/{id} | UUID | 200 ConversationDetail; 404 bila tidak ada. |
| DELETE /conversations/{id} | Body kosong | 204; 404 bila sudah tidak ada; 409 bila turn/worker masih aktif pada chat itu. |
| POST /conversations/{id}/turns | {client_request_id: UUID, content: string, mode: Mode} | 202 Turn ketika baru diterima; replay pending 202, replay terminal 200. |
| GET /turns/{id} | UUID | 200 Turn, termasuk jawaban bila completed; 404 bila tidak ada. |

Cursor daftar bersifat opaque dan mewakili pasangan updated_at/id terakhir, diurutkan keduanya descending. Cursor rusak mendapat 422. UI menggabungkan berdasarkan ID dan menyegarkan halaman pertama setelah aktivitas, karena urutan dapat berubah ketika chat aktif diperbarui.

POST conversation dibuat idempoten supaya retry jaringan tidak menghasilkan banyak chat kosong. Simpan ID request sampai server mengonfirmasi record. Tidak membuat chat kosong saat hanya menekan Chat baru.

## 3. DTO

**Mode:** `base | finetuned | source_only`.

**Health**

| Field | Tipe dan arti |
| --- | --- |
| api_version | "v1" |
| ready | boolean; setidaknya satu mode siap, database dan retrieval siap |
| components | {database, retrieval, model}; masing-masing bernilai loading, ready, error, atau disabled |
| available_modes | Mode[]; source_only jika retrieval siap, base jika model dasar siap, finetuned hanya jika adapter siap |
| inference_busy | boolean, termasuk worker yang belum berhenti setelah timeout |
| snapshot_date | YYYY-MM-DD atau null sebelum korpus terbaca |
| message | Pesan aman untuk pengguna, tanpa path/traceback |

GET health tidak menjalankan retrieval/LLM dan tidak mengembalikan prompt, versi driver, atau path lokal. Dalam konfigurasi source-only, model berstatus disabled dan source_only menjadi satu-satunya mode.

**ConversationSummary**

`id, title, created_at, updated_at`. Title default “Chat baru”, lalu diisi 60 code point pertama pesan awal yang dirapikan sesuai DESIGN. Daftar tidak membawa isi pesan.

**ConversationDetail**

Field ConversationSummary ditambah `messages: Message[]` urut sequence ascending dan `active_turn: Turn atau null`. V1 memuat seluruh pesan chat; pemotongan konteks model tidak menghapus pesan tampilan.

**Message**

`id, conversation_id, turn_id, sequence, role, content, answer, created_at`.

- role user: content teks pengguna, answer null.
- role assistant: content null, answer berupa AnswerDTO terstruktur; UI merender dari answer.
- sequence integer positif unik dalam conversation, ditentukan backend. Pesan user yang turn-nya failed tetap terlihat; status kegagalan berasal dari turn.
- Detail chat menambahkan `turn_state` dan `turn_error_code` pada setiap pesan user untuk menampilkan kegagalan setelah refresh. Nilai berasal dari tabel turn, bukan field pesan tersimpan terpisah.

**Turn**

`id, conversation_id, client_request_id, state, mode, user_message_id, assistant_message_id, answer, error, created_at, started_at, finished_at`.

- state: `pending | completed | failed`; ID pesan asisten/answer hanya terisi pada completed, error hanya pada failed.
- error: null atau {code, message}; detail teknis tidak diekspos.
- started_at null sampai worker mulai; finished_at null selama pending.
- `progress_phase`: `preparing | understanding | retrieving | generating | validating | null`. Field respons tambahan, hanya berisi tahap operasional aktual untuk turn pending yang sedang aktif. Nilai `null` pada turn terminal atau bila tahap tidak tersedia. Disediakan pada polling turn dan `ConversationDetail.active_turn`; tidak diterima dari browser, tidak menyimpan teks model, dan tidak mengubah state/domain status. Tahap disimpan sementara dalam memori worker, bukan SQLite. Polling dapat melewati tahap yang selesai dalam kurang dari satu interval; tidak ada jaminan semua tahap tampil pada setiap pertanyaan.
- failed merupakan kegagalan teknis. completed dengan status domain validation_failed/out_of_scope tetap jawaban terminal yang valid sebagai respons aplikasi.

**AnswerDTO**

| Field | Kontrak |
| --- | --- |
| status | `supported, needs_facts, out_of_scope, unsupported_time, source_only, validation_failed, invalid_input, small_talk, assistant_info` |
| summary, reason | string; reason boleh kosong |
| missing_facts | string[] |
| sources | SourceDTO[] dari registri backend; boleh kosong sesuai status |
| legal_basis | Hanya pada supported/needs_facts; daftar `{evidence_id, article, citation_label, legal_status, sanctions[], fines[]}` untuk sumber yang memuat ancaman. `sanctions` berisi `{label, paragraph, text, condition}`; `fines` berisi `{category, maximum, text, source_label, source_evidence_id}`. Semua isinya disalin backend dari teks sumber, bukan dari model. Jawaban lama tidak memiliki field ini |
| statute_quotes | Opsional; terisi hanya pada `supported`/`needs_facts` ketika pertanyaan meminta bunyi/isi/teks/rumusan pasal. Daftar `{evidence_id, article, citation_label, locator_label, legal_status, text}` yang disalin verbatim oleh backend dari bukti `statute_article` terpilih untuk ditampilkan langsung di bagian utama UI (bukan parafrase model) |
| snapshot_date | Tanggal korpus yang digunakan |
| model_mode | Mode yang diminta dan benar-benar digunakan |
| model_revision | Revision/config model atau null untuk source_only |
| adapter_id | Identitas adapter yang dikonfigurasi server atau null; bukan path absolut |
| prompt_version | String versi prompt/orkestrasi |
| corpus_chunks_sha256 | Hash snapshot yang digunakan |
| context_truncated | boolean, menandai riwayat tidak seluruhnya masuk prompt |
| clarification_origin | application, model, atau null; application untuk klarifikasi rujukan tanpa klaim hukum |

Dalam mode `base`/`finetuned`, satu generasi router menentukan maksud secara semantik. Sapaan dan pertanyaan identitas/kemampuan asisten selesai tanpa retrieval; penolakan luar cakupan dicek ulang dengan pencarian; pertanyaan hukum memakai kueri hasil rewrite, retrieval, lalu generasi kedua untuk jawaban berbukti. `small_talk` dan `assistant_info` tidak mengembalikan sumber; jawaban hukum tetap memerlukan bukti yang lolos validasi. Nomor pasal yang hanya disisipkan model ke query tidak memaksa exact lookup; nomor yang disebut pengguna atau diselesaikan dari rujukan riwayat tetap dipertahankan. `source_only` tidak memanggil model dan tetap mengembalikan kandidat retrieval.

**SourceDTO**

`id, record_type, law_id, article, citation_label, locator, locator_label, text, pdf_pages, official_urls, review_status, legal_status, related_legal_effects`.

- id adalah chunk evidence backend, bukan ID yang dibuat frontend/model.
- locator objek metadata sumber yang sudah ada; pdf_pages integer[] dan dapat kosong jika tidak berlaku.
- official_urls string[] URL https dari metadata; UI tidak menjadikan URL dalam prosa model sebagai sitasi.
- related_legal_effects: array {id, decision_number, legal_effect, text, citation_label, official_urls}.
- Adapter DTO harus membaca objek Evidence penuh; serializer lama Answer.as_dict belum mencakup seluruh field ini.

Contoh penerimaan turn, dengan UUID ilustratif dan tanpa contoh isi hukum:

~~~json
{
  "client_request_id": "cecf9f1b-2c23-4631-a39b-83d94242e70e",
  "content": "Apa isi Pasal 492?",
  "mode": "base"
}
~~~

## 4. Deduplikasi dan status proses

client_request_id turn unik secara global. Payload kanonis untuk deduplikasi adalah conversation_id, content setelah trim, dan mode. Replay identik mengembalikan turn lama sebelum mengecek busy/readiness; replay dengan payload berbeda mendapat 409 request_conflict.

Permintaan baru diperiksa atomik terhadap slot inferensi, keberadaan chat, serta readiness. Busy atau mode tidak tersedia tidak menyimpan turn/pesan. Penerimaan yang berhasil menyimpan pesan user dan turn pending dalam satu transaksi; jawaban disimpan terpisah setelah validasi selesai.

UI polling GET turn setiap 1 detik saat pending, maksimal satu polling aktif per chat yang ditampilkan. Error jaringan memakai backoff 1, 2, 4, lalu 10 detik; koneksi pulih memuat detail chat. Tidak ada retry generasi otomatis. Jika POST tidak mendapat respons, ulangi payload dan client_request_id yang sama; jangan membuat UUID baru sampai status diketahui.

Startup mengubah pending lama menjadi failed/interrupted dan tidak mengulang inferensi. failed/timeout dapat terlihat sebelum native worker selesai; inference_busy tetap true sampai slot benar-benar dilepas. Tidak ada endpoint batal v1.

## 5. Error

Error HTTP memakai bentuk seragam:

~~~json
{
  "error": {
    "code": "inference_busy",
    "message": "Masih ada jawaban yang sedang diproses.",
    "request_id": "identitas-korelasi-tanpa-isi-chat"
  }
}
~~~

| HTTP | code | Perilaku frontend |
| --- | --- | --- |
| 403 | forbidden_origin / forbidden_host | Hentikan mutasi; tampilkan petunjuk membuka URL lokal resmi. |
| 404 | not_found | Muat ulang daftar; jangan membuat ulang resource otomatis. |
| 409 | inference_busy / conversation_busy | Pertahankan draft; tunggu status berubah. |
| 409 | request_conflict | Jangan retry otomatis dengan ID/payload baru. |
| 413 | payload_too_large | Minta memendekkan input. |
| 415 | unsupported_media_type | Error kontrak request. |
| 422 | invalid_request / invalid_cursor | Tampilkan validasi; pesan belum disimpan. |
| 503 | mode_unavailable / service_not_ready | Muat health; jangan fallback model diam-diam. |
| 500 | internal_error | Pesan aman dan request_id; muat status sebelum mencoba kembali. |

Error worker disimpan dalam Turn.error dengan code `generation_failed, retrieval_failed, context_budget_exceeded, timeout, interrupted, persistence_failed`. Kegagalan persistensi yang juga mencegah update status harus dicatat tanpa isi chat, readiness database menjadi error, slot tidak dipakai untuk pekerjaan baru sampai storage pulih; recovery restart menyelesaikan pending. Respons domain seperti needs_facts bukan error HTTP.
