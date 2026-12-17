# Iterasi 2 — prompt dan nominal sumber

Build 2026-12-17 setelah guard durasi diperbaiki menghasilkan 1.431 baris eligible. Build ini tidak dipromosikan: prompt runtime masih lebih panjang daripada target v2 akhir, sehingga 127 baris tercatat melebihi 1.024 token, dan guard nominal masih menolak 2 kutipan yang perlu diperiksa terhadap bukti. Prompt dipadatkan dan guard nominal diubah agar hanya menolak jumlah yang tidak ditemukan pada bukti. Build v2 utama dibuat ulang sesudah perubahan tersebut.
