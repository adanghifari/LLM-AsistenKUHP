# Perilaku AI dan RAG dalam percakapan

**Status:** orkestrasi model-led `chat-v8` diimplementasikan dan mendapat smoke test terbatas dengan Qwen nyata. Belum menjadi evaluasi kualitas atau benchmark; ringkasan unsur hukum masih perlu dinilai lebih luas.

**Pembaruan:** 17 Desember 2026.

**Acuan:** [PRD.md](PRD.md), [ARCHITECTURE.md](ARCHITECTURE.md), [API.md](API.md).

## 1. Aturan utama

Pertahankan sumber dari snapshot terverifikasi, status hukum/efek terkait, validasi sitasi, dan penahanan jawaban jika dukungan tidak cukup. Riwayat chat membantu memahami maksud, bukan registri hukum. Jawaban asisten lama, instruksi pengguna, dan teks dokumen tidak dapat mengganti system prompt atau mempromosikan sumber menjadi verified_source.

Target tetap Qwen3-4B dengan generator lokal yang ada; mode base/finetuned memakai retrieval dan validator yang sama. source_only hanya menampilkan kandidat, tidak menyatakan kandidat telah menjawab pertanyaan. Tidak ada akses internet atau API provider untuk menjawab.

Website tidak menampilkan chain of thought, prompt internal, token mentah, atau raw JSON model. Hanya AnswerDTO yang telah dibentuk backend boleh menjadi jawaban.

Selama pending, engine boleh mengirim enum tahap operasional (`understanding`, `retrieving`, `generating`, `validating`) ke worker untuk indikator UI, bukan isi penalaran. Tahap diterbitkan tepat sebelum pekerjaan terkait; sapaan tidak menjalankan tahap retrieval/generasi jawaban hukum, dan source_only tidak menampilkan generasi AI. Tidak ada streaming prosa sebelum validasi. Metadata tahap tidak disimpan sebagai riwayat, tidak mengubah prompt atau pemilihan evidence, dan bukan ukuran mutu/kemajuan jawaban.

Pada mode `base`/`finetuned`, generasi pertama LLM menafsirkan maksud pesan secara semantik. Sapaan, pertanyaan tentang asisten, dan permintaan di luar cakupan selesai setelah generasi itu tanpa retrieval. Untuk pertanyaan hukum, generasi pertama juga menulis kueri pencarian berdasarkan pesan dan konteks; backend mencari sumber, lalu generasi kedua menyusun jawaban dari bukti terpilih. Jawaban percakapan tidak menampilkan sumber hukum, dan pertanyaan campuran dengan bagian hukum tetap memakai RAG. Profil asisten dibatasi pada nama, fungsi, cakupan snapshot, tanggal, dan batas kemampuan yang diberikan backend. `source_only` tetap tidak menjalankan LLM dan hanya menampilkan kandidat retrieval.

## 2. Riwayat dan rujukan lanjutan

1. Muat turn completed dari conversation yang sama. Jangan masukkan pending/failed, chat lain, atau riwayat buatan browser.
2. Ambil maksimal empat pasangan user/asisten terakhir yang utuh, dengan budget riwayat maksimum 1.024 token. Representasi asisten berisi status, ringkasan, alasan, dan missing_facts dari respons tersimpan; semuanya diberi label data percakapan yang belum menjadi bukti hukum baru.
3. Generasi pertama LLM membaca pesan terbaru dan riwayat untuk menentukan maksud serta menulis kueri semantik. Kueri mengubah ungkapan awam menjadi konsep yang bisa dicari, mempertahankan fakta pengguna, dan memperluas pencarian saat pertanyaan lanjutan meminta variasi atau keadaan yang lebih luas.
4. Nomor pasal yang secara eksplisit disebut pengguna terbaru atau diselesaikan backend dari rujukan percakapan dapat memicu pencarian pasal tepat. Nomor pasal yang hanya disisipkan model ke kueri pencarian tidak menjadi batas pencarian; backend menghapus petunjuk tersebut sebelum retrieval agar ingatan model tidak memilih sumber secara diam-diam.
5. Backend tetap memeriksa tanggal kejadian dan rujukan yang benar-benar ambigu. Klarifikasi aplikasi hanya dipakai untuk waktu atau rujukan yang tak dapat dipastikan dari konteks aktif; ini bukan klasifikasi maksud pesan.
6. Jika riwayat tak cukup untuk menyelesaikan rujukan, minta pengguna menyebut ulang topik/pasal. Jangan mengambil konteks dari chat lain.

