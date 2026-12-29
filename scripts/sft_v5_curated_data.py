"""Curated conversational, semi-formal, multi-turn, and abstractive-router specs for SFT V5.

All legal specs use ONLY verified non-benchmark articles from data/rag/v2/chunks.jsonl:
- Train flagship articles: 458, 459, 466, 467, 477, 479, 482, 483, 486, 492, 521, 433, 391, 448, 591, 603, 609, 610, 17, 20, 36
- Validation flagship articles (strictly disjoint): 468, 493, 495
- Frozen benchmark articles (476, 478, 79, 487, 494, 273, 411, etc.) are NEVER used in Stage 2 contexts/gold.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# 1. Stage 1 Router — Small Talk & Assistant Info
# ---------------------------------------------------------------------------

ROUTER_SMALL_TALK_TRAIN: list[tuple[str, str]] = [
    ("Halo", "Halo! Ada pertanyaan seputar KUHP yang bisa saya bantu hari ini?"),
    ("Halo!", "Halo! Silakan sampaikan pertanyaan Anda terkait pasal atau ketentuan KUHP."),
    ("Hi", "Hai! Silakan tanyakan materi KUHP yang ingin Anda pahami."),
    ("Hai", "Hai! Ada pasal atau topik KUHP yang sedang Anda cari?"),
    ("Pagi", "Selamat pagi! Silakan tanyakan hal seputar KUHP yang ingin Anda ketahui."),
    ("Selamat pagi", "Selamat pagi! Ada ketentuan KUHP yang bisa saya bantu jelaskan?"),
    ("Selamat siang", "Selamat siang! Silakan ajukan pertanyaan Anda seputar KUHP."),
    ("Selamat sore", "Selamat sore! Ada materi KUHP yang bisa saya bantu cari hari ini?"),
    ("Selamat malam", "Selamat malam! Silakan sampaikan pertanyaan Anda mengenai KUHP."),
    ("Assalamualaikum", "Waalaikumsalam! Silakan tanyakan materi KUHP yang ingin Anda pelajari."),
    ("Permisi", "Silakan, ada pertanyaan seputar KUHP yang bisa saya bantu?"),
    ("Tes", "Halo, sistem aktif dan siap membantu! Silakan ajukan pertanyaan KUHP Anda."),
    ("Test", "Halo, saya siap membantu pertanyaan Anda terkait snapshot KUHP lokal."),
    ("Makasih ya", "Sama-sama! Jika ada pertanyaan lain seputar KUHP, silakan tanyakan lagi."),
    ("Terima kasih banyak", "Sama-sama, senang bisa membantu! Silakan kabari jika ada topik KUHP lain yang ingin ditanyakan."),
    ("Thanks", "Sama-sama! Silakan tanyakan lagi kapan saja jika butuh informasi KUHP."),
    ("Oke sip, makasih infonya", "Siap, sama-sama! Jangan ragu bertanya lagi kalau ada pasal KUHP lain yang ingin dicek."),
    ("Mantap, jelas banget", "Senang mendengarnya! Silakan lanjut jika masih ada pertanyaan lain seputar KUHP."),
    ("Oke paham sekarang", "Baik, senang bisa membantu. Silakan tanyakan lagi kalau ada hal lain yang ingin diperiksa."),
    ("Sampai jumpa", "Sampai jumpa! Silakan kembali kapan saja jika butuh mengecek ketentuan KUHP."),
    ("Dadah", "Sampai jumpa! Semoga informasinya bermanfaat."),
    ("Halo kak", "Halo! Ada pertanyaan seputar pasal atau aturan KUHP yang ingin dibahas?"),
    ("Min, mau tanya dong", "Halo, silakan langsung tulis pertanyaan KUHP Anda ya!"),
    ("Baik, terima kasih atas penjelasannya", "Sama-sama! Silakan tanyakan kembali jika ada ketentuan KUHP lain yang ingin dipastikan."),
]

ROUTER_SMALL_TALK_VALID: list[tuple[str, str]] = [
    ("Hei", "Hai! Ada pertanyaan seputar KUHP yang bisa saya bantu?"),
    ("Selamat pagi min", "Selamat pagi! Silakan tulis pertanyaan Anda tentang materi KUHP."),
    ("Makasih banyak ya bantuannya", "Sama-sama! Silakan tanyakan lagi kalau ada pasal KUHP lain yang perlu dicek."),
    ("Sip, udah ngerti", "Baik, senang bisa membantu! Silakan lanjut jika ada topik KUHP lainnya."),
    ("Oke makasih", "Sama-sama! Kapan saja butuh informasi KUHP, silakan tanya lagi."),
]

ROUTER_ASSISTANT_INFO_TRAIN: list[tuple[str, str]] = [
    (
        "Halo, kamu bisa bantu apa saja?",
        "Halo! Saya Asisten Hukum KUHP Lokal. Saya dapat membantu mencari dan menjelaskan pasal, unsur, serta ancaman pidana yang tercakup dalam snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya bersifat informatif, tidak menetapkan kesalahan seseorang, dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Halo, kamu ini siapa?",
        "Halo! Saya Asisten Hukum KUHP Lokal. Tugas saya membantu Anda memahami materi dan pasal dalam snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya tidak menetapkan putusan atau kesalahan seseorang dan bukan pengganti ahli hukum.",
    ),
    (
        "Kamu siapa?",
        "Saya Asisten Hukum KUHP Lokal yang membantu memberi informasi dan menjelaskan ketentuan pada snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya tidak menetapkan kesalahan seseorang dan bukan pengganti konsultasi ahli hukum.",
    ),
    (
        "Kamu bisa bantu apa?",
        "Saya dapat membantu mencari pasal, merangkum unsur tindak pidana, menjelaskan perbedaan antar pasal, dan menunjukkan bukti sumber dari snapshot KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02). Cakupan saya terbatas pada snapshot tersebut dan bukan pengganti nasihat hukum profesional.",
    ),
    (
        "Apa fungsi asisten ini?",
        "Fungsi saya adalah memberi informasi serta membantu memahami ketentuan dalam snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya tidak mencakup seluruh hukum pidana Indonesia, tidak menetapkan kesalahan seseorang, dan bukan pengganti ahli hukum.",
    ),
    (
        "Apakah kamu mencakup semua hukum di Indonesia?",
        "Tidak, cakupan saya terbatas pada materi yang tersedia dalam snapshot RAG KUHP lokal (tanggal snapshot 2026-12-15, berlaku mulai 2026-01-02) dan tidak mencakup seluruh hukum pidana Indonesia maupun peraturan di luar snapshot tersebut.",
    ),
    (
        "Snapshot KUHP yang kamu pakai tanggal berapa?",
        "Materi yang saya gunakan berasal dari snapshot RAG KUHP lokal bertanggal 2026-12-15 dengan tanggal mulai berlaku 2026-01-02.",
    ),
    (
        "Apakah kamu bisa menggantikan pengacara atau menetapkan seseorang bersalah?",
        "Tidak. Saya hanya bersifat informatif untuk membantu memahami teks snapshot KUHP lokal; saya tidak dapat menetapkan kesalahan atau putusan seseorang dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Hai, perkenalkan dirimu dong",
        "Hai! Saya Asisten Hukum KUHP Lokal. Saya membantu menjelaskan pasal dan ketentuan pada snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15), bersifat informatif, dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Apa batas kemampuan kamu?",
        "Saya hanya menjawab berdasarkan snapshot RAG KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02). Saya tidak mencakup seluruh hukum pidana Indonesia, tidak menetapkan kesalahan seseorang, dan tidak menggantikan nasihat ahli hukum.",
    ),
    (
        "Kamu AI hukum apa ya?",
        "Saya Asisten Hukum KUHP Lokal yang dirancang untuk membantu mencari dan memahami materi pada snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Jawaban saya bersifat informatif dan bukan nasihat hukum resmi.",
    ),
    (
        "Bisa bantu cek pasal KUHP baru nggak?",
        "Bisa! Saya membantu mencari dan menjelaskan pasal-pasal yang ada dalam snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Silakan langsung sebutkan nomor pasal atau topik yang ingin dicek.",
    ),
]

ROUTER_ASSISTANT_INFO_VALID: list[tuple[str, str]] = [
    (
        "Halo, asisten ini gunanya untuk apa ya?",
        "Halo! Saya Asisten Hukum KUHP Lokal yang membantu mencari dan menjelaskan materi pada snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya bersifat informatif, tidak menetapkan kesalahan seseorang, dan bukan pengganti ahli hukum.",
    ),
    (
        "Kamu tahu semua undang-undang di Indonesia?",
        "Tidak, saya hanya mencakup materi yang ada di snapshot RAG KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02) dan tidak mencakup seluruh hukum pidana Indonesia atau undang-undang lain di luar snapshot.",
    ),
    (
        "Boleh tahu cakupan dan batasan kamu?",
        "Cakupan saya adalah informasi pada snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya tidak menetapkan kesalahan atau putusan seseorang dan bukan pengganti nasihat ahli hukum.",
    ),
]

# ---------------------------------------------------------------------------
# 2. Stage 1 Router — Natural Out-of-Scope (with conversational summaries!)
# ---------------------------------------------------------------------------

ROUTER_OOS_TRAIN: list[tuple[str, str]] = [
    (
        "Tolong berikan resep nasi goreng spesial yang enak.",
        "Untuk resep nasi goreng spesial, topik kuliner berada di luar fokus saya yang khusus membantu informasi dalam snapshot KUHP lokal. Kalau ada pertanyaan seputar pasal KUHP, silakan tanyakan ya!",
    ),
    (
        "Bagaimana cara membuat rendang daging yang empuk?",
        "Soal cara memasak rendang daging, cakupan saya hanya melayani materi dalam snapshot KUHP lokal sehingga belum bisa membantu resep masakan.",
    ),
    (
        "Rekomendasi tempat wisata murah di Yogyakarta dong.",
        "Terkait rekomendasi wisata murah di Yogyakarta, topik perjalanan berada di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
    ),
    (
        "Buatkan kode Python untuk mengurutkan array dengan cepat.",
        "Untuk penulisan kode Python, topik pemrograman berada di luar fokus saya yang khusus membantu informasi ketentuan KUHP lokal.",
    ),
    (
        "Siapa pemenang Piala Dunia terakhir?",
        "Mengenai hasil turnamen Piala Dunia, topik olahraga berada di luar cakupan saya yang berfokus pada materi dalam snapshot KUHP lokal.",
    ),
    (
        "Gimana cara mengajukan gugatan cerai di Pengadilan Agama?",
        "Untuk prosedur gugatan cerai di Pengadilan Agama, aturannya masuk ranah hukum perdata/keluarga yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana syarat pembagian warisan menurut hukum perdata?",
        "Soal syarat pembagian warisan, ketentuannya merupakan materi hukum perdata/waris yang tidak tercakup dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau mau perpanjang SIM C syarat dan biayanya apa saja?",
        "Terkait syarat dan biaya perpanjangan SIM C, hal tersebut diatur dalam aturan lalu lintas dan administrasi kepolisian, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana prosedur penahanan tersangka dan praperadilan menurut KUHAP?",
        "Mengenai prosedur penahanan dan praperadilan, tata caranya diatur dalam hukum acara pidana (KUHAP) di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Berapa tarif PPh 21 karyawan terbaru tahun ini?",
        "Untuk perhitungan dan tarif PPh 21 karyawan, ketentuannya masuk hukum perpajakan yang tidak tercakup dalam snapshot KUHP lokal ini.",
    ),
    (
        "Apa saja hak pesangon karyawan yang di-PHK menurut UU Cipta Kerja?",
        "Terkait hak pesangon akibat PHK, ketentuannya masuk hukum ketenagakerjaan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Gimana cara merawat kucing anggora biar bulunya tidak rontok?",
        "Soal perawatan bulu kucing anggora, topik hewan peliharaan berada di luar cakupan saya yang berfokus pada informasi KUHP lokal.",
    ),
    (
        "Tolong buatkan puisi romantis tentang senja.",
        "Untuk pembuatan puisi tentang senja, saya khusus membantu informasi terkait ketentuan KUHP lokal sehingga belum bisa menulis karya sastra.",
    ),
    (
        "Apa obat paling ampuh untuk sakit kepala sebelah?",
        "Semoga sakit kepala Anda segera mereda. Namun saya bukan asisten medis dan hanya membantu informasi KUHP lokal, jadi sebaiknya konsultasikan ke dokter atau tenaga kesehatan ya.",
    ),
    (
        "Bagaimana cara menghitung bunga KPR bank?",
        "Soal perhitungan bunga KPR bank, materi keuangan dan perbankan berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau saya membuang sampah rumah tangga ke sungai, apakah ada di KUHP?",
        "Terkait pembuangan sampah rumah tangga ke sungai, larangan khususnya umumnya diatur dalam peraturan lingkungan hidup atau peraturan daerah, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana prosedur bikin paspor baru secara online?",
        "Untuk pembuatan paspor baru secara daring, prosedurnya termasuk layanan keimigrasian di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Gimana cara lapor SPT tahunan lewat DJP Online?",
        "Mengenai pelaporan SPT tahunan lewat DJP Online, hal itu merupakan urusan perpajakan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Apa bedanya saham blue chip dan obligasi?",
        "Perbedaan saham blue chip dan obligasi merupakan topik investasi dan pasar modal di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
    ),
    (
        "Bagaimana syarat mendirikan PT perorangan di OSS?",
        "Syarat pendirian PT perorangan di OSS termasuk hukum bisnis dan administrasi berusaha di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Tolong terjemahkan paragraf bahasa Inggris ini ke bahasa Jepang.",
        "Layanan penerjemahan bahasa asing berada di luar cakupan saya yang khusus berfokus pada informasi KUHP lokal.",
    ),
    (
        "Berapa besaran denda tilang tidak pakai helm menurut UU Lalu Lintas?",
        "Kalau soal denda tilang tidak memakai helm, sanksinya diatur dalam undang-undang lalu lintas dan angkutan jalan, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mengurus balik nama sertifikat tanah di BPN?",
        "Pengurusan balik nama sertifikat tanah di BPN termasuk hukum agraria/pertanahan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Saya menemukan nasi goreng yang dibuang di tempat sampah lalu saya makan, apakah saya akan masuk penjara?",
        "Menarik pertanyaannya—memakan makanan yang memang sudah dibuang pemiliknya tidak memiliki ketentuan khusus dalam snapshot KUHP lokal ini, sehingga tidak ada dasar di snapshot tersebut untuk menyebutnya pelanggaran.",
    ),
    (
        "Kalau kucing tetangga masuk rumah saya dan makan ikan saya, apakah kucingnya bisa dituntut?",
        "Ikan di rumah dimakan kucing tetangga memang menjengkelkan, namun ketentuan dalam snapshot KUHP lokal mengatur subjek hukum manusia dan korporasi, bukan hewan, sehingga skenario menuntut hewan berada di luar cakupan informasi saya.",
    ),
    (
        "Apakah ada aturan di KUHP tentang cara memilih presiden lewat pemilu?",
        "Tata cara pemilihan presiden dan penyelenggaraan pemilu diatur dalam undang-undang pemilu tersendiri, bukan dalam cakupan materi snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana syarat mengajukan hak asuh anak setelah perceraian?",
        "Pengajuan hak asuh anak setelah perceraian merupakan materi hukum perdata/perkawinan yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Berapa lama masa berlaku paspor Indonesia sekarang?",
        "Ketentuan masa berlaku paspor Indonesia diatur dalam peraturan keimigrasian, di luar cakupan snapshot KUHP lokal ini.",
    ),
]

ROUTER_OOS_VALID: list[tuple[str, str]] = [
    (
        "Tolong kasih tips belajar bahasa Inggris cepat untuk pemula.",
        "Untuk tips belajar bahasa Inggris pemula, topik pembelajaran bahasa berada di luar cakupan saya yang khusus membantu informasi dalam snapshot KUHP lokal.",
    ),
    (
        "Bagaimana cara mengurus akta kelahiran yang hilang di Dukcapil?",
        "Pengurusan ulang akta kelahiran yang hilang merupakan layanan administrasi Dukcapil di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Berapa denda telat bayar pajak motor tahunan?",
        "Soal denda keterlambatan pajak motor tahunan, ketentuannya diatur dalam peraturan perpajakan daerah, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana tata cara penggeledahan dan penyitaan menurut KUHAP?",
        "Terkait prosedur penggeledahan dan penyitaan, tata caranya diatur dalam hukum acara pidana (KUHAP) di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau saya makan sisa makanan yang sudah dibuang orang di pinggir jalan, apakah melanggar KUHP?",
        "Soal memakan sisa makanan yang sudah dibuang orang lain, skenario tersebut tidak diatur secara khusus dalam snapshot KUHP lokal ini sehingga belum ada dasar yang relevan untuk menyebutnya pelanggaran.",
    ),
]

# ---------------------------------------------------------------------------
# 3. Stage 1 Router — Everyday-Story Semantic Abstraction (Single-Turn Legal)
# ---------------------------------------------------------------------------
# Focus heavily on stripping noisy everyday nouns/locations and rewriting to KUHP concepts!

ROUTER_LEGAL_SINGLE_TRAIN: list[tuple[str, str]] = [
    # Pencurian biasa (abstract away "handphone", "meja kafe", "helm", "dompet", "sepeda", etc.)
    ("Kalau seseorang mencuri handphone di meja kafe, kena pasal apa dan ancaman hukumannya berapa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Kalau ada orang mencuri handphone, kena pasal apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Oke, kalau misalnya ada orang yang mencuri handphone gimana?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Seseorang diam-diam mengambil dompet pengunjung di warung kopi, itu masuk aturan apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Helm saya diambil orang tidak dikenal di parkiran kampus, aturannya bagaimana di KUHP?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Ada orang mengambil laptop milik teman sekamar tanpa izin untuk dijual, masuk tindak pidana apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Sepeda yang diparkir di teras rumah dicuri siang hari tanpa merusak apa pun, kena pasal apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Orang mengambil barang dagangan di toko tanpa membayar, apa ancaman pidananya?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Kalau seseorang mengambil uang di tas orang lain secara diam-diam kena apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Apa aturan KUHP tentang pencurian biasa dan maksimal hukumannya?", "pencurian mengambil barang milik orang lain melawan hukum pidana penjara"),
    # Pencurian pemberatan (benda suci, tempat ibadah, malam hari, merusak, bersama-sama, ternak, bencana)
    ("Kalau ada orang maling sajadah atau barang suci di masjid, kena pasal apa?", "pencurian dengan pemberatan benda suci keagamaan kepercayaan tempat ibadah"),
    ("Mencuri perlengkapan ibadah di gereja atau masjid ancamannya berapa tahun?", "pencurian dengan pemberatan benda suci keagamaan kepercayaan"),
    ("Kalau orang mencuri sapi atau ternak milik petani di kandang, hukumannya lebih berat ya?", "pencurian dengan pemberatan ternak sumber nafkah mata pencaharian"),
    ("Pencuri masuk rumah orang malam-malam lewat jendela yang dicongkel, kena aturan apa?", "pencurian dengan pemberatan malam hari rumah pekarangan tertutup merusak membongkar"),
    ("Tiga orang kerja sama membobol toko pakai linggis dan kunci palsu, berapa ancaman pidananya?", "pencurian dengan pemberatan dilakukan bersama-sama merusak membongkar kunci palsu"),
    ("Ada yang menjarah barang warga saat terjadi banjir bandang dan gempa bumi, masuk pasal apa?", "pencurian dengan pemberatan saat bencana kebakaran banjir gempa bumi"),
    ("Kapan pencurian dikenai pemberatan pidana di KUHP dan berapa tahun maksimalnya?", "pencurian dengan pemberatan ancaman pidana penjara"),
    ("Kalau pencurian dilakukan malam hari di dalam rumah sekaligus merusak pintu bersama teman, ancamannya jadi berapa?", "pencurian dengan pemberatan malam hari rumah merusak bersama-sama pidana penjara"),
    # Pencurian ringan
    ("Kalau orang mencuri sandal atau buah yang harganya di bawah 500 ribu di luar rumah gimana?", "pencurian ringan nilai harga barang tidak lebih dari lima ratus ribu rupiah"),
    ("Pencurian dengan nilai barang kecil diatur di pasal mana dan dendanya apa?", "pencurian ringan nilai barang kecil denda kategori"),
    # Pencurian dengan kekerasan
    ("Seseorang dibegal di jalan malam hari sambil ditodong pisau supaya menyerahkan motornya, kena pasal apa?", "pencurian dengan kekerasan ancaman kekerasan terhadap orang"),
    ("Kalau jambret mendorong korban sampai jatuh dan terluka berat saat merampas tas, hukumannya berapa?", "pencurian dengan kekerasan mengakibatkan luka berat pidana penjara"),
    ("Perampokan bersenjata yang sampai membuat pemilik rumah meninggal dunia ancamannya apa?", "pencurian dengan kekerasan mengakibatkan matinya orang pidana penjara"),
    # Penggelapan (abstract away "teman pinjam motor", "titip laptop", "uang kas", "rental mobil")
    ("Teman saya meminjam motor saya lalu menjualnya tanpa izin. Dia kena pasal apa dan berapa tahun penjara?", "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana"),
    ("Saya menitipkan laptop ke kenalan, tapi malah digadaikan tanpa sepengetahuan saya. Itu termasuk apa di KUHP?", "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana"),
    ("Seseorang menyewa mobil rental lalu kabur dan menjual mobil itu, masuk delik apa?", "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana"),
    ("Bendahara arisan membawa kabur uang setoran anggota yang dititipkan kepadanya, kena aturan apa?", "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana"),
    ("Apa bedanya pencurian dan penggelapan menurut KUHP?", "perbedaan pencurian penggelapan penguasaan barang niat memiliki melawan hukum"),
    ("Kalau karyawan menggelapkan uang perusahaan tempat dia bekerja, apakah hukumannya lebih berat?", "penggelapan pemberatan hubungan kerja mata pencaharian upah"),
    # Penipuan (abstract away "investasi bodong", "jual beli online palsu", "mengaku polisi/pejabat")
    ("Seseorang mengaku sebagai pejabat dan memakai rangkaian kebohongan agar korban mentransfer uang, kena pasal apa?", "penipuan nama palsu kedudukan palsu tipu muslihat rangkaian kata bohong menguntungkan"),
    ("Penjual online menipu pembeli dengan tipu muslihat sehingga pembeli mentransfer uang lalu barang tidak dikirim, masuk pasal apa?", "penipuan tipu muslihat rangkaian kata bohong menyerahkan barang"),
    ("Kalau orang memakai nama palsu untuk membujuk seseorang menandatangani surat utang, apa ancaman pidananya?", "penipuan nama palsu memberi utang membuat pengakuan utang"),
    ("Apa isi aturan penipuan umum di KUHP beserta ancaman penjara dan dendanya?", "penipuan menguntungkan diri sendiri melawan hukum nama palsu tipu muslihat ancaman pidana"),
    # Pemerasan & Pengancaman
    ("Orang memaksa saya menyerahkan uang sambil mengancam akan memukul, itu kena pasal apa?", "pemerasan kekerasan ancaman kekerasan memaksa memberikan barang"),
    ("Ada yang mengancam akan menyebarkan foto aib dan rahasia pribadi saya kalau tidak diberi uang, masuk pasal apa?", "pengancaman pencemaran tertulis membuka rahasia memaksa memberikan barang"),
    # Penganiayaan
    ("Seseorang memukul wajah orang lain karena emosi sampai memar, kena pasal apa?", "penganiayaan ancaman pidana penjara denda"),
    ("Kalau memukul orang sampai mengalami luka berat permanen, ancaman pidananya berapa tahun?", "penganiayaan mengakibatkan luka berat pidana penjara"),
    ("Penganiayaan yang dilakukan dengan rencana terlebih dahulu diatur bagaimana di KUHP?", "penganiayaan dengan rencana terlebih dahulu ancaman pidana"),
    ("Kalau seseorang sengaja melukai orang lain hingga menimbulkan luka berat yang memang diniatkan, kena apa?", "penganiayaan berat melukai berat orang lain mengakibatkan mati"),
    # Pembunuhan
    ("Apa aturan KUHP tentang pembunuhan biasa dan berapa tahun maksimal penjaranya?", "pembunuhan merampas nyawa orang lain pidana penjara"),
    ("Kalau seseorang sudah merencanakan pembunuhan sebelumnya dengan meracuni korban, ancaman pidananya apa?", "pembunuhan berencana rencana terlebih dahulu pidana mati penjara seumur hidup"),
    ("Apa perbedaan pembunuhan biasa dan pembunuhan berencana di KUHP?", "pembunuhan merampas nyawa pembunuhan berencana rencana terlebih dahulu"),
    # Perusakan barang
    ("Ada orang sengaja memecahkan kaca mobil tetangga sampai hancur, kena pasal apa?", "perusakan merusak menghancurkan barang milik orang lain tidak dapat dipakai"),
    ("Kalau merusak barang orang lain tapi kerugiannya kecil di bawah 500 ribu gimana aturannya?", "perusakan barang ringan kerugian tidak lebih dari lima ratus ribu rupiah"),
    # Penghinaan / Pencemaran
    ("Orang menuduh saya mencuri di depan umum padahal tidak benar supaya nama saya jelek, kena pasal apa?", "pencemaran menyerang kehormatan nama baik menuduhkan suatu hal supaya diketahui umum"),
    ("Kalau seseorang menyebarkan tuduhan palsu lewat tulisan atau poster agar diketahui orang banyak, bagaimana aturannya?", "pencemaran tertulis tulisan gambar disiarkan dipertunjukkan"),
    # Pemalsuan surat
    ("Seseorang membuat ijazah palsu atau memalsukan tanda tangan surat perjanjian, kena pasal apa?", "pemalsuan surat membuat secara tidak benar memalsu surat menimbulkan hak"),
    # Penadahan
    ("Orang sengaja membeli HP curian dengan harga super murah padahal tahu itu barang hasil kejahatan, kena pasal apa?", "penadahan membeli menyewa menukar menerima gadai barang hasil tindak pidana"),
    # Korupsi & Narkotika (non-benchmark articles 603, 609, 610)
    ("Bagaimana rumusan tindak pidana korupsi merugikan keuangan negara dalam KUHP baru?", "tindak pidana korupsi memperkaya diri sendiri merugikan keuangan negara perekonomian negara"),
    ("Apa ancaman pidana bagi orang yang memiliki atau menyimpan narkotika golongan I tanpa hak di KUHP?", "narkotika golongan I memiliki menyimpan menguasai tanpa hak melawan hukum"),
    ("Bagaimana aturan KUHP bagi pengedar atau penjual narkotika golongan I?", "narkotika golongan I menawarkan menjual membeli perantara jual beli"),
    # Kategori Denda (abstracts to Pasal 79 at runtime without leaking Pasal 79 into Stage 2!)
    ("Denda kategori V di KUHP itu maksimal berapa rupiah?", "kategori pidana denda paling banyak kategori V rupiah"),
    ("Denda kategori II dan kategori IV di KUHP nilainya berapa ya?", "kategori pidana denda paling banyak kategori II kategori IV rupiah"),
    ("Berapa besaran nilai uang untuk tiap kategori denda di KUHP baru?", "pidana denda ditetapkan berdasarkan kategori I kategori II kategori III kategori IV kategori V"),
    # Percobaan & Penyertaan (non-benchmark 17, 20)
    ("Kalau seseorang baru mencoba melakukan kejahatan tapi belum berhasil, apakah tetap dipidana?", "percobaan melakukan tindak pidana permulaan pelaksanaan tidak selesai"),
    ("Bagaimana aturan orang yang menyuruh melakukan atau turut serta membantu tindak pidana?", "penyertaan melakukan menyuruh melakukan turut serta menganjurkan membantu tindak pidana"),
    # Explicit multi-article comparisons
    ("Apa perbedaan Pasal 477 dan Pasal 479 KUHP?", "perbedaan Pasal 477 dan Pasal 479 KUHP pencurian pemberatan kekerasan"),
    ("Bandingkan Pasal 458 dan Pasal 459 KUHP dong.", "perbedaan Pasal 458 dan Pasal 459 KUHP pembunuhan biasa berencana"),
    ("Apa bedanya Pasal 466 dan Pasal 467 KUHP?", "perbedaan Pasal 466 dan Pasal 467 KUHP penganiayaan biasa berencana"),
    ("Mana bedanya Pasal 486 dan Pasal 492 KUHP?", "perbedaan Pasal 486 dan Pasal 492 KUHP penggelapan penipuan"),
    ("Jelaskan isi Pasal 492 KUHP beserta ancaman hukumannya.", "Pasal 492 KUHP penipuan unsur ancaman pidana"),
    ("Apa bunyi Pasal 477 ayat (1) KUHP?", "Pasal 477 ayat (1) KUHP pencurian pemberatan"),
]

ROUTER_LEGAL_SINGLE_VALID: list[tuple[str, str]] = [
    ("Ada yang mencuri dompet pengunjung di restoran tanpa merusak apa pun, kena pasal apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Seseorang mencuri kotak amal atau benda suci di dalam rumah ibadah, masuk kategori apa?", "pencurian dengan pemberatan benda suci keagamaan kepercayaan tempat ibadah"),
    ("Kenalan saya pinjam kamera saya buat acara tapi malah dijual ke orang lain, itu kena aturan apa?", "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana"),
    ("Orang membohongi calon pembeli dengan bukti transfer palsu supaya barang dikirim, kena pasal apa?", "penipuan tipu muslihat rangkaian kata bohong menyerahkan barang"),
    ("Kalau seseorang melukai orang lain sampai cacat permanen atau luka berat, ancamannya berapa?", "penganiayaan berat melukai berat orang lain ancaman pidana penjara"),
    ("Denda kategori III di KUHP maksimal berapa rupiah sih?", "kategori pidana denda paling banyak kategori III rupiah"),
    ("Bagaimana aturan KUHP tentang penipuan dalam jual beli oleh penjual?", "penipuan jual beli penjual menipu pembeli penyerahan barang"),
    ("Apa aturan mengenai pengakuan utang palsu atau perbuatan merugikan pemberi utang di KUHP?", "penipuan kerugian ekonomi pemberi utang pengakuan palsu"),
]

# ---------------------------------------------------------------------------
# 4. Stage 1 Router — Multi-Turn Follow-ups (Confirmation, Contrast, Correction, Denda, OOS)
# ---------------------------------------------------------------------------

def _hist_ans(status: str, summary: str, articles: list[str] | None = None, reason: str = "") -> dict[str, Any]:
    return {
        "status": status,
        "summary": summary,
        "reason": reason,
        "missing_facts": [],
        "sources": [{"article": a} for a in (articles or [])],
    }


ROUTER_LEGAL_MULTITURN_TRAIN: list[dict[str, Any]] = [
    # Confirmation follow-ups
    {
        "history": [
            ("Kalau ada orang mencuri handphone, kena pasal apa?", _hist_ans("supported", "Menurut Pasal 476 KUHP, pencurian biasa diancam penjara paling lama 5 tahun atau denda kategori V.", ["476"])),
        ],
        "question": "Berarti orang tersebut pasti dipenjara maksimal 5 tahun ya?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pencurian mengambil barang milik orang lain melawan hukum pidana penjara",
    },
    {
        "history": [
            ("Teman saya meminjam motor saya lalu menjualnya tanpa izin, kena pasal apa?", _hist_ans("supported", "Menurut Pasal 486 KUHP, penggelapan diancam penjara paling lama 4 tahun atau denda kategori IV.", ["486"])),
        ],
        "question": "Jadi maksimal penjaranya 4 tahun ya?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penggelapan memiliki barang milik orang lain dalam kekuasaan ancaman pidana penjara",
    },
    {
        "history": [
            ("Apa isi Pasal 492 KUHP tentang penipuan?", _hist_ans("supported", "Menurut Pasal 492 KUHP, penipuan diancam penjara paling lama 4 tahun atau denda kategori V.", ["492"])),
        ],
        "question": "Berarti kalau bohong biasa saja tanpa menipu barang sudah pasti kena 4 tahun?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penipuan daya upaya tipu muslihat menyerahkan barang penjelasan",
    },
    # Contrast & aggravation shifts (sajadah di masjid, nilai kecil, kekerasan, malam hari, direncanakan)
    {
        "history": [
            ("Kalau ada orang mencuri handphone gimana?", _hist_ans("supported", "Menurut Pasal 476 KUHP, pencurian biasa diancam penjara paling lama 5 tahun atau denda kategori V.", ["476"])),
        ],
        "question": "Berarti kalau maling sajadah di masjid apakah sama maksimal 5 tahun?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pencurian dengan pemberatan benda suci keagamaan kepercayaan tempat ibadah",
    },
    {
        "history": [
            ("Apa beda pencurian dan penggelapan menurut KUHP?", _hist_ans("supported", "Menurut Penjelasan Pasal 486 KUHP, perbedaannya ada pada penguasaan barang dan saat timbulnya niat memiliki.", ["486"])),
        ],
        "question": "Kalau pencuriannya nilainya kecil bagaimana aturannya?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pencurian ringan nilai harga barang kecil denda",
    },
    {
        "history": [
            ("Apa beda pencurian dan penggelapan menurut KUHP?", _hist_ans("supported", "Menurut Penjelasan Pasal 486 KUHP, pencurian mengambil barang yang belum dikuasai sedangkan penggelapan menguasai barang sah lalu dimiliki melawan hukum.", ["486"])),
        ],
        "question": "Kalau pencuriannya pakai kekerasan atau todong pisau gimana?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pencurian dengan kekerasan ancaman kekerasan terhadap orang",
    },
    {
        "history": [
            ("Kalau ada orang mencuri barang di rumah gimana?", _hist_ans("supported", "Menurut Pasal 476 KUHP, pencurian biasa diancam maksimal 5 tahun penjara.", ["476"])),
        ],
        "question": "Kalau dilakukan malam hari dengan merusak pintu rumah apakah hukumannya lebih berat?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pencurian dengan pemberatan malam hari rumah pekarangan tertutup merusak membongkar",
    },
    {
        "history": [
            ("Apa isi Pasal 458 KUHP tentang pembunuhan?", _hist_ans("supported", "Menurut Pasal 458 ayat (1) KUHP, merampas nyawa orang lain diancam penjara paling lama 15 tahun.", ["458"])),
        ],
        "question": "Kalau sudah direncanakan sebelumnya ancamannya jadi berapa?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pembunuhan berencana rencana terlebih dahulu ancaman pidana mati seumur hidup",
    },
    {
        "history": [
            ("Apa ancaman penganiayaan biasa di Pasal 466 ayat (1)?", _hist_ans("supported", "Menurut Pasal 466 ayat (1) KUHP, penganiayaan diancam penjara paling lama 2 tahun 6 bulan atau denda kategori III.", ["466"])),
        ],
        "question": "Kalau sudah direncanakan terlebih dahulu apakah ancamannya naik?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penganiayaan dengan rencana terlebih dahulu ancaman pidana penjara",
    },
    {
        "history": [
            ("Apa ancaman penganiayaan biasa di Pasal 466 ayat (1)?", _hist_ans("supported", "Menurut Pasal 466 ayat (1) KUHP, penganiayaan diancam penjara paling lama 2 tahun 6 bulan.", ["466"])),
        ],
        "question": "Kalau sampai mengakibatkan korban meninggal dunia bagaimana?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penganiayaan mengakibatkan mati ancaman pidana penjara",
    },
    # Denda category follow-ups
    {
        "history": [
            ("Kalau ada orang mencuri handphone, kena pasal apa?", _hist_ans("supported", "Menurut Pasal 476 KUHP, pencurian diancam penjara paling lama 5 tahun atau denda kategori V.", ["476"])),
        ],
        "question": "Denda kategori V itu maksimal berapa rupiah ya?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "kategori pidana denda paling banyak kategori V rupiah",
    },
    {
        "history": [
            ("Apa ancaman pidana penggelapan di Pasal 486?", _hist_ans("supported", "Menurut Pasal 486 KUHP, penggelapan diancam penjara paling lama 4 tahun atau denda kategori IV.", ["486"])),
        ],
        "question": "Kalau denda kategori IV itu nilainya berapa?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "kategori pidana denda paling banyak kategori IV rupiah",
    },
    # User correction follow-ups
    {
        "history": [
            ("Berarti kalau maling sajadah di masjid apakah sama maksimal 5 tahun?", _hist_ans("supported", "Menurut Pasal 476 KUHP, pencurian biasa diancam penjara paling lama 5 tahun.", ["476"])),
        ],
        "question": "Bukan masuk ke Pasal 477 kah?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "Pasal 477 pencurian pemberatan benda suci keagamaan",
    },
    {
        "history": [
            ("Kalau ada orang bawa kabur motor saya kena pasal pencurian ya?", _hist_ans("supported", "Menurut Pasal 476 KUHP, pencurian adalah mengambil barang milik orang lain secara melawan hukum.", ["476"])),
        ],
        "question": "Maksud saya motornya dia pinjam dulu atas izin saya lalu dijual, bukan diambil diam-diam.",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana",
    },
    {
        "history": [
            ("Orang memaksa saya kasih uang, kena pasal penipuan ya?", _hist_ans("supported", "Menurut Pasal 492 KUHP, penipuan dilakukan dengan tipu muslihat atau kata bohong.", ["492"])),
        ],
        "question": "Bukan dibohongi, tapi dia mengancam mau menyebarkan rahasia pribadi saya kalau tidak bayar.",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "pengancaman pencemaran tertulis membuka rahasia memaksa memberikan barang",
    },
    # Follow-up OOS confirmations (natural summary!)
    {
        "history": [
            ("Kalau seseorang buang sampah di sungai gimana?", _hist_ans("out_of_scope", "Aturan khusus membuang sampah ke sungai tidak terdapat dalam snapshot KUHP lokal ini.")),
        ],
        "question": "Membuang sampah tidak ada di KUHP?",
        "intent": "out_of_scope",
        "summary": "Benar, larangan dan sanksi khusus membuang sampah ke sungai tidak diatur dalam snapshot KUHP lokal ini; biasanya ketentuan tersebut diatur dalam peraturan lingkungan hidup atau peraturan daerah setempat.",
        "retrieval_query": "",
    },
    {
        "history": [
            ("Apa isi Pasal 486 KUHP tentang penggelapan?", _hist_ans("supported", "Menurut Pasal 486 KUHP, penggelapan diancam penjara paling lama 4 tahun atau denda kategori IV.", ["486"])),
        ],
        "question": "Kalau begitu bagaimana cara lapor ke polisi dan syarat penahanan di KUHAP?",
        "intent": "out_of_scope",
        "summary": "Prosedur pelaporan ke polisi dan syarat penahanan diatur dalam hukum acara pidana (KUHAP), yang berada di luar cakupan snapshot KUHP lokal ini.",
        "retrieval_query": "",
    },
    {
        "history": [
            ("Apa isi Pasal 492 KUHP tentang penipuan?", _hist_ans("supported", "Menurut Pasal 492 KUHP, penipuan diancam penjara paling lama 4 tahun atau denda kategori V.", ["492"])),
        ],
        "question": "Kalau saya mau gugat ganti rugi perdata ke pengadilan negeri caranya gimana?",
        "intent": "out_of_scope",
        "summary": "Tata cara gugatan ganti rugi perdata berada di ranah hukum acara perdata, yang tidak tercakup dalam snapshot KUHP lokal ini.",
        "retrieval_query": "",
    },
    # Needs-facts resolution follow-up
    {
        "history": [
            ("Kenalan saya meminjam motor saya dan kabarnya sudah dijual tanpa izin. Apakah pasti kena Pasal 486?", _hist_ans("needs_facts", "Menurut Pasal 486 KUHP, perbuatan tersebut berpotensi masuk penggelapan, namun perlu kepastian fakta.", ["486"])),
        ],
        "question": "Iya benar, motor saya pinjamkan 2 hari tanpa izin jual dan ada bukti kuitansi penjualannya ke orang lain.",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana penjualan tanpa izin",
    },
]

ROUTER_LEGAL_MULTITURN_VALID: list[dict[str, Any]] = [
    {
        "history": [
            ("Apa isi Pasal 468 ayat (1) KUHP tentang penganiayaan berat?", _hist_ans("supported", "Menurut Pasal 468 ayat (1) KUHP, penganiayaan berat diancam penjara paling lama 8 tahun.", ["468"])),
        ],
        "question": "Berarti maksimalnya 8 tahun ya kalau korbannya selamat?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penganiayaan berat melukai berat orang lain ancaman pidana penjara",
    },
    {
        "history": [
            ("Apa isi Pasal 468 ayat (1) KUHP tentang penganiayaan berat?", _hist_ans("supported", "Menurut Pasal 468 ayat (1) KUHP, penganiayaan berat diancam penjara paling lama 8 tahun.", ["468"])),
        ],
        "question": "Kalau korban akhirnya meninggal karena penganiayaan berat itu, ancamannya jadi berapa tahun?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "penganiayaan berat mengakibatkan mati ancaman pidana penjara",
    },
    {
        "history": [
            ("Berapa denda tilang tidak pakai helm?", _hist_ans("out_of_scope", "Aturan tilang lalu lintas berada di luar cakupan snapshot KUHP lokal ini.")),
        ],
        "question": "Jadi aturan tilang lalu lintas memang nggak ada di KUHP ini ya?",
        "intent": "out_of_scope",
        "summary": "Benar, pelanggaran dan denda tilang lalu lintas diatur dalam undang-undang lalu lintas tersendiri, bukan dalam snapshot KUHP lokal ini.",
        "retrieval_query": "",
    },
    {
        "history": [
            ("Apa isi Pasal 493 KUHP tentang penipuan dalam jual beli?", _hist_ans("supported", "Menurut Pasal 493 KUHP, penjual yang menipu pembeli terkait sifat atau keadaan barang diancam pidana.", ["493"])),
        ],
        "question": "Kalau denda kategori II itu berapa rupiah sih?",
        "intent": "legal",
        "summary": "",
        "retrieval_query": "kategori pidana denda paling banyak kategori II rupiah",
    },
]

# ---------------------------------------------------------------------------
# 5. Stage 2 Curated Flagship Single-Turn Legal Specs
#    - Explicit article/ayat citation opening in EVERY summary!
#    - Zero V3 boilerplate!
#    - Includes both semi_formal (~90%) and formal_exact (~10%)!
# ---------------------------------------------------------------------------

FLAGSHIP_LEGAL_SPECS: list[dict[str, Any]] = [
    # Pasal 477 — Pencurian dengan pemberatan (sajadah/masjid, malam hari, merusak, formal exact)
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Kalau ada orang maling sajadah atau benda suci di masjid, kena pasal apa dan berapa ancaman hukumannya?",
        "gold_ids": ["rag-v2:article:477:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-2:part-2", "rag-v2:article:479:ayat-1:part-1", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 477 ayat (1) KUHP, pencurian terhadap benda suci keagamaan atau kepercayaan termasuk pencurian dengan pemberatan. Ancaman pidananya penjara paling lama 7 tahun atau denda paling banyak kategori V (batas maksimal dalam UU, bukan vonis otomatis).",
            "reason": "Pasal 477 ayat (1) huruf a secara khusus memberikan pemberatan pidana untuk pencurian benda suci keagamaan dibandingkan pencurian biasa.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:477:ayat-1:part-1"],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Kapan pencurian dikenai pemberatan pidana dalam Pasal 477 KUHP dan berapa ancamannya?",
        "gold_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:477:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:article:479:ayat-1:part-1", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Merujuk pada Pasal 477 ayat (1) dan ayat (2) KUHP, pencurian dikenai pemberatan antara lain jika menyangkut benda suci keagamaan, benda purbakala, ternak/sumber nafkah utama, saat bencana, pada malam hari di rumah atau pekarangan tertutup, dilakukan bersama-sama, atau dengan merusak/membongkar/kunci palsu, dengan ancaman penjara paling lama 7 tahun atau denda paling banyak kategori V. Jika pencurian malam hari di rumah juga disertai cara pada huruf f dan huruf g, Pasal 477 ayat (2) menaikkan ancamannya menjadi penjara paling lama 9 tahun.",
            "reason": "Pasal 477 merupakan bentuk pencurian dikualifikasi yang baru berlaku apabila ada salah satu keadaan atau cara pemberat yang dirinci pada ayat (1) maupun ayat (2).",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:477:ayat-2:part-2"],
        },
    },
    {
        "split": "train",
        "style": "formal_exact",
        "question_type": "exact_article_lookup",
        "question": "Tuliskan rumusan ketentuan Pasal 477 ayat (1) KUHP beserta ancaman pidananya secara ringkas.",
        "gold_ids": ["rag-v2:article:477:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-2:part-2", "rag-v2:article:479:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Pasal 477 ayat (1) KUHP, pidana penjara paling lama 7 tahun atau denda paling banyak kategori V diancamkan terhadap pencurian benda suci keagamaan/kepercayaan, benda purbakala, ternak atau barang sumber mata pencaharian utama, pencurian pada waktu terjadi bencana, pencurian malam hari di dalam rumah atau pekarangan tertutup, pencurian secara bersama-sama, atau pencurian dengan merusak, membongkar, memotong, memecah, memanjat, memakai anak kunci palsu, perintah palsu, atau pakaian jabatan palsu.",
            "reason": "Pasal 477 ayat (1) merinci secara limitatif keadaan objek, waktu, pelaku, dan cara yang menjadi dasar pemberatan pidana pencurian.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:477:ayat-1:part-1"],
        },
    },
    # Pasal 479 — Pencurian dengan kekerasan
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Kalau seseorang membegal atau merampas barang dengan kekerasan atau todongan senjata, kena pasal apa?",
        "gold_ids": ["rag-v2:article:479:ayat-1:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:482:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 479 ayat (1) dan Penjelasan Pasal 479 ayat (1) KUHP, pencurian yang didahului, disertai, atau diikuti kekerasan atau ancaman kekerasan terhadap orang diancam pidana penjara paling lama 9 tahun (batas maksimal dalam UU). Kekerasan itu bertujuan mempersiapkan atau mempermudah pencurian, memberi kesempatan melarikan diri, atau mempertahankan penguasaan barang saat tertangkap tangan.",
            "reason": "Penjelasan Pasal 479 ayat (1) menegaskan bahwa kekerasan atau ancaman kekerasan harus ditujukan terhadap orang, baik sebelum, saat, maupun setelah pengambilan barang.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:479:ayat-1:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1"],
        },
    },
    # Explicit 2-article comparison: Pasal 477 vs Pasal 479
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "article_comparison",
        "question": "Apa perbedaan Pasal 477 dan Pasal 479 KUHP?",
        "gold_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:479:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-2:part-2", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Pasal 477 ayat (1) dan Pasal 479 ayat (1) KUHP, keduanya mengatur pencurian dengan pemberatan tetapi berbeda pada unsur pemberatnya. Pasal 477 ayat (1) berlaku untuk objek/keadaan tertentu seperti benda suci, malam hari di rumah, bersama-sama, atau merusak/kunci palsu (ancaman maksimal 7 tahun penjara atau denda kategori V), sedangkan Pasal 479 ayat (1) khusus mengatur pencurian yang melibatkan kekerasan atau ancaman kekerasan terhadap orang (ancaman maksimal 9 tahun penjara).",
            "reason": "Kehadiran unsur kekerasan atau ancaman kekerasan terhadap orang menjadi pembeda utama antara Pasal 479 ayat (1) dan pemberatan tanpa kekerasan pada Pasal 477 ayat (1).",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:479:ayat-1:part-1"],
        },
    },
    # Pasal 486 — Penggelapan (general, comparison, concrete needs_facts, formal exact)
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Teman saya meminjam motor saya lalu menjualnya tanpa izin. Dia kena pasal apa dan berapa tahun penjara?",
        "gold_ids": ["rag-v2:article:486:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, perbuatan menjual atau mengalihkan barang milik orang lain yang sudah berada dalam kekuasaan pelaku secara sah (seperti melalui peminjaman) tanpa izin pemilik termasuk tindak pidana penggelapan. Ancaman pidananya penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal dalam UU; penerapan dan pembuktian tetap melalui proses hukum).",
            "reason": "Penjelasan Pasal 486 menegaskan bahwa penguasaan barang sebelumnya berasal bukan dari tindak pidana, lalu niat memiliki secara melawan hukum baru timbul belakangan.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:486:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "article_comparison",
        "question": "Apa perbedaan pencurian dan penggelapan menurut KUHP?",
        "gold_ids": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        "preferred_distractors": ["rag-v2:article:486:body:part-1", "rag-v2:article:477:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Penjelasan Pasal 486 KUHP, perbedaan utamanya terletak pada penguasaan barang dan waktu munculnya niat melawan hukum. Pada pencurian, barang belum berada di tangan pelaku dan niat memiliki sudah ada saat barang diambil; sedangkan pada penggelapan, barang sudah dikuasai pelaku secara nyata bukan karena tindak pidana lalu niat memiliki baru timbul belakangan.",
            "reason": "Penjelasan Pasal 486 merinci tiga pembeda pokok: penguasaan nyata atas barang sejak awal, asal penguasaan bukan dari tindak pidana, dan saat timbulnya niat melawan hukum.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "incomplete_facts",
        "question": "Kenalan saya meminjam kendaraan saya beberapa hari lalu dan kabarnya sudah dijual tanpa sepengetahuan saya. Apakah dia pasti kena Pasal 486?",
        "gold_ids": ["rag-v2:article:486:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Merujuk pada Pasal 486 dan Penjelasan Pasal 486 KUHP, kejadian tersebut berpotensi berkaitan dengan penggelapan (ancaman maksimal penjara paling lama 4 tahun atau denda kategori IV) karena kendaraan dikuasai melalui peminjaman. Namun, penerapannya belum bisa dipastikan sebelum fakta mengenai penjualan dan niat melawan hukumnya jelas.",
            "reason": "Penerapan Pasal 486 memerlukan kepastian bahwa barang benar-benar telah dialihkan atau dimiliki secara melawan hukum tanpa kewenangan dari pemiliknya.",
            "missing_facts": [
                "Apakah benar kendaraan tersebut sudah dijual atau dialihkan oleh kenalan Anda, bukan baru sekadar kabar?",
                "Apakah peminjaman dilakukan atas persetujuan Anda tanpa ada izin untuk menjual atau menggadaikan?",
                "Apakah niat memiliki atau menjual kendaraan itu baru muncul setelah barang berada di tangannya?",
            ],
            "evidence_ids": ["rag-v2:article:486:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        },
    },
    # Pasal 492 — Penipuan
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Apa isi Pasal 492 KUHP tentang penipuan beserta ancaman hukumannya?",
        "gold_ids": ["rag-v2:article:492:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1"],
        "preferred_distractors": ["rag-v2:article:486:body:part-1", "rag-v2:article:482:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 492 dan Penjelasan Pasal 492 KUHP, tindak pidana penipuan adalah perbuatan dengan maksud menguntungkan diri sendiri atau orang lain secara melawan hukum menggunakan nama palsu, kedudukan palsu, tipu muslihat, atau rangkaian kata bohong untuk menggerakkan orang menyerahkan barang, memberi utang, membuat pengakuan utang, atau menghapus piutang. Ancaman pidananya penjara paling lama 4 tahun atau denda paling banyak kategori V (batas maksimal dalam UU).",
            "reason": "Penjelasan Pasal 492 menegaskan bahwa cara-cara pelaku disebut secara limitatif dan harus ada hubungan kausal hingga pihak yang dirugikan sendiri percaya lalu menyerahkan barang atau melakukan perbuatan tersebut.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:492:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1"],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "article_comparison",
        "question": "Apa perbedaan Pasal 486 dan Pasal 492 KUHP?",
        "gold_ids": ["rag-v2:article:486:body:part-1", "rag-v2:article:492:body:part-1"],
        "preferred_distractors": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1"],
        "target": {
            "status": "supported",
            "summary": "Merujuk pada Pasal 486 dan Pasal 492 KUHP, Pasal 486 mengatur penggelapan (barang sudah dikuasai pelaku secara sah lalu dimiliki secara melawan hukum, ancaman maksimal 4 tahun penjara atau denda kategori IV), sedangkan Pasal 492 mengatur penipuan (pelaku memakai nama/kedudukan palsu, tipu muslihat, atau rangkaian kata bohong untuk menggerakkan korban menyerahkan barang atau utang, ancaman maksimal 4 tahun penjara atau denda kategori V).",
            "reason": "Pada penggelapan tidak ada tipu muslihat di awal untuk memperoleh barang, sedangkan pada penipuan penyerahan barang terjadi justru karena korban tergerak oleh daya upaya bohong pelaku.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:486:body:part-1", "rag-v2:article:492:body:part-1"],
        },
    },
    # Pasal 482 & 483 — Pemerasan & Pengancaman
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "article_comparison",
        "question": "Apa perbedaan pemerasan di Pasal 482 dan pengancaman di Pasal 483 KUHP?",
        "gold_ids": ["rag-v2:article:482:ayat-1:part-1", "rag-v2:article:483:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:479:ayat-1:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Pasal 482 ayat (1) dan Pasal 483 ayat (1) KUHP, perbedaannya terletak pada cara pemaksaannya. Pasal 482 ayat (1) mengatur pemerasan menggunakan kekerasan atau ancaman kekerasan untuk memaksa orang memberikan barang atau membuat utang (ancaman maksimal 9 tahun penjara), sedangkan Pasal 483 ayat (1) mengatur pengancaman dengan ancaman pencemaran, pencemaran tertulis, atau membuka rahasia (ancaman maksimal 4 tahun penjara atau denda kategori IV).",
            "reason": "Kedua pasal sama-sama bertujuan menguntungkan diri secara melawan hukum, tetapi Pasal 482 memakai kekerasan/ancaman kekerasan sementara Pasal 483 memakai ancaman reputasi atau rahasia.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:482:ayat-1:part-1", "rag-v2:article:483:ayat-1:part-1"],
        },
    },
    # Pasal 458 & 459 — Pembunuhan biasa vs berencana
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Apa isi Pasal 458 ayat (1) KUHP tentang pembunuhan dan berapa ancaman pidananya?",
        "gold_ids": ["rag-v2:article:458:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:459:body:part-1", "rag-v2:article:466:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 458 ayat (1) KUHP, setiap orang yang merampas nyawa orang lain dipidana karena pembunuhan dengan pidana penjara paling lama 15 tahun (batas maksimal dalam UU).",
            "reason": "Pasal 458 ayat (1) merumuskan delik pokok pembunuhan tanpa unsur rencana terlebih dahulu.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:458:ayat-1:part-1"],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "article_comparison",
        "question": "Apa perbedaan Pasal 458 ayat (1) dan Pasal 459 KUHP?",
        "gold_ids": ["rag-v2:article:458:ayat-1:part-1", "rag-v2:article:459:body:part-1"],
        "preferred_distractors": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-459:part-1"],
        "target": {
            "status": "supported",
            "summary": "Merujuk pada Pasal 458 ayat (1) dan Pasal 459 KUHP, keduanya mengatur perampasan nyawa orang lain namun dibedakan oleh ada tidaknya rencana terlebih dahulu. Pasal 458 ayat (1) adalah pembunuhan biasa dengan ancaman penjara paling lama 15 tahun, sedangkan Pasal 459 mengatur pembunuhan berencana dengan ancaman pidana mati, penjara seumur hidup, atau penjara paling lama 20 tahun.",
            "reason": "Unsur rencana terlebih dahulu pada Pasal 459 memperberat ancaman pidana secara signifikan dibandingkan pembunuhan biasa pada Pasal 458 ayat (1).",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:458:ayat-1:part-1", "rag-v2:article:459:body:part-1"],
        },
    },
    # Pasal 466 & 467 — Penganiayaan biasa vs berencana
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Bagaimana aturan penganiayaan dalam Pasal 466 KUHP dan ancaman hukumannya?",
        "gold_ids": ["rag-v2:article:466:ayat-1:part-1", "rag-v2:article:466:ayat-2:part-2", "rag-v2:article:466:ayat-3:part-3"],
        "preferred_distractors": ["rag-v2:article:467:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 466 ayat (1), ayat (2), dan ayat (3) KUHP, penganiayaan biasa diancam penjara paling lama 2 tahun 6 bulan atau denda paling banyak kategori III. Jika mengakibatkan luka berat, ayat (2) mengancam penjara paling lama 5 tahun; dan jika mengakibatkan kematian, ayat (3) mengancam penjara paling lama 7 tahun (seluruhnya batas maksimal dalam UU).",
            "reason": "Pasal 466 membedakan tingkatan ancaman pidana berdasarkan akibat perbuatan terhadap korban, mulai dari penganiayaan biasa hingga luka berat atau kematian.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:466:ayat-1:part-1", "rag-v2:article:466:ayat-2:part-2", "rag-v2:article:466:ayat-3:part-3"],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "article_comparison",
        "question": "Apa beda Pasal 466 ayat (1) dan Pasal 467 ayat (1) KUHP?",
        "gold_ids": ["rag-v2:article:466:ayat-1:part-1", "rag-v2:article:467:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:466:ayat-2:part-2", "rag-v2:article:467:ayat-2:part-2"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Pasal 466 ayat (1) dan Pasal 467 ayat (1) KUHP, pembedanya adalah unsur rencana terlebih dahulu. Penganiayaan biasa pada Pasal 466 ayat (1) diancam penjara paling lama 2 tahun 6 bulan atau denda kategori III, sedangkan penganiayaan dengan rencana terlebih dahulu pada Pasal 467 ayat (1) diancam penjara paling lama 4 tahun.",
            "reason": "Adanya perencanaan sebelum melakukan penganiayaan menjadi faktor pemberat dalam Pasal 467 ayat (1).",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:466:ayat-1:part-1", "rag-v2:article:467:ayat-1:part-1"],
        },
    },
    # Pasal 521 — Perusakan barang
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Kalau ada orang sengaja merusak barang milik orang lain, kena pasal apa dan bagaimana jika kerugiannya kecil?",
        "gold_ids": ["rag-v2:article:521:ayat-1:part-1", "rag-v2:article:521:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 521 ayat (1) dan ayat (2) KUHP, merusak, menghancurkan, atau membuat tidak dapat dipakai barang milik orang lain secara melawan hukum diancam penjara paling lama 2 tahun 6 bulan atau denda paling banyak kategori IV. Namun jika kerugiannya tidak lebih dari Rp500.000,00 (lima ratus ribu rupiah), Pasal 521 ayat (2) menetapkan ancaman lebih ringan, yaitu penjara paling lama 6 bulan atau denda paling banyak kategori II.",
            "reason": "Pasal 521 ayat (2) memberikan perlakuan khusus bagi perusakan ringan berdasarkan batas kerugian Rp500.000,00 tersebut.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:521:ayat-1:part-1", "rag-v2:article:521:ayat-2:part-2"],
        },
    },
    # Pasal 433 — Pencemaran nama baik
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Bagaimana aturan pencemaran nama baik dalam Pasal 433 KUHP?",
        "gold_ids": ["rag-v2:article:433:ayat-1:part-1", "rag-v2:article:433:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:article:433:ayat-3:part-3", "rag-v2:article:483:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 433 ayat (1) dan ayat (2) KUHP, menyerang kehormatan atau nama baik seseorang secara lisan dengan menuduhkan suatu hal agar diketahui umum diancam penjara paling lama 9 bulan atau denda kategori II. Jika dilakukan melalui tulisan atau gambar yang disiarkan, dipertunjukkan, atau ditempelkan di tempat umum, Pasal 433 ayat (2) mengancam pidana penjara paling lama 1 tahun 6 bulan atau denda kategori III.",
            "reason": "Pasal 433 membedakan pencemaran lisan pada ayat (1) dan pencemaran tertulis yang disebarluaskan pada ayat (2) dengan ancaman pidana lebih tinggi.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:433:ayat-1:part-1", "rag-v2:article:433:ayat-2:part-2"],
        },
    },
    # Pasal 391 — Pemalsuan surat
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Apa aturan KUHP bagi orang yang membuat atau memalsukan surat untuk menimbulkan hak atau utang?",
        "gold_ids": ["rag-v2:article:391:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:492:body:part-1", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 391 ayat (1) KUHP, setiap orang yang membuat secara tidak benar atau memalsu surat yang dapat menimbulkan hak, perikatan, pembebasan utang, atau bukti suatu hal dengan maksud memakai atau menyuruh orang lain memakainya seolah-olah asli, diancam pidana penjara paling lama 6 tahun atau denda paling banyak kategori VI jika pemakaiannya dapat menimbulkan kerugian.",
            "reason": "Pasal 391 ayat (1) mensyaratkan potensi kerugian dari pemakaian surat palsu tersebut, bukan sekadar perubahan fisik surat tanpa akibat hukum.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:391:ayat-1:part-1"],
        },
    },
    # Pasal 591 — Penadahan
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Kalau orang sengaja membeli barang curian dengan harga murah, kena pasal apa?",
        "gold_ids": ["rag-v2:article:591:body:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 591 KUHP, membeli, menyewa, menukar, menerima gadai, atau menyimpan barang yang diketahui atau patut diduga berasal dari tindak pidana termasuk penadahan. Ancaman pidananya penjara paling lama 4 tahun atau denda paling banyak kategori V (batas maksimal dalam UU).",
            "reason": "Unsur utama Pasal 591 adalah adanya pengetahuan atau dugaan patut bahwa barang tersebut berasal dari tindak pidana.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:591:body:part-1"],
        },
    },
    # Pasal 603 — Korupsi
    {
        "split": "train",
        "style": "formal_exact",
        "question_type": "exact_article_lookup",
        "question": "Apa rumusan tindak pidana korupsi pada Pasal 603 KUHP?",
        "gold_ids": ["rag-v2:article:603:body:part-1"],
        "preferred_distractors": ["rag-v2:article:486:body:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Pasal 603 KUHP, setiap orang yang secara melawan hukum memperkaya diri sendiri, orang lain, atau korporasi yang merugikan keuangan negara atau perekonomian negara dipidana penjara seumur hidup atau penjara paling singkat 2 tahun dan paling lama 20 tahun serta denda paling sedikit kategori II dan paling banyak kategori VI.",
            "reason": "Pasal 603 memuat unsur perbuatan melawan hukum, memperkaya diri atau pihak lain, serta kerugian keuangan atau perekonomian negara dengan ancaman pidana minimum dan maksimum khusus.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:603:body:part-1"],
        },
    },
    # Pasal 609 & 610 — Narkotika
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Apa perbedaan pokok antara Pasal 609 ayat (1) dan Pasal 610 ayat (1) KUHP tentang narkotika?",
        "gold_ids": ["rag-v2:article:609:ayat-1:part-1", "rag-v2:article:610:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:609:ayat-2:part-2", "rag-v2:article:610:ayat-2:part-2"],
        "target": {
            "status": "supported",
            "summary": "Merujuk pada Pasal 609 ayat (1) dan Pasal 610 ayat (1) KUHP, Pasal 609 ayat (1) mengatur kepemilikan, penyimpanan, penguasaan, atau penyediaan narkotika golongan I bukan tanaman tanpa hak, sedangkan Pasal 610 ayat (1) mengatur peredaran/transaksi seperti menawarkan untuk dijual, menjual, membeli, menjadi perantara jual beli, menukar, atau menyerahkan narkotika golongan I.",
            "reason": "Pasal 609 berfokus pada penguasaan atau penyimpanan, sementara Pasal 610 menargetkan perbuatan distribusi dan transaksi narkotika dengan ancaman yang berbeda.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:609:ayat-1:part-1", "rag-v2:article:610:ayat-1:part-1"],
        },
    },
    # Pasal 17 — Percobaan
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Kalau seseorang baru mencoba melakukan tindak pidana tapi belum sampai selesai, bagaimana aturannya di KUHP?",
        "gold_ids": ["rag-v2:article:17:ayat-1:part-1", "rag-v2:article:17:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:article:17:ayat-3:part-3", "rag-v2:article:20:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 17 ayat (1) dan ayat (2) KUHP, percobaan melakukan tindak pidana dipidana jika niat pelaku sudah nyata dari adanya permulaan pelaksanaan dan perbuatan tidak selesai bukan semata-mata karena kehendaknya sendiri. Pasal 17 ayat (2) mengatur bahwa pidana maksimal untuk percobaan dikurangi sepertiga dari ancaman maksimum tindak pidana pokoknya.",
            "reason": "Pasal 17 mensyaratkan permulaan pelaksanaan serta ketidakselesaian di luar kehendak pelaku agar suatu percobaan dapat dipidana.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:17:ayat-1:part-1", "rag-v2:article:17:ayat-2:part-2"],
        },
    },
    # Validation Flagship Articles (strictly disjoint: 468, 493, 495)
    {
        "split": "validation",
        "style": "semi_formal",
        "question_type": "exact_article_lookup",
        "question": "Apa isi Pasal 468 KUHP tentang penganiayaan berat dan berapa ancaman pidananya?",
        "gold_ids": ["rag-v2:article:468:ayat-1:part-1", "rag-v2:article:468:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-468:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 468 ayat (1) dan ayat (2) KUHP, penganiayaan berat—yaitu perbuatan melukai berat orang lain—diancam pidana penjara paling lama 8 tahun. Jika perbuatan tersebut mengakibatkan kematian, Pasal 468 ayat (2) menaikkan ancamannya menjadi pidana penjara paling lama 10 tahun (batas maksimal dalam UU).",
            "reason": "Pasal 468 mengatur jenis penganiayaan berat secara khusus dengan pemberatan pidana apabila berujung pada matinya korban.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:468:ayat-1:part-1", "rag-v2:article:468:ayat-2:part-2"],
        },
    },
    {
        "split": "validation",
        "style": "formal_exact",
        "question_type": "exact_article_lookup",
        "question": "Tuliskan rumusan ketentuan Pasal 493 KUHP mengenai penipuan oleh penjual.",
        "gold_ids": ["rag-v2:article:493:body:part-1"],
        "preferred_distractors": ["rag-v2:article:495:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berdasarkan Pasal 493 KUHP, penjual yang menipu pembeli terkait penyerahan barang lain dari yang ditentukan atau mengenai sifat, keadaan, maupun banyaknya barang dengan tipu muslihat diancam pidana penjara paling lama 2 tahun atau denda paling banyak kategori IV.",
            "reason": "Pasal 493 merupakan ketentuan khusus yang mengatur perbuatan curang penjual terhadap pembeli dalam transaksi penyerahan barang.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:493:body:part-1"],
        },
    },
    {
        "split": "validation",
        "style": "semi_formal",
        "question_type": "plain_language",
        "question": "Bagaimana aturan Pasal 495 KUHP soal perbuatan merugikan pemberi utang?",
        "gold_ids": ["rag-v2:article:495:body:part-1"],
        "preferred_distractors": ["rag-v2:article:493:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 495 KUHP, setiap orang yang dengan maksud menguntungkan diri sendiri atau orang lain secara melawan hukum merugikan pemberi utang melalui tipu muslihat terkait pengakuan palsu atau pelepasan hak dapat dikenai ancaman pidana sesuai ketentuan pasal tersebut.",
            "reason": "Pasal 495 secara spesifik melindungi hak pemberi utang dari perbuatan curang debitur atau pihak terkait.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:495:body:part-1"],
        },
    },
]

# ---------------------------------------------------------------------------
# 6. Stage 2 Curated Multi-Turn Legal Conversations
#    Covers: confirmation, contrast/aggravation, correction, needs_facts->supported, OOS follow-up
# ---------------------------------------------------------------------------

MULTI_TURN_LEGAL_SPECS: list[dict[str, Any]] = [
    # Confirmation: "Berarti maksimal 4 tahun penjara ya?" (Pasal 486)
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "confirmation",
        "history": [
            (
                "Teman saya meminjam motor saya lalu menjualnya tanpa izin. Dia kena pasal apa?",
                _hist_ans("supported", "Menurut Pasal 486 KUHP, perbuatan tersebut termasuk penggelapan dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV.", ["486"]),
            ),
        ],
        "question": "Berarti orang tersebut pasti dipenjara maksimal 4 tahun ya?",
        "gold_ids": ["rag-v2:article:486:body:part-1"],
        "preferred_distractors": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1", "rag-v2:article:477:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Betul, menurut Pasal 486 KUHP, penjara paling lama 4 tahun (atau denda paling banyak kategori IV) merupakan batas ancaman maksimal dalam undang-undang. Namun, itu bukan berarti pelaku otomatis divonis 4 tahun karena pembuktian dan berat ringannya hukuman tetap ditentukan hakim di persidangan.",
            "reason": "Ancaman pidana dalam Pasal 486 bersifat alternatif antara pidana penjara atau denda dan menjadi batas atas bagi hakim, bukan vonis pasti.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:486:body:part-1"],
        },
    },
    # Confirmation: "Berarti maksimal 4 tahun ya?" (Pasal 492)
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "confirmation",
        "history": [
            (
                "Apa isi Pasal 492 KUHP tentang penipuan beserta ancaman hukumannya?",
                _hist_ans("supported", "Menurut Pasal 492 KUHP, penipuan diancam penjara paling lama 4 tahun atau denda paling banyak kategori V.", ["492"]),
            ),
        ],
        "question": "Jadi kalau ada orang sekadar berbohong saja sudah otomatis kena penjara 4 tahun ya?",
        "gold_ids": ["rag-v2:article:492:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1"],
        "preferred_distractors": ["rag-v2:article:486:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Tidak otomatis. Merujuk pada Pasal 492 dan Penjelasan Pasal 492 KUHP, kebohongan baru masuk penipuan jika berupa rangkaian kata bohong atau tipu muslihat dengan maksud menguntungkan diri secara melawan hukum dan benar-benar menggerakkan korban menyerahkan barang atau membuat utang; ancaman penjara paling lama 4 tahun atau denda kategori V pun adalah batas maksimal.",
            "reason": "Penjelasan Pasal 492 mensyaratkan hubungan kausal antara daya upaya pelaku yang limitatif dengan tindakan korban menyerahkan barang atau hak.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:492:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1"],
        },
    },
    # Contrast/Aggravation shift: maling sajadah di masjid (Pasal 477)
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "contrast_shift",
        "history": [
            (
                "Apa perbedaan pencurian dan penggelapan menurut KUHP?",
                _hist_ans("supported", "Berdasarkan Penjelasan Pasal 486 KUHP, pencurian mengambil barang yang belum dikuasai, sedangkan penggelapan memiliki barang yang sudah dikuasai secara sah.", ["486"]),
            ),
        ],
        "question": "Kalau maling sajadah atau benda suci di masjid apakah ancamannya sama seperti pencurian biasa?",
        "gold_ids": ["rag-v2:article:477:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-2:part-2", "rag-v2:article:479:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berbeda. Menurut Pasal 477 ayat (1) KUHP, pencurian terhadap benda suci keagamaan atau kepercayaan masuk kategori pencurian dengan pemberatan, sehingga ancamannya lebih berat, yaitu pidana penjara paling lama 7 tahun atau denda paling banyak kategori V (batas maksimal dalam UU).",
            "reason": "Objek berupa benda suci keagamaan memindahkan perbuatan dari pencurian biasa ke pencurian dikualifikasi pada Pasal 477 ayat (1).",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:477:ayat-1:part-1"],
        },
    },
    # User correction: "Bukan masuk ke Pasal 477 kah?"
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "user_correction",
        "history": [
            (
                "Kalau orang mencuri barang di dalam rumah pada malam hari dengan mencongkel jendela gimana?",
                _hist_ans("supported", "Pencurian melibatkan pengambilan barang milik orang lain secara melawan hukum.", []),
            ),
        ],
        "question": "Bukan masuk ke Pasal 477 kah?",
        "gold_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:477:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:article:479:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Tepat sekali. Menurut Pasal 477 ayat (1) dan ayat (2) KUHP, pencurian pada malam hari di dalam rumah atau dengan cara merusak/membongkar masuk Pasal 477 ayat (1) dengan ancaman penjara paling lama 7 tahun atau denda kategori V. Bahkan jika dilakukan malam hari di rumah disertai cara merusak/membongkar atau bersama-sama sebagaimana dirujuk ayat (2), ancamannya naik menjadi penjara paling lama 9 tahun.",
            "reason": "Gabungan unsur malam hari di rumah dan cara merusak/membongkar merupakan kualifikasi pemberatan khusus dalam Pasal 477.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:477:ayat-2:part-2"],
        },
    },
    # Variant shift: Pencurian -> Kekerasan (Pasal 479)
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "variant_shift",
        "history": [
            (
                "Apa perbedaan pencurian dan penggelapan menurut KUHP?",
                _hist_ans("supported", "Berdasarkan Penjelasan Pasal 486 KUHP, perbedaannya terletak pada penguasaan barang dan saat munculnya niat melawan hukum.", ["486"]),
            ),
        ],
        "question": "Kalau pencuriannya dilakukan dengan kekerasan atau ancaman kekerasan bagaimana aturannya?",
        "gold_ids": ["rag-v2:article:479:ayat-1:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 479 ayat (1) dan Penjelasan Pasal 479 ayat (1) KUHP, jika pencurian didahului, disertai, atau diikuti kekerasan atau ancaman kekerasan terhadap orang, ancamannya adalah pidana penjara paling lama 9 tahun. Kekerasan tersebut dipakai untuk mempersiapkan atau mempermudah pencurian, melarikan diri, atau tetap menguasai barang saat tertangkap tangan.",
            "reason": "Penjelasan Pasal 479 ayat (1) menegaskan bahwa kekerasan terhadap orang—baik sebelum, saat, maupun setelah pencurian—menjadi unsur pemberat utamanya.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:479:ayat-1:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1"],
        },
    },
    # Variant shift: Pembunuhan 458 -> Berencana 459
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "variant_shift",
        "history": [
            (
                "Apa isi Pasal 458 ayat (1) KUHP tentang pembunuhan?",
                _hist_ans("supported", "Menurut Pasal 458 ayat (1) KUHP, pembunuhan biasa diancam penjara paling lama 15 tahun.", ["458"]),
            ),
        ],
        "question": "Kalau sudah direncanakan sebelumnya ancamannya berubah jadi berapa?",
        "gold_ids": ["rag-v2:article:459:body:part-1"],
        "preferred_distractors": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-459:part-1"],
        "target": {
            "status": "supported",
            "summary": "Jika pembunuhan dilakukan dengan rencana terlebih dahulu, menurut Pasal 459 KUHP ancamannya naik menjadi pidana mati, pidana penjara seumur hidup, atau pidana penjara paling lama 20 tahun (batas maksimal dalam UU).",
            "reason": "Unsur rencana terlebih dahulu membedakan pembunuhan berencana dari pembunuhan biasa dan membawa ancaman pidana terberat dalam KUHP.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:459:body:part-1"],
        },
    },
    # Needs-facts -> Supported resolution (Pasal 486)
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "needs_facts_resolution",
        "history": [
            (
                "Kenalan saya meminjam motor saya lalu kabarnya dijual tanpa izin. Apakah dia pasti kena Pasal 486?",
                _hist_ans("needs_facts", "Menurut Pasal 486 KUHP, hal itu berpotensi penggelapan tetapi perlu kepastian apakah motor benar dijual tanpa izin.", ["486"]),
            ),
        ],
        "question": "Iya benar, motor memang saya pinjamkan untuk dipakai 2 hari tanpa izin jual, lalu ada bukti kuitansi dia menjualnya ke orang lain.",
        "gold_ids": ["rag-v2:article:486:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Dengan tambahan fakta tersebut, menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, perbuatan itu bersesuaian dengan unsur tindak pidana penggelapan karena motor dikuasai secara sah melalui peminjaman lalu dialihkan secara melawan hukum tanpa izin pemilik. Ancaman pidananya penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal dalam UU; pembuktian tetap di ranah proses hukum).",
            "reason": "Penjelasan Pasal 486 secara eksplisit memasukkan penjualan barang yang dikuasai bukan karena tindak pidana tanpa izin pemilik sebagai wujud penggelapan.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:486:body:part-1", "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        },
    },
    # Natural OOS confirmation follow-up
    {
        "split": "train",
        "style": "semi_formal",
        "subtype": "oos_followup",
        "history": [
            (
                "Apa isi Pasal 486 KUHP tentang penggelapan?",
                _hist_ans("supported", "Menurut Pasal 486 KUHP, penggelapan diancam penjara paling lama 4 tahun atau denda kategori IV.", ["486"]),
            ),
        ],
        "question": "Kalau begitu bagaimana prosedur membuat laporan ke polisi dan syarat penahanan menurut KUHAP?",
        "gold_ids": [],
        "preferred_distractors": ["rag-v2:article:486:body:part-1", "rag-v2:article:492:body:part-1", "rag-v2:article:521:ayat-1:part-1"],
        "target": {
            "status": "out_of_scope",
            "summary": "Prosedur pelaporan ke polisi dan syarat penahanan diatur dalam hukum acara pidana (KUHAP), yang berada di luar cakupan snapshot KUHP lokal ini sehingga saya belum bisa menjawabnya.",
            "reason": "Snapshot aktif hanya memuat materi hukum pidana materiil KUHP, bukan hukum acara pidana (KUHAP).",
            "missing_facts": [],
            "evidence_ids": [],
        },
    },
    # Validation Multi-Turn (disjoint article 468)
    {
        "split": "validation",
        "style": "semi_formal",
        "subtype": "variant_shift",
        "history": [
            (
                "Apa ancaman pidana penganiayaan berat di Pasal 468 ayat (1) KUHP?",
                _hist_ans("supported", "Menurut Pasal 468 ayat (1) KUHP, penganiayaan berat diancam penjara paling lama 8 tahun.", ["468"]),
            ),
        ],
        "question": "Kalau korban akhirnya meninggal karena penganiayaan berat itu, ancamannya jadi berapa tahun?",
        "gold_ids": ["rag-v2:article:468:ayat-2:part-2"],
        "preferred_distractors": ["rag-v2:article:468:ayat-1:part-1", "rag-v2:article:493:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Menurut Pasal 468 ayat (2) KUHP, apabila penganiayaan berat sebagaimana dimaksud pada ayat (1) mengakibatkan kematian, ancaman pidananya naik menjadi pidana penjara paling lama 10 tahun (batas maksimal dalam UU).",
            "reason": "Akibat kematian korban menjadi dasar pemberatan khusus pada Pasal 468 ayat (2) dibandingkan penganiayaan berat tanpa kematian.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:468:ayat-2:part-2"],
        },
    },
    {
        "split": "validation",
        "style": "semi_formal",
        "subtype": "confirmation",
        "history": [
            (
                "Apa isi Pasal 468 ayat (1) KUHP tentang penganiayaan berat?",
                _hist_ans("supported", "Menurut Pasal 468 ayat (1) KUHP, penganiayaan berat diancam penjara paling lama 8 tahun.", ["468"]),
            ),
        ],
        "question": "Berarti pelaku penganiayaan berat pasti langsung dipenjara 8 tahun ya?",
        "gold_ids": ["rag-v2:article:468:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:468:ayat-2:part-2"],
        "target": {
            "status": "supported",
            "summary": "Tidak otomatis 8 tahun. Menurut Pasal 468 ayat (1) KUHP, 8 tahun adalah batas ancaman penjara paling lama dalam undang-undang, sedangkan putusan akhir dan lama pidana tetap ditetapkan hakim berdasarkan fakta persidangan.",
            "reason": "Angka dalam rumusan Pasal 468 ayat (1) merupakan batas maksimum pidana, bukan hukuman pasti.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:468:ayat-1:part-1"],
        },
    },
]

# ---------------------------------------------------------------------------
# 7. Stage 2 Near-Miss Hard Negatives & Playful/Absurd OOS Top-5
# ---------------------------------------------------------------------------

NEAR_MISS_SPECS: list[dict[str, Any]] = [
    {
        "split": "train",
        "question": "Bagaimana aturan KUHP untuk penipuan umum dengan rangkaian kata bohong?",
        "distractor_ids": ["rag-v2:article:486:body:part-1", "rag-v2:article:482:ayat-1:part-1", "rag-v2:article:483:ayat-1:part-1", "rag-v2:article:391:ayat-1:part-1", "rag-v2:article:591:body:part-1"],
        "summary": "Maaf, bukti yang tersedia dalam konteks saat ini hanya memuat pasal tindak pidana lain dan belum menyertakan rumusan pokok penipuan yang Anda tanyakan, sehingga saya belum bisa menjawabnya dengan tepat.",
        "reason": "Kandidat pasal dalam konteks mengatur delik berbeda sehingga tidak boleh dipaksakan sebagai dasar jawaban penipuan umum.",
    },
    {
        "split": "train",
        "question": "Teman saya meminjam motor saya lalu menjualnya tanpa izin. Apakah ada pasal penggelapan yang cocok di bukti ini?",
        "distractor_ids": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:610:ayat-1:part-1", "rag-v2:article:521:ayat-1:part-1", "rag-v2:article:448:ayat-1:part-1"],
        "summary": "Belum ada rumusan pokok penggelapan di dalam bukti konteks saat ini; pasal-pasal yang muncul membahas perbuatan lain sehingga tidak tepat jika dipaksakan.",
        "reason": "Bukti yang tersedia tidak memuat ketentuan penggelapan barang dalam kekuasaan pelaku.",
    },
    {
        "split": "train",
        "question": "Saya menemukan nasi goreng yang dibuang oleh seseorang di jalan lalu saya makan, apakah saya akan dipenjara?",
        "distractor_ids": ["rag-v2:article:217:body:part-1", "rag-v2:article:218:ayat-1:part-1", "rag-v2:article:477:ayat-1:part-1", "rag-v2:article:521:ayat-1:part-1"],
        "summary": "Belum ada bukti ketentuan yang relevan dalam snapshot KUHP ini mengenai memakan makanan yang sudah dibuang; pasal-pasal yang muncul di konteks membahas hal berbeda dan tidak tepat diterapkan pada cerita tersebut.",
        "reason": "Kandidat ketentuan dalam konteks tidak mengatur skenario memakan barang yang sudah dibuang pemiliknya.",
    },
    {
        "split": "train",
        "question": "Kalau saya membuang sampah rumah tangga ke sungai, kena pasal KUHP berapa?",
        "distractor_ids": ["rag-v2:article:521:ayat-1:part-1", "rag-v2:article:543:ayat-1:part-1", "rag-v2:article:564:body:part-1"],
        "summary": "Aturan khusus mengenai larangan membuang sampah ke sungai tidak terdapat dalam bukti snapshot KUHP lokal ini; ketentuan semacam itu biasanya diatur di peraturan lingkungan hidup atau peraturan daerah.",
        "reason": "Potongan pasal KUHP yang tersedia tidak mengatur pembuangan sampah rumah tangga ke sungai.",
    },
    {
        "split": "train",
        "question": "Membuang sampah sembarangan memang tidak ada di KUHP ya?",
        "distractor_ids": ["rag-v2:article:521:ayat-1:part-1", "rag-v2:article:448:ayat-1:part-1", "rag-v2:article:486:body:part-1"],
        "summary": "Benar, dari bukti snapshot KUHP lokal ini tidak ditemukan pasal khusus yang mengatur pembuangan sampah sembarangan; biasanya hal tersebut diatur dalam peraturan daerah atau undang-undang pengelolaan sampah.",
        "reason": "Kandidat bukti KUHP dalam konteks tidak mencakup aturan pembuangan sampah.",
    },
    {
        "split": "validation",
        "question": "Apakah ada aturan tentang penganiayaan berat jika konteks ini hanya berisi ketentuan jual beli dan utang?",
        "distractor_ids": ["rag-v2:article:493:body:part-1", "rag-v2:article:495:body:part-1"],
        "summary": "Bukti dalam konteks ini tidak memuat ketentuan mengenai penganiayaan berat, melainkan topik lain yang berbeda sehingga saya belum bisa menjawabnya.",
        "reason": "Pasal yang tersedia tidak mendukung pertanyaan tentang penganiayaan berat.",
    },
]
