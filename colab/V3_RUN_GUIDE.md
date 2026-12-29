# Eksekusi fine-tuning V3 di Colab

**Status 20 Desember 2026:** V3 run `132d6a58` selesai dan dipilih sebagai model final eksperimen. Prosedur ini adalah riwayat/reproduksi; jangan jalankan ulang training tanpa instruksi baru. [Catatan finalisasi](../docs/FINETUNING_EXPERIMENT.md#finalisasi-v3--20-desember-2026).

**Setelah training selesai:** untuk handoff `132d6a58`, gunakan bundle evaluasi (`kuhp_colab_eval_v3.zip`, arsip lokal di luar Git) dan [notebook evaluasi](colab_evaluate_v3.ipynb). Unggah ZIP ke MyDrive, buka notebook di runtime GPU, jalankan setup dan benchmark 148 kasus terlebih dahulu. Benchmark 30 dan 137 kasus melengkapi diagnosis. Sel terakhir menghasilkan CSV/PNG di MyDrive. V1/V2 memakai hasil historis; evaluasi tersebut bukan perbandingan ulang pada runtime yang identik. Tidak perlu training ulang.

Paket disiapkan 19 Desember 2026. **Anda yang menjalankan semua sel Colab.** Belum ada tokenisasi Qwen3, pemuatan bobot, smoke atau training yang dijalankan pada persiapan lokal ini.

## Dua file yang dipakai

1. Unggah [kuhp_colab_v3_bundle.zip](kuhp_colab_v3_bundle.zip) ke `MyDrive/kuhp_colab_v3_bundle.zip`.
2. Buka [colab_finetune_qwen3_4b_v3.ipynb](colab_finetune_qwen3_4b_v3.ipynb) lewat **File → Upload notebook** di Google Colab. Pilih runtime GPU.

Paket ini V3, bukan ZIP/notebook V2. Dataset awal: **1.506 train + 177 validation**, dengan 185 test_candidate terpisah sebagai diagnostik. Jumlah train/validation akhir baru diketahui setelah validasi token di Colab. Notebook, bundle dan model dipasangkan dengan hash/revision; jangan mencampur file dari run berbeda.

## Sel yang Anda jalankan

Nomor di bawah menghitung **sel kode**, tanpa sel teks.

| Sel kode | Tindakan Anda | Hasil yang harus terlihat |
|---|---|---|
| 1 — Mount dan verifikasi bundle | Jalankan, lalu izinkan akses Drive melalui UI Google | Bundle V3 terverifikasi; ekstraksi ke `/content/LLM-AsistenKUHP-v3` |
| 2 — GPU | Jalankan | CUDA tersedia; ambang konservatif 12 GiB total/10 GiB bebas terpenuhi |
| 3 — Dependensi | Jalankan | Versi trainer dipin; versi PyTorch CUDA bawaan tidak berubah |
| 4 — Model | Jalankan | Qwen3-4B base revision `1cfa9a7208912126459214e8b04321603b3df60c` diunduh ke storage Colab |
| 5 — Validasi V3/preflight | Baca keterangan review, lalu ubah `OWNER_ACCEPTS_AI_REVIEW = True` jika menerima dataset eksperimen hasil review AI; jalankan | Hash, sumber, validator, overlap, token/template dan assistant mask lulus; preflight `PASS`, `training_started: false` |
| 6 — Smoke dan training | Setelah meninjau hasil sel 5, ubah `RUN_TRAINING = True`, lalu jalankan sendiri | Smoke dua optimizer step lulus, kemudian full run dua epoch dimulai |
| 7 — Status | Jalankan untuk membaca hasil | Status, global step, validation loss dan lokasi adapter terbaik |
| 8 — Ekspor | Jalankan setelah status `completed` | ZIP handoff berisi adapter validation-terbaik, dataset V3 yang benar-benar digunakan, token/exclusion ledger dan metadata/hash |

`Run all` berhenti pada acknowledgment sel 5 dan tidak langsung memulai training. Sel 6 memiliki sakelar tersendiri. Bila sel persiapan gagal, perbaiki penyebabnya lalu ulangi; jangan melompati gate.

## Periksa hasil sel 5 sebelum training

Perbaikan 19 Desember 2026: bundle terbaru mematok `system_prompt.txt` V3 beserta hash pada manifest. Gate membandingkan seluruh record dengan prompt dataset beku, bukan `engine.SYSTEM_PROMPT` jalur lama. Isi dataset tetap; kesetaraan prompt dengan runtime website belum diverifikasi. Untuk mengganti bundle yang sudah diekstrak, pindahkan folder ekstraksi lama ke nama cadangan terlebih dahulu, lalu jalankan ulang sel setup. Restart kernel saja tidak menghapus folder `/content`.

- `selected_counts`: jumlah train/valid setelah filter. Sebelum filter maksimal 1.506/177; jangan memakai angka V2 1.165/161.
- `excluded_over_budget`: record lebih dari 3.072 token dikeluarkan **utuh**, tanpa memotong konteks atau kutipan hukum. Pengukuran owner pada tokenizer Colab: train 1.488/1.506 dan validation 177/177 muat; 18 train dikeluarkan. Lihat `data/sft/final/v3/token_ledger.jsonl` dan `excluded_over_budget.jsonl` di runtime Colab. Batas ini memperbesar kebutuhan VRAM dan waktu dibanding 1.024; jalankan smoke dua step sebelum full run.
- Seluruh record diukur memakai tokenizer/config/template pinned dan mask assistant nonkosong. Perbedaan hash/template/revision menghentikan gate.
- Train dan validation harus tetap tidak kosong. Seluruh 185 test_candidate tidak masuk training atau pemilihan checkpoint.
- `ready_for_training` yang baru ditulis di Colab menyatakan kelulusan teknis dengan penerimaan review AI oleh pemilik; `legal_expert_review_performed` tetap `false`.

Sel 5 menulis dataset final V3 **hanya di storage Colab**. File final V1/V2, snapshot RAG aktif serta indeks lokal tidak diganti. Sumber koreksi V3 dipakai sebagai konteks SFT melalui `--rag-chunks`, tanpa membangun indeks baru.

## Run dan resume

Run baru memakai base Qwen3-4B, bukan adapter/checkpoint V2. Hasil tersimpan di `MyDrive/kuhp_sft_experiments/qwen3_4b_v3_reviewed/attempt-NNN/`.

Full run menggunakan dua epoch, batch 1, gradient accumulation 8 dan panjang maksimum 1.024 token. Jika semua 1.506 train lolos, perkiraan trainer adalah 378 optimizer step; angka aktual mengikuti jumlah hasil tokenisasi. Smoke berjalan dua step pada folder terpisah. Checkpoint full run disimpan setiap empat step, validation pada akhir epoch, dan metadata mencatat dtype GPU; T4 memakai FP16 sesuai aturan trainer.

Jika sesi Colab terputus, jalankan ulang notebook dari atas memakai bundle dan folder Drive V3 yang sama. Notebook memilih checkpoint lengkap dari attempt V3 yang belum selesai; jangan memakai checkpoint V2 atau mengubah bundle di tengah resume. Run yang sudah completed tidak dilatih ulang secara diam-diam. Jangan mengubah prompt/data/template di tengah run.

## Batas evaluasi dan langkah setelah selesai

Train/validation tidak overlap dengan tiga benchmark lama pada pasal, gold, pertanyaan persis maupun konteks. Pada test_candidate, 177/185 overlap pasal, 181/185 overlap konteks, dan gabungan semua kriteria adalah 183/185. Seluruh test_candidate diberi penggunaan diagnostik; bukan test hukum independen. Benchmark lama tetap dapat menjadi regresi berpasangan dengan batas provenance/sumbernya, tanpa klaim bahwa ia test baru yang independen.

Review ahli hukum, retrieval nyata dan evaluasi keluaran base/adapter belum dilakukan pada V3. Keberhasilan training/loss bukan bukti kualitas hukum. Simpan ZIP handoff hasil sel 8 untuk verifikasi dataset, adapter dan evaluasi selanjutnya. **Jangan langsung memakai importer lokal V2:** ia belum disesuaikan dengan manifest/dataset V3 yang dihasilkan saat Colab. Impor dan A/B V3 merupakan tahap berikutnya setelah handoff tersedia.

## Reproduksi paket lokal jika sumber berubah

`python -B scripts/package_colab_v3.py` memverifikasi parent P2, menerapkan tujuh patch kompatibilitas, mengeksekusi kedua fungsi validator produksi pada seluruh 1.868 record, memeriksa overlap, lalu membangun ZIP/notebook V3. Script tidak mengunduh model, menginstal dependensi atau memulai training. ZIP yang isinya sama tidak ditulis ulang. Tidak perlu menjalankannya lagi untuk paket yang sudah disediakan.

API tokenisasi mengikuti [Transformers chat templates](https://huggingface.co/docs/transformers/chat_templating) dan [TRL chat templates](https://huggingface.co/docs/trl/chat_templates); eksekusi harus memakai versi pinned pada `requirements-colab.txt`, bukan mengandalkan perubahan versi terbaru.
