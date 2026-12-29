"""Curated high-craft semi-formal specs for SFT V4 (flagship legal, near-miss, multi-turn, and router).

All legal targets strictly reference non-benchmark KUHP snapshot v2 provisions so
train/validation remain 100% disjoint from the 3 frozen evaluation benchmarks.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# 1. Flagship Single-Turn Legal Examples (semi-formal, concise, complete)
# Train articles: 458, 459, 466, 467, 477, 479, 482, 483, 486, 492, 521, 433, 391, 448, 591, 603, 609, 610
# Valid articles: 468, 493, 495 (100% disjoint from train and all 3 benchmarks)
# ---------------------------------------------------------------------------
FLAGSHIP_LEGAL_SPECS: list[dict[str, Any]] = [
    # --- Pasal 486 (Penggelapan) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Apa isi Pasal 486 KUHP dan berapa ancaman pidananya?",
        "gold_ids": ["rag-v2:article:486:body:part-1"],
        "status": "supported",
        "summary": (
            "Pasal 486 KUHP mengatur tindak pidana penggelapan, yaitu perbuatan secara melawan hukum "
            "memiliki barang yang sebagian atau seluruhnya milik orang lain, sementara barang tersebut "
            "sudah berada dalam kekuasaan pelaku bukan karena tindak pidana. Ancaman pidananya adalah "
            "penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal dalam UU, bukan vonis)."
        ),
        "reason": (
            "Rumusan Pasal 486 mensyaratkan barang sudah dikuasai pelaku secara sah sebelumnya lalu "
            "dimiliki secara melawan hukum."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "article_comparison",
        "question": "Apa perbedaan pencurian dan penggelapan menurut KUHP?",
        "gold_ids": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1"],
        "status": "supported",
        "summary": (
            "Perbedaan utamanya terletak pada penguasaan barang dan waktu munculnya niat memiliki secara "
            "melawan hukum. Pada pencurian, barang belum berada di tangan pelaku dan niat memiliki sudah "
            "ada saat barang diambil; sedangkan pada penggelapan, barang sudah dikuasai pelaku secara nyata "
            "bukan karena tindak pidana lalu niat memiliki baru timbul belakangan."
        ),
        "reason": (
            "Penjelasan Pasal 486 menegaskan tiga pembeda utama: penguasaan nyata atas barang sejak awal, "
            "asal penguasaan bukan dari tindak pidana (misalnya barang jaminan), dan saat timbulnya niat melawan hukum."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "plain_language",
        "question": "Kalau seseorang dititipi atau dipinjami barang lalu menjualnya tanpa izin pemilik, aturan KUHP mana yang relevan?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "status": "supported",
        "summary": (
            "Secara umum, perbuatan tersebut berkaitan dengan tindak pidana penggelapan dalam Pasal 486 KUHP, "
            "karena barang sudah berada dalam penguasaan pelaku bukan karena tindak pidana lalu dimiliki atau "
            "dijual secara melawan hukum tanpa izin pemiliknya. Ancaman pidananya penjara paling lama 4 tahun "
            "atau denda paling banyak kategori IV."
        ),
        "reason": (
            "Penjelasan Pasal 486 mencontohkan barang yang sudah dikuasai pelaku bukan karena tindak pidana "
            "lalu dijual tanpa izin pemilik sebagai unsur penggelapan."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "incomplete_facts",
        "question": "Kenalan saya meminjam kendaraan saya beberapa hari lalu dan sekarang kabarnya sudah dijual tanpa sepengetahuan saya. Apakah dia pasti kena Pasal 486?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "status": "needs_facts",
        "summary": (
            "Perbuatan tersebut berpotensi berkaitan dengan penggelapan dalam Pasal 486 KUHP (ancaman maksimal "
            "penjara paling lama 4 tahun atau denda kategori IV), karena barang sudah dikuasai secara nyata "
            "melalui peminjaman. Namun, penerapannya pada kasus konkret ini belum bisa dipastikan sebelum "
            "fakta tentang penguasaan, penjualan, dan niat melawan hukumnya jelas."
        ),
        "reason": (
            "Pasal 486 dan penjelasannya mensyaratkan bukti bahwa pelaku benar-benar memiliki atau mengalihkan "
            "barang milik orang lain secara melawan hukum setelah menguasainya bukan karena tindak pidana."
        ),
        "missing_facts": [
            "Apakah benar kendaraan tersebut sudah dijual atau dialihkan oleh kenalan Anda, bukan sekadar kabar?",
            "Apakah peminjaman dilakukan atas persetujuan Anda tanpa ada kewenangan untuk menjual?",
            "Apakah niat untuk memiliki atau menjual kendaraan itu baru muncul setelah barang berada di tangannya?",
        ],
    },
    # --- Pasal 492 (Penipuan) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Jelaskan isi Pasal 492 KUHP tentang penipuan beserta ancaman hukumannya.",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pasal 492 KUHP mengatur tindak pidana penipuan, yaitu perbuatan dengan maksud menguntungkan "
            "diri sendiri atau orang lain secara melawan hukum dengan memakai nama palsu, kedudukan palsu, "
            "tipu muslihat, atau rangkaian kata bohong untuk menggerakkan orang menyerahkan barang, memberi "
            "utang, membuat pengakuan utang, atau menghapus piutang. Ancaman pidananya penjara paling lama "
            "4 tahun atau denda paling banyak kategori V (batas maksimal dalam UU)."
        ),
        "reason": (
            "Penjelasan Pasal 492 menegaskan bahwa daya upaya pelaku disebut secara limitatif dan harus ada "
            "hubungan kausal sehingga pihak yang dirugikan sendiri percaya lalu menyerahkan barang atau "
            "melakukan perbuatan yang dikehendaki pelaku."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "plain_language",
        "question": "Apakah berbohong saja sudah otomatis termasuk tindak pidana penipuan menurut KUHP?",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "status": "supported",
        "summary": (
            "Tidak otomatis. Menurut Pasal 492 KUHP, penipuan tidak cukup hanya berupa satu kebohongan biasa, "
            "melainkan harus menggunakan daya upaya tertentu seperti nama/kedudukan palsu, tipu muslihat, atau "
            "rangkaian kata bohong dengan maksud menguntungkan diri sendiri atau orang lain secara melawan hukum, "
            "serta berhasil menggerakkan korban menyerahkan barang, memberi/mengakui utang, atau menghapus piutang."
        ),
        "reason": (
            "Penjelasan Pasal 492 mensyaratkan hubungan kausal antara daya upaya limitatif pelaku dan perbuatan "
            "merugikan yang dilakukan sendiri oleh korban; tanpa perbuatan korban tersebut, penipuan belum selesai."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "incomplete_facts",
        "question": "Saya mentransfer uang setelah seseorang mengaku pejabat instansi dan menjanjikan proyek. Apakah itu sudah memenuhi Pasal 492?",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "status": "needs_facts",
        "summary": (
            "Situasi ini mengarah pada unsur penipuan dalam Pasal 492 KUHP (ancaman maksimal penjara 4 tahun "
            "atau denda kategori V) jika benar ada penggunaan kedudukan palsu atau rangkaian kata bohong yang "
            "menggerakkan Anda menyerahkan uang. Namun, masih ada fakta penting yang perlu dipastikan terlebih dahulu."
        ),
        "reason": (
            "Pasal 492 mensyaratkan kepalsuan kedudukan atau tipu muslihat/rangkaian kebohongan, maksud "
            "menguntungkan secara melawan hukum, serta hubungan sebab-akibat langsung dengan penyerahan barang/uang."
        ),
        "missing_facts": [
            "Apakah orang tersebut benar-benar bukan pejabat instansi sebagaimana yang diakuinya?",
            "Apakah proyek yang dijanjikan fiktif atau disertai tipu muslihat/rangkaian kebohongan?",
            "Apakah penyerahan uang tersebut terjadi karena Anda percaya pada pengakuan palsu atau janji tersebut?",
        ],
    },
    # --- Pasal 477 & 479 (Pencurian Pemberatan & Kekerasan) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Kapan pencurian dikenai pemberatan pidana dalam Pasal 477 KUHP dan berapa ancamannya?",
        "gold_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:article:477:ayat-2:part-2",
        ],
        "status": "supported",
        "summary": (
            "Pasal 477 ayat (1) KUHP mengatur pencurian dengan pemberatan — antara lain terhadap benda suci, "
            "benda purbakala, ternak/barang sumber nafkah utama, saat bencana, pada malam hari di rumah atau "
            "pekarangan tertutup, dilakukan bersama-sama, atau dengan merusak/membongkar/kunci palsu — dengan "
            "ancaman penjara paling lama 7 tahun atau denda paling banyak kategori V. Jika pencurian pada "
            "malam hari di rumah disertai cara pada huruf f dan huruf g, Pasal 477 ayat (2) mengancam pidana "
            "penjara paling lama 9 tahun."
        ),
        "reason": (
            "Pasal 477 merupakan pencurian dikualifikasi yang hanya berlaku apabila terdapat salah satu keadaan "
            "atau cara pemberat sebagaimana dirinci pada ayat (1) dan ayat (2)."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "plain_language",
        "question": "Bagaimana ketentuan KUHP jika pencurian disertai ancaman kekerasan atau penjambretan yang melukai korban?",
        "gold_ids": [
            "rag-v2:article:479:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pencurian yang didahului, disertai, atau diikuti kekerasan atau ancaman kekerasan terhadap orang "
            "diatur dalam Pasal 479 ayat (1) KUHP. Kekerasan tersebut ditujukan untuk mempersiapkan atau "
            "mempermudah pencurian, atau agar pelaku dapat melarikan diri maupun tetap menguasai barang curian "
            "ketika tertangkap tangan."
        ),
        "reason": (
            "Penjelasan Pasal 479 ayat (1) menegaskan bahwa unsur pemberatnya adalah kekerasan atau ancaman "
            "kekerasan terhadap orang yang dapat terjadi sebelum, saat, maupun sesudah pencurian."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "incomplete_facts",
        "question": "Rumah tetangga saya dibobol dan barangnya dicuri. Apakah pelakunya otomatis kena ancaman 9 tahun penjara?",
        "gold_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:article:477:ayat-2:part-2",
        ],
        "status": "needs_facts",
        "summary": (
            "Belum tentu langsung terkena ancaman maksimal 9 tahun. Pasal 477 ayat (1) mengancam pidana penjara "
            "paling lama 7 tahun atau denda kategori V untuk pencurian dengan keadaan pemberat tertentu, "
            "sedangkan ancaman paling lama 9 tahun pada ayat (2) baru berlaku bila pencurian pada ayat (1) "
            "huruf e disertai cara pada huruf f dan huruf g."
        ),
        "reason": (
            "Perbedaan ancaman antara ayat (1) dan ayat (2) Pasal 477 bergantung pada kombinasi waktu kejadian "
            "serta cara masuk dan keterlibatan pelaku."
        ),
        "missing_facts": [
            "Apakah pencurian terjadi pada malam hari di dalam rumah atau pekarangan tertutup yang ada rumahnya?",
            "Apakah pelaku merusak, membongkar, memanjat, atau memakai kunci palsu untuk masuk?",
            "Apakah perbuatan tersebut dilakukan oleh dua orang atau lebih secara bersama-sama?",
        ],
    },
    # --- Pasal 458 & 459 (Pembunuhan & Pembunuhan Berencana) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Apa isi Pasal 458 KUHP tentang pembunuhan dan berapa ancaman pidananya?",
        "gold_ids": [
            "rag-v2:article:458:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2026:pasal-vii:item-42:explanation-change:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pasal 458 ayat (1) KUHP mengatur bahwa setiap orang yang merampas nyawa orang lain dipidana "
            "karena pembunuhan dengan pidana penjara paling lama 15 tahun. Jika dilakukan terhadap ibu, ayah, "
            "istri, suami, atau anaknya, Pasal 458 ayat (2) menyatakan pidananya dapat ditambah 1/3."
        ),
        "reason": (
            "Penjelasan Pasal 458 ayat (1) menegaskan bahwa pembunuhan mengandung unsur kesengajaan, yaitu "
            "kematian korban memang dikehendaki oleh pelaku."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "article_comparison",
        "question": "Apa perbedaan pembunuhan biasa dan pembunuhan berencana dalam KUHP?",
        "gold_ids": [
            "rag-v2:article:458:ayat-1:part-1",
            "rag-v2:article:459:body:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pembunuhan biasa (Pasal 458 ayat (1)) adalah perbuatan merampas nyawa orang lain dengan ancaman "
            "penjara paling lama 15 tahun. Sementara pembunuhan berencana (Pasal 459) dilakukan dengan rencana "
            "terlebih dahulu, sehingga ancamannya lebih berat: pidana mati, penjara seumur hidup, atau penjara "
            "paling lama 20 tahun."
        ),
        "reason": (
            "Pembeda utamanya adalah unsur 'dengan rencana terlebih dahulu' pada Pasal 459 yang meningkatkan "
            "ancaman pidana dibanding Pasal 458 ayat (1)."
        ),
        "missing_facts": [],
    },
    # --- Pasal 466 & 467 (Penganiayaan & Penganiayaan Berencana) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Bagaimana ketentuan penganiayaan dan ancaman pidananya dalam Pasal 466 KUHP?",
        "gold_ids": [
            "rag-v2:article:466:ayat-1:part-1",
            "rag-v2:article:466:ayat-2:part-2",
            "rag-v2:article:466:ayat-3:part-3",
        ],
        "status": "supported",
        "summary": (
            "Pasal 466 KUHP mengatur penganiayaan secara bertingkat sesuai akibatnya: penganiayaan biasa "
            "(ayat (1)) diancam penjara paling lama 2 tahun 6 bulan atau denda kategori III; jika mengakibatkan "
            "luka berat (ayat (2)) diancam penjara paling lama 5 tahun; dan jika mengakibatkan matinya orang "
            "(ayat (3)) diancam penjara paling lama 7 tahun."
        ),
        "reason": (
            "Ancaman pidana dalam Pasal 466 meningkat berdasarkan tingkat akibat perbuatan terhadap korban, "
            "dari penganiayaan biasa hingga luka berat atau kematian."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "category": "article_comparison",
        "question": "Apa bedanya penganiayaan biasa dengan penganiayaan berencana di KUHP?",
        "gold_ids": [
            "rag-v2:article:466:ayat-1:part-1",
            "rag-v2:article:467:ayat-1:part-1",
        ],
        "status": "supported",
        "summary": (
            "Penganiayaan biasa (Pasal 466 ayat (1)) diancam penjara paling lama 2 tahun 6 bulan atau denda "
            "paling banyak kategori III. Jika penganiayaan dilakukan dengan rencana lebih dahulu (Pasal 467 "
            "ayat (1)), ancaman pidananya naik menjadi penjara paling lama 4 tahun."
        ),
        "reason": (
            "Adanya unsur perencanaan lebih dahulu pada Pasal 467 ayat (1) memperberat ancaman pidana "
            "dibandingkan penganiayaan biasa pada Pasal 466 ayat (1)."
        ),
        "missing_facts": [],
    },
    # --- Pasal 482 & 483 (Pemerasan & Pengancaman) — TRAIN ---
    {
        "split": "train",
        "category": "article_comparison",
        "question": "Apa perbedaan pemerasan dan pengancaman dalam KUHP?",
        "gold_ids": [
            "rag-v2:article:482:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-482:ayat-1:part-1",
            "rag-v2:article:483:ayat-1:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pemerasan (Pasal 482 ayat (1)) menggunakan kekerasan atau ancaman kekerasan (paksaan fisik/lahiriah) "
            "untuk memaksa orang menyerahkan barang atau membuat/menghapus utang, dengan ancaman penjara paling "
            "lama 9 tahun. Sementara pengancaman (Pasal 483 ayat (1)) memaksa dengan ancaman pencemaran nama "
            "baik atau pembukaan rahasia, dengan ancaman penjara paling lama 4 tahun atau denda kategori IV."
        ),
        "reason": (
            "Kedua pasal sama-sama mensyaratkan maksud menguntungkan secara melawan hukum, tetapi dibedakan "
            "oleh sarana paksaan: kekerasan fisik/ancaman kekerasan (Pasal 482) versus ancaman pencemaran atau "
            "membuka rahasia (Pasal 483)."
        ),
        "missing_facts": [],
    },
    # --- Pasal 521 (Perusakan Barang) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Apa sanksi KUHP bagi orang yang merusak atau menghancurkan barang milik orang lain?",
        "gold_ids": [
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:article:521:ayat-2:part-2",
        ],
        "status": "supported",
        "summary": (
            "Pasal 521 ayat (1) KUHP mengancam perbuatan merusak, menghancurkan, membuat tidak dapat dipakai, "
            "atau menghilangkan barang milik orang lain secara melawan hukum dengan penjara paling lama 2 tahun "
            "6 bulan atau denda paling banyak kategori IV. Jika nilai kerugiannya tidak lebih dari Rp500.000,00 "
            "(lima ratus ribu rupiah), Pasal 521 ayat (2) menetapkan ancaman lebih ringan, yaitu penjara paling "
            "lama 6 bulan atau denda paling banyak kategori II."
        ),
        "reason": (
            "Pasal 521 membedakan ancaman pidana berdasarkan apakah nilai kerugian akibat perusakan melebihi "
            "atau tidak melebihi batas Rp500.000,00 tersebut."
        ),
        "missing_facts": [],
    },
    # --- Pasal 433 (Pencemaran Nama Baik) — TRAIN ---
    {
        "split": "train",
        "category": "plain_language",
        "question": "Bagaimana aturan pencemaran nama baik di KUHP, dan apakah ada kondisi yang membuat pelakunya tidak dipidana?",
        "gold_ids": [
            "rag-v2:article:433:ayat-1:part-1",
            "rag-v2:article:433:ayat-2:part-2",
            "rag-v2:article:433:ayat-3:part-3",
        ],
        "status": "supported",
        "summary": (
            "Pasal 433 KUHP mengatur pencemaran lisan (ayat (1)) dengan ancaman penjara paling lama 9 bulan "
            "atau denda kategori II, serta pencemaran tertulis/gambar di tempat umum (ayat (2)) dengan ancaman "
            "penjara paling lama 1 tahun 6 bulan atau denda kategori III. Namun, berdasarkan ayat (3), perbuatan "
            "tersebut tidak dipidana jika dilakukan untuk kepentingan umum atau karena terpaksa membela diri."
        ),
        "reason": (
            "Pasal 433 mensyaratkan serangan kehormatan dengan menuduhkan suatu hal agar diketahui umum, "
            "sekaligus menyediakan alasan pengecualian pidana pada ayat (3)."
        ),
        "missing_facts": [],
    },
    # --- Pasal 391 (Pemalsuan Surat) — TRAIN ---
    {
        "split": "train",
        "category": "plain_language",
        "question": "Apakah memalsukan dokumen fotokopi atau surat tertulis bisa kena pidana pemalsuan surat di KUHP?",
        "gold_ids": [
            "rag-v2:article:391:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-391:part-1",
        ],
        "status": "supported",
        "summary": (
            "Bisa, selama syarat Pasal 391 ayat (1) KUHP terpenuhi. Penjelasan Pasal 391 menyatakan pengertian "
            "surat mencakup tulisan tangan maupun mesin, termasuk salinan, fotokopi, dan faksimile. Surat yang "
            "dipalsu harus dapat menimbulkan hak, perikatan, pembebasan utang, atau menjadi alat bukti, disertai "
            "maksud memakai seolah-olah asli dan berpotensi menimbulkan kerugian."
        ),
        "reason": (
            "Pasal 391 ayat (1) dan penjelasannya tidak hanya melihat bentuk surat/fotokopinya, tetapi juga "
            "fungsi hukum surat, maksud penggunaan, serta potensi kerugian."
        ),
        "missing_facts": [],
    },
    # --- Pasal 591 (Penadahan) — TRAIN ---
    {
        "split": "train",
        "category": "plain_language",
        "question": "Apa aturan KUHP bagi orang yang membeli atau menjual barang hasil curian?",
        "gold_ids": [
            "rag-v2:article:591:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-591:part-1",
        ],
        "status": "supported",
        "summary": (
            "Perbuatan membeli, menjual, menyewa, menggadaikan, atau mengambil keuntungan dari benda yang "
            "berasal dari tindak pidana diatur sebagai penadahan dalam Pasal 591 KUHP. Ancaman pidananya "
            "penjara paling lama 4 tahun atau denda paling banyak kategori V."
        ),
        "reason": (
            "Penjelasan Pasal 591 menegaskan benda tersebut mencakup barang yang berasal dari tindak pidana "
            "seperti pencurian, penggelapan, atau penipuan."
        ),
        "missing_facts": [],
    },
    # --- Pasal 603 (Korupsi) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Bagaimana rumusan tindak pidana korupsi merugikan keuangan negara di Pasal 603 KUHP?",
        "gold_ids": [
            "rag-v2:article:603:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-603:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pasal 603 KUHP mengatur setiap orang yang secara melawan hukum memperkaya diri sendiri, orang lain, "
            "atau korporasi yang merugikan keuangan negara atau perekonomian negara. Ancaman pidananya penjara "
            "seumur hidup atau penjara paling singkat 2 tahun dan paling lama 20 tahun beserta pidana denda."
        ),
        "reason": (
            "Penjelasan Pasal 603 menetapkan bahwa kerugian keuangan negara tersebut didasarkan pada hasil "
            "pemeriksaan lembaga negara audit keuangan."
        ),
        "missing_facts": [],
    },
    # --- Pasal 448 (Pemaksaan) — TRAIN ---
    {
        "split": "train",
        "category": "exact_article_lookup",
        "question": "Apa ketentuan Pasal 448 KUHP tentang memaksa orang lain dengan kekerasan atau ancaman?",
        "gold_ids": [
            "rag-v2:article:448:ayat-1:part-1",
            "rag-v2:article:448:ayat-2:part-2",
        ],
        "status": "supported",
        "summary": (
            "Pasal 448 ayat (1) KUHP mengancam pidana penjara paling lama 1 tahun atau denda paling banyak "
            "kategori II bagi setiap orang yang secara melawan hukum memaksa orang lain melakukan, tidak "
            "melakukan, atau membiarkan sesuatu dengan kekerasan atau ancaman kekerasan. Khusus perbuatan "
            "pada ayat (1) huruf b, ayat (2) menetapkan hanya dapat dituntut atas pengaduan korban."
        ),
        "reason": (
            "Pasal 448 membedakan cakupan pemaksaan melawan hukum pada ayat (1) serta sifat delik aduan "
            "khusus untuk ayat (1) huruf b pada ayat (2)."
        ),
        "missing_facts": [],
    },
    # --- Pasal 609 & 610 (Narkotika) — TRAIN ---
    {
        "split": "train",
        "category": "article_comparison",
        "question": "Apa perbedaan fokus perbuatan antara Pasal 609 dan Pasal 610 KUHP mengenai narkotika?",
        "gold_ids": [
            "rag-v2:article:609:ayat-1:part-1",
            "rag-v2:article:610:ayat-1:part-1",
        ],
        "status": "supported",
        "summary": (
            "Pasal 609 ayat (1) berfokus pada perbuatan tanpa hak memiliki, menyimpan, menguasai, atau "
            "menyediakan narkotika (misalnya Golongan I bukan tanaman diancam penjara paling lama 12 tahun "
            "dan/atau denda kategori VI). Sedangkan Pasal 610 ayat (1) mengatur perbuatan memproduksi, "
            "mengimpor, mengekspor, atau menyalurkan narkotika (Golongan I diancam penjara paling lama "
            "15 tahun dan/atau denda kategori V)."
        ),
        "reason": (
            "Kedua pasal membedakan penguasaan/penyimpanan (Pasal 609) dari produksi, impor/ekspor, dan "
            "penyaluran (Pasal 610) dengan ancaman yang juga berbeda menurut golongan narkotika."
        ),
        "missing_facts": [],
    },
    # --- VALIDATION FLAGSHIP (Articles 468, 493, 495 — disjoint from train & benchmarks) ---
    {
        "split": "validation",
        "category": "exact_article_lookup",
        "question": "Apa isi Pasal 468 KUHP tentang penganiayaan berat dan berapa ancamannya?",
        "gold_ids": [
            "rag-v2:article:468:ayat-1:part-1",
            "rag-v2:article:468:ayat-2:part-2",
        ],
        "status": "supported",
        "summary": (
            "Pasal 468 ayat (1) KUHP mengatur penganiayaan berat, yaitu perbuatan melukai berat orang lain, "
            "dengan ancaman pidana penjara paling lama 8 tahun. Jika perbuatan tersebut mengakibatkan kematian, "
            "Pasal 468 ayat (2) menaikkan ancamannya menjadi pidana penjara paling lama 10 tahun."
        ),
        "reason": (
            "Pasal 468 mengatur jenis penganiayaan berat tersendiri dengan pemberatan ancaman apabila "
            "berujung pada kematian korban."
        ),
        "missing_facts": [],
    },
    {
        "split": "validation",
        "category": "plain_language",
        "question": "Bagaimana aturan KUHP jika seorang penjual menipu pembeli soal jumlah atau jenis barang yang diserahkan?",
        "gold_ids": ["rag-v2:article:493:body:part-1"],
        "status": "supported",
        "summary": (
            "Pasal 493 KUHP secara khusus mengatur penipuan oleh penjual terhadap pembeli, baik dengan "
            "menyerahkan barang lain selain yang ditentukan pembeli maupun menipu mengenai keadaan, sifat, "
            "atau banyaknya barang. Ancaman pidananya penjara paling lama 2 tahun atau denda paling banyak kategori IV."
        ),
        "reason": (
            "Pasal 493 berlaku khusus dalam hubungan jual beli ketika penjual mengelabui pembeli terkait "
            "identitas, keadaan, sifat, atau jumlah barang yang diserahkan."
        ),
        "missing_facts": [],
    },
    {
        "split": "validation",
        "category": "incomplete_facts",
        "question": "Saya beli barang dari toko tetapi yang dikirim berbeda dari pesanan. Apakah penjualnya langsung terkena Pasal 493?",
        "gold_ids": ["rag-v2:article:493:body:part-1"],
        "status": "needs_facts",
        "summary": (
            "Kasus tersebut bisa berkaitan dengan Pasal 493 KUHP (ancaman maksimal penjara 2 tahun atau denda "
            "kategori IV) apabila penjual memang menipu dengan menyerahkan barang lain dari yang ditentukan "
            "atau memalsukan keadaan, sifat, maupun jumlah barang. Namun, perlu dipastikan dulu apakah hal itu "
            "benar-benar penipuan yang disengaja atau sekadar kekeliruan pengiriman."
        ),
        "reason": (
            "Pasal 493 mensyaratkan adanya unsur penipuan oleh penjual terhadap pembeli mengenai barang yang "
            "diserahkan, bukan sekadar kesalahan administratif tanpa niat menipu."
        ),
        "missing_facts": [
            "Apakah penjual sengaja menukar jenis, sifat, atau jumlah barang untuk mengelabui Anda, atau salah kirim?",
            "Apakah spesifikasi barang yang dipesan telah disepakati secara jelas sebelumnya?",
        ],
    },
    {
        "split": "validation",
        "category": "exact_article_lookup",
        "question": "Apa yang diatur dalam Pasal 495 KUHP mengenai perbuatan curang?",
        "gold_ids": ["rag-v2:article:495:body:part-1"],
        "status": "supported",
        "summary": (
            "Pasal 495 KUHP mengatur perbuatan curang yang mengakibatkan orang lain menderita kerugian ekonomi "
            "melalui pengakuan palsu atau tipu daya tertentu sebagaimana dirinci dalam teks pasal tersebut."
        ),
        "reason": (
            "Pasal 495 mensyaratkan cara curang yang menimbulkan kerugian ekonomi pada pihak lain sesuai "
            "unsur yang tertulis dalam bukti."
        ),
        "missing_facts": [],
    },
]


# ---------------------------------------------------------------------------
# 2. Hard-Negative / Near-Miss Context Specs (ALL must return out_of_scope with evidence_ids=[])
# Teaches model NOT to force an aggravated/narrow/sibling article when base article is absent!
# ---------------------------------------------------------------------------
NEAR_MISS_SPECS: list[dict[str, Any]] = [
    # Train near-misses (context uses ONLY non-benchmark articles; never includes the true base article!)
    {
        "split": "train",
        "question": "Kalau seseorang mengambil HP orang lain di meja kafe secara diam-diam tanpa kekerasan dan bukan malam hari di rumah, pasal pencurian biasa mana yang berlaku?",
        "distractor_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-477:ayat-1:part-1",
            "rag-v2:article:479:ayat-1:part-1",
            "rag-v2:article:591:body:part-1",
            "rag-v2:article:482:ayat-1:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Apa isi aturan dasar pencurian biasa di KUHP untuk mengambil dompet orang tanpa unsur pemberatan?",
        "distractor_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:article:477:ayat-2:part-2",
            "rag-v2:article:479:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1",
            "rag-v2:article:591:body:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Teman saya meminjam motor saya lalu menjualnya tanpa izin. Apakah ada pasal penggelapan yang cocok dalam bukti ini?",
        "distractor_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:article:610:ayat-1:part-1",
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:article:448:ayat-1:part-1",
            "rag-v2:article:482:ayat-1:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Seseorang meminjam laptop kantor lalu menggadaikannya untuk kepentingan pribadi. Pasal penggelapan apa yang mengaturnya?",
        "distractor_ids": [
            "rag-v2:article:591:body:part-1",
            "rag-v2:article:479:ayat-1:part-1",
            "rag-v2:article:609:ayat-1:part-1",
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:article:391:ayat-1:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Jika ada pencurian biasa dengan nilai kerugian kecil di bawah Rp500.000, apakah ada ketentuan pencurian ringan dalam konteks ini?",
        "distractor_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:article:479:ayat-1:part-1",
            "rag-v2:article:486:body:part-1",
            "rag-v2:article:521:ayat-2:part-2",
            "rag-v2:article:591:body:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Bagaimana aturan KUHP untuk penipuan umum dengan rangkaian kata bohong?",
        "distractor_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:article:482:ayat-1:part-1",
            "rag-v2:article:483:ayat-1:part-1",
            "rag-v2:article:391:ayat-1:part-1",
            "rag-v2:article:591:body:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Apa aturan dasar pembunuhan biasa tanpa perencanaan dalam KUHP?",
        "distractor_ids": [
            "rag-v2:article:459:body:part-1",
            "rag-v2:article:466:ayat-3:part-3",
            "rag-v2:article:467:ayat-3:part-3",
            "rag-v2:article:479:ayat-3:part-2",
            "rag-v2:article:448:ayat-1:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Bagaimana ketentuan penganiayaan biasa tanpa perencanaan dan tanpa luka berat?",
        "distractor_ids": [
            "rag-v2:article:467:ayat-1:part-1",
            "rag-v2:article:467:ayat-2:part-2",
            "rag-v2:article:458:ayat-1:part-1",
            "rag-v2:article:482:ayat-1:part-1",
            "rag-v2:article:448:ayat-1:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Bagaimana ketentuan pidana penghinaan atau pencemaran nama baik secara lisan di KUHP?",
        "distractor_ids": [
            "rag-v2:article:483:ayat-1:part-1",
            "rag-v2:article:448:ayat-1:part-1",
            "rag-v2:article:391:ayat-1:part-1",
            "rag-v2:article:492:body:part-1",
            "rag-v2:article:521:ayat-1:part-1",
        ],
    },
    {
        "split": "train",
        "question": "Apa aturan KUHP tentang pemalsuan surat atau dokumen resmi?",
        "distractor_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:article:486:body:part-1",
            "rag-v2:article:603:body:part-1",
            "rag-v2:article:433:ayat-2:part-2",
            "rag-v2:article:591:body:part-1",
        ],
    },
    # Validation near-misses (strictly using validation-safe / non-train / non-benchmark distractors handled in builder)
]


# ---------------------------------------------------------------------------
# 3. Non-KUHP Out-of-Scope Questions (paired with real top-5 KUHP distractors by builder)
# ---------------------------------------------------------------------------
NON_KUHP_OOS_QUESTIONS_TRAIN: list[str] = [
    "Kalau saya membuang sampah sembarangan ke sungai, kena pasal KUHP berapa?",
    "Berapa denda tilang elektronik jika menerobos lampu merah menurut UU Lalu Lintas?",
    "Bagaimana prosedur membuat laporan polisi di kantor polres menurut KUHAP?",
    "Berapa lama batas waktu penahanan tersangka oleh penyidik polisi menurut KUHAP?",
    "Kalau perusahaan telat membayar gaji dan pesangon PHK, aturan ketenagakerjaan mana yang berlaku?",
    "Bagaimana cara menggugat wanprestasi kontrak jual beli tanah di pengadilan negeri?",
    "Bagaimana pembagian harta warisan menurut KUHPerdata dan Kompilasi Hukum Islam?",
    "Apa syarat mengajukan gugatan cerai di pengadilan agama?",
    "Bagaimana cara mengurus balik nama STNK dan BPKB motor bekas?",
    "Berapa tarif pajak penghasilan PPh 21 untuk karyawan swasta tahun ini?",
    "Bagaimana cara mendaftarkan merek dagang ke DJKI Kemenkumham?",
    "Apa syarat mendirikan PT perorangan lewat sistem OSS?",
    "Jika parkir liar di trotoar kota, Perda ketertiban umum mana yang mengatur denda dereknya?",
    "Bagaimana prosedur mengajukan praperadilan atas penetapan tersangka?",
    "Berapa biaya resmi pengacara untuk mendampingi perkara pidana di pengadilan?",
    "Apakah pelanggaran jam operasional kafe diatur dalam Perda setempat atau KUHP?",
    "Bagaimana cara memblokir rekening penipu melalui layanan perbankan dan OJK?",
    "Apa sanksi administratif keterlambatan pelaporan SPT tahunan menurut UU KUP?",
    "Bagaimana aturan cuti melahirkan dan hak lembur karyawan dalam UU Cipta Kerja?",
    "Apa syarat pencairan klaim BPJS Ketenagakerjaan JHT setelah resign?",
    "Bagaimana cara membuat perjanjian sewa rumah yang sah secara perdata?",
    "Apakah utang piutang murni tanpa penipuan bisa digugat lewat gugatan sederhana perdata?",
    "Bagaimana aturan hak cipta lagu untuk penggunaan komersial di kafe menurut UU Hak Cipta?",
    "Apa langkah pengaduan konsumen ke BPSK jika barang elektronik rusak dalam masa garansi?",
    "Bagaimana cara menghitung denda keterlambatan pembayaran KPR di bank?",
    "Bagaimana prosedur eksekusi lelang hak tanggungan jika debitur gagal bayar?",
    "Apa aturan impor barang kiriman bea cukai untuk pembelian gadget dari luar negeri?",
    "Bagaimana cara membuat surat kuasa khusus untuk sidang perdata?",
    "Apakah pelanggaran kode etik dokter diproses oleh majelis disiplin kedokteran?",
    "Bagaimana cara mengajukan permohonan paspor baru secara online lewat M-Paspor?",
    "Bagaimana resep memasak rendang daging sapi yang empuk?",
    "Bisa tolong buatkan kode Python untuk sorting array?",
    "Apa rekomendasi tempat wisata keluarga terbaik di Bandung?",
    "Bagaimana cara memperbaiki koneksi Wi-Fi laptop Windows yang sering putus?",
    "Apa gejala umum demam berdarah dan pertolongan pertamanya?",
    "Bagaimana cara menghitung bunga majemuk pada tabungan deposito?",
    "Siapa pemenang Piala Dunia sepak bola terakhir?",
    "Tolong buatkan jadwal belajar persiapan ujian semester dalam seminggu.",
    "Bagaimana cara merawat baterai laptop agar tidak cepat rusak?",
    "Apa perbedaan RAM DDR4 dan DDR5 untuk komputer kerja?",
]

NON_KUHP_OOS_QUESTIONS_VALID: list[str] = [
    "Bagaimana cara mengurus akta kelahiran anak yang terlambat dicatatkan di Dukcapil?",
    "Berapa batas maksimal kecepatan berkendara di jalan tol menurut peraturan lalu lintas?",
    "Bagaimana prosedur pengajuan banding pidana dan tenggat waktunya di KUHAP?",
    "Apa syarat sah perjanjian menurut Pasal 1320 KUHPerdata?",
    "Bagaimana cara lapor pelanggaran hak konsumen belanja online ke Kementerian Perdagangan?",
    "Berapa sanksi denda Perda jika merokok di kawasan tanpa rokok?",
    "Bagaimana cara membuat nasi goreng kampung yang enak di rumah?",
    "Tolong jelaskan cara kerja algoritma binary search secara singkat.",
]


# ---------------------------------------------------------------------------
# 4. Multi-Turn Legal Conversations (Stage 2 — 2-turn & 3-turn)
# Directly trains natural multi-turn follow-up without repeating Turn 1!
# ---------------------------------------------------------------------------
MULTI_TURN_LEGAL_SPECS: list[dict[str, Any]] = [
    # Pattern 1: Variant / Topic Shift Follow-Up (fixes Turn A3!)
    {
        "split": "train",
        "pattern": "variant_shift",
        "history": [
            (
                "Apa perbedaan pencurian dan penggelapan menurut KUHP?",
                {
                    "status": "supported",
                    "summary": (
                        "Pada pencurian, barang belum berada di tangan pelaku dan niat memiliki sudah ada saat "
                        "barang diambil; sedangkan pada penggelapan, barang sudah dikuasai pelaku bukan karena "
                        "tindak pidana lalu niat memiliki muncul belakangan."
                    ),
                    "reason": "Penjelasan Pasal 486 membedakan keduanya dari penguasaan barang awal dan saat timbulnya niat.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau pencuriannya dilakukan dengan kekerasan atau ancaman kekerasan bagaimana aturannya?",
        "gold_ids": [
            "rag-v2:article:479:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-479:ayat-1:part-1",
        ],
        "status": "supported",
        "summary": (
            "Jika pencurian didahului, disertai, atau diikuti kekerasan atau ancaman kekerasan terhadap orang, "
            "hal itu masuk pencurian dengan pemberatan dalam Pasal 479 ayat (1) KUHP. Kekerasan tersebut "
            "digunakan untuk mempersiapkan atau mempermudah pencurian, atau agar pelaku tetap menguasai barang "
            "saat tertangkap tangan."
        ),
        "reason": (
            "Penjelasan Pasal 479 ayat (1) menekankan bahwa unsur pemberatnya adalah kekerasan atau ancaman "
            "kekerasan terhadap orang, baik sebelum, pada saat, maupun sesudah pencurian."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "variant_shift",
        "history": [
            (
                "Apa perbedaan pencurian dan penggelapan menurut KUHP?",
                {
                    "status": "supported",
                    "summary": (
                        "Pencurian terjadi saat barang belum di tangan pelaku dan niat memiliki ada ketika diambil, "
                        "sedangkan penggelapan terjadi saat barang sudah dikuasai bukan karena tindak pidana lalu "
                        "dimiliki secara melawan hukum."
                    ),
                    "reason": "Penjelasan Pasal 486 membedakan penguasaan nyata awal dan waktu timbulnya niat.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau pencuriannya terjadi malam hari di rumah atau membobol pintu, pasal mana yang mengatur?",
        "gold_ids": [
            "rag-v2:article:477:ayat-1:part-1",
            "rag-v2:article:477:ayat-2:part-2",
        ],
        "status": "supported",
        "summary": (
            "Pencurian pada malam hari di rumah atau pekarangan tertutup, atau dengan merusak/membongkar, "
            "termasuk pencurian dengan pemberatan dalam Pasal 477 ayat (1) KUHP dengan ancaman penjara paling "
            "lama 7 tahun atau denda kategori V. Bila pencurian pada ayat (1) huruf e disertai cara pada huruf f "
            "dan huruf g, Pasal 477 ayat (2) mengancam pidana penjara paling lama 9 tahun."
        ),
        "reason": (
            "Pasal 477 mengatur keadaan dan cara pemberat khusus dalam pencurian yang membedakannya dari "
            "pencurian biasa maupun penggelapan."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "variant_shift",
        "history": [
            (
                "Apa isi Pasal 458 KUHP tentang pembunuhan?",
                {
                    "status": "supported",
                    "summary": "Pasal 458 ayat (1) mengancam perbuatan merampas nyawa orang lain dengan penjara paling lama 15 tahun.",
                    "reason": "Pembunuhan mengandung unsur kesengajaan menghendaki kematian korban.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau pembunuhannya sudah direncanakan sebelumnya beda lagi ancamannya?",
        "gold_ids": ["rag-v2:article:459:body:part-1"],
        "status": "supported",
        "summary": (
            "Ya, berbeda. Jika perampasan nyawa dilakukan dengan rencana terlebih dahulu, perbuatan itu masuk "
            "pembunuhan berencana dalam Pasal 459 KUHP dengan ancaman pidana mati, penjara seumur hidup, atau "
            "penjara paling lama 20 tahun."
        ),
        "reason": (
            "Unsur 'dengan rencana terlebih dahulu' pada Pasal 459 memperberat ancaman dibanding pembunuhan biasa."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "variant_shift",
        "history": [
            (
                "Berapa ancaman pidana penganiayaan biasa di KUHP?",
                {
                    "status": "supported",
                    "summary": "Berdasarkan Pasal 466 ayat (1) KUHP, penganiayaan biasa diancam penjara paling lama 2 tahun 6 bulan atau denda paling banyak kategori III.",
                    "reason": "Pasal 466 ayat (1) mengatur bentuk dasar tindak pidana penganiayaan.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Bagaimana kalau penganiayaannya sampai bikin korban luka berat atau meninggal?",
        "gold_ids": [
            "rag-v2:article:466:ayat-2:part-2",
            "rag-v2:article:466:ayat-3:part-3",
        ],
        "status": "supported",
        "summary": (
            "Ancamannya meningkat sesuai akibatnya. Menurut Pasal 466 ayat (2), jika penganiayaan mengakibatkan "
            "luka berat, ancaman pidananya penjara paling lama 5 tahun; sedangkan jika mengakibatkan matinya "
            "orang, Pasal 466 ayat (3) mengancam penjara paling lama 7 tahun."
        ),
        "reason": (
            "Pasal 466 ayat (2) dan ayat (3) memperberat ancaman pidana apabila penganiayaan menimbulkan "
            "akibat luka berat atau kematian."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "variant_shift",
        "history": [
            (
                "Bagaimana aturan pencemaran nama baik secara lisan di KUHP?",
                {
                    "status": "supported",
                    "summary": "Pasal 433 ayat (1) mengancam pencemaran lisan dengan penjara paling lama 9 bulan atau denda kategori II.",
                    "reason": "Unsurnya menuduhkan suatu hal secara lisan agar diketahui umum.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau dilakukan lewat tulisan atau gambar yang disebar di tempat umum bagaimana? Ada pengecualiannya?",
        "gold_ids": [
            "rag-v2:article:433:ayat-2:part-2",
            "rag-v2:article:433:ayat-3:part-3",
        ],
        "status": "supported",
        "summary": (
            "Jika dilakukan dengan tulisan atau gambar yang disiarkan, dipertunjukkan, atau ditempelkan di "
            "tempat umum, Pasal 433 ayat (2) mengancam pidana penjara paling lama 1 tahun 6 bulan atau denda "
            "kategori III. Adapun pengecualiannya ada di ayat (3): tidak dipidana jika dilakukan untuk "
            "kepentingan umum atau karena terpaksa membela diri."
        ),
        "reason": (
            "Ayat (2) memperberat ancaman untuk bentuk tertulis/gambar di ruang publik, sedangkan ayat (3) "
            "menghapus pemidanaan untuk kepentingan umum atau pembelaan diri terpaksa."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "variant_shift",
        "history": [
            (
                "Apa sanksi merusak barang milik orang lain menurut KUHP?",
                {
                    "status": "supported",
                    "summary": "Pasal 521 ayat (1) mengancam perusakan barang milik orang lain dengan penjara paling lama 2 tahun 6 bulan atau denda kategori IV.",
                    "reason": "Pasal 521 ayat (1) berlaku untuk perusakan, penghancuran, atau penghilangan barang secara melawan hukum.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau kerugiannya kecil, tidak sampai Rp500.000, apakah sanksinya lebih ringan?",
        "gold_ids": ["rag-v2:article:521:ayat-2:part-2"],
        "status": "supported",
        "summary": (
            "Ya, lebih ringan. Menurut Pasal 521 ayat (2) KUHP, jika kerugian akibat perusakan tidak lebih dari "
            "Rp500.000,00 (lima ratus ribu rupiah), pelakunya diancam pidana penjara paling lama 6 bulan atau "
            "denda paling banyak kategori II."
        ),
        "reason": (
            "Pasal 521 ayat (2) memberi ancaman khusus yang lebih rendah apabila nilai kerugian tidak melebihi "
            "batas Rp500.000,00 tersebut."
        ),
        "missing_facts": [],
    },
    # Pattern 2: needs_facts -> User supplies facts -> supported
    {
        "split": "train",
        "pattern": "needs_facts_resolution",
        "history": [
            (
                "Kenalan saya meminjam motor saya lalu kabarnya dijual tanpa izin. Dia kena pasal apa?",
                {
                    "status": "needs_facts",
                    "summary": "Perbuatan ini berpotensi terkait penggelapan (Pasal 486), tetapi fakta penguasaan dan penjualannya perlu dipastikan dulu.",
                    "reason": "Pasal 486 mensyaratkan barang dikuasai bukan karena tindak pidana lalu dimiliki secara melawan hukum.",
                    "missing_facts": [
                        "Apakah motor dipinjam atas persetujuan Anda tanpa izin menjual?",
                        "Apakah benar motor sudah dijual tanpa sepengetahuan Anda?",
                    ],
                },
            )
        ],
        "question": "Iya benar, motor memang saya pinjamkan untuk dipakai 2 hari tanpa izin jual, lalu ada bukti kuitansi dia menjualnya ke orang lain.",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "status": "supported",
        "summary": (
            "Dengan keterangan tersebut, perbuatan itu bersesuaian dengan unsur tindak pidana penggelapan dalam "
            "Pasal 486 KUHP, karena motor berada dalam kekuasaannya secara sah melalui peminjaman lalu dialihkan "
            "secara melawan hukum tanpa izin pemilik. Ancaman pidananya penjara paling lama 4 tahun atau denda "
            "paling banyak kategori IV (batas maksimal dalam UU; pembuktian tetap melalui proses hukum)."
        ),
        "reason": (
            "Penjelasan Pasal 486 secara eksplisit memasukkan penjualan barang yang sudah dikuasai pelaku "
            "bukan karena tindak pidana tanpa izin pemilik sebagai unsur penggelapan."
        ),
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "needs_facts_resolution",
        "history": [
            (
                "Saya transfer uang karena seseorang mengaku pejabat dan menjanjikan proyek. Apakah itu Pasal 492?",
                {
                    "status": "needs_facts",
                    "summary": "Situasi ini mengarah ke penipuan (Pasal 492), tetapi perlu dipastikan apakah kedudukannya palsu dan proyeknya fiktif.",
                    "reason": "Pasal 492 mensyaratkan kedudukan palsu/rangkaian kebohongan dan hubungan kausal dengan penyerahan uang.",
                    "missing_facts": [
                        "Apakah pengakuan jabatannya palsu?",
                        "Apakah proyek tersebut fiktif dan membuat Anda percaya hingga mentransfer uang?",
                    ],
                },
            )
        ],
        "question": "Ternyata dia bukan pejabat instansi itu, surat tugasnya palsu, dan proyeknya fiktif. Saya transfer uang karena percaya pada klaim itu.",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "status": "supported",
        "summary": (
            "Berdasarkan fakta yang Anda sampaikan, pola perbuatan tersebut bersesuaian dengan unsur penipuan "
            "dalam Pasal 492 KUHP, karena memakai kedudukan palsu dan tipu muslihat yang menggerakkan Anda "
            "menyerahkan uang. Ancaman pidana Pasal 492 adalah penjara paling lama 4 tahun atau denda paling "
            "banyak kategori V (batas maksimal UU, bukan penetapan kesalahan)."
        ),
        "reason": (
            "Unsur kedudukan palsu/tipu muslihat dan hubungan kausal hingga korban menyerahkan barang atau uang "
            "sesuai dengan rumusan Pasal 492 dan penjelasannya."
        ),
        "missing_facts": [],
    },
    # Pattern 3: Follow-up shift to out_of_scope (must NOT hallucinate legal answer from old history!)
    {
        "split": "train",
        "pattern": "multi_turn_oos",
        "history": [
            (
                "Apa isi Pasal 486 KUHP tentang penggelapan?",
                {
                    "status": "supported",
                    "summary": "Pasal 486 mengatur penggelapan dengan ancaman penjara paling lama 4 tahun atau denda kategori IV.",
                    "reason": "Barang dikuasai pelaku bukan karena tindak pidana lalu dimiliki secara melawan hukum.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau begitu bagaimana prosedur membuat laporan ke polisi dan syarat penahanan menurut KUHAP?",
        "gold_ids": [],
        "status": "out_of_scope",
        "summary": (
            "Prosedur pelaporan ke polisi dan syarat penahanan diatur dalam hukum acara pidana (KUHAP), "
            "yang berada di luar cakupan snapshot KUHP ini sehingga saya belum bisa menjawabnya dari bukti yang ada."
        ),
        "reason": "Snapshot aktif hanya memuat materi KUHP (UU 1/2023 dan perubahannya di UU 1/2026), bukan KUHAP.",
        "missing_facts": [],
    },
    {
        "split": "train",
        "pattern": "multi_turn_oos",
        "history": [
            (
                "Apa isi Pasal 492 KUHP tentang penipuan?",
                {
                    "status": "supported",
                    "summary": "Pasal 492 mengatur penipuan dengan ancaman penjara paling lama 4 tahun atau denda kategori V.",
                    "reason": "Memakai nama/kedudukan palsu, tipu muslihat, atau rangkaian kata bohong untuk menggerakkan korban.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau saya mau sekaligus menggugat ganti rugi perdata ke pengadilan negeri, biaya panjar dan tahap sidangnya bagaimana?",
        "gold_ids": [],
        "status": "out_of_scope",
        "summary": (
            "Tahapan gugatan perdata dan biaya panjar perkara di pengadilan negeri berada di luar cakupan "
            "snapshot KUHP ini, sehingga belum ada bukti yang mendukung untuk menjawabnya."
        ),
        "reason": "Materi hukum acara perdata dan biaya perkara tidak tercakup dalam snapshot KUHP.",
        "missing_facts": [],
    },
    # Validation multi-turn (uses validation-only articles 468, 493)
    {
        "split": "validation",
        "pattern": "variant_shift",
        "history": [
            (
                "Apa ancaman pidana penganiayaan berat di Pasal 468 ayat (1)?",
                {
                    "status": "supported",
                    "summary": "Pasal 468 ayat (1) mengancam penganiayaan berat dengan pidana penjara paling lama 8 tahun.",
                    "reason": "Pasal 468 ayat (1) berlaku untuk perbuatan melukai berat orang lain.",
                    "missing_facts": [],
                },
            )
        ],
        "question": "Kalau korban akhirnya meninggal karena penganiayaan berat itu, ancamannya berubah jadi berapa tahun?",
        "gold_ids": ["rag-v2:article:468:ayat-2:part-2"],
        "status": "supported",
        "summary": (
            "Jika penganiayaan berat sebagaimana dimaksud pada ayat (1) mengakibatkan kematian, Pasal 468 ayat (2) "
            "KUHP menaikkan ancaman pidananya menjadi penjara paling lama 10 tahun."
        ),
        "reason": (
            "Pasal 468 ayat (2) menetapkan pemberatan ancaman pidana apabila penganiayaan berat berujung pada kematian."
        ),
        "missing_facts": [],
    },
    {
        "split": "validation",
        "pattern": "needs_facts_resolution",
        "history": [
            (
                "Saya beli barang dari penjual tapi yang datang beda dengan pesanan. Apakah dia kena Pasal 493?",
                {
                    "status": "needs_facts",
                    "summary": "Bisa mengarah ke Pasal 493 jika penjual sengaja menipu soal jenis/sifat/jumlah barang, bukan salah kirim biasa.",
                    "reason": "Pasal 493 mensyaratkan penipuan oleh penjual terhadap pembeli.",
                    "missing_facts": ["Apakah penjual sengaja menipu tentang barang yang diserahkan?"],
                },
            )
        ],
        "question": "Iya, penjual sengaja menukar barang asli yang saya pesan dengan barang lain yang kualitasnya jauh di bawah kesepakatan.",
        "gold_ids": ["rag-v2:article:493:body:part-1"],
        "status": "supported",
        "summary": (
            "Dengan keterangan tersebut, perbuatan penjual bersesuaian dengan unsur Pasal 493 KUHP, yaitu "
            "penjual yang menipu pembeli dengan menyerahkan barang lain selain yang ditentukan atau menipu "
            "mengenai keadaan/sifat barang. Ancaman pidananya penjara paling lama 2 tahun atau denda paling "
            "banyak kategori IV (batas maksimal UU)."
        ),
        "reason": (
            "Pasal 493 huruf a dan b mencakup penyerahan barang lain maupun penipuan mengenai keadaan atau "
            "sifat barang dalam transaksi jual beli."
        ),
        "missing_facts": [],
    },
]


# ---------------------------------------------------------------------------
# 5. Stage 1 Intent Router & Semantic Query Rewrite Specs (task_type="router")
# ---------------------------------------------------------------------------
ROUTER_SMALL_TALK_TRAIN: list[tuple[str, str]] = [
    ("Halo", "Halo! Ada pertanyaan seputar KUHP yang ingin Anda tanyakan hari ini?"),
    ("Halo!", "Halo! Silakan tanyakan pasal atau topik KUHP yang ingin Anda pahami."),
    ("Hai", "Hai! Ada materi KUHP yang bisa saya bantu jelaskan?"),
    ("Hai asisten", "Hai! Silakan tuliskan pertanyaan atau nomor pasal KUHP yang ingin Anda cari."),
    ("Selamat pagi", "Selamat pagi! Ada topik atau pasal KUHP yang ingin dibahas?"),
    ("Selamat siang", "Selamat siang! Silakan tanyakan hal seputar KUHP yang ingin Anda ketahui."),
    ("Selamat sore", "Selamat sore! Ada pertanyaan mengenai ketentuan KUHP yang bisa saya bantu?"),
    ("Selamat malam", "Selamat malam! Silakan sampaikan pertanyaan Anda seputar materi KUHP."),
    ("Assalamualaikum", "Waalaikumsalam! Ada pertanyaan seputar KUHP yang bisa saya bantu hari ini?"),
    ("Pagi", "Pagi! Silakan ketik pertanyaan atau pasal KUHP yang ingin Anda cek."),
    ("Permisi", "Halo, silakan! Ada pertanyaan seputar KUHP yang ingin Anda tanyakan?"),
    ("Tes", "Halo, saya siap membantu. Silakan ajukan pertanyaan seputar materi KUHP."),
    ("Test 123", "Halo! Koneksi lancar dan saya siap membantu pertanyaan seputar KUHP."),
    ("Apa kabar?", "Baik, terima kasih! Ada topik atau pasal KUHP yang ingin Anda tanyakan?"),
    ("Terima kasih banyak", "Sama-sama! Jika ada pertanyaan lain seputar KUHP, silakan tanyakan kapan saja."),
    ("Makasih ya penjelasannya", "Sama-sama, senang bisa membantu! Kabari jika masih ada yang ingin ditanyakan."),
    ("Thanks!", "Sama-sama! Silakan tanyakan lagi bila ada materi KUHP lain yang ingin dicari."),
    ("Oke siap, paham sekarang", "Baik, senang mendengarnya! Silakan bertanya lagi jika ada topik KUHP lain."),
    ("Sip, jelas banget", "Senang bisa membantu! Jika ada pertanyaan lanjutan, silakan tulis saja."),
    ("Sampai jumpa", "Sampai jumpa! Silakan kembali kapan pun ada pertanyaan seputar KUHP."),
    ("Dadah", "Sampai jumpa! Semoga informasinya bermanfaat."),
    ("Halo bro", "Halo! Ada pertanyaan tentang pasal atau aturan KUHP yang ingin Anda cek?"),
    ("Hi", "Hai! Silakan sampaikan pertanyaan Anda seputar KUHP."),
    ("Good morning", "Selamat pagi! Silakan tanyakan materi KUHP yang ingin Anda pahami."),
    ("Mantap, terima kasih", "Terima kasih kembali! Silakan lanjut bertanya jika masih ada topik KUHP lain."),
    ("Baik, mengerti", "Baik! Jika masih ada pasal atau situasi lain yang ingin ditanyakan, silakan tulis saja."),
    ("Oke makasih infonya", "Sama-sama! Semoga informasinya membantu."),
    ("Siap, lanjut nanti ya", "Baik, silakan kembali kapan saja bila butuh informasi seputar KUHP."),
]

ROUTER_SMALL_TALK_VALID: list[tuple[str, str]] = [
    ("Halo admin", "Halo! Silakan ajukan pertanyaan seputar ketentuan KUHP yang ingin Anda ketahui."),
    ("Makasih banyak atas bantuannya", "Sama-sama! Silakan bertanya lagi jika ada topik KUHP lain yang ingin dibahas."),
    ("Oke paham, terima kasih", "Sama-sama, senang bisa membantu!"),
    ("Selamat malam, permisi", "Selamat malam! Ada pertanyaan mengenai KUHP yang bisa saya bantu?"),
]

ROUTER_ASSISTANT_INFO_TRAIN: list[tuple[str, str]] = [
    (
        "Halo, kamu bisa bantu apa saja?",
        "Halo! Saya Asisten Hukum KUHP Lokal. Saya dapat membantu mencari dan menjelaskan pasal, unsur, maupun ketentuan yang tercakup dalam snapshot KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Saya bersifat informatif, tidak menetapkan kesalahan seseorang, dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Kamu siapa?",
        "Saya Asisten Hukum KUHP Lokal, asisten informasi untuk membantu memahami materi dalam snapshot RAG KUHP lokal (tanggal snapshot 2026-12-15, berlaku mulai 2026-01-02). Saya bukan pengganti nasihat ahli hukum dan tidak menentukan kesalahan seseorang.",
    ),
    (
        "Hai, ini aplikasi apa ya?",
        "Hai! Ini adalah Asisten Hukum KUHP Lokal yang membantu Anda mencari dan memahami isi ketentuan dalam snapshot RAG KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02). Jawaban bersifat informatif dan tidak menggantikan nasihat ahli hukum.",
    ),
    (
        "Cakupan hukum apa saja yang kamu miliki?",
        "Saya hanya mencakup materi dalam snapshot RAG KUHP lokal bertanggal 2026-12-15 (berlaku mulai 2026-01-02). Cakupan ini tidak meliputi seluruh hukum pidana Indonesia atau peraturan di luar snapshot.",
    ),
    (
        "Data KUHP yang dipakai sampai tanggal berapa?",
        "Saya menggunakan snapshot RAG KUHP lokal bertanggal 2026-12-15 untuk materi yang berlaku mulai 2026-01-02. Ketentuan di luar cakupan atau sesudah tanggal snapshot tidak tercakup.",
    ),
    (
        "Apakah kamu bisa menentukan seseorang pasti bersalah atau memberi nasihat hukum pribadi?",
        "Tidak. Saya hanya memberikan informasi berdasarkan snapshot RAG KUHP lokal. Saya tidak menetapkan kesalahan atau putusan untuk seseorang dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Kamu bisa cari pasal berdasarkan cerita sehari-hari nggak?",
        "Bisa. Anda dapat bertanya dengan bahasa sehari-hari maupun menyebut nomor pasal tertentu selama materinya ada di snapshot RAG KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02). Jika bukti tidak cukup atau di luar cakupan, saya akan menyampaikannya.",
    ),
    (
        "Apa keterbatasan asisten ini?",
        "Keterbatasan utama saya adalah cakupan hanya terbatas pada snapshot RAG KUHP lokal bertanggal 2026-12-15 (berlaku mulai 2026-01-02) dan tidak mencakup seluruh hukum pidana Indonesia. Selain itu, saya tidak menetapkan kesalahan atau menggantikan nasihat ahli hukum.",
    ),
    (
        "Apakah kamu terhubung ke internet untuk mencari peraturan terbaru?",
        "Saya bekerja berdasarkan snapshot RAG KUHP lokal bertanggal 2026-12-15 (materi berlaku mulai 2026-01-02), jadi saya hanya menjawab dari materi dalam snapshot tersebut dan tidak mencakup seluruh hukum pidana Indonesia.",
    ),
    (
        "Halo! Tolong perkenalkan dirimu singkat saja.",
        "Halo! Saya Asisten Hukum KUHP Lokal. Saya membantu menjelaskan materi pada snapshot RAG KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02) secara informatif, bukan sebagai pengganti ahli hukum.",
    ),
    (
        "Bisa bantu apa aja di sini?",
        "Saya dapat membantu menemukan dan menjelaskan pasal serta ketentuan dalam snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15). Perlu diingat, informasi ini tidak menentukan kesalahan seseorang dan bukan nasihat hukum pribadi.",
    ),
    (
        "Kamu memakai KUHP lama atau KUHP baru?",
        "Saya merujuk pada snapshot RAG KUHP lokal bertanggal 2026-12-15 dengan materi yang berlaku mulai 2026-01-02. Cakupan ini tidak meliputi seluruh hukum pidana Indonesia.",
    ),
    (
        "Apakah jawabanmu bisa dijadikan putusan hukum resmi?",
        "Tidak. Saya hanya alat informasi untuk memahami materi pada snapshot RAG KUHP lokal (2026-12-15). Saya tidak menetapkan kesalahan atau putusan dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Siapa nama asisten ini dan apa fungsinya?",
        "Nama saya Asisten Hukum KUHP Lokal. Fungsi saya memberi informasi dan membantu memahami materi dalam snapshot RAG KUHP lokal (berlaku mulai 2026-01-02, snapshot 2026-12-15), tanpa menggantikan nasihat ahli hukum.",
    ),
]

ROUTER_ASSISTANT_INFO_VALID: list[tuple[str, str]] = [
    (
        "Hai, bisa jelaskan tugasmu di sini apa?",
        "Hai! Saya Asisten Hukum KUHP Lokal. Tugas saya membantu memberi informasi dan menjelaskan materi yang ada dalam snapshot RAG KUHP lokal (snapshot 2026-12-15, berlaku mulai 2026-01-02), bukan menggantikan ahli hukum.",
    ),
    (
        "Apa saja batasan kemampuan asisten hukum ini?",
        "Saya hanya merujuk pada snapshot RAG KUHP lokal bertanggal 2026-12-15 (materi berlaku mulai 2026-01-02), tidak mencakup seluruh hukum pidana Indonesia, tidak menetapkan kesalahan seseorang, dan bukan pengganti nasihat ahli hukum.",
    ),
    (
        "Halo, apakah kamu bisa dipakai untuk konsultasi perkara pribadi?",
        "Halo! Saya hanya memberikan informasi umum berdasarkan snapshot RAG KUHP lokal (2026-12-15). Saya tidak menetapkan kesalahan atau putusan dan bukan pengganti konsultasi dengan ahli hukum.",
    ),
]

ROUTER_OOS_TRAIN: list[str] = [
    "Tolong berikan resep nasi goreng spesial yang enak.",
    "Bagaimana cara membuat kue brownies kukus tanpa oven?",
    "Rekomendasikan hotel murah dekat Malioboro Yogyakarta.",
    "Buatkan script Python untuk scraping harga saham.",
    "Berapa hasil integral dari x kuadrat dx?",
    "Bagaimana cara menurunkan demam tinggi pada anak di rumah?",
    "Siapa pencetak gol terbanyak Liga Inggris musim lalu?",
    "Tolong buatkan caption Instagram untuk promosi kedai kopi.",
    "Bagaimana cara mengurus perpanjangan SIM C yang sudah mati?",
    "Berapa denda tilang tidak memakai helm menurut UU Lalu Lintas?",
    "Bagaimana cara melaporkan SPT Tahunan pajak orang pribadi lewat DJP Online?",
    "Apa syarat mengurus sertifikat hak milik tanah di BPN?",
    "Bagaimana pembagian hak waris anak menurut KUHPerdata?",
    "Bagaimana cara menghitung uang pesangon PHK menurut UU Ketenagakerjaan?",
    "Bagaimana prosedur pembuatan paspor elektronik di kantor imigrasi?",
    "Apa syarat mengajukan gugatan perceraian di pengadilan agama?",
    "Kalau membuang sampah di sungai kena denda Perda berapa?",
    "Bagaimana cara mengatasi laptop lemot di Windows 11?",
    "Tolong terjemahkan paragraf bahasa Inggris ini ke bahasa Jepang.",
    "Bagaimana cara budidaya ikan lele di kolam terpal?",
    "Apa perbedaan investasi reksadana pasar uang dan obligasi?",
    "Bagaimana prosedur balik nama STNK kendaraan bermotor?",
    "Tolong buatkan surat lamaran kerja untuk posisi data analyst.",
    "Bagaimana cara mengajukan KPR subsidi rumah pertama?",
    "Apakah cuaca Jakarta besok akan hujan deras?",
    "Bagaimana cara mereset password akun Gmail yang lupa?",
    "Apa syarat mendaftar beasiswa LPDP tahun depan?",
    "Bagaimana cara memperbaiki rem cakram motor yang berbunyi?",
    "Bagaimana cara membuat perjanjian sewa menyewa ruko secara perdata?",
    "Bagaimana prosedur praperadilan dalam KUHAP?",
]

ROUTER_OOS_VALID: list[str] = [
    "Tolong kasih resep soto ayam lamongan yang gurih.",
    "Bagaimana cara mengurus penggantian KTP elektronik yang hilang?",
    "Berapa tarif pajak kendaraan bermotor progresif di daerah?",
    "Tolong buatkan contoh kode SQL untuk join tiga tabel.",
    "Bagaimana cara mendaftarkan BPJS Kesehatan mandiri lewat aplikasi?",
    "Apa tips itinerary liburan tiga hari di Bali?",
]

# Legal single-turn semantic query rewrites (NO invented Pasal numbers when user didn't state one!)
ROUTER_LEGAL_SINGLE_TRAIN: list[tuple[str, str]] = [
    ("Kalau ada orang mencuri handphone di meja kafe, kena aturan apa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Seseorang mencuri HP milik temannya, ancaman hukumannya berapa?", "pencurian mengambil barang milik orang lain pidana penjara denda"),
    ("Apa pasal KUHP tentang pencurian biasa?", "pencurian mengambil barang milik orang lain melawan hukum"),
    ("Bagaimana aturan pencurian yang dilakukan malam hari di dalam rumah?", "pencurian malam hari dalam rumah pekarangan tertutup pemberatan"),
    ("Kalau pencurian dilakukan sambil membobol pintu atau merusak gembok bagaimana?", "pencurian dengan merusak membongkar kunci palsu pemberatan"),
    ("Pencurian dengan kekerasan atau todongan senjata masuk aturan apa?", "pencurian dengan kekerasan ancaman kekerasan terhadap orang"),
    ("Kalau barang yang dicuri nilainya kecil atau ringan, bagaimana ketentuannya?", "pencurian ringan harga barang nilai kecil"),
    ("Teman saya meminjam motor saya lalu menjualnya tanpa izin. Dia kena pasal apa dan berapa tahun penjara?", "penggelapan memiliki barang milik orang lain dalam kekuasaan bukan karena tindak pidana"),
    ("Barang yang dititipkan ke seseorang malah digadaikan tanpa persetujuan pemilik, masuk delik apa?", "penggelapan barang dalam kekuasaan bukan tindak pidana dimiliki melawan hukum"),
    ("Apa beda pencurian dan penggelapan menurut KUHP?", "perbedaan pencurian dan penggelapan penguasaan barang niat memiliki"),
    ("Saya ditipu orang yang memakai nama palsu dan rangkaian kebohongan agar menyerahkan uang.", "penipuan memakai nama palsu kedudukan palsu tipu muslihat rangkaian kata bohong menyerahkan barang"),
    ("Apakah berbohong saja sudah otomatis termasuk tindak pidana penipuan?", "penipuan tipu muslihat rangkaian kata bohong hubungan kausal menggerakkan korban"),
    ("Penjual menipu pembeli dengan mengganti jenis atau mengurangi jumlah barang pesanan.", "penjual menipu pembeli menyerahkan barang lain keadaan sifat banyaknya barang"),
    ("Seseorang memaksa orang lain menyerahkan uang dengan ancaman kekerasan fisik.", "pemerasan memaksa dengan kekerasan ancaman kekerasan menyerahkan barang"),
    ("Bagaimana aturan KUHP tentang mengancam akan menyebarkan rahasia agar diberi uang?", "pengancaman memaksa dengan ancaman pencemaran membuka rahasia"),
    ("Apa ketentuan KUHP tentang tindak pidana pembunuhan?", "pembunuhan merampas nyawa orang lain kesengajaan"),
    ("Bagaimana hukuman jika pembunuhan dilakukan dengan rencana terlebih dahulu?", "pembunuhan berencana rencana terlebih dahulu merampas nyawa orang lain"),
    ("Kalau seseorang memukul orang lain hingga luka ringan atau memar kena apa?", "penganiayaan pidana penjara denda"),
    ("Bagaimana jika penganiayaan menyebabkan korban mengalami luka berat?", "penganiayaan mengakibatkan luka berat penganiayaan berat"),
    ("Bagaimana jika penganiayaan dilakukan dengan perencanaan lebih dahulu?", "penganiayaan dengan rencana lebih dahulu"),
    ("Seseorang menghancurkan atau merusak kendaraan milik orang lain secara sengaja.", "merusak menghancurkan membuat tidak dapat dipakai barang milik orang lain"),
    ("Bagaimana jika kerusakan barang milik orang lain nilainya di bawah 500 ribu rupiah?", "merusak barang kerugian nilai tidak lebih dari lima ratus ribu rupiah"),
    ("Seseorang menuduh orang lain di depan umum sehingga mencemarkan nama baiknya.", "pencemaran menyerang kehormatan nama baik menuduhkan suatu hal diketahui umum"),
    ("Bagaimana jika penghinaan atau pencemaran dilakukan lewat tulisan atau gambar di tempat umum?", "pencemaran tertulis tulisan gambar disiarkan ditempelkan tempat umum"),
    ("Kapan perbuatan menuduh seseorang tidak dipidana pencemaran nama baik?", "pencemaran tidak dipidana kepentingan umum terpaksa membela diri"),
    ("Memalsukan surat atau dokumen fotokopi yang menimbulkan hak atau bukti masuk pidana apa?", "membuat secara tidak benar memalsu surat menimbulkan hak perikatan bukti"),
    ("Apa sanksi membeli atau menjual barang yang diketahui hasil curian?", "penadahan membeli menjual mengambil keuntungan benda berasal dari tindak pidana"),
    ("Bagaimana aturan korupsi yang merugikan keuangan negara di KUHP baru?", "melawan hukum memperkaya diri sendiri orang lain korporasi merugikan keuangan negara"),
    ("Apa aturan KUHP tentang memiliki atau menyimpan narkotika tanpa hak?", "tanpa hak memiliki menyimpan menguasai menyediakan narkotika"),
    ("Apa sanksi memproduksi atau mengedarkan narkotika golongan I menurut KUHP?", "tanpa hak memproduksi mengimpor mengekspor menyalurkan narkotika"),
    ("Seseorang memaksa orang lain melakukan sesuatu dengan ancaman kekerasan.", "melawan hukum memaksa orang lain melakukan tidak melakukan membiarkan sesuatu kekerasan ancaman"),
    ("Masuk paksa ke rumah atau pekarangan tertutup orang lain tanpa izin kena aturan apa?", "memaksa masuk rumah ruangan pekarangan tertutup tanpa hak tidak segera pergi"),
    ("Kelalaian mengemudi yang mengakibatkan orang lain meninggal dunia diatur bagaimana?", "kealpaan mengakibatkan matinya orang lain kematian"),
    ("Apa definisi barang dalam KUHP, apakah data elektronik termasuk?", "pengertian barang benda berwujud tidak berwujud data program komputer"),
    ("Apa yang dimaksud dengan korporasi menurut KUHP?", "pengertian korporasi kumpulan terorganisasi orang kekayaan badan hukum"),
    ("Bagaimana aturan percobaan tindak pidana dalam KUHP?", "percobaan tindak pidana niat permulaan pelaksanaan tidak selesai"),
    ("Apa yang dimaksud pembelaan terpaksa dalam KUHP?", "pembelaan terpaksa serangan melawan hukum tidak dipidana"),
    ("Bagaimana kategori pidana denda I sampai VIII diatur di KUHP?", "pidana denda kategori besaran nominal rupiah"),
    ("Kapan suatu tindak pidana dianggap dilakukan oleh penyertaan atau turut serta?", "penyertaan turut serta melakukan menganjurkan membantu tindak pidana"),
    ("Halo, mau tanya dong apa isi Pasal 492?", "Pasal 492"),
    ("Halo, bisa jelaskan Pasal 486 KUHP?", "Pasal 486 KUHP"),
    ("Apa isi Pasal 458 ayat (1) dan (2)?", "Pasal 458 ayat (1) ayat (2)"),
    ("Jelaskan ketentuan Pasal 466 KUHP.", "Pasal 466 KUHP"),
    ("Tolong bacakan bunyi Pasal 459.", "Pasal 459"),
    ("Apa perbedaan Pasal 482 dan Pasal 483 KUHP?", "Pasal 482 Pasal 483 KUHP pemerasan pengancaman"),
    ("Halo, kalau seseorang membohongi orang lain supaya mau meminjamkan uang apakah bisa dipidana?", "penipuan tipu muslihat rangkaian kata bohong menggerakkan orang memberi utang"),
    ("Selamat siang, mau tanya aturan KUHP soal perbuatan merusak properti tetangga.", "merusak menghancurkan barang milik orang lain melawan hukum"),
    ("Apakah anak di bawah umur yang melakukan tindak pidana diperlakukan berbeda di KUHP?", "pertanggungjawaban pidana anak batas usia"),
    ("Bagaimana ketentuan pidana tambahan berupa pencabutan hak tertentu di KUHP?", "pidana tambahan pencabutan hak tertentu"),
    ("Bagaimana aturan jika seseorang melakukan perbuatan karena daya paksa atau keadaan darurat?", "daya paksa keadaan darurat tidak dipidana alasan pembenar pemaaf"),
]

ROUTER_LEGAL_SINGLE_VALID: list[tuple[str, str]] = [
    ("Seseorang melukai orang lain secara berat dengan sengaja, aturan apa yang relevan?", "melukai berat orang lain penganiayaan berat"),
    ("Kalau penjual curang mengurangi timbangan barang yang dibeli pelanggan, kena aturan apa?", "penjual menipu pembeli keadaan sifat banyaknya barang"),
    ("Apa ketentuan KUHP soal perbuatan curang yang menimbulkan kerugian ekonomi?", "perbuatan curang kerugian ekonomi pengakuan palsu"),
    ("Halo, boleh jelaskan Pasal 468 KUHP?", "Pasal 468 KUHP"),
    ("Apa isi Pasal 493?", "Pasal 493"),
    ("Kalau ada orang menipu dengan menjual barang berbeda dari yang dipesan pembeli?", "penjual menipu pembeli menyerahkan barang lain selain yang ditentukan"),
    ("Bagaimana aturan KUHP tentang kealpaan yang menimbulkan luka berat?", "kealpaan mengakibatkan luka berat"),
    ("Apa syarat pengaduan dalam delik aduan menurut KUHP?", "tindak pidana aduan pengaduan korban batas waktu"),
]

# Legal multi-turn router rewrites (NO copying old article numbers when topic/variant shifts!)
ROUTER_LEGAL_MULTITURN_TRAIN: list[dict[str, Any]] = [
    {
        "history": [
            (
                "Apa beda pencurian dan penggelapan menurut KUHP?",
                {"status": "supported", "summary": "Penggelapan terjadi saat barang sudah dikuasai pelaku bukan karena tindak pidana, sedangkan pencurian barang belum di tangan pelaku.", "reason": "Penjelasan Pasal 486 membedakan penguasaan dan waktu niat.", "missing_facts": []},
            )
        ],
        "question": "Kalau pencuriannya nilainya kecil bagaimana aturannya?",
        "retrieval_query": "pencurian ringan nilai harga barang kecil",
    },
    {
        "history": [
            (
                "Apa beda pencurian dan penggelapan menurut KUHP?",
                {"status": "supported", "summary": "Pencurian dan penggelapan dibedakan dari penguasaan awal barang dan kapan niat memiliki timbul.", "reason": "Sesuai Penjelasan Pasal 486.", "missing_facts": []},
            )
        ],
        "question": "Kalau pencuriannya disertai kekerasan atau ancaman senjata gimana?",
        "retrieval_query": "pencurian disertai kekerasan ancaman kekerasan terhadap orang",
    },
    {
        "history": [
            (
                "Apa beda pencurian dan penggelapan menurut KUHP?",
                {"status": "supported", "summary": "Pencurian dan penggelapan dibedakan dari penguasaan barang dan waktu niat.", "reason": "Sesuai Penjelasan Pasal 486.", "missing_facts": []},
            )
        ],
        "question": "Kalau pencurian dilakukan malam hari di dalam rumah ada pemberatan nggak?",
        "retrieval_query": "pencurian pemberatan malam hari dalam rumah pekarangan tertutup",
    },
    {
        "history": [
            (
                "Apa isi Pasal 458 KUHP tentang pembunuhan?",
                {"status": "supported", "summary": "Pasal 458 mengatur pembunuhan dengan ancaman penjara paling lama 15 tahun.", "reason": "Pembunuhan mensyaratkan kesengajaan.", "missing_facts": []},
            )
        ],
        "question": "Kalau sudah direncanakan sebelumnya ancamannya jadi berapa?",
        "retrieval_query": "pembunuhan berencana rencana terlebih dahulu ancaman pidana",
    },
    {
        "history": [
            (
                "Apa ketentuan penganiayaan biasa di KUHP?",
                {"status": "supported", "summary": "Pasal 466 ayat (1) mengancam penganiayaan biasa dengan penjara paling lama 2 tahun 6 bulan.", "reason": "Bentuk dasar penganiayaan.", "missing_facts": []},
            )
        ],
        "question": "Bagaimana kalau sampai mengakibatkan luka berat atau kematian?",
        "retrieval_query": "penganiayaan mengakibatkan luka berat matinya orang",
    },
    {
        "history": [
            (
                "Apa ketentuan penganiayaan biasa di KUHP?",
                {"status": "supported", "summary": "Pasal 466 ayat (1) mengatur penganiayaan biasa.", "reason": "Bentuk dasar penganiayaan.", "missing_facts": []},
            )
        ],
        "question": "Kalau penganiayaannya direncanakan dulu gimana?",
        "retrieval_query": "penganiayaan dengan rencana lebih dahulu",
    },
    {
        "history": [
            (
                "Bagaimana aturan pencemaran nama baik lisan di KUHP?",
                {"status": "supported", "summary": "Pasal 433 ayat (1) mengancam pencemaran lisan dengan penjara paling lama 9 bulan.", "reason": "Menuduhkan suatu hal secara lisan agar diketahui umum.", "missing_facts": []},
            )
        ],
        "question": "Kalau lewat tulisan atau gambar di tempat umum?",
        "retrieval_query": "pencemaran tertulis tulisan gambar disiarkan ditempelkan tempat umum",
    },
    {
        "history": [
            (
                "Bagaimana aturan pencemaran nama baik lisan di KUHP?",
                {"status": "supported", "summary": "Pasal 433 ayat (1) mengatur pencemaran lisan.", "reason": "Menyerang kehormatan secara lisan.", "missing_facts": []},
            )
        ],
        "question": "Kapan perbuatan itu tidak dipidana?",
        "retrieval_query": "pencemaran tidak dipidana kepentingan umum terpaksa membela diri",
    },
    {
        "history": [
            (
                "Apa sanksi merusak barang milik orang lain?",
                {"status": "supported", "summary": "Pasal 521 ayat (1) mengancam perusakan barang dengan penjara paling lama 2 tahun 6 bulan.", "reason": "Merusak atau menghancurkan barang secara melawan hukum.", "missing_facts": []},
            )
        ],
        "question": "Kalau kerugiannya tidak sampai Rp500.000 bagaimana?",
        "retrieval_query": "merusak barang nilai kerugian tidak lebih dari lima ratus ribu rupiah",
    },
    {
        "history": [
            (
                "Teman saya pinjam motor lalu kabarnya dijual tanpa izin. Dia kena pasal apa?",
                {"status": "needs_facts", "summary": "Mengarah pada penggelapan, tetapi fakta penguasaan dan penjualan perlu diperjelas.", "reason": "Penggelapan mensyaratkan barang dikuasai bukan karena tindak pidana lalu dijual tanpa izin.", "missing_facts": ["Apakah motor dipinjam tanpa izin jual?", "Apakah benar sudah dijual?"]},
            )
        ],
        "question": "Iya benar, saya pinjamkan 2 hari tanpa izin jual lalu dia jual ke orang lain.",
        "retrieval_query": "penggelapan barang dikuasai bukan karena tindak pidana dijual tanpa izin pemilik",
    },
    {
        "history": [
            (
                "Apa isi Pasal 492 tentang penipuan?",
                {"status": "supported", "summary": "Pasal 492 mengatur penipuan dengan ancaman penjara paling lama 4 tahun atau denda kategori V.", "reason": "Memakai daya upaya limitatif dan hubungan kausal.", "missing_facts": []},
            )
        ],
        "question": "Kalau yang menipu itu penjual terhadap pembeli soal jumlah barang gimana?",
        "retrieval_query": "penjual menipu pembeli menyerahkan barang lain keadaan sifat banyaknya barang",
    },
    {
        "history": [
            (
                "Bagaimana aturan pemerasan di KUHP?",
                {"status": "supported", "summary": "Pasal 482 ayat (1) mengancam pemerasan dengan kekerasan atau ancaman kekerasan paling lama 9 tahun.", "reason": "Paksaan fisik/lahiriah untuk menguntungkan secara melawan hukum.", "missing_facts": []},
            )
        ],
        "question": "Kalau ancamannya bukan kekerasan fisik tapi mau menyebarkan rahasia pribadi?",
        "retrieval_query": "pengancaman memaksa dengan ancaman pencemaran membuka rahasia",
    },
    {
        "history": [
            (
                "Apa aturan KUHP tentang membeli barang curian?",
                {"status": "supported", "summary": "Pasal 591 mengatur penadahan dengan ancaman penjara paling lama 4 tahun atau denda kategori V.", "reason": "Benda berasal dari tindak pidana.", "missing_facts": []},
            )
        ],
        "question": "Selain membeli, perbuatan lain seperti menggadaikan atau menyimpan ikut kena nggak?",
        "retrieval_query": "penadahan menyewa menukarkan menerima gadai menyimpan menjual benda tindak pidana",
    },
    {
        "history": [
            (
                "Apa isi Pasal 609 tentang narkotika?",
                {"status": "supported", "summary": "Pasal 609 mengatur kepemilikan, penyimpanan, penguasaan, atau penyediaan narkotika tanpa hak.", "reason": "Berfokus pada penguasaan tanpa hak.", "missing_facts": []},
            )
        ],
        "question": "Kalau memproduksi atau mengedarkan sanksinya berbeda?",
        "retrieval_query": "memproduksi mengimpor mengekspor menyalurkan narkotika tanpa hak",
    },
]

ROUTER_LEGAL_MULTITURN_VALID: list[dict[str, Any]] = [
    {
        "history": [
            (
                "Apa ancaman pidana penganiayaan berat?",
                {"status": "supported", "summary": "Pasal 468 ayat (1) mengancam penganiayaan berat paling lama 8 tahun penjara.", "reason": "Berlaku untuk perbuatan melukai berat orang lain.", "missing_facts": []},
            )
        ],
        "question": "Kalau korbannya meninggal dunia karena penganiayaan berat itu?",
        "retrieval_query": "penganiayaan berat mengakibatkan mati kematian ancaman pidana",
    },
    {
        "history": [
            (
                "Apa aturan penipuan oleh penjual terhadap pembeli?",
                {"status": "supported", "summary": "Pasal 493 mengatur penipuan penjual soal jenis, sifat, atau jumlah barang.", "reason": "Ancaman paling lama 2 tahun atau denda kategori IV.", "missing_facts": []},
            )
        ],
        "question": "Kalau kecurangannya menyebabkan kerugian ekonomi lewat pengakuan palsu?",
        "retrieval_query": "perbuatan curang mengakibatkan kerugian ekonomi melalui pengakuan palsu",
    },
]