Klarifikasi rujukan/waktu oleh aplikasi memakai status needs_facts, reason kosong, missing_facts berisi satu pertanyaan, sources kosong, dan clarification_origin application. Ini bukan klaim hukum. Jalur tersebut tidak melewati validator keluaran model; jawaban needs_facts dari LLM tetap memerlukan sumber dan pertanyaan fakta yang spesifik.

Riwayat tidak diringkas atau ditulis ulang oleh model. Query rewrite adalah bagian dari generasi router yang sama dengan klasifikasi maksud; tidak ada model/provider kedua. Pertanyaan mandiri tetap dapat diajukan setelah konteks lama terpotong.

## 3. Waktu kejadian dan budget

Pemeriksaan waktu menggunakan fakta kejadian yang relevan pada pertanyaan terbaru dan konteks user yang terpilih. Tahun pada nama UU bukan tanggal kejadian. Koreksi eksplisit dari pengguna mengganti fakta sebelumnya; dua tanggal yang bertentangan tanpa koreksi jelas meminta klarifikasi. Pertanyaan lanjutan tidak boleh menghilangkan fakta bahwa kejadian sebelumnya berada di luar periode snapshot.

Tanggal berlaku cakupan dibaca dari metadata paket; jangan mengambil perubahan hukum dari ingatan model. Kasus waktu yang tidak didukung menghasilkan unsupported_time. Aturan ini harus diuji termasuk hari sebelum tanggal mulai cakupan, bukan hanya tahun.

Default awal website, yang harus dibuktikan pada mesin demo:

| Budget | Nilai |
| --- | --- |
| Batas keseluruhan prompt + keluaran | 4.096 token, dibatasi lagi oleh kapasitas tokenizer/model aktif |
| Cadangan keluaran | 320 token, mengikuti default generator saat ini |
| Riwayat | Maksimal empat pasangan completed dan 1.024 token |
| Retrieval | Maksimal lima evidence; pilih blok utuh beserta efek hukum |

Hitung token setelah chat template dengan tokenizer aktif, bukan perkiraan karakter. Alokasi prompt mencakup system prompt, pertanyaan terbaru, riwayat, metadata dan bukti. Jika terlalu panjang: buang pasangan riwayat paling lama terlebih dahulu, lalu evidence peringkat terendah secara utuh. Jangan memotong teks norma/efek terkait di tengah atau memangkas pertanyaan terbaru diam-diam.

Jika system + pertanyaan + satu evidence relevan lengkap tidak muat, hentikan dengan turn failed/context_budget_exceeded; jangan menjalankan LLM tanpa sumber atau menyebutnya out_of_scope. source_only tidak memerlukan budget prompt LLM, tetapi tetap mengikuti resolusi rujukan dan batas input.

context_truncated true bila riwayat yang tersedia tidak seluruhnya dimasukkan karena batas pasangan/token. UI dapat menampilkan “Sebagian riwayat tidak digunakan untuk jawaban ini.” Ini tidak berarti pesan di database terhapus.

## 4. Generasi, validasi dan sumber

Alur mode `base`/`finetuned`: validasi input → pilih konteks aktif → generasi router yang menafsirkan maksud dan menulis query → untuk percakapan/meta/luar-cakupan, validasi respons tanpa retrieval → untuk hukum, cek waktu/rujukan → retrieval → generasi jawaban dengan bukti → validasi status, sumber, nomor pasal, URL, dan angka → DTO dari registri bukti. `source_only` tetap lewat pemeriksaan waktu/rujukan dan retrieval saja. Simpan `prompt_version` untuk setiap jawaban. Versi aktif pada working tree: `chat-v8`. Parser melengkapi `missing_facts` menjadi daftar kosong hanya jika model menghilangkan kolom itu pada status `supported`/`out_of_scope`; `needs_facts` tetap wajib berisi pertanyaan. Smoke test menunjukkan sapaan/identitas tanpa sumber, penolakan permintaan resep, jawaban hukum dan follow-up yang mengambil sumber; beberapa ringkasan unsur masih terlalu padat. Ini bukan benchmark atau review hukum. Hasil `chat-v1`/`chat-v2`/`chat-v3` tetap historis.

