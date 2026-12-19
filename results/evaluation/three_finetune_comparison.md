# Perbandingan tiga fine-tune terhadap baseline

**Tanggal:** 20 Desember 2026. **Baseline:** Qwen3-4B base + RAG, dipasangkan dengan adapter pada tiap run. **Run yang dibandingkan:** v1 `52bedf0b`, v2 `776c2996`, v3 `132d6a58`.

![Grafik perbandingan tiga fine-tune terhadap baseline](three_finetunes_vs_baseline.png)

## Exact-lookup heldout yang sama (148 kasus)

Ini perbandingan paling langsung: seluruh run memakai benchmark `benchmark_v2_sft_holdout` yang sama. Baseline berpasangan mencatat 144/148 status benar.

| Metrik | Baseline | Fine-tune v1 | Fine-tune v2 | Fine-tune v3 |
| --- | ---: | ---: | ---: | ---: |
| Status benar | 144/148 (97,30%) | 146/148 (98,65%) | **148/148 (100%)** | 146/148 (98,65%) |
| Citation precision | 83,33% | 85,09% | 83,12% | **89,81%** |
| Citation recall | 94,59% | 92,57% | 86,49% | **95,27%** |
| Exact text match | 0% | 91,84%* | **92,57%** | 43,92% |
| Token F1 | 58,82% | **97,10%*** | 96,69% | 79,94% |
| Validation failure | 2 | 2 | **0** | 1 |

\* Metrik teks v1 dihitung pada 147 dari 148 jawaban; satu keluaran tidak dapat diskor.

**Pembacaan:** v2 menang pada status dan exact text match untuk lookup yang sempit. V3 memberi citation precision/recall tertinggi. V1 dan v2 lebih tinggi pada metrik kemiripan teks otomatis, tetapi itu tidak mengukur ketepatan hukum.

## Suite tambahan untuk perilaku

Benchmark tambahan tidak sama antar-run. V1 diuji pada broad v1 (137 kasus), sedangkan v2 dan v3 diuji pada behavior v2 (30 kasus). Jadi bandingkan baseline dan adapter di baris yang sama; jangan mengurutkan persentase dari suite berbeda seolah itu satu leaderboard.

| Run dan suite | Baseline | Adapter | Perubahan status | Catatan |
| --- | ---: | ---: | ---: | --- |
| V1 · broad v1 (137) | 126/137 (91,97%) | 124/137 (90,51%) | −2 kasus | `needs_facts` 4/6→2/6; `out_of_scope` 8/9→5/9. |
| V2 · behavior v2 (30) | 29/30 (96,67%) | 28/30 (93,33%) | −1 kasus | `needs_facts` tetap 9/10; `out_of_scope` 20/20→19/20; citation P/R `needs_facts` 55,56%/100%→50%/80%; 1 adapter validation failure. |
| V3 · behavior v2 (30) | 29/30 (96,67%) | **30/30 (100%)** | +1 kasus | `needs_facts` 9/10→10/10; `out_of_scope` tetap 20/20; citation P/R pada 10 kasus `needs_facts` 55,56%/100%→64,29%/90%; validation failure tetap 0. |

## Mana yang lebih baik?

**V3 adalah kandidat paling seimbang untuk dicoba lebih lanjut di aplikasi saat ini.** Pada heldout utama ia mempertahankan peningkatan status +2 kasus seperti v1, memimpin precision dan recall sitasi, dan pada suite behavior yang sama dengan v2 memperbaiki 29/30 menjadi 30/30 tanpa validation failure. Trade-off-nya: skor teks exact-lookup v3 di bawah v1/v2, dan citation recall pada 10 kasus `needs_facts` turun 100%→90%.

**Jika sasaran hanya exact lookup bunyi pasal, v2 mendapat hasil tertinggi**: 148/148 status benar, 92,57% exact text match, dan nol validation failure pada heldout. Namun citation recall v2 turun ke 86,49%, dan behavior v2 turun ke 28/30 dengan satu validation failure. Karena itu hasil exact lookup saja belum cukup untuk menyebut v2 paling baik untuk asisten secara umum.

V1 membaik sedikit pada heldout utama dan bahasa awam, tetapi turun pada broad v1 secara keseluruhan, terutama `needs_facts` dan `out_of_scope`. V1 tidak tampak sebagai pilihan keseluruhan yang lebih kuat daripada v3.

## Batas bukti

- Semua skor berasal dari evaluator otomatis. Belum ada review groundedness manual atau review ahli hukum; ini bukan pengukuran akurasi hukum.
- Heldout 148 kasus sudah dibuka dan dipakai pada eksperimen terdahulu, sehingga menjadi regresi, bukan test independen baru. Suite behavior v2 berisi 30 kasus sintetis dan belum mendapat review independen.
- Training v3 memakai RAG v3 dan system prompt hash `f1964a0b…`, sedangkan evaluasi lokal memakai RAG v2 dan runtime prompt hash `91777ef…`; handoff menyatakan kesetaraan prompt belum diverifikasi. Perbandingan v3 menunjukkan kompatibilitas dengan stack lokal yang diuji, bukan isolasi sempurna efek SFT.
- Run v3 tidak mencatat source commit training. Hasilnya tidak mengubah status kesiapan hukum produk atau menetapkan adapter sebagai default.

## Artefak

- Grafik: [PNG](three_finetunes_vs_baseline.png)
- Data sumber grafik: [CSV](three_finetunes_vs_baseline.csv)
- Laporan tiap run: [v1](finetuning_colab_52bedf0b_ab_report.md), [v2](colab_behavior_v2_776c2996_ab_report.md), [v3](colab_v3_132d6a58_ab_report.md)
