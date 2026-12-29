# Panduan Eksekusi Fine-Tuning V4 di Google Colab

Paket disiapkan 20 Desember 2026 setelah review 22 sampel V4 oleh pemilik. **Anda yang menjalankan seluruh sel di Google Colab.** Tidak ada training yang dijalankan secara lokal.

## Dua file yang dipakai

1. Unggah [kuhp_colab_v4_bundle.zip](kuhp_colab_v4_bundle.zip) ke `MyDrive/kuhp_colab_v4_bundle.zip`.
2. Buka [colab_finetune_qwen3_4b_v4.ipynb](colab_finetune_qwen3_4b_v4.ipynb) lewat **File → Upload notebook** di Google Colab, lalu pilih runtime GPU (minimal T4 15 GiB atau L4/A100).

## Ringkasan konfigurasi V4

- **Model base:** `Qwen/Qwen3-4B` (revision `1cfa9a7208912126459214e8b04321603b3df60c`), mulai dari base model (bukan melanjutkan adapter V3).
- **LoRA (Opsi A):** `r=8`, `alpha=16`, `dropout=0.05`, `target_modules=["q_proj", "v_proj"]` — sama dengan V1–V3 agar perbandingan ablasi data tetap bersih.
- **Loss masking:** `final_assistant_completion_only` (`completion_only_loss=True`, `enable_thinking=False`), sehingga pada percakapan multi-turn hanya JSON jawaban target akhir yang diberi loss.
- **Dataset V4 (`chat-v9`, terikat ke `data/rag/v2/chunks.jsonl`):** **2.284 train** + **301 validation** (**2.585 record total**; 0 over-budget ≤ 3.072 token, 0 overlap pada 3 benchmark beku, 0 kebocoran pasal antar-split).
  - Multi-task: **514** baris Stage 1 router (`small_talk`, `assistant_info`, `out_of_scope`, `legal` single-turn & multi-turn rewrite) + **2.071** baris Stage 2 legal QA semi-formal (`supported`, `needs_facts`, `near_miss_hard_negative`, `out_of_scope` top-5, multi-turn).
- **Jadwal training:** 2 epoch, batch size 1, gradient accumulation 8 (**~572 optimizer step**), `max_length=3072`, checkpoint setiap 4 step ke `MyDrive/kuhp_sft_experiments/qwen3_4b_v4_multitask/attempt-NNN/`.

## Urutan sel kode yang Anda jalankan

Nomor di bawah menghitung **sel kode**, tanpa sel teks.

| Sel kode | Tindakan Anda | Hasil yang harus terlihat |
|---|---|---|
| 1 — Mount & verifikasi bundle | Jalankan, izinkan akses Google Drive | 39 file bundle terverifikasi SHA-256; ekstraksi ke `/content/LLM-AsistenKUHP-v4` |
| 2 — Cek GPU | Jalankan | CUDA aktif; ambang ≥ 12 GiB total / ≥ 10 GiB free terpenuhi |
| 3 — Pasang dependensi | Jalankan | Paket `requirements-colab.txt` terpasang; versi PyTorch CUDA bawaan tidak berubah |
| 4 — Unduh base model | Jalankan | `Qwen/Qwen3-4B` revision `1cfa9a7208912126459214e8b04321603b3df60c` tersimpan di `/content/models/Qwen3-4B` |
| 5 — Validasi V4 & preflight | Ubah `OWNER_ACCEPTS_AI_REVIEW = True`, lalu jalankan | `runtime_prompt_equivalence_verified: true`, `selected_counts: {train: 2284, valid: 301}`, `excluded_over_budget: 0`, preflight `PASS`, `loss_mask_mode: final_assistant_completion_only`, `training_started: false` |
| 6 — Smoke 2 step & full training | Setelah memeriksa hasil sel 5, ubah `RUN_TRAINING = True`, lalu jalankan | Smoke 2 step lulus, lalu full run 2 epoch (~572 step) berjalan dengan checkpoint Drive tiap 4 step |
| 7 — Cek status | Jalankan untuk melihat ringkasan | Status `completed`, `global_step`, `best_metric` (`eval_loss`), dan path `best_adapter` |
| 8 — Ekspor handoff ZIP | Jalankan setelah status `completed` | Membuat dan mengunduh `kuhp-sft-v4-colab-handoff-<run_id>.zip` (berisi `best_adapter/`, `data/sft/final/v4/`, `audit/`, `HANDOFF.json`) |

## Resume bila runtime Colab terputus

Jalankan ulang notebook dari atas dengan bundle dan folder Drive yang sama. Notebook otomatis mencari checkpoint lengkap terakhir di `MyDrive/kuhp_sft_experiments/qwen3_4b_v4_multitask/attempt-NNN/checkpoints/` dan melanjutkan tanpa menimpa run yang sudah selesai.

## Langkah setelah handoff ZIP V4 diunduh ke komputer lokal

1. Ekstrak `best_adapter/` ke `checkpoints/kuhp-sft-v4-multitask-colab-b4daf81b/` dan arsipkan `audit/` serta `data/sft/final/v4/`.
2. Uji end-to-end lokal dengan evaluator `chat-v9`:
   ```powershell
   .\.venv\Scripts\python.exe scripts/evaluate_chat_v9.py --adapter checkpoints/kuhp-sft-v4-multitask-colab-b4daf81b
   ```
3. **Evaluasi 3 benchmark beku (315 kasus: Base vs V4) & grafik Base/V1/V2/V3/V4 di Colab:**
   - Unggah [kuhp_colab_eval_v4.zip](kuhp_colab_eval_v4.zip) ke `MyDrive/kuhp_colab_eval_v4.zip`.
   - Buka [colab_evaluate_v4.ipynb](colab_evaluate_v4.ipynb) di Google Colab (**File → Upload notebook**), pilih runtime GPU (**A100** ~10–15 menit atau **L4/T4**), lalu jalankan semua sel dari atas ke bawah.
   - Output tersimpan di `MyDrive/kuhp_eval_v4/<timestamp>/` dan otomatis terunduh sebagai ZIP berisi `comparison.csv`, `comparison.png` (Base vs V1 vs V2 vs V3 vs V4), `chat_v9_base_vs_v4.png`, serta seluruh log & grafik per-benchmark.