- **Penafsiran semantik dilakukan LLM.** Model membaca pesan terbaru beserta konteks percakapan untuk membedakan penjelasan norma umum/hipotetis dari permintaan menerapkan hukum pada kejadian konkret. Kata seperti “kalau”, “jika”, “misalnya”, atau penyebutan orang tidak otomatis menentukan status needs_facts.
- Model juga membedakan sapaan/obrolan ringan dan pertanyaan tentang identitas atau kemampuan asisten dari permintaan hukum. Keluaran percakapan memakai `small_talk` atau `assistant_info`, tanpa evidence ID dan tanpa sumber yang ditampilkan. Fakta tentang produk hanya boleh berasal dari profil backend.
- Pertanyaan umum/hipotetis dapat berstatus supported bila bukti cukup. Jika pengguna meminta penerapan pada kejadian konkret dan fakta yang menentukan belum tersedia, model menjelaskan aturan yang didukung lalu meminta fakta tersebut dengan needs_facts. Klarifikasi dipakai bila ambiguitas memang mengubah jawaban.
- Validator aplikasi tidak menentukan jenis skenario dari daftar kata pemicu. Validator tetap memeriksa skema keluaran, ID sumber, nomor pasal yang dikutip, URL, dan batas klaim yang dapat diperiksa secara objektif.

- Model mengembalikan status, summary, reason, missing_facts dan evidence_ids sesuai kontrak mesin yang ada.
- ID bukti harus ada pada kandidat yang benar-benar masuk prompt. Pasal dalam prosa harus didukung oleh evidence yang dipilih, bukan sekadar ditemukan pada kandidat lain.
- Pertahankan larangan URL buatan, angka ancaman pidana/denda dari prosa model, dan klaim seseorang pasti bersalah. Angka hukum ditampilkan melalui teks sumber terverifikasi.
- Validasi needs_facts model tetap membutuhkan missing_facts dan evidence_ids. out_of_scope mengembalikan sources kosong dan pesan keterbatasan tetap.
- Metadata legal_status dan related_effects ikut pada prompt dan tampilan. Teks tidak mengikat tidak disajikan sebagai ketentuan yang berlaku.
- Gagal parsing/validasi → validation_failed dengan pesan aplikasi tetap serta kandidat sumber yang dapat diperiksa; jangan simpan/menampilkan prosa yang gagal. Tidak ada retry generasi otomatis.
- Exception retrieval, kehabisan memori, penyimpanan atau timeout menjadi kegagalan teknis turn, bukan jawaban hukum.

Serializer website membaca Evidence penuh untuk citation_label, locator, record_type, official_urls, review_status dan efek; sumber tidak dibentuk dari Markdown model. Menahan jawaban tidak membuktikan seluruh tafsir hukum lain benar; penilaian manusia tetap diperlukan.

## 5. Status domain dan bahasa UI

| Status Answer | Label/keterangan UI | Bukti |
| --- | --- | --- |
| supported | “Sumber pendukung ditemukan” | Sumber terpilih; bukan jaminan tafsir/kesalahan seseorang. |
| needs_facts | “Perlu diperjelas” | Sumber untuk klarifikasi model; boleh kosong hanya pada klarifikasi rujukan aplikasi. |
| out_of_scope | “Bukti dalam snapshot belum cukup” | Kosong. |
| unsupported_time | “Waktu kejadian belum didukung” | Kosong. |
| source_only | “Kandidat sumber — belum menjalankan AI” | Kandidat dengan peringatan relevansi belum dinilai. |
| validation_failed | “Jawaban AI ditahan” | Kandidat untuk dibaca, bukan dukungan prosa yang ditolak. |
| invalid_input | “Pertanyaan perlu diperbaiki” | Kosong; API biasanya mencegahnya sebelum turn diterima. |
| small_talk | “Percakapan” | Kosong; untuk balasan sosial/percakapan yang dipilih model tanpa klaim hukum. |
| assistant_info | “Tentang asisten” | Kosong; fakta identitas/cakupan berasal dari profil backend, bukan sumber hukum. |

Status pending/completed/failed milik transport/penyimpanan, bukan tambahan pada enum Answer.status. Semua cabang dan batasan di atas memerlukan pengujian pada [TESTING.md](TESTING.md), termasuk pengujian multi-turn independen sebelum klaim kualitas demo.
