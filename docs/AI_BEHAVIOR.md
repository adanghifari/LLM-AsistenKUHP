# Perilaku AI dan RAG dalam percakapan

**Status:** spesifikasi target untuk multi-turn; mesin saat ini masih single-turn.

**Pembaruan:** 16 Desember 2026.

**Acuan:** [PRD.md](PRD.md), [ARCHITECTURE.md](ARCHITECTURE.md), [API.md](API.md).

## 1. Aturan utama

Pertahankan sumber dari snapshot terverifikasi, status hukum/efek terkait, validasi sitasi, dan penahanan jawaban jika dukungan tidak cukup. Riwayat chat membantu memahami maksud, bukan registri hukum. Jawaban asisten lama, instruksi pengguna, dan teks dokumen tidak dapat mengganti system prompt atau mempromosikan sumber menjadi verified_source.

Target tetap Qwen3-4B dengan generator lokal yang ada; mode base/finetuned memakai retrieval dan validator yang sama. source_only hanya menampilkan kandidat, tidak menyatakan kandidat telah menjawab pertanyaan. Tidak ada akses internet atau API provider untuk menjawab.

Website tidak menampilkan chain of thought, prompt internal, token mentah, atau raw JSON model. Hanya AnswerDTO yang telah dibentuk backend boleh menjadi jawaban.

## 2. Riwayat dan rujukan lanjutan

1. Muat turn completed sebelum turn aktif pada conversation yang sama. Jangan masukkan pending/failed, chat lain, atau riwayat buatan browser.
2. Ambil maksimal empat pasangan user/asisten terakhir yang utuh, dengan budget riwayat maksimum 1.024 token. Representasi asisten hanya ringkasan, alasan, dan missing_facts dari respons tersimpan, diberi label data percakapan yang belum menjadi bukti turn baru.
3. Pertanyaan mandiri/nomor pasal eksplisit terbaru menjadi retrieval query utama. Jangan menggabungkan semua nomor pasal lama ke query sehingga jalur explicit article memilih nomor yang salah.
4. Untuk rujukan “pasal itu”, “yang tadi”, “tersebut”, “kalau begitu”, atau jawaban pendek atas missing_facts, gunakan konteks turn terbaru yang masih termuat. Prioritas rujukan pasal: satu nomor eksplisit pada pesan user sebelumnya; jika tidak ada, satu nomor unik di sumber jawaban sebelumnya. Nomor eksplisit pada pesan terbaru selalu menang.
5. Jika satu rujukan dapat ditentukan, bentuk query dari pertanyaan terbaru dan topik/nomor pasal itu. Jawaban lanjutan atas klarifikasi menyertakan pertanyaan user sebelumnya dan fakta baru, tanpa menambahkan kesimpulan asisten sebagai fakta.
6. Jika beberapa pasal/topik sama-sama mungkin, percakapan baru tidak punya antecedent, atau antecedent sudah di luar jendela konteks, minta pengguna menyebut ulang topik/pasal. Jangan menebak atau mengambilnya dari chat lain.

Klarifikasi rujukan di langkah 6 dibuat oleh aplikasi tanpa LLM: status needs_facts, summary meminta topik/pasal, reason kosong, missing_facts berisi pertanyaan klarifikasi, sources kosong, clarification_origin application. Ini bukan klaim hukum. Jalur khusus ini tidak melewati validator keluaran model; validator model tetap mensyaratkan bukti pada needs_facts dari LLM. Tidak mengendurkan validasi sitasi untuk keluaran model.

Jangan membuat ringkasan riwayat dengan LLM atau melakukan query rewrite melalui model tambahan pada v1. Implementasi resolver harus kecil, deterministik, dan diuji dengan contoh rujukan jelas/ambigu. Pertanyaan mandiri tetap dapat diajukan setelah konteks lama terpotong.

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

Alur: input/resolusi konteks → pemeriksaan waktu → retrieval snapshot aktif → budget → generasi → parsing JSON → validasi → DTO dari registri bukti. Simpan prompt_version untuk setiap jawaban. Nama awal versi website: chat-v1; perubahan aturan prompt/resolver menaikkan versi.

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

Status pending/completed/failed milik transport/penyimpanan, bukan tambahan pada enum Answer.status. Semua cabang dan batasan di atas memerlukan pengujian pada [TESTING.md](TESTING.md), termasuk pengujian multi-turn independen sebelum klaim kualitas demo.
