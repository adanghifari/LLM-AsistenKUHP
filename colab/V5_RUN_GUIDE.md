# Panduan Eksekusi Fine-Tuning V5 Final di Google Colab

Paket disiapkan 20 Desember 2026 setelah audit 10 dimensi & review 25 sampel V5 oleh pemilik. **Anda yang menjalankan seluruh sel di Google Colab.** Tidak ada training yang dijalankan secara lokal.

## Dua file yang dipakai

1. Unggah [kuhp_colab_v5_bundle.zip](kuhp_colab_v5_bundle.zip) ke **`MyDrive/kuhp_colab_v5_bundle.zip`**.
2. Buka [colab_finetune_qwen3_4b_v5.ipynb](colab_finetune_qwen3_4b_v5.ipynb) lewat **File → Upload notebook** di Google Colab, lalu pilih runtime GPU (**A100** ~65–80 menit atau **L4** ~2,5–3 jam).

## Ringkasan konfigurasi V5 Final

- **Model base:** `Qwen/Qwen3-4B` (revision `1cfa9a7208912126459214e8b04321603b3df60c`), mulai dari base model (bukan melanjutkan adapter V4).
- **LoRA (Opsi B):** `r=16`, `alpha=32`, `dropout=0.05`, `target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]`.
- **Loss masking:** `final_assistant_completion_only` (`completion_only_loss=True`, `enable_thinking=False`) — pada percakapan multi-turn, loss hanya dihitung pada JSON jawaban target akhir.
- **Dataset V5 (`chat-v10`, terikat `data/rag/v2/chunks.jsonl`):** **3.196 train** + **477 validation** (**3.673 record total**; `2.914 legal_answer` + `759 router`; 0 over-budget ≤ 3.072 token, 0 overlap 3 benchmark beku, 0 kebocoran pasal/pertanyaan lintas split, 0 boilerplate V3, 0 spasi ganda/artefak PDF, 100% menyebut pasal di awal jawaban, **95,0% semi-formal / 5,0% formal presisi**, **30,1% multi-turn**, **200 `near_miss`** (`158` jebakan perdata/non-KUHP + `42` delik KUHP asli tanpa pasal pokok, **90,4% chunk hasil mining `HybridRetriever` nyata**), **104 `router_out_of_scope`** empatik bervariasi (max pembukaan tunggal `5,3%`), serta **63 baris disambiguasi perdata/kelalaian vs pidana** dengan rasio kata jebakan `meminjam` tepat `12:12`).
- **Bebas error `rank_bm25`:** `retrieval.py` sudah memakai lazy import sehingga tidak perlu `%pip install rank-bm25` manual lagi.
- **Jadwal training:** 2 epoch, batch 1, gradient accumulation 8 (**~800 optimizer step**), `max_length=3072`, checkpoint tiap 4 step ke `MyDrive/kuhp_sft_experiments/qwen3_4b_v5_conversational/attempt-NNN/`.

## Urutan sel kode

| Sel kode | Tindakan Anda | Hasil yang harus terlihat |
|---|---|---|
| 1 — Mount & verifikasi bundle | Jalankan, izinkan akses Drive | 39 file bundle terverifikasi SHA-256; ekstraksi ke `/content/LLM-AsistenKUHP-v5` |
| 2 — Cek GPU | Jalankan | CUDA aktif; ambang ≥ 12 GiB total / ≥ 10 GiB free terpenuhi |
| 3 — Pasang dependensi | Jalankan | Paket `requirements-colab.txt` terpasang; versi PyTorch CUDA bawaan tidak berubah |
| 4 — Unduh base model | Jalankan | `Qwen/Qwen3-4B` revision `1cfa9a7208912126459214e8b04321603b3df60c` tersimpan di `/content/models/Qwen3-4B` |
| 5 — Validasi V5 & preflight | Ubah `OWNER_ACCEPTS_AI_REVIEW = True`, lalu jalankan | `runtime_prompt_equivalence_verified: true`, `selected_counts: {train: 3196, valid: 477}`, `excluded_over_budget: 0`, preflight `PASS`, `lora: {r: 16, alpha: 32, ...}`, `training_started: false` |
| 6 — Smoke 2 step & full training | Setelah memeriksa sel 5, ubah `RUN_TRAINING = True`, lalu jalankan | Smoke 2 step lulus, lalu full run 2 epoch (~800 step) berjalan dengan checkpoint Drive tiap 4 step |
| 7 — Cek status | Jalankan | Status `completed`, `global_step`, `best_metric` (`eval_loss`), dan lokasi `best_adapter` |
| 8 — Ekspor handoff ZIP | Jalankan setelah `completed` | Membuat dan mengunduh `kuhp-sft-v5-colab-handoff-<run_id>.zip` |
