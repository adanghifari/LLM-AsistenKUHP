# Iterasi 1 — guard durasi terlalu luas

Build percobaan 2026-12-17 dikeluarkan dari penggunaan. Guard baru menghitung kutipan durasi pidana yang memang muncul persis di bunyi pasal sebagai gagal, sehingga 482 baris legal yang bersumber tepat masuk reason runtime_guard_numeric_duration. Guard diperbaiki agar frasa durasi hanya lulus bila terdapat di bukti terpilih. Kandidat v2 utama dibangun ulang setelah perubahan ini. Jangan gunakan artefak iterasi ini untuk training atau evaluasi.
