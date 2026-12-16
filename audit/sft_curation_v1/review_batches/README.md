# Worklist review manusia SFT KUHP v1

Empat worklist di folder ini mencakup seluruh 1.308 kandidat, masing-masing tepat satu kali. Workload diseimbangkan berdasarkan jumlah record dan seluruh record untuk satu nomor pasal ditempatkan pada sesi yang sama. Pembagian ini hanya administrasi review; split train/valid/test kandidat tetap tidak berubah.

## Isi

- session_01.jsonl sampai session_04.jsonl: masing-masing 327 kandidat; berisi ID kandidat, nomor baris sumber, pasal, split, pertanyaan, ID bukti, token, dan status pending.
- manifest.json: jumlah dan penugasan pasal per sesi serta ID kandidat.

## Prosedur reviewer

Untuk setiap candidate_id, buka record pada data/sft/candidate/v1 sesuai nilai split. Cocokkan:

1. Pertanyaan dengan sumber Q&A pada nomor baris yang tercatat.
2. Bunyi jawaban target dengan pertanyaan (pasal/ayat/huruf yang diminta), sumber hukum, dan evidence ID.
3. Evidence chunk mendukung seluruh target dan locatornya sesuai cakupan pertanyaan.
4. Status hukum/snapshot tidak menyesatkan, target JSON valid, dan tidak ada isi di luar sumber.

Catat keputusan pada salinan terpisah dengan status approve, revise, atau reject, identitas reviewer, tanggal, serta catatan/bukti. Jangan mengubah file kandidat atau menandai review selesai sebelum keputusan dicatat dan disetujui sesuai alur tim.

Setelah empat sesi tuntas, gabungkan hanya record yang disetujui, terapkan revisi yang tercatat, jalankan validator final, lalu promosikan record ke data/sft/final/v1/. Worklist bukan bukti bahwa review telah dilakukan dan tidak membuat dataset siap training dengan sendirinya.
