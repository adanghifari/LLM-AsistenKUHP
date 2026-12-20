"""Balanced empathetic out-of-scope, real HybridRetriever lexical-trap, missing-core KUHP near-miss,
and civil-vs-criminal disambiguation data for SFT V5.

Red-team audit improvements included:
1. Natural opening diversity across all OOS replies (<20% "Saya paham/mengerti/memahami") while ALWAYS
   acknowledging the user's specific situation/topic first before calmly explaining the KUHP scope boundary.
2. Balanced keyword polarity in Stage 2 (~1:1 positive vs OOS for trap words like meminjam/pinjam/motor/utang/jual)
   so LoRA Option B learns true evidence-and-intent reasoning instead of keyword shortcuts.
3. Real HybridRetriever-mined missing-core-article near-miss rows (36 train + 6 valid) for genuine KUHP
   questions when RAG fails to retrieve the core article.
"""

from __future__ import annotations

from typing import Any


def _hist_ans(status: str, summary: str, articles: list[str] | None = None, missing: list[str] | None = None) -> dict[str, Any]:
    return {
        "status": status,
        "summary": summary,
        "reason": "",
        "missing_facts": list(missing or []),
        "sources": [{"article": art} for art in (articles or [])],
    }


# ---------------------------------------------------------------------------
# 1. Empathetic, Varied Stage 1 Router OOS (Clear Non-KUHP / Civil / KUHAP / Daily Life)
#    Every summary acknowledges the user's specific topic/situation FIRST with natural variety,
#    then explains the KUHP snapshot boundary without citing articles, URLs, or sanctions.
# ---------------------------------------------------------------------------

EMPATHETIC_ROUTER_OOS_TRAIN: list[tuple[str, str]] = [
    # --- Utang-piutang, cicilan, leasing, pinjol (Perdata murni) ---
    (
        "Saya telat bayar cicilan motor 3 bulan ke leasing, apakah saya bisa langsung masuk penjara?",
        "Soal keterlambatan cicilan motor ke leasing, gagal bayar angsuran pada dasarnya merupakan urusan perjanjian utang-piutang (perdata/pembiayaan) yang berada di luar cakupan snapshot KUHP lokal saya. Jika ada tindakan tertentu yang Anda khawatirkan menyentuh pidana—misalnya pengalihan kendaraan jaminan tanpa izin—silakan ceritakan kronologinya agar saya bantu cek di KUHP.",
    ),
    (
        "Teman saya pinjam uang Rp2 juta tapi belum bisa bayar karena baru kena PHK, apakah itu pidana?",
        "Untuk situasi utang-piutang yang tertunda karena teman Anda terkena PHK, ketidakmampuan membayar utang secara murni umumnya masuk ranah perdata (wanprestasi) di luar cakupan snapshot KUHP lokal saya. Kalau ada indikasi tipu muslihat atau kebohongan sejak awal peminjaman yang ingin dicek ketentuannya di KUHP, silakan ceritakan detailnya ya.",
    ),
    (
        "Saya gagal bayar pinjaman online karena usaha bangkrut, apakah masuk pasal KUHP?",
        "Bisa dimengerti betapa beratnya menghadapi gagal bayar pinjaman online saat usaha terpuruk. Sengketa gagal bayar utang pribadi pada umumnya termasuk ranah perdata dan aturan pembiayaan di luar cakupan snapshot KUHP lokal saya. Jika ada ancaman atau pemaksaan saat penagihan yang ingin dicek dari sisi KUHP, silakan ceritakan ya.",
    ),
    (
        "Bagaimana cara menyelesaikan utang kartu kredit yang menunggak di bank?",
        "Mengenai penyelesaian tunggakan kartu kredit di bank, langkah restrukturisasi atau negosiasi pembayaran termasuk ranah perdata dan perbankan yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Teman saya ikut arisan lalu telat setor iuran bulanan, apa ada aturannya di KUHP?",
        "Terkait peserta arisan yang telat membayar iuran bulanan, hal itu pada dasarnya merupakan urusan kesepakatan perdata antarpeserta di luar cakupan snapshot KUHP lokal ini. Namun, jika uang arisan dibawa kabur atau ada dugaan penipuan, Anda bisa ceritakan kronologinya untuk dicek ketentuannya di KUHP.",
    ),
    (
        "Apakah saya wajib bayar bunga utang yang terlalu tinggi ke rentenir?",
        "Persoalan keabsahan perjanjian utang dan besaran bunga yang memberatkan termasuk materi hukum perdata serta regulasi jasa keuangan, sehingga berada di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Bagaimana cara membuat surat perjanjian utang piutang di atas materai agar sah?",
        "Kalau Anda ingin menyusun surat perjanjian utang-piutang yang sah, syarat formal kontrak termasuk materi hukum perdata yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kreditur menaikkan denda keterlambatan cicilan secara sepihak, bagaimana aturannya?",
        "Keberatan atas kenaikan denda keterlambatan secara sepihak menyangkut isi perjanjian pembiayaan dan perlindungan konsumen keuangan, di luar cakupan snapshot KUHP lokal saya.",
    ),
    # --- Pinjam-meminjam & kerusakan/kehilangan murni tidak sengaja (Perdata) ---
    (
        "Saya pinjam motor teman lalu rusak spionnya karena jatuh sendiri di jalan licin, apakah ini masuk KUHP?",
        "Untuk motor pinjaman yang spionnya rusak karena terjatuh tidak sengaja di jalan licin, kerugian akibat kecelakaan tanpa niat merusak umumnya berkaitan dengan tanggung jawab ganti rugi perdata, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Saya meminjam laptop kantor lalu tidak sengaja ketumpahan air saat kerja, apa hukumnya?",
        "Dalam kejadian laptop kantor yang tidak sengaja ketumpahan air, kerusakan akibat ketidaksengajaan biasanya diselesaikan lewat aturan internal perusahaan atau ganti rugi perdata, bukan materi pidana dalam snapshot KUHP lokal ini.",
    ),
    (
        "Saya pinjam buku perpustakaan terus hilang di bus, apakah bisa dituntut pakai KUHP?",
        "Soal buku perpustakaan yang hilang di perjalanan, kehilangan barang pinjaman akibat ketidaksengajaan umumnya diselesaikan melalui denda atau penggantian administratif/perdata, di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Teman saya meminjam gitar saya lalu senarnya putus saat dimainkan, kena aturan apa?",
        "Kerusakan pemakaian wajar seperti senar gitar pinjaman yang putus saat dimainkan termasuk urusan kekeluargaan atau ganti rugi perdata antarpribadi, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Saya menitipkan koper di teman lalu koper itu basah karena rumahnya kebanjiran, apakah teman saya bisa diproses KUHP?",
        "Terkait koper titipan yang rusak karena rumah teman Anda kebanjiran, kerugian akibat musibah atau keadaan memaksa termasuk ranah hukum perdata, bukan ketentuan dalam snapshot KUHP lokal ini.",
    ),
    # --- Sewa-menyewa, kontrakan, kos, jual-beli wanprestasi (Perdata) ---
    (
        "Penyewa kontrakan saya telat bayar uang sewa 2 bulan dan belum mau pindah, kena pasal apa di KUHP?",
        "Menghadapi penyewa kontrakan yang menunggak sewa memang merepotkan, namun perselisihan sewa-menyewa dan tunggakan pembayaran umumnya termasuk sengketa perdata (wanprestasi) di luar cakupan snapshot KUHP lokal saya. Jika ada unsur perusakan sengaja yang ingin dicek di KUHP, silakan ceritakan detailnya ya.",
    ),
    (
        "Saya sudah bayar DP beli motor bekas tapi penjualnya membatalkan sepihak dan mengembalikan uangnya, apakah masuk pidana?",
        "Untuk pembatalan transaksi beli motor secara sepihak sementara uang muka sudah dikembalikan, sengketa seperti ini umumnya masuk wanprestasi perdata di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Pemilik kos tidak mau mengembalikan uang deposit saya padahal kamar sudah bersih, aturannya bagaimana?",
        "Mengenai uang deposit kos yang tidak dikembalikan, persoalan pengembalian jaminan sewa termasuk sengketa perjanjian perdata di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Saya beli HP bekas online tapi baterainya cepat habis padahal tidak rusak total, gimana cara menuntut penjualnya?",
        "Keluhan soal kondisi baterai HP bekas yang tidak sesuai ekspektasi termasuk ranah garansi, perlindungan konsumen, dan hukum perdata, di luar cakupan snapshot KUHP lokal ini. Jika ada indikasi keterangan palsu atau tipu muslihat yang disengaja oleh penjual, Anda bisa ceritakan detailnya untuk dicek di KUHP.",
    ),
    (
        "Kontraktor rumah saya telat menyelesaikan renovasi 3 bulan dari jadwal kontrak, apakah itu masuk KUHP?",
        "Keterlambatan penyelesaian proyek renovasi dibandingkan jadwal kontrak umumnya merupakan wanprestasi (hukum perdata), sehingga berada di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Bagaimana cara membatalkan perjanjian jual beli tanah yang sudah ditandatangani di notaris?",
        "Terkait pembatalan akta jual-beli tanah yang dibuat di notaris, prosedurnya termasuk materi hukum perdata dan kenotariatan di luar cakupan snapshot KUHP lokal ini.",
    ),
    # --- Lalu lintas, tilang, SIM/STNK, kecelakaan kecil ---
    (
        "Saya ditilang polisi karena lupa membawa SIM dan STNK, berapa besaran dendanya?",
        "Kalau urusan denda tilang karena tidak membawa SIM dan STNK, pelanggaran lalu lintas diatur tersendiri dalam undang-undang lalu lintas, di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Mobil saya tidak sengaja menyerempet spion mobil lain di parkiran mal, kena aturan KUHP berapa?",
        "Untuk senggolan spion tidak sengaja di area parkir, penyelesaiannya umumnya melalui ganti rugi perdata atau aturan lalu lintas, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau menerobos lampu merah terekam kamera ETLE, bagaimana cara bayar dendanya?",
        "Soal mekanisme dan pembayaran denda tilang elektronik ETLE, hal tersebut diatur dalam peraturan lalu lintas yang berada di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Apakah motor knalpot brong kena pasal di KUHP?",
        "Mengenai knalpot bising (brong), persyaratan teknis kendaraan bermotor dan sanksi tilangnya diatur dalam undang-undang lalu lintas, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana syarat mengurus klaim asuransi mobil setelah tabrakan ringan?",
        "Prosedur pengajuan klaim asuransi kendaraan setelah tabrakan ringan mengikuti polis asuransi dan hukum perdata, di luar cakupan snapshot KUHP lokal saya.",
    ),
    # --- Keluarga, perkawinan, waris, nafkah ---
    (
        "Suami saya sudah 6 bulan tidak memberi nafkah, bagaimana cara saya menggugat cerai?",
        "Saya memahami beratnya situasi yang Anda hadapi terkait nafkah dan rencana gugatan cerai. Prosedur perceraian dan kewajiban nafkah keluarga termasuk hukum perkawinan/perdata yang berada di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Kakak saya menguasai sertifikat tanah warisan orang tua dan belum mau membagi, apakah masuk KUHP?",
        "Terkait perselisihan pembagian tanah warisan keluarga, penetapan ahli waris dan pembagian harta peninggalan termasuk ranah hukum perdata/waris di luar cakupan snapshot KUHP lokal ini. Jika ada dugaan pemalsuan dokumen yang ingin dicek di KUHP, silakan ceritakan kronologinya ya.",
    ),
    (
        "Bagaimana syarat hukum mengadopsi anak secara resmi di Indonesia?",
        "Untuk pengangkatan anak secara resmi, syarat dan penetapannya termasuk materi hukum perdata serta perlindungan anak di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Apakah perjanjian pisah harta sebelum menikah harus dibuat di notaris?",
        "Soal pembuatan perjanjian pranikah (pisah harta), ketentuannya masuk ranah hukum perkawinan dan perdata yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    # --- Ketenagakerjaan, PHK, gaji, lembur ---
    (
        "Perusahaan menunda pembayaran gaji saya selama 2 minggu, apakah ada pasalnya di KUHP?",
        "Keterlambatan pembayaran gaji memang sangat meresahkan, namun hak upah pekerja dan sanksinya terhadap perusahaan diatur dalam hukum ketenagakerjaan, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Saya di-PHK mendadak tanpa surat peringatan dan tanpa pesangon, langkah hukumnya gimana?",
        "Saya memahami betapa beratnya menghadapi PHK mendadak tanpa pesangon. Prosedur PHK, perhitungan pesangon, dan penyelesaian perselisihan hubungan industrial diatur dalam hukum ketenagakerjaan di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Apakah perusahaan boleh memotong gaji karyawan yang telat masuk 10 menit?",
        "Mengenai keabsahan pemotongan gaji akibat keterlambatan, aturannya berada pada hukum ketenagakerjaan dan peraturan perusahaan, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Saya disuruh lembur tiap akhir pekan tapi tidak dibayar uang lembur, aturannya bagaimana?",
        "Terkait waktu kerja dan upah lembur akhir pekan yang tidak dibayar, ketentuannya diatur dalam peraturan ketenagakerjaan, bukan dalam snapshot KUHP lokal saya.",
    ),
    (
        "Kalau saya resign sebelum masa kontrak PKWT habis, apakah wajib bayar penalti?",
        "Untuk konsekuensi pengunduran diri sebelum masa kontrak PKWT berakhir, aturannya masuk hukum ketenagakerjaan di luar cakupan snapshot KUHP lokal ini.",
    ),
    # --- Hukum Acara Pidana (KUHAP) & Prosedur Penegakan Hukum ---
    (
        "Bagaimana langkah-langkah membuat laporan polisi di Polres jika saya jadi korban kejahatan?",
        "Untuk langkah pelaporan di Polres, prosedur penerimaan laporan hingga penyidikan merupakan hukum acara pidana (KUHAP) dan aturan kepolisian di luar cakupan snapshot KUHP lokal saya. Jika Anda ingin mengecek pasal perbuatan pidananya dalam KUHP, silakan ceritakan kejadiannya ya.",
    ),
    (
        "Berapa hari maksimal polisi boleh menahan tersangka sebelum dilimpahkan ke kejaksaan?",
        "Soal batas waktu penahanan tersangka oleh penyidik, ketentuannya diatur dalam hukum acara pidana (KUHAP), bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau saya ingin mencabut laporan polisi yang sudah terlanjur saya buat, prosedurnya bagaimana?",
        "Mengenai prosedur pencabutan laporan di kepolisian dan penghentian penyidikan, hal itu termasuk hukum acara pidana (KUHAP) di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Apa saja alat bukti yang sah di persidangan pidana Indonesia?",
        "Terkait jenis alat bukti yang sah di persidangan pidana, ketentuannya diatur dalam hukum acara pidana (KUHAP), bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mengajukan banding jika tidak puas dengan putusan pengadilan negeri?",
        "Untuk upaya hukum banding atas putusan pengadilan negeri, tata cara dan tenggat waktunya masuk hukum acara (KUHAP) di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Apakah saksi wajib hadir jika dipanggil penyidik, dan bagaimana prosedur pemanggilannya?",
        "Tata cara pemanggilan dan pemeriksaan saksi oleh penyidik merupakan materi hukum acara pidana (KUHAP), di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mendapatkan bantuan pengacara gratis dari LBH untuk masyarakat tidak mampu?",
        "Kalau Anda sedang mencari bantuan hukum gratis melalui LBH atau posbakum, syarat permohonannya diatur dalam peraturan bantuan hukum di luar cakupan snapshot KUHP lokal saya.",
    ),
    # --- Pajak, imigrasi, kependudukan, agraria, bisnis, lingkungan/perda ---
    (
        "Kalau saya telat lapor SPT tahunan pribadi, dendanya berapa dan bayarnya ke mana?",
        "Soal sanksi dan pembayaran denda telat lapor SPT tahunan, kewajiban perpajakan diatur dalam peraturan pajak di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "KTP dan Kartu Keluarga saya hilang beserta dompet, bagaimana cara mengurusnya lagi?",
        "Untuk mengurus ulang KTP dan Kartu Keluarga yang hilang, prosedurnya merupakan layanan administrasi kependudukan Dukcapil di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Tetangga saya sering membakar sampah plastik sore hari sampai asapnya masuk rumah, kena aturan apa?",
        "Asap pembakaran sampah plastik memang mengganggu kenyamanan, namun larangan pembakaran sampah rumah tangga umumnya diatur dalam peraturan daerah atau aturan lingkungan hidup, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mengurus IMB atau PBG sebelum merenovasi rumah tingkat dua?",
        "Mengenai pengurusan izin bangunan (PBG) sebelum renovasi rumah, hal tersebut termasuk peraturan tata ruang dan administrasi daerah di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Tetangga saya parkir mobil terus-terusan di depan garasi rumah saya, apakah masuk KUHP?",
        "Akses garasi yang terhalang parkir tetangga memang menjengkelkan, namun penertiban parkir di jalan perumahan umumnya diatur dalam peraturan lalu lintas atau peraturan daerah, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mendaftarkan merek dagang kedai kopi saya agar tidak ditiru orang lain?",
        "Untuk melindungi merek dagang kedai kopi Anda, pendaftarannya termasuk ranah hukum kekayaan intelektual (DJKI) di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Apakah saya harus punya NIB kalau cuma jualan makanan ringan di rumah secara online?",
        "Terkait kewajiban NIB untuk usaha makanan ringan rumahan, ketentuannya masuk hukum perizinan berusaha/UMKM di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mengecek keaslian sertifikat tanah SHM sebelum membeli rumah?",
        "Untuk mengecek keaslian sertifikat SHM sebelum transaksi, prosedurnya termasuk layanan pertanahan (BPN/hukum agraria) di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Berapa biaya dan syarat memperpanjang paspor yang sudah habis masa berlakunya?",
        "Soal syarat dan biaya perpanjangan paspor, aturannya merupakan layanan keimigrasian di luar cakupan snapshot KUHP lokal ini.",
    ),
    # --- Sehari-hari, non-hukum, teknologi, kesehatan, kuliner, cerita unik ---
    (
        "Tolong buatkan jadwal belajar persiapan ujian CPNS selama satu bulan dong.",
        "Persiapan ujian CPNS memang butuh jadwal belajar yang teratur, tapi peran saya khusus membantu memahami ketentuan dalam snapshot KUHP lokal sehingga belum bisa menyusun jadwal belajar umum.",
    ),
    (
        "Bagaimana cara memperbaiki laptop Windows yang sering blue screen saat dipakai kerja?",
        "Kendala blue screen di Windows memang mengganggu pekerjaan, namun karena saya khusus melayani informasi seputar snapshot KUHP lokal, saya belum bisa membantu perbaikan teknis komputer.",
    ),
    (
        "Tolong beri rekomendasi kafe tenang buat kerja di daerah Bandung selatan.",
        "Untuk rekomendasi kafe tempat kerja di Bandung selatan, topik gaya hidup dan kuliner berada di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
    ),
    (
        "Saya demam dan batuk sudah 3 hari, obat apa yang sebaiknya saya minum?",
        "Semoga demam dan batuk Anda segera membaik ya. Namun saya bukan asisten medis dan hanya membantu informasi seputar snapshot KUHP lokal, jadi sebaiknya konsultasikan langsung ke dokter atau tenaga kesehatan.",
    ),
    (
        "Apakah saham perbankan bagus dibeli untuk investasi jangka panjang tahun ini?",
        "Terkait analisis investasi saham perbankan, topik pasar modal berada di luar cakupan saya yang khusus membantu memahami materi snapshot KUHP lokal.",
    ),
    (
        "Ayam tetangga masuk ke halaman rumah saya lalu memakan tanaman cabai saya, apakah ayamnya bisa dilaporkan ke KUHP?",
        "Tanaman rusak dimakan ayam tetangga memang bikin kesal, namun norma dalam snapshot KUHP lokal berlaku untuk manusia dan korporasi, bukan hewan—masalah seperti ini biasanya diselesaikan secara musyawarah atau ganti rugi perdata di luar snapshot ini.",
    ),
    (
        "Saya makan gorengan yang sudah dibuang ke tong sampah oleh pemilik warung, apakah saya akan masuk penjara?",
        "Menarik pertanyaannya—memakan makanan yang memang sudah dibuang pemiliknya tidak memiliki ketentuan khusus dalam snapshot KUHP lokal ini, sehingga tidak ada dasar di snapshot ini untuk menyebutnya pelanggaran.",
    ),
    (
        "Kalau saya menemukan kerupuk jatuh di jalan lalu saya makan karena lapar, apakah melanggar KUHP?",
        "Soal memungut makanan yang terjatuh di jalan, kejadian sehari-hari seperti itu tidak diatur secara khusus dalam snapshot KUHP lokal saya, sehingga berada di luar cakupan informasi snapshot ini.",
    ),
    (
        "Tolong buatkan caption Instagram yang menarik untuk jualan kopi susu kekinian.",
        "Untuk pembuatan caption promosi kopi susu, penulisan konten pemasaran berada di luar cakupan saya yang khusus menjelaskan materi dalam snapshot KUHP lokal.",
    ),
    (
        "Berapa kalori dalam seporsi nasi padang rendang dan perkedel?",
        "Informasi gizi dan kalori makanan berada di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
    ),
    (
        "Tolong jelaskan perbedaan antara React dan Vue untuk pengembangan frontend web.",
        "Terkait perbandingan React dan Vue, topik pemrograman berada di luar cakupan saya yang berfokus pada informasi snapshot KUHP lokal.",
    ),
    (
        "Bagaimana tips menghadapi wawancara kerja pertama agar tidak gugup?",
        "Semoga wawancara kerja pertama Anda berjalan lancar! Namun fokus saya khusus pada materi snapshot KUHP lokal sehingga saya belum bisa memberikan tips karier atau wawancara.",
    ),
]

EMPATHETIC_ROUTER_OOS_VALID: list[tuple[str, str]] = [
    (
        "Saya telat bayar cicilan HP di paylater 2 bulan, apakah bisa langsung masuk penjara menurut KUHP?",
        "Soal tunggakan cicilan paylater, keterlambatan pembayaran utang pada dasarnya merupakan urusan perjanjian perdata dan pembiayaan di luar cakupan snapshot KUHP lokal saya. Jika ada unsur lain seperti penipuan identitas yang ingin dicek di KUHP, silakan jelaskan kronologinya ya.",
    ),
    (
        "Saya meminjam payung teman lalu tidak sengaja tertinggal di kereta, apa hukumnya di KUHP?",
        "Untuk payung pinjaman yang tidak sengaja tertinggal di kereta, kehilangan barang pinjaman murni karena lupa umumnya berkaitan dengan tanggung jawab penggantian perdata, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Pemilik kontrakan menaikkan harga sewa tiba-tiba di tengah masa kontrak, bagaimana aturannya?",
        "Keberatan atas kenaikan harga sewa di tengah masa kontrak termasuk sengketa perjanjian sewa-menyewa (hukum perdata) di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Saya kena tilang elektronik karena tidak memakai sabuk pengaman, cara cek dendanya gimana?",
        "Kalau ingin mengecek denda tilang elektronik sabuk pengaman, pelanggaran dan denda lalu lintas diatur dalam undang-undang lalu lintas, bukan dalam snapshot KUHP lokal saya.",
    ),
    (
        "Perusahaan tidak mendaftarkan saya ke BPJS Ketenagakerjaan padahal sudah kerja setahun, masuk KUHP nggak?",
        "Mengenai perusahaan yang belum mendaftarkan BPJS Ketenagakerjaan, kewajiban jaminan sosial pekerja diatur dalam undang-undang ketenagakerjaan dan jaminan sosial, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana prosedur mengajukan praperadilan jika merasa penangkapan tidak sesuai prosedur?",
        "Terkait pengajuan praperadilan atas penangkapan, mekanismenya diatur dalam hukum acara pidana (KUHAP), sehingga berada di luar cakupan snapshot KUHP lokal saya.",
    ),
    (
        "Bagaimana cara mengurus surat keterangan ahli waris di kelurahan untuk mengambil tabungan almarhum?",
        "Untuk pengurusan surat keterangan ahli waris keperluan bank, prosedurnya masuk ranah hukum perdata waris dan administrasi kependudukan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Tolong buatkan contoh surat lamaran kerja dalam bahasa Indonesia yang rapi.",
        "Untuk penulisan surat lamaran kerja, topik karier berada di luar cakupan saya yang khusus membantu memahami ketentuan dalam snapshot KUHP lokal.",
    ),
    (
        "Kucing liar masuk ke teras rumah saya dan memecahkan pot bunga, apakah bisa dituntut pidana?",
        "Pot bunga pecah ulah kucing liar memang disayangkan, namun ketentuan dalam snapshot KUHP lokal berlaku untuk manusia dan korporasi, bukan hewan liar, sehingga skenario tersebut di luar cakupan snapshot ini.",
    ),
    (
        "Apakah ada aturan di KUHP tentang cara mengganti nama di akta kelahiran?",
        "Soal prosedur perubahan nama pada akta kelahiran, aturannya termasuk hukum administrasi kependudukan dan perdata di luar cakupan snapshot KUHP lokal ini.",
    ),
]


# ---------------------------------------------------------------------------
# 2. Balanced Real HybridRetriever Lexical-Trap Stage 2 Near-Miss Hard Negatives
#    - Trimmed repetitive "meminjam X rusak" clones so trap keywords stay balanced (~1:1 with positive!).
#    - Rich opening variety across all 10 real-world domains!
# ---------------------------------------------------------------------------

LEXICAL_TRAP_OOS_TRAIN: list[tuple[str, str, str]] = [
    # --- Domain A: Pinjam-meminjam & kerusakan/kehilangan tak sengaja (16 varied, non-repetitive traps!) ---
    (
        "Saya meminjam motor teman lalu rusak parah karena jatuh sendiri di jalan licin, apakah ini pidana KUHP?",
        "Untuk kasus motor pinjaman yang rusak karena terjatuh tidak sengaja, kutipan KUHP yang muncul membahas topik lain dan tidak mengatur ganti rugi akibat kecelakaan ringan—umumnya hal ini diselesaikan secara perdata di luar cakupan snapshot KUHP lokal ini.",
        "Kerusakan barang pinjaman akibat kecelakaan tanpa unsur melawan hukum termasuk ranah perdata, dan bukti konteks membahas norma pidana yang berbeda.",
    ),
    (
        "Saya meminjam uang ke koperasi desa lalu usaha saya sepi sehingga telat bayar cicilan, apakah saya bisa dipenjara?",
        "Soal keterlambatan cicilan pinjaman koperasi karena usaha sedang sepi, kutipan KUHP yang ditemukan mengatur hal berbeda (bukan tunggakan pinjaman pribadi biasa); keterlambatan bayar utang murni merupakan urusan perdata di luar cakupan snapshot KUHP lokal ini.",
        "Tunggakan utang perorangan biasa merupakan hubungan perdata dan tidak cocok dengan ketentuan pidana khusus pada konteks.",
    ),
    (
        "Saya meminjam kamera milik teman lalu hilang dicopet orang di kereta, apakah saya kena pasal KUHP?",
        "Dalam situasi kamera pinjaman yang hilang dicopet di kereta, potongan KUHP pada konteks membahas ketentuan lain yang tidak relevan dengan tanggung jawab peminjam atas kehilangan akibat pencurian pihak ketiga; umumnya ganti ruginya diselesaikan secara perdata di luar snapshot ini.",
        "Tanggung jawab peminjam atas kehilangan akibat pencurian oleh pihak ketiga umumnya bersifat perdata, bukan unsur norma pada bukti konteks.",
    ),
    (
        "Saya pinjam helm teman terus hilang di parkiran kampus, apa hukumnya?",
        "Terkait helm pinjaman yang hilang di parkiran kampus, bukti KUHP yang tersedia membahas perkara berbeda dan tidak mengatur ganti rugi kehilangan barang pinjaman akibat dicuri orang lain, yang umumnya merupakan urusan perdata di luar snapshot KUHP lokal ini.",
        "Bukti konteks tidak membahas tanggung jawab perdata atas barang pinjaman yang hilang di tempat umum.",
    ),
    (
        "Adik saya meminjam laptop sepupu lalu layarnya retak karena tidak sengaja terinjak, kena pasal apa?",
        "Kerusakan laptop pinjaman akibat tidak sengaja terinjak bukan merupakan unsur dalam potongan KUHP yang ditemukan di konteks; persoalan ganti rugi tanpa kesengajaan seperti ini biasanya diselesaikan secara kekeluargaan atau perdata di luar snapshot ini.",
        "Kerusakan tanpa unsur kesengajaan melawan hukum berada di luar norma pidana yang tersedia dalam konteks.",
    ),
    (
        "Saya meminjam mobil rental lalu bannya bocor dan peleknya penyok karena kena lubang jalan, apa hukumnya di KUHP?",
        "Mengenai kerusakan mobil rental akibat lubang jalan, kutipan KUHP yang tersedia tidak membahas biaya perbaikan kendaraan sewaan; hal tersebut biasanya mengikuti isi perjanjian sewa (hukum perdata) di luar cakupan snapshot KUHP lokal ini.",
        "Tanggung jawab kerusakan barang sewaan diatur dalam perjanjian sewa perdata dan tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Saya pinjam uang Rp500 ribu ke teman dan baru bisa mencicil bulan depan, apakah termasuk pailit di KUHP?",
        "Bisa dimengerti jika Anda khawatir soal keterlambatan melunasi pinjaman Rp500 ribu, tetapi kutipan KUHP yang muncul tidak tepat diterapkan pada utang-piutang pribadi biasa; keterlambatan bayar utang antarpribadi merupakan urusan perdata di luar cakupan snapshot KUHP lokal ini.",
        "Utang-piutang pribadi biasa tidak boleh dipaksakan ke pasal kepailitan atau delik khusus lain dalam konteks.",
    ),
    (
        "Saya meminjam barang inventaris kantor lalu hilang saat banjir melanda rumah saya, apakah masuk pidana?",
        "Saya memahami beratnya kondisi Anda saat rumah kebanjiran hingga barang kantor ikut hilang. Bukti KUHP yang tersedia membahas topik pidana lain dan tidak mengatur kehilangan akibat bencana alam; hal tersebut biasanya diselesaikan melalui prosedur internal kantor atau perdata di luar snapshot ini.",
        "Kehilangan barang karena musibah banjir tidak memenuhi norma pidana pada bukti konteks.",
    ),
    (
        "Saya meminjam uang modal usaha ke bank lalu angsuran menunggak 2 bulan, kena sanksi KUHP apa?",
        "Terkait tunggakan angsuran kredit usaha di bank, kutipan KUHP yang muncul tidak mengatur penunggakan kredit perbankan biasa; penyelesaiannya masuk ranah perdata dan perbankan di luar cakupan snapshot KUHP lokal ini.",
        "Penunggakan cicilan kredit bank merupakan perkara perdata/perbankan, bukan objek ketentuan pada bukti konteks.",
    ),
    (
        "Saya meminjamkan motor ke saudara lalu motornya mogok di jalan, siapa yang wajib bayar bengkel menurut KUHP?",
        "Untuk pembagian biaya bengkel motor pinjaman yang mogok, kutipan KUHP dalam konteks membahas ketentuan pidana lain dan tidak mengatur biaya perawatan barang pinjaman, karena itu termasuk kesepakatan perdata di luar snapshot KUHP lokal ini.",
        "Biaya perbaikan kendaraan pinjaman termasuk kesepakatan perdata dan tidak ada pada bukti KUHP konteks.",
    ),
    (
        "Motor yang saya kredit lewat leasing hilang dicuri maling di parkiran, apakah saya tetap wajib bayar cicilan menurut KUHP?",
        "Saya memahami beratnya situasi Anda saat motor kredit hilang dicuri. Kewajiban cicilan dan klaim asuransi kendaraan kredit mengikuti isi perjanjian pembiayaan serta polis asuransi (hukum perdata), bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Kewajiban kredit dan asuransi atas kendaraan hilang diatur dalam perjanjian perdata, bukan bukti konteks.",
    ),
    (
        "Saya pinjam tenda kemping dari rental outdoor lalu ada tiang patah karena angin kencang, apa hukumnya?",
        "Soal kerusakan tenda sewaan akibat angin kencang, penggantian alat sewaan karena faktor cuaca mengikuti kesepakatan rental (hukum perdata), bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Ganti rugi barang sewaan akibat cuaca merupakan hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Saya menitipkan kunci rumah ke saudara lalu saat hujan deras jendela terbuka dan lantai kebanjiran, kena pasal KUHP?",
        "Kelalaian lupa menutup jendela pada rumah yang dititipkan hingga lantai kebanjiran umumnya diselesaikan secara kekeluargaan atau ganti rugi perdata, dan tidak cocok dengan norma pidana pada bukti konteks ini.",
        "Kelalaian ringan dalam penitipan rumah tidak cocok dengan bukti pidana pada konteks.",
    ),
    (
        "Saya telat mengembalikan mobil sewaan selama 4 jam karena macet parah di tol, apakah saya bisa diproses KUHP?",
        "Keterlambatan pengembalian mobil rental akibat kemacetan di tol merupakan urusan denda keterlambatan sesuai kontrak sewa (hukum perdata), bukan ketentuan pidana dalam bukti snapshot KUHP lokal ini.",
        "Keterlambatan pengembalian kendaraan rental karena macet merupakan urusan kontrak perdata, bukan bukti konteks.",
    ),
    (
        "Saya telat mengembalikan buku pinjaman perpustakaan daerah selama 2 bulan, apakah bisa diproses pidana KUHP?",
        "Terkait keterlambatan mengembalikan buku perpustakaan daerah, sanksi yang berlaku umumnya berupa denda administratif perpustakaan, bukan ketentuan pidana dalam bukti snapshot KUHP lokal ini.",
        "Denda keterlambatan perpustakaan bersifat administratif, bukan norma pada bukti KUHP konteks.",
    ),
    (
        "Saya meminjam uang lewat teman untuk beli bahan dagangan lalu rugi karena hujan terus, apakah itu penipuan di KUHP?",
        "Kerugian usaha dagang akibat cuaca buruk memang berat, namun kutipan KUHP yang tersedia dalam konteks membahas topik lain dan tidak mengatur kerugian dagang biasa; pelunasan modal seperti ini pada dasarnya termasuk urusan perdata di luar snapshot KUHP lokal ini.",
        "Kerugian usaha biasa tanpa tipu muslihat termasuk ranah perdata, dan bukti konteks tidak mendukung kesimpulan pidana.",
    ),
    # --- Domain B: Utang-Piutang, Kredit, Leasing, Pinjol, Bank ---
    (
        "Saya gagal bayar cicilan mobil ke perusahaan pembiayaan karena toko saya tutup, apakah langsung kena pidana KUHP?",
        "Bisa dimengerti kekhawatiran Anda saat cicilan mobil macet karena usaha tutup. Namun kutipan KUHP yang muncul membahas perkara lain; ketidakmampuan membayar cicilan pembiayaan secara murni termasuk sengketa perdata (wanprestasi) di luar cakupan snapshot KUHP lokal ini.",
        "Gagal bayar cicilan pembiayaan tanpa unsur pidana khusus merupakan perkara perdata dan tidak cocok dengan bukti konteks.",
    ),
    (
        "Teman saya punya utang Rp5 juta sudah lewat jatuh tempo tapi selalu minta waktu, apakah bisa langsung dipidana?",
        "Menagih piutang yang sudah lewat jatuh tempo memang menguji kesabaran, tetapi bukti KUHP dalam konteks membahas norma berbeda; keterlambatan pembayaran utang tanpa unsur penipuan sejak awal termasuk ranah hukum perdata di luar cakupan snapshot KUHP lokal ini.",
        "Keterlambatan pelunasan utang pribadi merupakan wanprestasi perdata, bukan unsur delik pada bukti konteks.",
    ),
    (
        "Saya jadi penjamin utang teman di bank lalu teman saya kabur, apakah saya bisa masuk penjara?",
        "Untuk posisi Anda sebagai penjamin utang saat peminjam utama tidak membayar, kutipan KUHP dalam konteks mengatur hal berbeda; tanggung jawab penjamin utang diatur dalam hukum perdata dan perjanjian kredit, bukan dalam snapshot KUHP lokal ini.",
        "Kewajiban penjamin utang merupakan perikatan perdata dan tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Debt collector menelepon saya tiap hari karena telat bayar pinjol 1 minggu, berapa batas denda pinjol menurut KUHP?",
        "Terkait batas denda dan etika penagihan pinjaman daring, hal itu diatur oleh regulasi jasa keuangan/OJK, bukan dalam bukti snapshot KUHP lokal ini. Jika ada ancaman kekerasan atau pemaksaan fisik yang ingin Anda cek di KUHP, silakan ceritakan ya.",
        "Aturan denda dan penagihan pinjol berada di regulasi keuangan, bukan dalam bukti KUHP yang tersedia.",
    ),
    (
        "Bagaimana hukumnya jika saya melunasi utang lebih cepat dari jadwal kontrak KPR tapi kena penalti bank?",
        "Soal penalti pelunasan dipercepat pada KPR, kutipan KUHP yang tersedia membahas topik berbeda karena klausul kredit bank termasuk hukum perdata dan perbankan di luar cakupan snapshot KUHP lokal ini.",
        "Klausul pelunasan kredit perbankan berada di luar materi bukti KUHP konteks.",
    ),
    (
        "Apakah jaminan BPKB bisa langsung ditarik leasing tanpa surat pengadilan saat telat bayar 1 bulan?",
        "Mengenai penarikan kendaraan jaminan leasing saat telat bayar, eksekusi jaminan fidusia diatur dalam undang-undang jaminan fidusia dan hukum perdata, bukan dalam kutipan snapshot KUHP lokal ini.",
        "Mekanisme eksekusi jaminan fidusia diatur di luar snapshot KUHP dan tidak terdapat pada bukti konteks.",
    ),
    (
        "Saya menabung di koperasi lalu koperasi terlambat mencairkan simpanan berjangka saya, pasal KUHP mana yang mengatur?",
        "Terkait keterlambatan pencairan simpanan berjangka di koperasi, kutipan KUHP dalam konteks tidak mengatur kewajiban pencairan simpanan koperasi; hal itu umumnya masuk hukum perkoperasian dan perdata di luar snapshot KUHP lokal ini.",
        "Kewajiban pencairan simpanan koperasi tidak tercakup dalam ketentuan bukti konteks.",
    ),
    (
        "Bisakah perusahaan bangkrut memohon penundaan kewajiban pembayaran utang PKPU menurut KUHP?",
        "Untuk permohonan penundaan kewajiban pembayaran utang (PKPU), prosedurnya diatur dalam undang-undang kepailitan dan hukum niaga/perdata, bukan dalam bukti KUHP pada konteks ini.",
        "Prosedur PKPU diatur dalam hukum kepailitan perdata/niaga, berbeda dari norma pidana pada bukti konteks.",
    ),
    (
        "Apakah utang almarhum orang tua otomatis wajib dibayar ahli waris menurut KUHP?",
        "Soal tanggung jawab ahli waris atas utang pewaris, pengalihan harta dan kewajiban utang termasuk materi hukum perdata/waris di luar cakupan bukti snapshot KUHP lokal ini.",
        "Kewajiban ahli waris atas utang pewaris merupakan materi hukum waris perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mengecek apakah nama saya masuk daftar hitam BI Checking atau SLIK OJK?",
        "Untuk mengecek riwayat kredit di SLIK OJK, prosedurnya merupakan layanan informasi keuangan OJK di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
        "Layanan SLIK OJK berada di ranah perbankan/keuangan, bukan bukti KUHP konteks.",
    ),
    (
        "Saya salah transfer uang Rp1 juta ke rekening orang lain lewat mobile banking, bagaimana cara mengurusnya di bank?",
        "Untuk kendala salah transfer lewat mobile banking, pelaporan dan pengembalian dana ditangani melalui layanan bank dan aturan transfer dana, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur salah transfer perbankan tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Bagaimana prosedur mengajukan permohonan pailit terhadap perusahaan yang menunggak utang ke banyak vendor?",
        "Syarat dan tata cara mengajukan permohonan pailit ke pengadilan niaga diatur dalam undang-undang kepailitan dan PKPU (hukum niaga/perdata), bukan dalam bukti KUHP pada konteks ini.",
        "Prosedur pengajuan pailit di pengadilan niaga berada di hukum kepailitan, bukan bukti konteks.",
    ),
    (
        "Saya membeli mobil secara kredit lalu ingin melakukan oper kredit resmi ke pembeli lain, bagaimana prosedurnya?",
        "Untuk melakukan oper kredit kendaraan secara resmi, prosesnya memerlukan persetujuan tertulis perusahaan pembiayaan sesuai hukum perdata dan jaminan fidusia, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur pengalihan kredit kendaraan termasuk hukum perdata/pembiayaan, bukan bukti KUHP konteks.",
    ),
    # --- Domain C: Sewa-menyewa, Kontrakan, Jual-Beli, Properti ---
    (
        "Saya menyewa ruko selama 2 tahun tapi baru 6 bulan ingin berhenti sewa, apakah uang sewa bisa diminta kembali?",
        "Soal pengembalian uang sewa jika berhenti sebelum kontrak ruko habis, kutipan KUHP yang muncul membahas topik lain; pengakhiran kontrak sewa mengikuti perjanjian sewa serta hukum perdata di luar cakupan snapshot KUHP lokal ini.",
        "Pengakhiran kontrak sewa ruko merupakan materi hukum perdata, tidak relevan dengan bukti konteks.",
    ),
    (
        "Penjual rumah tidak mau memperbaiki atap bocor setelah serah terima kunci, kena pasal KUHP berapa?",
        "Untuk sengketa atap bocor setelah serah terima rumah, kutipan KUHP dalam konteks membahas hal berbeda; tanggung jawab cacat bangunan atau garansi termasuk hukum perdata dan perjanjian jual-beli di luar snapshot KUHP lokal ini.",
        "Sengketa cacat bangunan setelah jual-beli termasuk hukum perdata dan tidak ada di bukti konteks.",
    ),
    (
        "Saya pesan katering pernikahan tapi makanannya datang telat 2 jam, apakah bisa diproses pakai KUHP?",
        "Keterlambatan layanan katering di acara penting tentu mengecewakan, namun kutipan KUHP yang tersedia membahas topik pidana lain; ketidaksesuaian waktu layanan umumnya masuk wanprestasi perdata di luar cakupan snapshot KUHP lokal ini.",
        "Keterlambatan layanan katering merupakan wanprestasi perdata, bukan norma pada bukti konteks.",
    ),
    (
        "Pembeli online membatalkan pesanan COD di depan kurir tanpa alasan jelas, kena pasal KUHP apa?",
        "Penolakan paket COD sepihak memang merugikan penjual, tetapi potongan KUHP dalam konteks tidak mengatur pembatalan COD; penyelesaiannya mengikuti aturan platform niaga dan hukum perdata di luar snapshot KUHP lokal ini.",
        "Pembatalan transaksi COD termasuk ranah perjanjian niaga dan aturan platform, bukan bukti KUHP konteks.",
    ),
    (
        "Tetangga membangun tembok batas rumah melewati tanah saya 20 sentimeter, pasal KUHP berapa yang berlaku?",
        "Terkait perselisihan batas tanah 20 sentimeter dengan tetangga, kutipan KUHP yang muncul membahas topik lain; sengketa batas kepemilikan tanah umumnya diselesaikan melalui pengukuran BPN atau gugatan perdata di luar cakupan snapshot KUHP lokal ini.",
        "Sengketa batas bidang tanah termasuk hukum agraria/perdata dan tidak cocok dengan bukti konteks.",
    ),
    (
        "Saya beli kulkas baru di toko elektronik lalu rusak setelah 3 hari tapi toko menolak tukar baru, apa hukumnya?",
        "Untuk klaim garansi kulkas baru yang ditolak toko, hak garansi dan penggantian produk cacat diatur dalam hukum perlindungan konsumen serta perdata, bukan dalam bukti snapshot KUHP lokal ini.",
        "Klaim garansi produk elektronik termasuk perlindungan konsumen dan perdata, di luar bukti KUHP konteks.",
    ),
    (
        "Saya sudah bayar booking fee apartemen tapi pengembang menunda pembangunan 2 tahun, gimana hukumnya di KUHP?",
        "Proyek apartemen yang tertunda lama memang meresahkan, namun sengketa keterlambatan serah terima properti umumnya termasuk hukum perdata/perumahan di luar bukti snapshot KUHP lokal ini. Jika ada dugaan penipuan yang disengaja, Anda bisa ceritakan kronologinya untuk dicek di KUHP.",
        "Keterlambatan pembangunan properti termasuk wanprestasi perdata dan tidak dijawab oleh bukti konteks.",
    ),
    (
        "Apakah perjanjian sewa rumah cukup pakai materai tanpa notaris menurut KUHP?",
        "Mengenai syarat formal perjanjian sewa rumah, keabsahan bentuk kontrak termasuk materi hukum perdata, bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Syarat formal kontrak sewa rumah termasuk hukum perdata dan tidak ada dalam bukti konteks.",
    ),
    (
        "Saya menjual barang lewat marketplace lalu dana saya ditahan sistem karena komplain pembeli, bagaimana hukumnya di KUHP?",
        "Untuk dana penjualan yang tertahan akibat komplain pembeli di marketplace, penyelesaian sengketa transaksi mengikuti syarat layanan platform dan hukum perdata, di luar bukti snapshot KUHP lokal ini.",
        "Mekanisme resolusi komplain marketplace berada di luar bukti KUHP konteks.",
    ),
    (
        "Saya membeli mobil bekas lalu baru tahu pajaknya menunggak 3 tahun, apakah penjual wajib menanggung menurut KUHP?",
        "Soal tanggungan pajak kendaraan bekas yang menunggak, pembagian kewajiban tersebut bergantung pada kesepakatan jual-beli (hukum perdata), bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Tanggungan pajak dalam jual-beli kendaraan termasuk kesepakatan perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Jika paket saya hilang di gudang ekspedisi, berapa ganti rugi maksimal yang wajib dibayar kurir?",
        "Untuk paket yang hilang di gudang ekspedisi, besaran ganti rugi mengikuti ketentuan layanan ekspedisi, asuransi pengiriman, dan hukum perlindungan konsumen, bukan bukti snapshot KUHP lokal ini.",
        "Ganti rugi jasa ekspedisi termasuk hukum perdata/konsumen, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah uang muka pembelian rumah bisa hangus jika pengajuan KPR ditolak bank?",
        "Terkait status uang muka pembelian rumah saat KPR ditolak bank, pengembalian atau pemotongan dana sepenuhnya mengikuti klausul perjanjian pemesanan rumah (hukum perdata), di luar bukti snapshot KUHP lokal ini.",
        "Klausul uang muka KPR merupakan hukum perdata, bukan ketentuan dalam bukti KUHP konteks.",
    ),
    (
        "Saya menitipkan motor di parkiran resmi gedung lalu helm saya hilang, apakah pengelola parkir wajib ganti menurut KUHP?",
        "Kewajiban ganti rugi pengelola parkir atas helm yang hilang di area parkir resmi termasuk hukum perlindungan konsumen dan perdata, bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Tanggung jawab perdata pengelola parkir tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Jika rumah kontrakan saya kebocoran parah karena hujan badai, siapa yang wajib memperbaiki menurut KUHP?",
        "Pembagian tanggung jawab perbaikan rumah kontrakan antara pemilik dan penyewa mengikuti perjanjian sewa serta hukum perdata, bukan bukti snapshot KUHP lokal ini.",
        "Kewajiban perbaikan rumah sewa termasuk hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Saya beli rumah lelang bank tapi penghuni lama belum mau mengosongkan rumah, prosedurnya bagaimana?",
        "Untuk pengosongan rumah hasil lelang bank yang masih dihuni, prosedurnya ditempuh melalui permohonan eksekusi ke pengadilan negeri sesuai hukum acara perdata, di luar bukti snapshot KUHP lokal ini.",
        "Eksekusi pengosongan objek lelang merupakan hukum acara perdata, bukan bukti KUHP konteks.",
    ),
    # --- Domain D: Lalu Lintas, Tilang, Jalan Raya (UU LLAJ) ---
    (
        "Saya tidak memakai helm saat naik motor ke warung dekat rumah lalu ditilang, dendanya berapa?",
        "Kalau soal besaran denda tilang tidak memakai helm, kutipan KUHP dalam konteks membahas ketentuan lain; pelanggaran helm diatur dalam undang-undang lalu lintas di luar cakupan snapshot KUHP lokal ini.",
        "Pelanggaran lalu lintas tanpa helm diatur dalam UU LLAJ, bukan dalam bukti KUHP konteks.",
    ),
    (
        "SIM A saya mati 2 minggu lalu, apakah harus bikin baru dari awal atau cukup perpanjang?",
        "Untuk SIM A yang sudah melewati masa berlaku, ketentuan penerbitan baru atau perpanjangan merupakan aturan lalu lintas dan administrasi kepolisian, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Administrasi masa berlaku SIM berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Kalau STNK mati pajak 2 tahun apakah motor boleh disita di jalan menurut KUHP?",
        "Mengenai penindakan kendaraan dengan STNK yang telat pajak saat razia, ketentuannya diatur dalam aturan lalu lintas dan pajak kendaraan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Penindakan administrasi STNK merupakan aturan lalu lintas, bukan materi pada bukti konteks.",
    ),
    (
        "Saya parkir motor sebentar di bahu jalan bertanda dilarang parkir lalu diderek petugas, aturannya bagaimana?",
        "Terkait penertiban parkir dan biaya derek di area dilarang parkir, ketentuannya diatur dalam peraturan daerah serta undang-undang lalu lintas, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Sanksi pelanggaran rambu parkir tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Apakah mobil pribadi boleh memakai lampu strobo dan sirine di jalan raya menurut KUHP?",
        "Larangan penggunaan lampu isyarat (strobo) dan sirine pada kendaraan pribadi diatur dalam undang-undang lalu lintas, bukan dalam bukti snapshot KUHP lokal ini.",
        "Ketentuan perlengkapan kendaraan bermotor diatur dalam UU LLAJ, bukan bukti KUHP konteks.",
    ),
    (
        "Saya naik motor lawan arah untuk memotong jalan lalu terekam kamera jalan, sanksinya apa?",
        "Soal sanksi berkendara melawan arus lalu lintas, pelanggaran rambu dan marka jalan diatur dalam undang-undang lalu lintas, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pelanggaran melawan arus lalu lintas tidak termasuk norma dalam bukti KUHP konteks.",
    ),
    (
        "Apakah anak usia 15 tahun boleh mengendarai sepeda motor listrik di jalan raya?",
        "Persyaratan batas usia dan izin mengemudi kendaraan listrik di jalan raya diatur dalam aturan lalu lintas dan perhubungan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Syarat usia mengemudi diatur dalam peraturan lalu lintas, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara memblokir STNK motor lama yang sudah saya jual agar tidak kena pajak progresif?",
        "Untuk memblokir STNK kendaraan lama demi menghindari pajak progresif, prosedurnya termasuk layanan administrasi Samsat dan pajak daerah di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur blokir STNK merupakan layanan administrasi kendaraan, bukan ketentuan dalam bukti konteks.",
    ),
    (
        "Truk proyek sering lewat jalan komplek melebihi batas muatan sampai aspal rusak, kena pasal KUHP mana?",
        "Pembatasan kelas jalan dan muatan kendaraan niaga diatur dalam undang-undang lalu lintas dan jalan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Aturan batas muatan jalan tidak tercakup dalam bukti KUHP yang tersedia.",
    ),
    (
        "Apakah saya boleh mengganti warna cat motor menjadi warna lain tanpa mengubah STNK?",
        "Kewajiban penyesuaian STNK saat mengganti warna kendaraan bermotor diatur dalam aturan registrasi lalu lintas dan Samsat, di luar bukti snapshot KUHP lokal ini.",
        "Registrasi perubahan warna kendaraan diatur dalam aturan lalu lintas, bukan bukti KUHP konteks.",
    ),
    # --- Domain E: Keluarga, Perkawinan, Waris, Anak ---
    (
        "Bagaimana perhitungan pembagian harta gono-gini setelah perceraian jika rumah dibeli bersama?",
        "Soal pembagian harta bersama (gono-gini) setelah perceraian, ketentuannya termasuk materi hukum perkawinan dan perdata di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pembagian harta bersama perkawinan termasuk hukum perdata dan tidak ada pada bukti KUHP konteks.",
    ),
    (
        "Apakah anak di luar nikah tetap berhak mendapat warisan dari ayah biologisnya?",
        "Terkait hubungan keperdataan dan hak waris anak, pengaturannya termasuk hukum perdata serta perkawinan di luar cakupan bukti snapshot KUHP lokal ini.",
        "Hak waris anak merupakan materi hukum perdata/waris, bukan norma pada bukti konteks.",
    ),
    (
        "Saya mau menikah siri dulu sebelum pencatatan KUA, apakah sah secara hukum negara?",
        "Mengenai keabsahan dan pencatatan perkawinan secara hukum negara, syaratnya diatur dalam undang-undang perkawinan serta hukum perdata, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Keabsahan dan pencatatan perkawinan berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Bagaimana syarat mengajukan hak perwalian anak jika kedua orang tuanya sudah meninggal?",
        "Penetapan perwalian anak melalui pengadilan agama/negeri termasuk ranah hukum perdata di luar cakupan bukti snapshot KUHP lokal ini.",
        "Penetapan perwalian anak merupakan prosedur perdata, bukan ketentuan dalam bukti konteks.",
    ),
    (
        "Orang tua membuat surat wasiat yang memberikan seluruh rumah ke satu anak saja, apakah boleh?",
        "Ketentuan mengenai batasan isi surat wasiat dan bagian mutlak ahli waris termasuk hukum perdata/waris, bukan materi dalam bukti snapshot KUHP lokal ini.",
        "Hukum wasiat dan pembagian waris tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Jika suami istri sepakat bercerai baik-baik, apakah tetap harus lewat sidang pengadilan?",
        "Tata cara perceraian meskipun atas kesepakatan bersama diatur dalam undang-undang perkawinan dan hukum acara perdata, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur perceraian tidak tercakup dalam bukti KUHP yang tersedia.",
    ),
    (
        "Bagaimana hak nafkah anak setelah orang tua bercerai jika mantan pasangan tidak mau membayar?",
        "Terkait pemenuhan dan eksekusi putusan nafkah anak pascaperceraian, ketentuannya masuk hukum perkawinan dan hukum acara perdata di luar cakupan bukti snapshot KUHP lokal ini.",
        "Kewajiban nafkah pascaperceraian merupakan materi hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah rumah warisan yang masih atas nama kakek bisa langsung dijual oleh cucunya?",
        "Untuk penjualan properti warisan yang belum dibalik nama, prosedurnya mengikuti hukum perdata waris dan aturan pertanahan BPN, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Balik nama dan penjualan tanah warisan merupakan hukum perdata/agraria, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana syarat mengajukan permohonan pengesahan perkawinan isbat nikah di pengadilan agama?",
        "Prosedur pengesahan pernikahan melalui isbat nikah termasuk ranah hukum perkawinan dan peradilan agama, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur isbat nikah termasuk hukum perkawinan, bukan bukti KUHP konteks.",
    ),
    # --- Domain F: Ketenagakerjaan, Gaji, PHK, Kantor ---
    (
        "Berapa rumus perhitungan uang pesangon dan uang penghargaan masa kerja jika kerja sudah 5 tahun?",
        "Untuk perhitungan pesangon dan uang penghargaan masa kerja 5 tahun, rumusnya diatur dalam peraturan ketenagakerjaan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Perhitungan pesangon merupakan materi hukum ketenagakerjaan, di luar bukti KUHP konteks.",
    ),
    (
        "Apakah perusahaan boleh menahan ijazah asli karyawan sebagai syarat kontrak kerja?",
        "Soal penahanan ijazah asli oleh perusahaan sebagai syarat kerja, penyelesaiannya umumnya melalui hukum ketenagakerjaan atau perselisihan perdata di luar cakupan bukti snapshot KUHP lokal ini.",
        "Ketentuan hubungan kerja dan penahanan ijazah tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Saya pekerja kontrak tapi selalu diperpanjang sampai 6 tahun tanpa diangkat tetap, aturannya bagaimana?",
        "Terkait batas waktu perjanjian kerja waktu tertentu (PKWT) dan pengangkatan karyawan tetap, ketentuannya diatur dalam undang-undang ketenagakerjaan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Aturan PKWT dan status karyawan tetap merupakan hukum ketenagakerjaan, di luar bukti konteks.",
    ),
    (
        "Apakah karyawan yang sedang sakit dengan surat dokter tetap berhak menerima gaji penuh?",
        "Hak upah pekerja selama cuti sakit dengan surat dokter diatur dalam peraturan ketenagakerjaan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Hak upah sakit karyawan tidak diatur dalam bukti KUHP yang tersedia.",
    ),
    (
        "Bagaimana cara mengadukan perusahaan yang membayar gaji di bawah UMP daerah?",
        "Untuk jalur pengaduan pelanggaran upah minimum, pengawasan dan sanksinya diatur dalam hukum ketenagakerjaan dan dinas tenaga kerja, bukan dalam bukti snapshot KUHP lokal ini.",
        "Pengawasan upah minimum berada di luar materi bukti KUHP konteks.",
    ),
    (
        "Perusahaan tidak membayarkan THR tepat waktu sebelum hari raya, apa sanksinya menurut KUHP?",
        "Kewajiban pembayaran THR dan sanksi keterlambatannya diatur dalam peraturan ketenagakerjaan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Kewajiban THR pekerja berada di luar ketentuan pada bukti KUHP konteks.",
    ),
    (
        "Bolehkah atasan memindahkan saya ke cabang luar kota secara sepihak tanpa persetujuan?",
        "Keberatan atas mutasi kerja ke luar kota mengikuti perjanjian kerja, peraturan perusahaan, dan hukum ketenagakerjaan di luar cakupan bukti snapshot KUHP lokal ini.",
        "Aturan mutasi karyawan tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Apakah karyawan kontrak yang sedang hamil boleh tidak diperpanjang kontraknya oleh perusahaan?",
        "Perlindungan pekerja perempuan yang sedang hamil dan aturan kontrak kerja diatur dalam hukum ketenagakerjaan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Perlindungan pekerja hamil merupakan materi hukum ketenagakerjaan, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mencairkan dana JHT BPJS Ketenagakerjaan setelah berhenti bekerja?",
        "Syarat dan prosedur pencairan saldo JHT setelah berhenti kerja diatur dalam peraturan jaminan sosial ketenagakerjaan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur pencairan JHT merupakan layanan jaminan sosial, bukan bukti KUHP konteks.",
    ),
    # --- Domain G: KUHAP, Prosedur Polisi, Pengadilan, Saksi, Bukti ---
    (
        "Apa syarat polisi boleh melakukan penangkapan tanpa surat perintah penangkapan?",
        "Kewenangan dan tata cara penangkapan oleh kepolisian—termasuk saat tertangkap tangan—diatur dalam hukum acara pidana (KUHAP), bukan dalam bukti snapshot KUHP lokal ini.",
        "Tata cara penangkapan merupakan hukum acara pidana (KUHAP) dan tidak ada pada bukti KUHP konteks.",
    ),
    (
        "Bagaimana prosedur mengajukan penangguhan penahanan untuk anggota keluarga yang ditahan?",
        "Saya memahami kekhawatiran Anda yang ingin mengurus penangguhan penahanan bagi keluarga. Syarat dan jaminannya diatur dalam hukum acara pidana (KUHAP), di luar cakupan bukti snapshot KUHP lokal ini.",
        "Penangguhan penahanan termasuk hukum acara pidana (KUHAP), bukan materi bukti konteks.",
    ),
    (
        "Apakah rekaman CCTV dan tangkapan layar chat WhatsApp bisa jadi alat bukti di sidang?",
        "Terkait kekuatan pembuktian rekaman CCTV dan chat elektronik di sidang, keabsahan alat bukti diatur dalam hukum acara pidana (KUHAP) dan aturan informasi elektronik, bukan dalam bukti snapshot KUHP lokal ini.",
        "Hukum pembuktian elektronik berada di luar materi bukti KUHP konteks.",
    ),
    (
        "Berapa lama batas waktu jaksa melimpahkan berkas perkara ke pengadilan setelah P21?",
        "Soal tenggat waktu pelimpahan berkas oleh penuntut umum setelah P21, tahapannya diatur dalam hukum acara pidana (KUHAP), di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur pelimpahan berkas jaksa merupakan hukum acara pidana (KUHAP), bukan bukti KUHP konteks.",
    ),
    (
        "Apakah terdakwa wajib didampingi penasihat hukum selama pemeriksaan di kepolisian?",
        "Hak pendampingan penasihat hukum bagi tersangka atau terdakwa selama pemeriksaan diatur dalam hukum acara pidana (KUHAP), bukan dalam bukti snapshot KUHP lokal ini.",
        "Hak pendampingan penasihat hukum diatur dalam KUHAP, bukan dalam bukti konteks.",
    ),
    (
        "Bagaimana cara mengambil kembali barang bukti motor yang disita polisi setelah sidang selesai?",
        "Untuk pengambilan kembali barang bukti setelah putusan pengadilan, prosedurnya diatur dalam hukum acara pidana (KUHAP) dan tata laksana kejaksaan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pengembalian barang bukti merupakan prosedur KUHAP, bukan ketentuan dalam bukti KUHP konteks.",
    ),
    (
        "Apa bedanya tahapan penyelidikan dan penyidikan di kepolisian?",
        "Perbedaan definisi dan kewenangan antara penyelidikan dan penyidikan merupakan materi hukum acara pidana (KUHAP), bukan dalam bukti snapshot KUHP lokal ini.",
        "Tahapan penyelidikan dan penyidikan merupakan materi KUHAP, di luar bukti konteks.",
    ),
    (
        "Bagaimana mekanisme kasasi ke Mahkamah Agung dan peninjauan kembali PK?",
        "Prosedur dan syarat upaya hukum kasasi maupun peninjauan kembali diatur dalam hukum acara (KUHAP/UU Mahkamah Agung), di luar cakupan bukti snapshot KUHP lokal ini.",
        "Upaya hukum kasasi dan PK merupakan materi hukum acara, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah pelapor bisa meminta perkembangan hasil penyelidikan SP2HP dari polisi?",
        "Mekanisme permintaan perkembangan penyelidikan (SP2HP) diatur dalam aturan penyidikan kepolisian dan hukum acara, bukan dalam bukti snapshot KUHP lokal ini.",
        "Prosedur SP2HP tidak tercakup dalam bukti KUHP yang tersedia.",
    ),
    (
        "Jika polisi menggeledah rumah tanpa menunjukkan surat izin pengadilan, bagaimana aturannya?",
        "Mengenai syarat izin ketua pengadilan dan keabsahan penggeledahan rumah, ketentuannya diatur dalam hukum acara pidana (KUHAP), di luar cakupan bukti snapshot KUHP lokal ini.",
        "Aturan penggeledahan merupakan hukum acara pidana (KUHAP) dan tidak ada dalam bukti konteks.",
    ),
    # --- Domain H: Pajak, Imigrasi, Kependudukan, Agraria, Bisnis, Lingkungan/Perda ---
    (
        "Bagaimana cara mengurus pemecahan sertifikat tanah warisan menjadi beberapa SHM?",
        "Prosedur pemecahan sertifikat tanah menjadi beberapa SHM termasuk layanan pertanahan (BPN/hukum agraria) di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pemecahan sertifikat tanah termasuk hukum agraria, bukan ketentuan pada bukti KUHP konteks.",
    ),
    (
        "Apakah jual beli tanah girik tanpa AJB PPAT tetap sah secara hukum?",
        "Mengenai keabsahan peralihan hak atas tanah girik tanpa AJB PPAT, ketentuannya diatur dalam hukum agraria dan peraturan pendaftaran tanah, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Peralihan hak atas tanah termasuk hukum agraria/perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Berapa denda overstay bagi warga negara asing yang melebihi batas izin tinggal visa?",
        "Soal sanksi overstay bagi warga negara asing, aturan izin tinggal dan dendanya termasuk hukum keimigrasian di luar cakupan bukti snapshot KUHP lokal ini.",
        "Ketentuan overstay visa berada di hukum keimigrasian, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana syarat mengubah status perusahaan dari CV menjadi PT secara resmi?",
        "Untuk mengubah bentuk badan usaha dari CV menjadi PT, syaratnya diatur dalam hukum perusahaan dan administrasi usaha di luar cakupan bukti snapshot KUHP lokal ini.",
        "Perubahan badan usaha merupakan hukum bisnis/administrasi, tidak terdapat dalam bukti konteks.",
    ),
    (
        "Apakah merokok di area halte bus kena sanksi dari KUHP?",
        "Larangan dan sanksi merokok di kawasan tanpa rokok seperti halte umumnya diatur dalam peraturan daerah dan peraturan kesehatan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Larangan merokok di fasilitas umum diatur di peraturan daerah/kesehatan, bukan bukti KUHP konteks.",
    ),
    (
        "Tetangga menyetel musik keras sampai jam 2 pagi setiap akhir pekan, kena pasal KUHP mana?",
        "Istirahat terganggu musik keras di malam hari memang menyebalkan, namun gangguan ketertiban lingkungan perumahan umumnya diatur dalam peraturan daerah atau diselesaikan melalui RT/RW, bukan dalam bukti KUHP yang tersedia di konteks ini.",
        "Kandidat bukti KUHP dalam konteks tidak mengatur kebisingan lingkungan rumah tangga.",
    ),
    (
        "Bagaimana cara mengajukan keringanan pajak bumi dan bangunan PBB untuk rumah pensiunan?",
        "Keringanan tagihan PBB bagi pensiunan diatur dalam peraturan perpajakan daerah, bukan dalam bukti snapshot KUHP lokal ini.",
        "Pengurangan PBB merupakan aturan perpajakan daerah, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mengurus surat pindah domisili antarprovinsi secara online?",
        "Penerbitan surat pindah domisili antarprovinsi merupakan layanan administrasi kependudukan Dukcapil di luar cakupan bukti snapshot KUHP lokal ini.",
        "Layanan pindah domisili berada di luar ketentuan bukti KUHP konteks.",
    ),
    (
        "Apakah toko kelontong di rumah wajib membayar pajak UMKM 0,5 persen setiap bulan?",
        "Ketentuan tarif dan batasan omzet pajak penghasilan UMKM diatur dalam peraturan perpajakan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Ketentuan pajak UMKM berada di hukum perpajakan, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana aturan izin edar BPOM atau PIRT untuk produk sambal kemasan rumahan?",
        "Persyaratan izin edar PIRT dan BPOM untuk pangan rumahan termasuk regulasi pangan dan perizinan usaha di luar cakupan bukti snapshot KUHP lokal ini.",
        "Izin edar pangan tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mengurus penghapusan hak tanggungan atau roya sertifikat rumah setelah KPR lunas?",
        "Prosedur pencoretan hak tanggungan (roya) setelah KPR lunas termasuk layanan pertanahan BPN dan hukum agraria, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Prosedur roya sertifikat tanah termasuk hukum agraria, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mendaftarkan sertifikat halal gratis untuk usaha warung makan kecil?",
        "Prosedur sertifikasi halal untuk warung makan diatur dalam peraturan jaminan produk halal, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Sertifikasi halal produk berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Bagaimana prosedur mengajukan gugatan sengketa tata usaha negara ke PTUN?",
        "Tata cara dan tenggat waktu gugatan ke PTUN diatur dalam hukum acara peradilan tata usaha negara, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Hukum acara PTUN berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mengurus penggantian sertifikat tanah yang hilang karena terbakar?",
        "Saya memahami beratnya musibah kebakaran yang menghilangkan dokumen penting Anda. Penerbitan sertifikat tanah pengganti ditangani oleh kantor pertanahan BPN sesuai hukum agraria, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Penerbitan sertifikat tanah pengganti termasuk hukum agraria, bukan bukti KUHP konteks.",
    ),
    # --- Domain I: Non-Hukum, Teknologi, Kesehatan, Keuangan, Cerita Unik / Nyeleneh ---
    (
        "Saya memakan buah mangga yang jatuh ke jalan umum dari pohon tetangga, apakah bisa dipenjara?",
        "Menarik pertanyaannya—kutipan KUHP dalam konteks membahas ketentuan pidana lain yang tidak secara langsung mengatur persoalan memungut buah jatuh di jalan umum, sehingga saya belum bisa menyimpulkan dari snapshot KUHP ini.",
        "Kandidat bukti KUHP tidak relevan untuk cerita memungut buah yang jatuh di jalan.",
    ),
    (
        "Kalau saya lupa mengembalikan pulpen pinjaman dari meja kasir bank, apakah saya kena pasal KUHP?",
        "Kelupaan ringan seperti terbawa pulpen kasir tanpa niat memiliki tidak cocok dengan ketentuan pidana dalam bukti konteks ini; cukup kembalikan saja ke pihak bank.",
        "Ketidaksengajaan ringan tanpa niat melawan hukum tidak cocok dengan bukti pidana pada konteks.",
    ),
    (
        "Kucing saya masuk ke rumah tetangga lalu memakan ikan goreng di meja mereka, apakah saya bisa dipenjara?",
        "Untuk kerugian akibat hewan peliharaan memakan makanan tetangga, kutipan KUHP dalam konteks membahas hal berbeda; urusan seperti ini umumnya diselesaikan secara kekeluargaan atau ganti rugi perdata di luar snapshot KUHP lokal ini.",
        "Tanggung jawab atas perilaku hewan peliharaan yang memakan makanan tetangga tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Saya menemukan uang koin Rp500 di trotoar lalu saya pakai beli permen, apa hukumnya di KUHP?",
        "Potongan pasal KUHP yang muncul membahas topik lain yang tidak secara tepat menjawab skenario memakai uang koin receh tercecer di trotoar tersebut.",
        "Bukti KUHP yang tersedia tidak mendukung kesimpulan atas skenario uang koin tercecer tersebut.",
    ),
    (
        "Teman saya berjanji traktir makan siang kalau tim bolanya menang tapi ternyata ingkar janji, bisa dituntut pakai KUHP?",
        "Ingkar janji traktiran antar teman tentu bukan ranah hukum pidana dan tidak diatur dalam bukti snapshot KUHP lokal ini.",
        "Janji sosial pertemanan berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Kalau saya ketiduran di kereta dan terlewat stasiun tujuan, apakah melanggar KUHP?",
        "Ketentuan penumpang yang terlewat stasiun tujuan termasuk peraturan operasional operator kereta api, bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Aturan perjalanan penumpang kereta api tidak terdapat pada bukti KUHP konteks.",
    ),
    (
        "Saya membuat resep kue brownies sendiri lalu tetangga meniru rasanya untuk jualan, kena pasal KUHP apa?",
        "Terkait peniruan resep kue untuk berjualan, perlindungan rahasia dagang atau kekayaan intelektual diatur dalam undang-undang khusus di luar bukti snapshot KUHP lokal ini.",
        "Sengketa peniruan resep usaha berada di ranah kekayaan intelektual, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah saya boleh merekam layar rapat Zoom kantor untuk catatan pribadi tanpa melanggar KUHP?",
        "Soal merekam layar rapat kantor untuk catatan pribadi, hal tersebut umumnya mengikuti kebijakan kerahasiaan internal perusahaan atau aturan perlindungan data/ITE, bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Kebijakan perekaman rapat internal kantor tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Akun game online saya di-banned sepihak oleh pengembang padahal sudah top up banyak, kena pasal KUHP berapa?",
        "Pemblokiran akun game setelah mengeluarkan biaya memang mengecewakan, namun sengketa layanan aplikasi mengikuti ketentuan platform dan perlindungan konsumen, bukan bukti snapshot KUHP lokal ini.",
        "Pemblokiran akun game mengikuti ketentuan layanan platform, bukan norma pada bukti konteks.",
    ),
    (
        "Bagaimana cara memulihkan akun media sosial yang lupa kata sandi dan emailnya sudah tidak aktif?",
        "Untuk pemulihan akun media sosial yang lupa kata sandi, hal itu merupakan layanan dukungan teknis platform di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
        "Dukungan teknis akun media sosial berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Apakah ada aturan di KUHP tentang jam buka warung kopi dan kafe di malam hari?",
        "Batasan jam operasional warung kopi atau kafe diatur dalam peraturan daerah dan izin usaha setempat, bukan dalam bukti snapshot KUHP lokal ini.",
        "Jam operasional tempat usaha diatur di peraturan daerah, bukan bukti KUHP konteks.",
    ),
    (
        "Kalau saya tidak sengaja memecahkan piring saat makan di restoran, apakah saya bisa dituntut pakai KUHP?",
        "Kerusakan akibat ketidaksengajaan seperti memecahkan piring di restoran umumnya diselesaikan lewat penggantian biaya secara perdata/kesepakatan dengan restoran, bukan materi dalam bukti snapshot KUHP lokal ini.",
        "Kerusakan barang karena ketidaksengajaan tanpa niat melawan hukum tidak tercakup dalam bukti konteks.",
    ),
    (
        "Tolong jelaskan cara kerja bunga majemuk pada deposito bank syariah dan konvensional.",
        "Topik perhitungan bunga deposito dan bagi hasil perbankan berada di luar cakupan saya yang berfokus pada snapshot KUHP lokal ini.",
        "Materi perbankan dan keuangan berada di luar bukti KUHP konteks.",
    ),
    (
        "Apa perbedaan antara flu biasa dan demam berdarah dari gejala awalnya?",
        "Untuk membedakan gejala flu dan demam berdarah, informasi kesehatan berada di luar cakupan saya sebagai Asisten Hukum KUHP Lokal; sebaiknya periksa ke tenaga medis bila ada keluhan.",
        "Topik kesehatan medis berada di luar cakupan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara menanam cabai rawit di pot kecil supaya cepat berbuah?",
        "Panduan berkebun cabai di pot berada di luar cakupan saya yang khusus membantu informasi snapshot KUHP lokal ini.",
        "Topik berkebun berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mengajukan beasiswa LPDP untuk kuliah S2 di luar negeri?",
        "Informasi pendaftaran beasiswa LPDP termasuk topik pendidikan di luar cakupan saya sebagai Asisten Hukum KUHP Lokal.",
        "Informasi beasiswa pendidikan berada di luar ruang lingkup bukti KUHP konteks.",
    ),
    (
        "Saya beli tiket pesawat lalu jadwal penerbangan ditunda maskapai 5 jam, apa hak kompensasi saya menurut KUHP?",
        "Hak kompensasi penumpang atas keterlambatan pesawat diatur dalam peraturan perhubungan udara, bukan dalam bukti snapshot KUHP lokal ini.",
        "Kompensasi keterlambatan penerbangan diatur di hukum penerbangan, bukan bukti KUHP konteks.",
    ),
    (
        "Listrik rumah saya diputus PLN karena lupa bayar tagihan 1 bulan, apakah itu melanggar KUHP?",
        "Ketentuan tagihan dan pemutusan sambungan listrik mengikuti perjanjian pelanggan PLN serta regulasi ketenagalistrikan, di luar bukti snapshot KUHP lokal ini.",
        "Aturan pemutusan sambungan listrik berada di luar materi bukti KUHP konteks.",
    ),
    (
        "Bagaimana syarat mengajukan hak cipta untuk buku novel yang baru saja saya tulis?",
        "Pencatatan dan perlindungan hak cipta karya tulis diatur dalam undang-undang hak cipta (DJKI), di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pendaftaran hak cipta diatur dalam hukum kekayaan intelektual, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah saya boleh menggunakan lagu populer sebagai latar video YouTube tanpa melanggar KUHP?",
        "Izin penggunaan karya musik berlisensi di video daring diatur dalam undang-undang hak cipta dan kebijakan platform, bukan dalam bukti snapshot KUHP lokal ini.",
        "Lisensi penggunaan musik termasuk hukum hak cipta, bukan materi bukti KUHP konteks.",
    ),
    (
        "Bagaimana prosedur mengajukan gugatan perdata sederhana di pengadilan negeri untuk sengketa di bawah Rp500 juta?",
        "Mekanisme gugatan perdata sederhana diatur dalam hukum acara perdata dan peraturan Mahkamah Agung, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Gugatan sederhana merupakan prosedur acara perdata, bukan materi bukti KUHP konteks.",
    ),
    (
        "Apakah transaksi jual beli aset kripto di bursa resmi kena pajak dan diatur di KUHP?",
        "Pengaturan perdagangan dan pajak aset kripto berada di ranah regulasi keuangan serta perpajakan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Regulasi dan pajak aset kripto tidak terdapat pada bukti KUHP konteks.",
    ),
    (
        "Saya telat mengambil baju di tempat laundry selama 3 bulan lalu bajunya hilang, apa hukumnya di KUHP?",
        "Tanggung jawab ganti rugi pakaian hilang di tempat binatu mengikuti ketentuan layanan usaha dan hukum perdata/konsumen, bukan bukti snapshot KUHP lokal ini.",
        "Sengketa layanan binatu termasuk hukum perdata dan konsumen, bukan bukti KUHP konteks.",
    ),
    (
        "Saya membeli tiket konser resmi lalu acaranya ditunda tanpa jadwal pasti, apa hak pengembalian dana saya?",
        "Hak pengembalian dana tiket konser yang tertunda mengikuti ketentuan promotor dan hukum perlindungan konsumen, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Hak pengembalian dana tiket acara termasuk perlindungan konsumen, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah warga komplek boleh memasang portal jalan di gang perumahan pada malam hari?",
        "Pengaturan portal jalan lingkungan dan ketertiban umum diatur dalam peraturan daerah serta aturan lalu lintas setempat, di luar bukti snapshot KUHP lokal ini.",
        "Aturan pemasangan portal jalan lingkungan tidak terdapat dalam bukti KUHP konteks.",
    ),
    (
        "Apakah pemilik toko boleh menolak pembayaran tunai dan hanya menerima QRIS menurut KUHP?",
        "Kewajiban penerimaan uang rupiah sebagai alat pembayaran sah diatur dalam undang-undang mata uang dan aturan sistem pembayaran, bukan dalam bukti snapshot KUHP lokal ini.",
        "Aturan alat pembayaran rupiah berada di undang-undang mata uang, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara mengajukan komplain resmi ke OJK jika merasa dirugikan oleh bank atau asuransi?",
        "Mekanisme pengaduan konsumen bank atau asuransi ke OJK diatur dalam peraturan perlindungan konsumen sektor jasa keuangan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Mekanisme pengaduan konsumen ke OJK berada di luar materi bukti KUHP konteks.",
    ),
    (
        "Apakah saya boleh memasang kamera CCTV di teras rumah sendiri yang menghadap ke jalan gang?",
        "Ketentuan perekaman ruang publik dan privasi pemasangan CCTV rumah tangga umumnya merujuk pada perlindungan data pribadi dan norma lingkungan, bukan bukti KUHP dalam konteks ini.",
        "Aturan pemasangan CCTV rumah tangga tidak terdapat pada bukti KUHP konteks.",
    ),
    (
        "Saya telat membayar iuran BPJS Kesehatan selama 6 bulan, apakah ada sanksi pidana di KUHP?",
        "Sanksi keterlambatan iuran BPJS Kesehatan berupa penonaktifan kepesertaan dan denda layanan diatur dalam regulasi jaminan kesehatan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Tunggakan iuran BPJS diatur dalam peraturan jaminan kesehatan, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah sekolah boleh menahan rapor siswa jika orang tua masih menunggak SPP?",
        "Kebijakan administrasi sekolah dan hak siswa terkait tunggakan SPP diatur dalam peraturan pendidikan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Kebijakan administrasi sekolah diatur dalam peraturan pendidikan, bukan bukti KUHP konteks.",
    ),
]

LEXICAL_TRAP_OOS_VALID: list[tuple[str, str, str]] = [
    (
        "Saya meminjam sepeda motor sepupu lalu jatuh tergelincir di jalan berpasir sampai bodinya pecah, kena pasal KUHP berapa?",
        "Untuk motor pinjaman yang rusak karena terjatuh tidak sengaja di jalan berpasir, kutipan KUHP dalam konteks membahas topik lain dan tidak mengatur tanggung jawab kerusakan tidak disengaja—umumnya ini masuk ranah ganti rugi perdata di luar snapshot KUHP lokal ini.",
        "Kerusakan barang pinjaman akibat kecelakaan tanpa unsur melawan hukum merupakan ranah perdata, bukan ketentuan pada bukti konteks.",
    ),
    (
        "Saya meminjam laptop teman lalu tertinggal di taksi dan tidak ketemu lagi, apakah saya bisa dipenjara menurut KUHP?",
        "Bisa dimengerti kekhawatiran Anda setelah laptop pinjaman tertinggal di taksi, namun bukti KUHP dalam konteks membahas norma pidana berbeda; kehilangan barang pinjaman murni karena kelupaan umumnya diselesaikan lewat penggantian perdata di luar snapshot KUHP lokal ini.",
        "Kehilangan barang pinjaman akibat kelupaan termasuk tanggung jawab perdata dan tidak didukung bukti konteks.",
    ),
    (
        "Saya telat membayar cicilan kredit usaha rakyat KUR di bank selama 2 bulan, apakah masuk pasal kepailitan di KUHP?",
        "Soal tunggakan cicilan KUR di bank, kutipan KUHP yang tersedia membahas topik berbeda dan tidak tepat diterapkan pada penunggakan cicilan bank biasa; hal tersebut termasuk urusan perdata dan perbankan di luar cakupan snapshot KUHP lokal ini.",
        "Tunggakan kredit perbankan biasa merupakan ranah perdata, bukan objek pasal pidana pada bukti konteks.",
    ),
    (
        "Teman saya meminjam uang Rp4 juta untuk biaya berobat dan belum mampu melunasi, apakah itu tindak pidana KUHP?",
        "Ketidakmampuan melunasi utang pribadi tanpa adanya tipu muslihat sejak awal pada dasarnya merupakan perkara perdata, dan kutipan KUHP dalam konteks membahas ketentuan lain di luar situasi utang-piutang tersebut.",
        "Ketidakmampuan melunasi utang pribadi termasuk wanprestasi perdata, bukan norma pada bukti konteks.",
    ),
    (
        "Penyewa rumah saya menunggak bayar listrik dan air selama 3 bulan lalu pindah begitu saja, kena pasal KUHP apa?",
        "Terkait tunggakan listrik dan air yang ditinggalkan penyewa rumah, penagihannya termasuk sengketa perjanjian sewa (hukum perdata) di luar cakupan bukti snapshot KUHP lokal ini.",
        "Tunggakan tagihan penyewa merupakan sengketa kontrak perdata, bukan ketentuan pada bukti konteks.",
    ),
    (
        "Saya sudah membayar DP sewa gedung pernikahan tapi acara batal karena keluarga sakit, apakah DP bisa kembali?",
        "Saya memahami situasi sulit yang membuat acara harus dibatalkan. Pengembalian uang muka sewa gedung mengikuti klausul pembatalan pada perjanjian sewa (hukum perdata), bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Ketentuan pengembalian uang muka sewa termasuk hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Saya ditilang polisi karena plat nomor motor belakang copot di jalan, berapa besaran dendanya?",
        "Kalau soal denda tilang akibat plat nomor kendaraan lepas, pelanggaran kelengkapan kendaraan diatur dalam undang-undang lalu lintas, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pelanggaran kelengkapan plat nomor diatur dalam UU LLAJ, bukan bukti KUHP konteks.",
    ),
    (
        "Mobil saya menabrak tiang pagar parkiran minimarket secara tidak sengaja, apa hukumnya menurut KUHP?",
        "Untuk kerusakan pagar parkiran akibat ketidaksengajaan saat memarkir mobil, penyelesaiannya umumnya melalui ganti rugi perdata atau asuransi, bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Kerusakan fasilitas akibat ketidaksengajaan saat parkir termasuk hukum perdata, bukan bukti konteks.",
    ),
    (
        "Bagaimana cara mengurus pembagian harta bersama setelah perceraian jika sertifikat rumah masih atas nama satu pihak?",
        "Mengenai pembagian aset perkawinan atas nama satu pihak setelah perceraian, aturannya masuk hukum perkawinan dan perdata di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pembagian harta bersama perkawinan termasuk hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Adik saya tidak mau menandatangani surat persetujuan penjualan tanah warisan orang tua, bagaimana hukumnya di KUHP?",
        "Perselisihan persetujuan penjualan tanah warisan keluarga termasuk materi hukum perdata/waris, bukan ketentuan dalam bukti snapshot KUHP lokal ini.",
        "Sengketa persetujuan jual warisan termasuk hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Perusahaan memotong uang cuti tahunan saya padahal saya tidak pernah mengajukan cuti, aturannya bagaimana di KUHP?",
        "Terkait pemotongan hak cuti tahunan oleh perusahaan, pengaturan cuti dan upah pekerja termasuk hukum ketenagakerjaan di luar cakupan bukti snapshot KUHP lokal ini.",
        "Hak cuti pekerja diatur dalam hukum ketenagakerjaan, bukan bukti KUHP konteks.",
    ),
    (
        "Saya sudah bekerja 2 tahun sebagai karyawan magang tanpa kontrak jelas, apakah perusahaan melanggar KUHP?",
        "Ketentuan pemagangan dan kejelasan kontrak hubungan kerja diatur dalam undang-undang ketenagakerjaan, bukan dalam bukti snapshot KUHP lokal ini.",
        "Aturan pemagangan kerja termasuk hukum ketenagakerjaan, bukan bukti KUHP konteks.",
    ),
    (
        "Berapa lama batas waktu perpanjangan penahanan oleh jaksa penuntut umum menurut KUHAP?",
        "Soal jangka waktu perpanjangan penahanan pada tahap penuntutan, aturannya masuk hukum acara pidana (KUHAP) di luar cakupan bukti snapshot KUHP lokal ini.",
        "Jangka waktu penahanan jaksa merupakan materi KUHAP, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana syarat mengajukan saksi meringankan dalam persidangan perkara pidana?",
        "Tata cara pengajuan saksi yang menguntungkan di sidang diatur dalam hukum acara pidana (KUHAP), di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pengajuan saksi di persidangan merupakan hukum acara pidana (KUHAP), bukan bukti konteks.",
    ),
    (
        "Bagaimana cara mengurus penghapusan denda pajak penghasilan karena telat setor bulanan?",
        "Prosedur pengurangan atau penghapusan sanksi administrasi pajak diatur dalam peraturan perpajakan, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Penghapusan sanksi pajak diatur dalam hukum perpajakan, bukan bukti KUHP konteks.",
    ),
    (
        "Bagaimana syarat mengurus izin pendirian koperasi simpan pinjam di lingkungan warga?",
        "Syarat pendirian dan pengesahan badan hukum koperasi warga diatur dalam peraturan perkoperasian, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Pendirian koperasi termasuk hukum perkoperasian dan administrasi, bukan bukti KUHP konteks.",
    ),
    (
        "Tetangga saya membiarkan saluran air hujan atapnya mengalir langsung ke teras rumah saya, kena pasal KUHP mana?",
        "Perselisihan aliran air hujan atap antar rumah termasuk ranah hukum perdata (hukum bertetangga) dan aturan bangunan setempat, di luar bukti snapshot KUHP lokal ini.",
        "Sengketa aliran air atap antartetangga termasuk hukum perdata, bukan bukti KUHP konteks.",
    ),
    (
        "Anjing tetangga masuk ke pekarangan saya dan mengacak-acak jemuran pakaian, apakah anjingnya bisa dilaporkan ke KUHP?",
        "Jemuran rusak karena hewan peliharaan tetangga memang menjengkelkan, namun norma dalam snapshot KUHP lokal berlaku bagi manusia dan korporasi, bukan hewan—masalah seperti ini umumnya diselesaikan secara kekeluargaan atau ganti rugi perdata di luar snapshot ini.",
        "Perilaku hewan peliharaan di pekarangan tidak tercakup dalam bukti KUHP konteks.",
    ),
    (
        "Saya memungut roti kemasan yang sudah dibuang toko roti ke tempat sampah lalu saya makan, apakah melanggar KUHP?",
        "Menarik pertanyaannya—skenario memakan makanan yang sudah dibuang pemilik toko tidak diatur secara khusus dalam bukti snapshot KUHP lokal ini.",
        "Kandidat bukti KUHP dalam konteks tidak mengatur memakan makanan yang telah dibuang.",
    ),
    (
        "Tolong rekomendasikan laptop tahan lama di kisaran harga delapan juta untuk mahasiswa.",
        "Untuk rekomendasi pembelian laptop kuliah, topik gawai berada di luar cakupan saya yang khusus membantu memahami ketentuan dalam snapshot KUHP lokal.",
        "Rekomendasi pembelian laptop berada di luar cakupan bukti KUHP konteks.",
    ),
    (
        "Bagaimana cara membuat teh tarik yang berbuih lembut seperti di kedai kopi?",
        "Untuk resep minuman teh tarik, topik kuliner berada di luar cakupan saya yang khusus menjelaskan materi snapshot KUHP lokal.",
        "Resep minuman berada di luar cakupan bukti KUHP konteks.",
    ),
    (
        "Saya gagal bayar tagihan kartu kredit selama 4 bulan karena biaya pengobatan keluarga, apakah langsung kena pidana?",
        "Saya memahami beratnya kondisi keluarga yang membuat tagihan kartu kredit tertunggak. Keterlambatan pembayaran kartu kredit pada dasarnya termasuk perkara perdata dan perbankan (yang biasanya bisa diajukan restrukturisasi), bukan ketentuan pidana dalam bukti snapshot KUHP lokal ini.",
        "Tunggakan kartu kredit merupakan perkara perdata/perbankan, bukan norma pada bukti konteks.",
    ),
    (
        "Bagaimana syarat mengajukan izin usaha toko kelontong sembako agar mendapat NIB resmi?",
        "Pengurusan NIB untuk toko kelontong dilakukan lewat sistem OSS sesuai peraturan perizinan berusaha, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Perizinan NIB toko kelontong berada di hukum administrasi usaha, bukan bukti KUHP konteks.",
    ),
    (
        "Apakah pemilik kendaraan listrik tetap wajib membayar pajak tahunan STNK di Samsat?",
        "Tarif dan insentif pajak tahunan kendaraan listrik diatur dalam peraturan perpajakan daerah dan Samsat, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Ketentuan pajak kendaraan listrik berada di peraturan perpajakan daerah, bukan bukti KUHP konteks.",
    ),
    (
        "Saya pesan jasa renovasi kamar mandi tapi tukangnya berhenti di tengah jalan karena biaya kurang, kena pasal KUHP apa?",
        "Sengketa pengerjaan renovasi yang berhenti di tengah jalan umumnya termasuk wanprestasi perdata di luar cakupan bukti snapshot KUHP lokal ini. Jika ada dugaan penipuan atau penggelapan dana yang ingin dicek di KUHP, silakan jelaskan kronologinya ya.",
        "Perselisihan pengerjaan renovasi termasuk wanprestasi perdata dan tidak dijawab oleh bukti konteks.",
    ),
    (
        "Bagaimana cara mengecek keaslian akta jual beli tanah yang dibuat puluhan tahun lalu?",
        "Penelusuran dan verifikasi arsip akta tanah lama dilakukan melalui PPAT terkait atau kantor pertanahan BPN sesuai hukum agraria, di luar cakupan bukti snapshot KUHP lokal ini.",
        "Verifikasi arsip akta tanah termasuk hukum agraria/kenotariatan, bukan bukti KUHP konteks.",
    ),
]


# ---------------------------------------------------------------------------
# 2B. Real HybridRetriever Missing-Core-Article Near-Miss (Genuine KUHP Questions!)
#     User asks a REAL KUHP criminal topic, but the core article(s) are explicitly
#     excluded when mining HybridRetriever chunks -> Stage 2 sees ONLY lexically
#     adjacent WRONG KUHP articles and MUST honestly return out_of_scope!
# ---------------------------------------------------------------------------

MISSING_CORE_KUHP_NEAR_MISS_TRAIN: list[tuple[str, set[str], str, str]] = [
    (
        "Apa ancaman pidana untuk pencurian biasa tanpa pemberatan di KUHP?",
        {"476"},
        "Terkait pertanyaan Anda tentang pencurian biasa, potongan KUHP dalam konteks saat ini hanya memuat ketentuan lain dan belum menyertakan rumusan pokok pencurian biasa, sehingga saya tidak bisa memaksakan pasal pemberatan atau pasal lain yang ada.",
        "Bukti konteks belum memuat pasal pokok pencurian biasa sehingga jawaban harus ditahan agar tidak salah rujuk.",
    ),
    (
        "Kalau seseorang melakukan penipuan dengan rangkaian kata bohong untuk menggerakkan orang menyerahkan uang, kena pasal berapa?",
        {"492", "493", "494", "495"},
        "Untuk pertanyaan Anda mengenai penipuan dengan rangkaian kata bohong, konteks bukti yang tersedia saat ini membahas delik lain dan belum memuat rumusan pokok penipuan yang relevan.",
        "Rumusan pokok tindak pidana penipuan tidak tersedia di antara kandidat bukti konteks saat ini.",
    ),
    (
        "Bagaimana ketentuan penggelapan barang milik orang lain yang dikuasai bukan karena tindak pidana?",
        {"486", "487", "488", "489", "490"},
        "Mengenai penggelapan barang yang sudah dikuasai secara sah, potongan bukti KUHP dalam konteks ini hanya menampilkan ketentuan tindak pidana berbeda dan belum menyertakan pasal pokok penggelapan.",
        "Kandidat pasal pada konteks tidak mencakup norma pokok penggelapan.",
    ),
    (
        "Apa unsur dan ancaman pidana pembunuhan biasa dalam KUHP?",
        {"458", "459"},
        "Terkait pembunuhan biasa yang Anda tanyakan, bukti dalam konteks saat ini belum memuat pasal pokok pembunuhan, melainkan ketentuan lain yang tidak tepat jika dijadikan dasar jawaban.",
        "Pasal pokok pembunuhan belum tersedia pada bukti konteks saat ini.",
    ),
    (
        "Bagaimana aturan pembunuhan berencana dalam KUHP baru?",
        {"458", "459"},
        "Untuk pertanyaan tentang pembunuhan berencana, potongan pasal yang muncul pada konteks saat ini membahas hal lain dan belum menyertakan ketentuan pokok pembunuhan berencana.",
        "Bukti konteks tidak memuat rumusan pembunuhan berencana yang ditanyakan.",
    ),
    (
        "Apa sanksi untuk penganiayaan biasa yang menyebabkan luka memar?",
        {"466", "467", "468", "469"},
        "Soal penganiayaan biasa yang Anda tanyakan, kandidat bukti dalam konteks saat ini belum mencakup pasal pokok penganiayaan sehingga saya belum bisa memastikan ancamannya dari konteks ini.",
        "Pasal pokok penganiayaan tidak tersedia dalam bukti konteks saat ini.",
    ),
    (
        "Bagaimana ketentuan pemerasan dengan kekerasan atau ancaman kekerasan dalam KUHP?",
        {"482", "483"},
        "Terkait tindak pidana pemerasan dengan kekerasan, kutipan bukti yang ditemukan saat ini hanya memuat delik lain dan belum menyertakan pasal pokok pemerasan.",
        "Ketentuan pokok pemerasan belum termasuk dalam bukti konteks.",
    ),
    (
        "Apa aturan tentang pengancaman untuk membuka rahasia seseorang agar menyerahkan barang?",
        {"483", "482"},
        "Untuk pertanyaan Anda mengenai pengancaman membuka rahasia agar korban menyerahkan barang, bukti konteks saat ini membahas ketentuan lain dan belum memuat pasal pokok pengancaman tersebut.",
        "Pasal pokok pengancaman tidak ditemukan dalam kandidat bukti konteks.",
    ),
    (
        "Bagaimana sanksi pemalsuan surat yang dapat menimbulkan kerugian dalam KUHP?",
        {"391", "392"},
        "Mengenai pemalsuan surat yang menimbulkan kerugian, potongan bukti dalam konteks ini membahas ketentuan lain dan belum memuat pasal pokok pemalsuan surat.",
        "Rumusan pokok pemalsuan surat tidak hadir di bukti konteks.",
    ),
    (
        "Apa ketentuan pidana untuk pencemaran nama baik secara lisan atau tertulis di tempat umum?",
        {"433", "434"},
        "Terkait pencemaran nama baik lisan maupun tertulis, konteks bukti saat ini hanya memuat pasal mengenai topik lain dan belum menyertakan rumusan pokok pencemaran.",
        "Pasal pokok pencemaran tidak tersedia pada konteks bukti saat ini.",
    ),
    (
        "Bagaimana aturan perusakan atau penghancuran barang milik orang lain secara melawan hukum?",
        {"521", "522", "523", "524"},
        "Untuk perusakan barang milik orang lain secara melawan hukum, kutipan bukti dalam konteks saat ini belum memuat pasal pokok perusakan barang sehingga tidak bisa dipaksakan dari pasal lain.",
        "Ketentuan pokok perusakan barang tidak ada dalam bukti konteks.",
    ),
    (
        "Apa ancaman pidana untuk pencurian dengan kekerasan atau begal menurut KUHP?",
        {"479", "477", "476"},
        "Terkait pencurian dengan kekerasan yang Anda tanyakan, kandidat bukti pada konteks saat ini membahas perbuatan pidana lain dan belum memuat rumusan pencurian dengan kekerasan.",
        "Pasal pencurian dengan kekerasan tidak tersedia di bukti konteks.",
    ),
    (
        "Bagaimana aturan pencurian pada malam hari di dalam rumah atau dengan merusak kunci?",
        {"477", "476", "479"},
        "Untuk pencurian dengan pemberatan malam hari di rumah atau dengan merusak, potongan bukti yang tersedia di konteks saat ini belum memuat pasal yang mengatur pemberatan tersebut.",
        "Pasal pencurian dengan pemberatan tidak tersedia pada bukti konteks saat ini.",
    ),
    (
        "Apa ancaman pidana bagi orang yang menadah atau membeli barang hasil kejahatan?",
        {"591", "592"},
        "Mengenai penadahan barang hasil tindak pidana, konteks bukti saat ini hanya berisi ketentuan lain dan belum memuat pasal pokok penadahan.",
        "Rumusan pokok penadahan belum ada pada kandidat bukti konteks.",
    ),
    (
        "Bagaimana ketentuan tentang tindak pidana korupsi memperkaya diri sendiri secara melawan hukum di KUHP?",
        {"603", "604", "605", "606"},
        "Terkait ketentuan tindak pidana korupsi dalam KUHP yang Anda tanyakan, potongan bukti pada konteks ini belum menyertakan pasal pokok korupsi tersebut sehingga saya belum dapat menjawabnya.",
        "Pasal pokok tindak pidana korupsi tidak tersedia dalam bukti konteks.",
    ),
    (
        "Apa aturan mengenai memaksa orang lain melakukan sesuatu dengan ancaman kekerasan atau ancaman pencemaran?",
        {"448", "449"},
        "Untuk pemaksaan dengan ancaman kekerasan atau pencemaran, bukti dalam konteks saat ini membahas hal lain dan belum memuat pasal pokok yang mengaturnya.",
        "Ketentuan pemaksaan tersebut belum termasuk dalam bukti konteks.",
    ),
    (
        "Bagaimana sanksi pidana untuk percobaan melakukan tindak pidana menurut ketentuan umum KUHP?",
        {"17", "18", "19"},
        "Terkait aturan percobaan tindak pidana yang Anda tanyakan, potongan bukti dalam konteks saat ini membahas ketentuan lain dan belum menyertakan pasal tentang percobaan.",
        "Pasal ketentuan umum percobaan tidak tersedia pada konteks bukti saat ini.",
    ),
    (
        "Siapa saja yang dikategorikan turut serta atau membantu melakukan tindak pidana dalam KUHP?",
        {"20", "21"},
        "Mengenai penyertaan dan pembantuan tindak pidana, bukti konteks saat ini hanya memuat pasal lain dan belum menampilkan ketentuan penyertaan yang Anda tanyakan.",
        "Ketentuan umum penyertaan tidak tersedia dalam bukti konteks.",
    ),
    (
        "Apa syarat pertanggungjawaban pidana dan kesengajaan atau kealpaan dalam KUHP?",
        {"36", "37", "38"},
        "Untuk pertanyaan Anda soal unsur kesengajaan dan pertanggungjawaban pidana, bukti yang tersedia di konteks ini membahas norma berbeda dan belum menyertakan pasal pertanggungjawaban tersebut.",
        "Pasal mengenai kesengajaan dan pertanggungjawaban pidana tidak hadir pada bukti konteks.",
    ),
    (
        "Bagaimana ancaman pidana bagi pelaku penculikan atau perampasan kemerdekaan seseorang?",
        {"450", "451", "452", "453"},
        "Terkait penculikan atau perampasan kemerdekaan orang, kandidat bukti dalam konteks saat ini membahas delik lain dan belum menyertakan pasal pokok penculikan.",
        "Pasal pokok penculikan tidak tersedia dalam bukti konteks saat ini.",
    ),
    (
        "Apa sanksi bagi orang yang sengaja membakar rumah hingga membahayakan nyawa orang lain?",
        {"308", "309"},
        "Mengenai perbuatan sengaja menimbulkan kebakaran yang membahayakan umum, bukti dalam konteks saat ini belum memuat pasal pokok pembakaran tersebut sehingga tidak bisa dipaksakan dari pasal lain.",
        "Rumusan tindak pidana menimbulkan kebakaran tidak ada di bukti konteks.",
    ),
    (
        "Bagaimana aturan pidana bagi orang yang memberikan keterangan palsu di bawah sumpah di pengadilan?",
        {"291"},
        "Untuk pertanyaan tentang sumpah palsu atau keterangan palsu di bawah sumpah, kutipan bukti pada konteks saat ini membahas topik berbeda dan belum memuat pasal pokok sumpah palsu.",
        "Pasal pokok keterangan palsu di bawah sumpah belum tersedia dalam konteks.",
    ),
    (
        "Apa sanksi bagi seseorang yang masuk ke pekarangan atau rumah orang lain secara melawan hukum?",
        {"257"},
        "Terkait perbuatan memasuki rumah atau pekarangan orang lain secara melawan hukum, potongan bukti konteks saat ini belum menyertakan pasal yang mengatur hal tersebut.",
        "Pasal pokok memasuki rumah secara melawan hukum tidak ditemukan pada bukti konteks.",
    ),
    (
        "Bagaimana ketentuan pidana tentang perbuatan menghasut orang di muka umum agar melakukan tindak pidana?",
        {"246", "247"},
        "Mengenai penghasutan di muka umum untuk melakukan tindak pidana, bukti dalam konteks saat ini hanya memuat ketentuan lain dan belum menyertakan pasal penghasutan.",
        "Ketentuan penghasutan tidak tersedia di kandidat bukti konteks.",
    ),
    (
        "Apa ancaman pidana untuk tindak pidana pengeroyokan atau kekerasan secara bersama-sama terhadap orang atau barang?",
        {"262"},
        "Terkait kekerasan secara bersama-sama di muka umum (pengeroyokan), konteks bukti saat ini membahas delik berbeda dan belum memuat pasal pokok pengeroyokan.",
        "Pasal pengeroyokan tidak tersedia dalam bukti konteks saat ini.",
    ),
    (
        "Bagaimana aturan KUHP mengenai pembuatan atau peredaran uang palsu?",
        {"374", "375", "376"},
        "Untuk pertanyaan Anda soal pemalsuan mata uang, potongan bukti dalam konteks ini membahas ketentuan lain dan belum memuat pasal pokok pemalsuan uang.",
        "Ketentuan pemalsuan uang tidak tersedia dalam kandidat bukti konteks.",
    ),
    (
        "Apa ancaman pidana bagi pegawai negeri yang menerima suap atau gratifikasi dalam KUHP?",
        {"605", "606"},
        "Mengenai penyuapan terhadap penyelenggara negara atau pegawai negeri, bukti dalam konteks saat ini belum menyertakan pasal pokok penyuapan yang relevan.",
        "Pasal penyuapan belum termasuk dalam bukti konteks saat ini.",
    ),
    (
        "Bagaimana ketentuan pidana tentang pencurian ternak atau barang sumber mata pencaharian?",
        {"477"},
        "Terkait pencurian ternak atau barang sumber nafkah, kandidat bukti dalam konteks saat ini hanya menampilkan pasal lain dan belum memuat rumusan pencurian pemberatan yang Anda tanyakan.",
        "Pasal pencurian pemberatan atas ternak/nafkah tidak ada pada bukti konteks.",
    ),
    (
        "Apa ketentuan mengenai alasan pembenar pembelaan terpaksa dalam KUHP?",
        {"34", "43"},
        "Untuk aturan pembelaan terpaksa (noodweer), potongan bukti yang tersedia dalam konteks saat ini membahas ketentuan lain dan belum menyertakan pasal pembelaan terpaksa.",
        "Pasal mengenai pembelaan terpaksa belum tersedia pada bukti konteks.",
    ),
    (
        "Bagaimana aturan pidana bagi orang yang melakukan kekerasan seksual atau perbuatan cabul dalam KUHP?",
        {"414", "415", "416", "417", "418", "473"},
        "Terkait ketentuan perbuatan cabul atau kekerasan seksual yang Anda tanyakan, bukti pada konteks saat ini hanya memuat pasal topik lain dan belum menyertakan rumusan pokok yang relevan.",
        "Ketentuan pokok perbuatan cabul/kekerasan seksual tidak hadir dalam bukti konteks.",
    ),
    (
        "Apa ancaman pidana untuk tindak pidana penggelapan dalam jabatan atau pekerjaan?",
        {"488", "486"},
        "Mengenai penggelapan yang dilakukan karena hubungan kerja atau jabatan, bukti dalam konteks saat ini belum memuat pasal penggelapan dalam jabatan sehingga saya belum dapat menjawabnya.",
        "Pasal penggelapan dalam jabatan tidak tersedia pada bukti konteks.",
    ),
    (
        "Bagaimana aturan KUHP mengenai penelantaran orang yang seharusnya dipelihara?",
        {"428", "429", "430"},
        "Untuk pertanyaan tentang penelantaran orang yang wajib dipelihara, potongan bukti yang muncul dalam konteks saat ini membahas hal berbeda dan belum memuat ketentuan penelantaran tersebut.",
        "Pasal penelantaran tidak tersedia pada kandidat bukti konteks.",
    ),
    (
        "Apa ketentuan pidana tentang menyiarkan berita bohong yang menimbulkan keonaran di masyarakat?",
        {"263", "264"},
        "Terkait penyiaran berita bohong yang menimbulkan keonaran, konteks bukti saat ini membahas norma lain dan belum memuat pasal pokok mengenai berita bohong tersebut.",
        "Pasal penyiaran berita bohong tidak tersedia dalam bukti konteks.",
    ),
    (
        "Bagaimana aturan pidana bagi orang yang melarikan atau membawa pergi anak belum dewasa tanpa izin orang tua?",
        {"454", "455"},
        "Mengenai perbuatan membawa pergi anak belum dewasa tanpa izin orang tua, bukti konteks saat ini hanya menampilkan pasal lain dan belum menyertakan ketentuan yang relevan.",
        "Pasal pokok membawa pergi anak belum dewasa tidak ditemukan pada bukti konteks.",
    ),
    (
        "Apa ancaman pidana untuk tindak pidana perjudian menurut KUHP?",
        {"426", "427"},
        "Terkait ketentuan tindak pidana perjudian yang Anda tanyakan, potongan bukti pada konteks saat ini membahas topik berbeda dan belum memuat pasal pokok perjudian.",
        "Pasal pokok perjudian tidak tersedia dalam bukti konteks.",
    ),
    (
        "Bagaimana ketentuan pidana tentang penghinaan ringan yang tidak bersifat pencemaran?",
        {"436", "433"},
        "Untuk pertanyaan mengenai penghinaan ringan, bukti dalam konteks saat ini membahas ketentuan lain dan belum menyertakan pasal penghinaan ringan.",
        "Pasal penghinaan ringan belum tersedia pada kandidat bukti konteks.",
    ),
]

MISSING_CORE_KUHP_NEAR_MISS_VALID: list[tuple[str, set[str], str, str]] = [
    (
        "Apa ancaman pidana untuk penganiayaan berat yang melukai berat orang lain?",
        {"468", "469"},
        "Terkait penganiayaan berat yang Anda tanyakan, bukti dalam konteks saat ini hanya memuat pasal mengenai topik lain dan belum menyertakan rumusan pokok penganiayaan berat.",
        "Pasal pokok penganiayaan berat tidak tersedia pada bukti konteks saat ini.",
    ),
    (
        "Bagaimana aturan pidana bagi penjual yang menipu pembeli dengan menyerahkan barang lain?",
        {"493", "495"},
        "Untuk penipuan penjual terhadap pembeli dalam penyerahan barang, potongan bukti dalam konteks ini membahas ketentuan lain dan belum memuat pasal pokok yang Anda tanyakan.",
        "Pasal penipuan penjual terhadap pembeli belum ada dalam bukti konteks.",
    ),
    (
        "Apa sanksi perbuatan curang dalam perdagangan yang menimbulkan kerugian ekonomi konsumen?",
        {"495", "493"},
        "Mengenai perbuatan curang dalam perdagangan yang merugikan konsumen, kandidat bukti dalam konteks saat ini belum memuat ketentuan pokok yang relevan sehingga tidak dapat dipaksakan.",
        "Pasal perbuatan curang perdagangan tidak ditemukan dalam bukti konteks.",
    ),
    (
        "Bagaimana ketentuan pidana bagi orang yang dengan sengaja merusak kesehatan orang lain?",
        {"466", "468"},
        "Terkait perbuatan merusak kesehatan orang lain, bukti pada konteks saat ini membahas norma berbeda dan belum memuat pasal pokok penganiayaan atau perusakan kesehatan.",
        "Ketentuan pokok penganiayaan tidak tersedia pada bukti konteks.",
    ),
    (
        "Apa ancaman pidana penganiayaan berat yang mengakibatkan korban meninggal dunia?",
        {"468", "469"},
        "Untuk penganiayaan berat yang berakibat kematian, potongan bukti dalam konteks saat ini belum memuat pasal pokoknya sehingga saya belum bisa memastikan ancamannya dari konteks ini.",
        "Pasal penganiayaan berat berakibat kematian tidak ada pada bukti konteks.",
    ),
    (
        "Bagaimana ketentuan pidana untuk kejahatan terhadap keselamatan pelayaran atau kapal?",
        {"331", "332", "333", "334"},
        "Terkait kejahatan terhadap keselamatan pelayaran, bukti dalam konteks saat ini hanya berisi ketentuan topik lain dan belum memuat pasal pelayaran yang dimaksud.",
        "Ketentuan pokok keselamatan pelayaran tidak tersedia dalam bukti konteks.",
    ),
]


# ---------------------------------------------------------------------------
# 3. Civil/Accidental vs Criminal Disambiguation — Stage 1 Router (Gray-Area Everyday Stories)
# ---------------------------------------------------------------------------

CIVIL_VS_CRIMINAL_ROUTER_TRAIN: list[tuple[str, str]] = [
    ("Saya telah meminjam motor terus hilang, apa hukumnya?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Saya pinjam motor teman lalu hilang, apakah saya bisa dipenjara?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Teman saya meminjam HP saya lalu bilang hilang, tapi ada yang lihat HP-nya dipakai orang lain, gimana hukumnya?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Saya meminjam mobil kantor lalu tidak saya kembalikan lewat batas waktu karena saya pakai usaha sendiri, kena pasal apa?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Barang titipan teman di rumah saya hilang dan dia menuduh saya menjualnya, aturan KUHP-nya gimana?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Saya dititipi uang kas arisan lalu sebagian uangnya saya pakai dulu tanpa izin, apa hukumnya?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Kenalan saya meminjam sepeda motor saya lalu malah digadaikan tanpa sepengetahuan saya, masuk pasal apa?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Kalau saya meminjam barang teman lalu sengaja saya hilangkan atau buang karena kesal, kena pasal apa?", "merusak menghancurkan membuat tidak dapat dipakai menghilangkan barang milik orang lain secara melawan hukum"),
    ("Teman saya marah lalu sengaja membanting dan merusak HP saya sampai mati total, apa hukumnya?", "merusak menghancurkan membuat tidak dapat dipakai menghilangkan barang milik orang lain secara melawan hukum"),
    ("Saya kesal sama tetangga lalu sengaja menggores bodi mobilnya sampai rusak parah, kena pasal berapa?", "merusak menghancurkan membuat tidak dapat dipakai menghilangkan barang milik orang lain secara melawan hukum"),
    ("Kalau barang orang lain yang sengaja dirusak nilainya cuma Rp300 ribu, ancamannya tetap sama nggak?", "merusak menghancurkan barang milik orang lain kerugian nilainya tidak lebih dari lima ratus ribu rupiah"),
    ("Orang meminjam uang ke saya dengan cerita bohong kalau anaknya masuk ICU padahal sehat, apakah itu utang biasa atau pidana?", "penipuan memakai nama palsu tipu muslihat rangkaian kata bohong menggerakkan menyerahkan barang memberi utang"),
    ("Ada orang menawarkan investasi fiktif dengan mengaku pejabat bank padahal palsu, itu perdata atau pidana?", "penipuan memakai nama palsu kedudukan palsu tipu muslihat rangkaian kata bohong menggerakkan menyerahkan barang"),
    ("Saya menyewa mobil lalu mematikan alat pengukur kilometer supaya biaya sewanya lebih murah, apakah kena KUHP?", "penipuan tipu muslihat rangkaian kata bohong menghapus piutang memperhitungkan sewa lebih kecil"),
    ("Rekan saya membuat kuitansi pembayaran palsu supaya seolah-olah utangnya ke saya sudah lunas, kena pasal apa?", "pemalsuan surat membuat secara tidak benar memalsu surat menimbulkan hak perikatan pembebasan utang"),
    ("Saya menagih utang tapi malah mengancam akan memukuli peminjam jika tidak langsung menyerahkan motornya, apa hukumnya?", "pemerasan dengan kekerasan ancaman kekerasan memaksa memberikan barang membuat pengakuan utang"),
    ("Tetangga menuduh saya mencuri di depan banyak warga padahal tidak benar, apakah itu cuma salah paham atau pidana?", "pencemaran menyerang kehormatan nama baik menuduhkan suatu hal diketahui umum"),
    ("Kalau saya mengkritik pejabat atau menyampaikan laporan untuk kepentingan umum, apakah bisa kena pencemaran?", "pencemaran tidak dipidana dilakukan untuk kepentingan umum terpaksa membela diri"),
    ("Seseorang memaksa saya menandatangani surat pengakuan utang dengan ancaman akan menyebarkan aib saya, kena pasal apa?", "memaksa orang lain melakukan tidak melakukan membiarkan sesuatu dengan ancaman pencemaran kekerasan"),
    ("Waktu cekcok rebutan parkir, seseorang mendorong dan memukul bahu saya sampai memar, itu masuk pasal apa?", "penganiayaan merusak kesehatan ancaman pidana penjara denda"),
    ("Bagaimana kalau seseorang merusak kesehatan orang lain secara sengaja tanpa memukul, apakah termasuk penganiayaan?", "penganiayaan termasuk perbuatan merusak kesehatan"),
    ("Teman saya meminjam kamera saya dan mengaku hilang, tapi sebenarnya dia jual di toko loak, kena pasal apa?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Kalau orang mengambil barang milik orang lain yang belum ada di tangannya, bedanya apa dengan pinjam lalu tidak dikembalikan?", "perbedaan pencurian dan penggelapan penguasaan barang saat timbulnya niat melawan hukum"),
    ("Seseorang menagih utang dengan mengancam akan menyakiti anak saya jika saya tidak menyerahkan sertifikat rumah, masuk pasal apa?", "pemerasan kekerasan ancaman kekerasan ditujukan orang lain anak istri memaksa memberikan barang"),
    ("Saya meminjam motor saudara untuk sehari tapi malah saya jual ke orang lain tanpa izin, kena pasal apa?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Orang menyewa mobil saya lalu tidak dikembalikan dan justru digadaikan tanpa sepengetahuan saya, masuk pasal apa?", "penggelapan memiliki barang milik orang lain yang berada dalam kekuasaan bukan karena tindak pidana"),
    ("Saya meminjam barang jaminan utang lalu saya jual tanpa izin pemilik barang, apakah itu penggelapan?", "penggelapan barang jaminan utang piutang dijual tanpa izin pemiliknya"),
    ("Seseorang meminjam uang ke saya dengan nama palsu dan alamat palsu lalu kabur, apakah itu penipuan?", "penipuan memakai nama palsu tipu muslihat rangkaian kata bohong menggerakkan memberi utang"),
]

CIVIL_VS_CRIMINAL_ROUTER_VALID: list[tuple[str, str]] = [
    ("Saya beli HP di toko tapi penjualnya diam-diam menukar barang dengan barang lain yang lebih jelek dari yang saya pilih, itu perdata atau pidana?", "penjual menipu pembeli menyerahkan barang lain selain ditentukan keadaan sifat banyaknya barang"),
    ("Penjual beras mengurangi timbangan dan berbohong soal berat karung supaya untung lebih besar, kena pasal apa?", "penjual menipu pembeli keadaan sifat banyaknya barang diserahkan"),
    ("Seseorang menjual barang dengan pengakuan palsu tentang kualitasnya sehingga pembeli rugi besar, masuk pasal KUHP mana?", "perbuatan dengan cara curang mengakibatkan kerugian ekonomi pengakuan palsu tidak memberitahukan keadaan sebenarnya"),
    ("Kalau ada perkelahian dan seseorang sengaja melukai orang lain sampai cacat permanen atau luka berat, masuk pasal apa?", "penganiayaan berat melukai berat orang lain"),
    ("Penjual barang elektronik menyembunyikan fakta bahwa barangnya rusak parah agar pembeli mau membayar penuh, kena pasal apa?", "perbuatan dengan cara curang kerugian ekonomi tidak memberitahukan keadaan sebenarnya perdagangan konsumen"),
    ("Kalau penganiayaan berat sampai menyebabkan korbannya meninggal dunia, ancaman hukumannya berubah jadi apa?", "penganiayaan berat mengakibatkan mati pidana penjara"),
]


# ---------------------------------------------------------------------------
# 4. Civil/Accidental vs Criminal Disambiguation — Stage 2 Curated Specs
#    Balanced positive examples using trap keywords (meminjam, pinjam, motor, utang, jual, sewa)
#    when the true KUHP article (486, 521, 492, 391, 482, 448, 433, 466; valid: 493, 495, 468) IS in evidence!
# ---------------------------------------------------------------------------

CIVIL_VS_CRIMINAL_LEGAL_SPECS: list[dict[str, Any]] = [
    # --- Train: Pinjam motor lalu hilang (EXACT user scenario + paraphrases!) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya telah meminjam motor terus hilang, apa hukumnya?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:521:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Untuk kasus motor pinjaman yang hilang, tidak otomatis masuk pidana. Jika motor hilang murni karena kelalaian atau dicuri pihak lain tanpa niat memiliki, persoalan ini umumnya berkaitan dengan tanggung jawab ganti rugi perdata di luar KUHP. Namun, menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, perbuatan baru dapat masuk pidana penggelapan (ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV, sebagai batas maksimal UU) apabila barang yang dikuasai secara sah justru dimiliki atau dialihkan secara melawan hukum tanpa izin pemilik.",
            "reason": "Pasal 486 dan Penjelasan Pasal 486 KUHP mensyaratkan adanya perbuatan memiliki atau mengalihkan barang secara melawan hukum setelah barang berada dalam kekuasaan pelaku, sehingga kehilangan tanpa unsur kesengajaan melawan hukum perlu dibedakan dari penggelapan.",
            "missing_facts": [
                "Apakah motor tersebut benar-benar hilang karena kelalaian atau dicuri orang lain, atau justru sengaja dialihkan, dijual, atau digadaikan tanpa izin pemilik?",
                "Apakah Anda sudah melaporkan kehilangan dan memberi tahu kronologi sebenarnya kepada pemilik motor?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya pinjam motor teman lalu hilang, apakah saya bisa dipenjara?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Soal motor pinjaman yang hilang, Anda tidak otomatis dipenjara—jika hilangnya murni akibat kelalaian atau dicuri pihak lain tanpa niat menguasai, umumnya ini urusan tanggung jawab perdata di luar KUHP. Merujuk pada Pasal 486 dan Penjelasan Pasal 486 KUHP, ancaman pidana penggelapan (penjara paling lama 4 tahun atau denda kategori IV) baru relevan apabila barang yang dikuasai secara sah sengaja dimiliki atau dialihkan secara melawan hukum.",
            "reason": "Penentuan apakah peristiwa masuk penggelapan pada Pasal 486 bergantung pada ada tidaknya niat serta perbuatan memiliki atau mengalihkan barang secara melawan hukum.",
            "missing_facts": [
                "Bagaimana kronologi hilangnya motor tersebut—apakah dicuri pihak lain di tempat parkir atau dipindahtangankan tanpa izin pemilik?",
                "Apakah ada kesepakatan penggantian atau komunikasi itikad baik dengan pemilik motor?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    # --- Train Multi-Turn Branch A: User clarifies accidental theft -> NOT Pasal 486 penggelapan ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "multi_turn_civil_resolution",
        "history": [
            (
                "Saya telah meminjam motor terus hilang, apa hukumnya?",
                _hist_ans(
                    "needs_facts",
                    "Menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, kehilangan murni umumnya ranah perdata, sedangkan penggelapan mensyaratkan kepemilikan atau pengalihan barang secara melawan hukum.",
                    ["486"],
                    ["Apakah motor hilang karena dicuri/lalai atau sengaja dialihkan tanpa izin?"],
                ),
            ),
        ],
        "question": "Motornya benar-benar hilang dicuri maling waktu saya parkir di depan minimarket, saya sudah lapor polisi dan langsung kasih tahu teman saya.",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:521:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Terima kasih atas kronologi lengkapnya. Berdasarkan Pasal 486 dan Penjelasan Pasal 486 KUHP, unsur tindak pidana penggelapan—yaitu secara melawan hukum memiliki atau mengalihkan barang—tidak tampak terpenuhi bila motor benar-benar hilang dicuri pihak lain tanpa niat memiliki atau menjual. Dengan kondisi tersebut, persoalan penggantian kerugian kepada pemilik motor umumnya masuk ranah tanggung jawab perdata atau musyawarah di luar pidana penggelapan (sementara penilaian akhir tetap berada pada aparat penegak hukum bila ada laporan).",
            "reason": "Pasal 486 dan Penjelasan Pasal 486 KUHP mensyaratkan adanya niat dan perbuatan memiliki barang secara melawan hukum, bukan kehilangan karena pencurian oleh pihak ketiga.",
            "missing_facts": [],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    # --- Train Multi-Turn Branch B: User clarifies intentional pawning -> Matches Pasal 486 penggelapan ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "multi_turn_criminal_resolution",
        "history": [
            (
                "Saya telah meminjam motor terus hilang, apa hukumnya?",
                _hist_ans(
                    "needs_facts",
                    "Menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, kehilangan murni umumnya ranah perdata, sedangkan penggelapan mensyaratkan pengalihan barang secara melawan hukum.",
                    ["486"],
                    ["Apakah motor hilang karena dicuri/lalai atau sengaja dialihkan tanpa izin?"],
                ),
            ),
        ],
        "question": "Sebenarnya motornya tidak dicuri, tapi sempat saya gadaikan ke orang lain tanpa izin pemilik karena butuh uang, lalu tidak bisa saya tebus.",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Dengan tambahan fakta tersebut, menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, menggadaikan motor pinjaman tanpa izin pemilik berkesesuaian dengan unsur tindak pidana penggelapan karena barang yang sudah dikuasai secara sah dialihkan secara melawan hukum. Ancaman pidananya dalam UU adalah pidana penjara paling lama 4 tahun atau pidana denda paling banyak kategori IV (batas maksimal, bukan hukuman otomatis; pembuktian dan putusan tetap di ranah proses hukum).",
            "reason": "Penjelasan Pasal 486 KUHP menegaskan bahwa penggelapan terjadi ketika barang yang dikuasai bukan karena tindak pidana kemudian dimiliki atau dialihkan tanpa izin pemiliknya.",
            "missing_facts": [],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    # --- Additional balanced positive meminjam/pinjam/motor/sewa/jual/utang specs (Pasal 486, 521, 492, 391, 482) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Teman saya meminjam HP saya lalu bilang hilang, tapi ada yang lihat HP-nya dipakai orang lain, gimana hukumnya?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, jika teman Anda meminjam HP secara sah lalu ternyata dengan sengaja mengalihkan atau menjualnya kepada orang lain tanpa izin, perbuatan itu dapat mengarah pada tindak pidana penggelapan dengan ancaman penjara paling lama 4 tahun atau denda kategori IV (batas maksimal UU). Namun bila HP itu benar-benar hilang lalu ditemukan orang lain tanpa keterlibatan teman Anda, unsur penggelapan tidak otomatis terpenuhi.",
            "reason": "Pasal 486 dan Penjelasan Pasal 486 mensyaratkan adanya perbuatan memiliki atau mengalihkan barang pinjaman secara melawan hukum oleh peminjam.",
            "missing_facts": [
                "Apakah ada bukti bahwa teman Anda sendiri yang menjual, menggadaikan, atau menyerahkan HP tersebut tanpa izin?",
                "Apakah HP tersebut memang masih milik Anda tanpa persetujuan pemindahtanganan?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya meminjam motor saudara untuk sehari tapi malah saya jual ke orang lain tanpa izin, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:492:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, menjual motor yang semula dipinjam secara sah tanpa izin pemilik bersesuaian dengan unsur tindak pidana penggelapan, dengan ancaman pidana penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal UU). Kepastian penerapannya tetap bergantung pada fakta kepemilikan dan ketiadaan izin penjualan dari pemilik motor.",
            "reason": "Penjelasan Pasal 486 secara eksplisit mencontohkan penjualan barang yang dikuasai secara sah tanpa izin pemiliknya sebagai wujud penggelapan.",
            "missing_facts": [
                "Apakah pemilik motor sama sekali tidak memberi kuasa atau izin untuk menjual motor tersebut?",
                "Apakah niat menjual muncul setelah motor berada dalam penguasaan Anda, bukan sejak awal meminjam?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Orang menyewa mobil saya lalu tidak dikembalikan dan justru digadaikan tanpa sepengetahuan saya, masuk pasal apa?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:492:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Merujuk pada Pasal 486 dan Penjelasan Pasal 486 KUHP, penyewa yang menguasai mobil berdasarkan sewa lalu menggadaikannya tanpa izin pemilik tidak lagi sekadar melanggar kontrak sewa perdata, melainkan dapat masuk tindak pidana penggelapan dengan ancaman penjara paling lama 4 tahun atau denda kategori IV (batas maksimal UU). Penerapannya bergantung pada pembuktian pengalihan tanpa izin tersebut.",
            "reason": "Mobil sewaan berada dalam kekuasaan penyewa bukan karena tindak pidana, sehingga menggadaikannya tanpa izin pemilik memenuhi pola penguasaan melawan hukum pada Pasal 486.",
            "missing_facts": [
                "Apakah terdapat bukti bahwa penyewa benar-benar menggadaikan mobil tanpa izin tertulis maupun lisan dari pemilik?",
                "Apakah penguasaan mobil semula diawali perjanjian sewa yang sah atau tipu daya sejak awal?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_supported",
        "history": [],
        "question": "Kalau barang yang berada di tangan saya sebagai jaminan utang piutang lalu saya jual tanpa izin pemiliknya, apakah itu penggelapan?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:492:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Ya, tepat sekali. Berdasarkan Pasal 486 dan Penjelasan Pasal 486 KUHP, menjual barang yang dikuasai sebagai jaminan utang-piutang tanpa izin pemiliknya secara eksplisit dicontohkan sebagai tindak pidana penggelapan, dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal UU).",
            "reason": "Penjelasan Pasal 486 secara langsung menyebutkan barang jaminan utang-piutang yang dijual tanpa izin pemilik sebagai contoh penguasaan bukan karena tindak pidana yang berubah menjadi penggelapan.",
            "missing_facts": [],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya meminjam mobil kantor lalu tidak saya kembalikan lewat batas waktu karena saya pakai usaha sendiri tanpa izin, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:521:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Berdasarkan Pasal 486 dan Penjelasan Pasal 486 KUHP, tidak mengembalikan mobil pinjaman dan menguasainya seolah-olah milik sendiri untuk usaha pribadi tanpa izin dapat mengarah pada penggelapan dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal UU). Penerapannya tetap bergantung pada kepastian adanya penguasaan secara melawan hukum melampaui izin pemilik.",
            "reason": "Unsur melawan hukum memiliki barang yang sudah dikuasai secara sah dalam Pasal 486 membedakan keterlambatan biasa dari penggelapan.",
            "missing_facts": [
                "Apakah kantor sudah meminta pengembalian mobil namun Anda tetap menolak atau menguasainya tanpa izin?",
                "Apakah mobil tersebut dipakai di luar batas izin peminjaman yang disepakati?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Kenalan saya meminjam sepeda motor saya lalu malah digadaikan tanpa sepengetahuan saya, masuk pasal apa?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Menurut Pasal 486 dan Penjelasan Pasal 486 KUHP, meminjam motor secara sah lalu menggadaikannya tanpa sepengetahuan pemilik dapat memenuhi unsur tindak pidana penggelapan, dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal UU). Kepastiannya tetap bergantung pada bukti gadai dan ketiadaan izin dari Anda.",
            "reason": "Menggadaikan motor pinjaman tanpa izin pemilik merupakan bentuk penguasaan atau pengalihan melawan hukum atas barang milik orang lain sebagaimana dimaksud Pasal 486.",
            "missing_facts": [
                "Apakah ada bukti bahwa motor tersebut benar digadaikan tanpa persetujuan Anda?",
                "Apakah niat menggadaikan baru muncul setelah motor dipinjam atau sudah direncanakan lewat tipu daya sejak awal?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Teman saya meminjam kamera saya dan mengaku hilang, tapi sebenarnya dia jual di toko loak, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:492:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Berbeda dari kehilangan sungguhan, merujuk pada Pasal 486 dan Penjelasan Pasal 486 KUHP, berpura-pura mengaku hilang padahal kamera pinjaman dijual tanpa izin di toko loak mengarah pada tindak pidana penggelapan dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal UU).",
            "reason": "Penjualan barang pinjaman tanpa izin pemilik mencerminkan perbuatan memiliki secara melawan hukum pada Pasal 486.",
            "missing_facts": [
                "Apakah ada bukti transaksi atau saksi bahwa kamera tersebut memang dijual oleh teman Anda tanpa izin?",
                "Apakah kamera tersebut seluruhnya atau sebagian merupakan milik Anda?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Seseorang meminjam uang ke saya dengan nama palsu dan alamat palsu lalu kabur, apakah itu cuma utang biasa atau penipuan?",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:486:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Jika peminjam memakai nama palsu sejak awal untuk membuat Anda menyerahkan uang, ini berbeda dari gagal bayar utang biasa. Menurut Pasal 492 dan Penjelasan Pasal 492 KUHP, menggerakkan orang lain untuk menyerahkan barang atau memberi utang dengan nama palsu, tipu muslihat, atau rangkaian kata bohong demi keuntungan melawan hukum termasuk penipuan dengan ancaman penjara paling lama 4 tahun atau denda kategori V (batas maksimal UU).",
            "reason": "Pasal 492 dan Penjelasan Pasal 492 mensyaratkan hubungan kausal antara penggunaan nama palsu/tipu daya dengan keputusan korban memberikan uang atau utang.",
            "missing_facts": [
                "Apakah penggunaan nama dan identitas palsu itulah yang membuat Anda percaya dan menyerahkan uang?",
                "Apakah ada bukti identitas palsu dan rangkaian kebohongan sejak awal transaksi?",
            ],
            "evidence_ids": [
                "rag-v2:article:492:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Teman saya marah lalu sengaja membanting dan merusak HP pinjaman saya sampai mati total, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:article:521:ayat-2:part-2",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:486:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Berbeda dengan rusak karena terjatuh tidak sengaja, menurut Pasal 521 ayat (1), ayat (2), dan Penjelasan Pasal 521 ayat (1) KUHP, sengaja menghancurkan barang milik orang lain hingga tidak dapat dipakai lagi secara melawan hukum diancam penjara paling lama 2 tahun 6 bulan atau denda kategori IV. Jika nilai kerugiannya tidak lebih dari Rp500.000,00 (lima ratus ribu rupiah), Pasal 521 ayat (2) menetapkan ancaman penjara paling lama 6 bulan atau denda kategori II (batas maksimal UU).",
            "reason": "Penjelasan Pasal 521 ayat (1) membedakan merusak sementara dari menghancurkan sama sekali, sedangkan ayat (2) meringankan ancaman bila kerugian paling banyak Rp500.000,00 (lima ratus ribu rupiah).",
            "missing_facts": [
                "Apakah HP tersebut benar-benar dibanting secara sengaja dan melawan hukum?",
                "Berapa taksiran nilai kerugian HP tersebut (di atas atau tidak lebih dari Rp500.000,00)?",
            ],
            "evidence_ids": [
                "rag-v2:article:521:ayat-1:part-1",
                "rag-v2:article:521:ayat-2:part-2",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya meminjam motor teman lalu waktu cekcok saya sengaja menghilangkan kunci dan merusak mesinnya supaya tidak bisa dipakai, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:486:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Tindakan sengaja membuat motor orang lain tidak dapat dipakai berbeda dari kerusakan pemakaian biasa. Menurut Pasal 521 ayat (1) dan Penjelasan Pasal 521 ayat (1) KUHP, secara melawan hukum merusak atau membuat tidak dapat dipakai barang milik orang lain diancam penjara paling lama 2 tahun 6 bulan atau denda paling banyak kategori IV (batas maksimal UU).",
            "reason": "Penjelasan Pasal 521 ayat (1) menegaskan bahwa membuat barang tidak dapat dipakai sementara waktu sudah memenuhi pengertian merusak.",
            "missing_facts": [
                "Apakah perusakan mesin dan penghilangan kunci dilakukan secara sengaja serta melawan hukum?",
                "Berapa perkiraan nilai kerugian perbaikan motor tersebut?",
            ],
            "evidence_ids": [
                "rag-v2:article:521:ayat-1:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1",
            ],
        },
    },
    # --- Train: Barang titipan hilang vs dijual (Pasal 486) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Barang titipan teman di rumah saya hilang dan dia menuduh saya menjualnya, aturan KUHP-nya gimana?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:477:ayat-1:part-1", "rag-v2:article:433:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Dalam posisi barang titipan hilang lalu muncul tuduhan penggelapan, berdasarkan Pasal 486 dan Penjelasan Pasal 486 KUHP, tindak pidana penggelapan (ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV) hanya terpenuhi jika penerima titipan secara melawan hukum memiliki atau menjual barang tersebut tanpa izin pemilik. Apabila barang benar-benar hilang tanpa niat memiliki atau mengalihkan, hal itu tidak serta-merta memenuhi penggelapan dan umumnya menyangkut tanggung jawab perdata.",
            "reason": "Pembeda utama antara penggelapan pada Pasal 486 dan kehilangan perdata terletak pada ada tidaknya perbuatan memiliki atau mengalihkan barang titipan secara melawan hukum.",
            "missing_facts": [
                "Apakah ada bukti bahwa barang tersebut hilang karena pencurian/kelalaian, atau ada bukti pengalihan/penjualan oleh penerima titipan?",
                "Bagaimana kesepakatan awal penitipan barang antara Anda dan pemilik barang?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    # --- Train: Uang kas arisan dipakai dulu tanpa izin (Pasal 486) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya dititipi uang kas arisan lalu sebagian uangnya saya pakai dulu tanpa izin, apa hukumnya?",
        "gold_ids": [
            "rag-v2:article:486:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:492:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Terkait pemakaian uang kas arisan titipan tanpa izin, merujuk pada Pasal 486 dan Penjelasan Pasal 486 KUHP, secara melawan hukum memiliki atau memakai barang/uang milik orang lain yang berada dalam penguasaan bukan karena tindak pidana dapat mengarah pada penggelapan dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori IV (batas maksimal UU). Namun penerapannya tetap bergantung pada fakta persetujuan pemilik dan unsur melawan hukumnya.",
            "reason": "Unsur melawan hukum pada Pasal 486 mensyaratkan penguasaan atau pemakaian barang/uang melampaui izin yang diberikan pemiliknya.",
            "missing_facts": [
                "Apakah para peserta arisan sama sekali tidak memberikan izin atas pemakaian dana tersebut?",
                "Apakah uang tersebut digunakan untuk kepentingan pribadi sehingga tidak dapat dikembalikan sesuai kesepakatan?",
            ],
            "evidence_ids": [
                "rag-v2:article:486:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-486:part-1",
            ],
        },
    },
    # --- Train: Merusak/menghilangkan barang orang lain: sengaja vs tidak sengaja (Pasal 521) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Kalau saya meminjam barang teman lalu sengaja saya hilangkan atau rusak karena kesal, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:article:521:ayat-2:part-2",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:486:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Berbeda dengan rusak tidak sengaja yang masuk perdata, menurut Pasal 521 ayat (1), ayat (2), dan Penjelasan Pasal 521 ayat (1) KUHP, perbuatan secara melawan hukum merusak, menghancurkan, membuat tidak dapat dipakai, atau menghilangkan barang milik orang lain diancam penjara paling lama 2 tahun 6 bulan atau denda kategori IV. Namun jika nilai kerugiannya tidak lebih dari Rp500.000,00 (lima ratus ribu rupiah), berdasarkan Pasal 521 ayat (2) ancamannya lebih ringan, yakni penjara paling lama 6 bulan atau denda kategori II (batas maksimal UU).",
            "reason": "Pasal 521 membedakan ancaman pidana berdasarkan besar nilai kerugian, sedangkan sifat melawan hukum dan kesengajaan membedakannya dari kerusakan tidak sengaja yang masuk ranah perdata.",
            "missing_facts": [
                "Berapa perkiraan nilai kerugian barang yang dirusak atau dihilangkan tersebut (apakah melebihi Rp500.000,00 atau tidak)?",
                "Apakah kerusakan atau penghilangan benar-benar dilakukan secara sengaja dan melawan hukum?",
            ],
            "evidence_ids": [
                "rag-v2:article:521:ayat-1:part-1",
                "rag-v2:article:521:ayat-2:part-2",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1",
            ],
        },
    },
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_supported",
        "history": [],
        "question": "Kalau barang orang lain yang sengaja dirusak nilainya cuma Rp300 ribu, ancamannya tetap 2 tahun 6 bulan nggak?",
        "gold_ids": [
            "rag-v2:article:521:ayat-1:part-1",
            "rag-v2:article:521:ayat-2:part-2",
        ],
        "preferred_distractors": ["rag-v2:explanation:UU-1-2023:penjelasan:pasal-521:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Berbeda, ancamannya lebih ringan. Menurut Pasal 521 ayat (1) dan ayat (2) KUHP, ancaman penjara paling lama 2 tahun 6 bulan atau denda kategori IV berlaku secara umum pada ayat (1), tetapi karena kerugiannya tidak lebih dari Rp500.000,00 (lima ratus ribu rupiah), Pasal 521 ayat (2) menetapkan ancaman penjara paling lama 6 bulan atau denda paling banyak kategori II (batas maksimal dalam UU).",
            "reason": "Nilai kerugian paling banyak Rp500.000,00 memindahkan ancaman pidana dari Pasal 521 ayat (1) ke ketentuan yang lebih ringan pada Pasal 521 ayat (2).",
            "missing_facts": [],
            "evidence_ids": [
                "rag-v2:article:521:ayat-1:part-1",
                "rag-v2:article:521:ayat-2:part-2",
            ],
        },
    },
    # --- Train: Utang biasa (Perdata) vs Penipuan dengan rangkaian kata bohong (Pasal 492) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Orang meminjam uang ke saya dengan cerita bohong kalau anaknya masuk ICU padahal sehat, apakah itu utang biasa atau pidana?",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:486:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Jika murni gagal bayar utang tanpa tipu daya sejak awal, itu ranah perdata di luar KUHP. Namun, menurut Pasal 492 dan Penjelasan Pasal 492 KUHP, menggerakkan orang lain untuk menyerahkan barang atau memberi utang dengan memakai nama/kedudukan palsu, tipu muslihat, atau rangkaian kata bohong demi keuntungan secara melawan hukum termasuk tindak pidana penipuan dengan ancaman penjara paling lama 4 tahun atau denda paling banyak kategori V (batas maksimal UU).",
            "reason": "Penjelasan Pasal 492 menegaskan harus ada hubungan kausal antara daya upaya bohong atau tipu muslihat yang digunakan pelaku dengan keputusan korban menyerahkan uang/utang.",
            "missing_facts": [
                "Apakah rangkaian kebohongan soal kondisi darurat itulah yang secara langsung membuat Anda tergerak meminjamkan uang?",
                "Apakah terdapat bukti bahwa cerita tersebut memang direkayasa sejak awal untuk menguntungkan diri secara melawan hukum?",
            ],
            "evidence_ids": [
                "rag-v2:article:492:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
            ],
        },
    },
    # --- Train: Mematikan kilometer mobil sewaan (Contoh eksplisit Penjelasan Pasal 492!) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_supported",
        "history": [],
        "question": "Kalau penyewa mobil sengaja mematikan alat pengukur kilometer supaya biaya sewanya lebih murah, itu cuma pelanggaran kontrak atau kena KUHP?",
        "gold_ids": [
            "rag-v2:article:492:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:486:body:part-1", "rag-v2:article:521:ayat-1:part-1"],
        "target": {
            "status": "supported",
            "summary": "Itu tidak sekadar pelanggaran kontrak biasa. Berdasarkan Pasal 492 dan Penjelasan Pasal 492 KUHP, menghentikan sementara pencatat kilometer mobil sewaan agar pemilik menghitung biaya sewa lebih kecil secara eksplisit dicontohkan sebagai wujud tindak pidana penipuan (ancaman penjara paling lama 4 tahun atau denda paling banyak kategori V, sebagai batas maksimal UU).",
            "reason": "Penjelasan Pasal 492 secara langsung memasukkan rekayasa pencatat kilometer kendaraan sewaan sebagai bentuk tipu muslihat untuk mengurangi utang/biaya sewa.",
            "missing_facts": [],
            "evidence_ids": [
                "rag-v2:article:492:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-492:part-1",
            ],
        },
    },
    # --- Train: Kuitansi palsu pembebasan utang (Pasal 391) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Rekan saya membuat kuitansi pembayaran palsu supaya seolah-olah utangnya ke saya sudah lunas, itu urusan utang perdata atau kena KUHP?",
        "gold_ids": ["rag-v2:article:391:ayat-1:part-1"],
        "preferred_distractors": ["rag-v2:article:492:body:part-1", "rag-v2:article:486:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Meski pokok utangnya adalah urusan perdata, kuitansi palsu berbeda lagi. Menurut Pasal 391 ayat (1) dan ayat (2) KUHP, membuat secara tidak benar, memalsu, atau menggunakan surat palsu yang dapat menimbulkan pembebasan utang atau bukti suatu hal—jika penggunaannya dapat menimbulkan kerugian—diancam pidana pemalsuan surat paling lama 6 tahun penjara atau denda paling banyak kategori VI (batas maksimal UU).",
            "reason": "Pasal 391 secara tegas mencakup surat yang dapat menimbulkan pembebasan utang atau bukti suatu hal selama terdapat maksud penggunaan seolah-olah benar dan potensi kerugian.",
            "missing_facts": [
                "Apakah kuitansi tersebut benar-benar dibuat tidak benar atau dipalsukan tanpa pembayaran yang sah?",
                "Apakah kuitansi palsu tersebut dimaksudkan untuk digunakan seolah-olah asli dan berpotensi menimbulkan kerugian bagi Anda?",
            ],
            "evidence_ids": ["rag-v2:article:391:ayat-1:part-1"],
        },
    },
    # --- Train: Menagih utang dengan ancaman kekerasan (Pasal 482) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Ada penagih utang mengancam akan memukuli saya atau menyakiti anak saya jika saya tidak langsung menyerahkan motor, apakah itu tetap urusan utang biasa?",
        "gold_ids": [
            "rag-v2:article:482:ayat-1:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-482:ayat-1:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:448:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Walaupun hubungan utangnya bersifat perdata, cara penagihan dengan ancaman kekerasan bukan lagi urusan utang biasa. Menurut Pasal 482 ayat (1) dan Penjelasan Pasal 482 ayat (1) KUHP, memaksa orang dengan kekerasan atau ancaman kekerasan—termasuk ancaman terhadap anak atau pasangan—untuk menyerahkan barang atau membuat pengakuan utang demi keuntungan secara melawan hukum masuk tindak pidana pemerasan dengan ancaman penjara paling lama 9 tahun (batas maksimal UU).",
            "reason": "Penjelasan Pasal 482 ayat (1) menegaskan ancaman kekerasan tidak harus ditujukan langsung kepada korban, melainkan dapat ditujukan kepada anak, istri, atau suami, dan tetap berlaku meski pemaksaan gagal.",
            "missing_facts": [
                "Apakah terdapat unsur melawan hukum dan maksud menguntungkan diri sendiri atau orang lain di luar hak penagihan yang sah?",
                "Bentuk kekerasan atau ancaman kekerasan apa yang disampaikan dan apakah ada saksi atau bukti rekamannya?",
            ],
            "evidence_ids": [
                "rag-v2:article:482:ayat-1:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-482:ayat-1:part-1",
            ],
        },
    },
    # --- Train: Memaksa dengan ancaman menyebarkan aib (Pasal 448) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Seseorang memaksa saya menandatangani surat perjanjian dengan ancaman akan menyebarkan aib saya ke kantor, kena pasal apa?",
        "gold_ids": [
            "rag-v2:article:448:ayat-1:part-1",
            "rag-v2:article:448:ayat-2:part-2",
        ],
        "preferred_distractors": ["rag-v2:article:482:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Merujuk pada Pasal 448 ayat (1) dan ayat (2) KUHP, memaksa orang lain melakukan, tidak melakukan, atau membiarkan sesuatu dengan ancaman pencemaran lisan maupun tertulis diancam penjara paling lama 1 tahun atau denda paling banyak kategori II (batas maksimal UU). Berdasarkan Pasal 448 ayat (2), delik pemaksaan dengan ancaman pencemaran ini hanya dapat dituntut atas pengaduan korban.",
            "reason": "Pasal 448 ayat (1) huruf b mengatur pemaksaan melalui ancaman pencemaran, dan ayat (2) menjadikannya delik aduan yang memerlukan pengaduan korban.",
            "missing_facts": [
                "Apakah ancaman penyebaran aib tersebut benar-benar dipakai untuk memaksa Anda menandatangani surat tersebut?",
                "Apakah korban bermaksud mengajukan pengaduan resmi sesuai syarat delik aduan pada Pasal 448 ayat (2)?",
            ],
            "evidence_ids": [
                "rag-v2:article:448:ayat-1:part-1",
                "rag-v2:article:448:ayat-2:part-2",
            ],
        },
    },
    # --- Train: Salah paham/kritik kepentingan umum vs Pencemaran (Pasal 433) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Tetangga menuduh saya mencuri di depan banyak warga padahal tidak benar, apakah itu cuma salah paham atau pidana?",
        "gold_ids": [
            "rag-v2:article:433:ayat-1:part-1",
            "rag-v2:article:433:ayat-2:part-2",
            "rag-v2:article:433:ayat-3:part-3",
        ],
        "preferred_distractors": ["rag-v2:article:448:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Menurut Pasal 433 ayat (1), ayat (2), dan ayat (3) KUHP, menyerang kehormatan atau nama baik orang lain dengan menuduhkan suatu hal agar diketahui umum diancam pidana pencemaran paling lama 9 bulan penjara atau denda kategori II (lisan), atau paling lama 1 tahun 6 bulan penjara atau denda kategori III jika dilakukan secara tertulis/gambar yang disiarkan di tempat umum. Namun berdasarkan Pasal 433 ayat (3), perbuatan itu tidak dipidana jika dilakukan untuk kepentingan umum atau karena terpaksa membela diri.",
            "reason": "Pasal 433 membedakan bentuk lisan dan tertulis sekaligus memberikan pengecualian pada ayat (3) apabila dilakukan untuk kepentingan umum atau pembelaan diri terpaksa.",
            "missing_facts": [
                "Apakah tuduhan disampaikan secara lisan atau melalui tulisan/gambar yang disiarkan di tempat umum?",
                "Apakah ada maksud agar tuduhan diketahui umum, dan apakah tidak ada alasan kepentingan umum atau pembelaan diri terpaksa?",
            ],
            "evidence_ids": [
                "rag-v2:article:433:ayat-1:part-1",
                "rag-v2:article:433:ayat-2:part-2",
                "rag-v2:article:433:ayat-3:part-3",
            ],
        },
    },
    # --- Train: Cekcok/dorong-dorongan/penganiayaan (Pasal 466) ---
    {
        "split": "train",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Waktu cekcok rebutan parkir, seseorang memukul bahu saya sampai memar dan nyeri, apakah bisa masuk pasal KUHP?",
        "gold_ids": [
            "rag-v2:article:466:ayat-1:part-1",
            "rag-v2:article:466:ayat-2:part-2",
            "rag-v2:article:466:ayat-4:part-4",
        ],
        "preferred_distractors": ["rag-v2:article:448:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Berdasarkan Pasal 466 ayat (1), ayat (2), dan ayat (4) KUHP, penganiayaan (termasuk perbuatan yang merusak kesehatan) diancam pidana penjara paling lama 2 tahun 6 bulan atau denda paling banyak kategori III, dan bila mengakibatkan luka berat ancamannya naik menjadi paling lama 5 tahun penjara (batas maksimal UU). Penentuan pasalnya tetap memerlukan kejelasan fakta luka dan kesengajaan perbuatan.",
            "reason": "Pasal 466 membedakan penganiayaan biasa dari penganiayaan yang mengakibatkan luka berat serta menegaskan perbuatan merusak kesehatan tercakup di dalamnya.",
            "missing_facts": [
                "Apakah pukulan dilakukan secara sengaja dan bagaimana tingkat luka berdasarkan pemeriksaan medis (luka biasa atau luka berat)?",
                "Apakah kejadian tersebut merupakan pemukulan sepihak atau ada unsur pembelaan diri?",
            ],
            "evidence_ids": [
                "rag-v2:article:466:ayat-1:part-1",
                "rag-v2:article:466:ayat-2:part-2",
                "rag-v2:article:466:ayat-4:part-4",
            ],
        },
    },
    # --- Validation Disjoint Articles (493, 495, 468): Civil vs Criminal! ---
    {
        "split": "validation",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Saya beli HP di toko tapi penjualnya diam-diam menukar barang dengan barang lain yang lebih jelek dari yang saya pilih, itu cuma masalah jual beli atau pidana?",
        "gold_ids": ["rag-v2:article:493:body:part-1"],
        "preferred_distractors": ["rag-v2:article:495:body:part-1", "rag-v2:article:468:ayat-1:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Jika murni kesalahan pengambilan tanpa kesengajaan, biasanya diselesaikan sebagai keluhan jual-beli perdata. Namun, menurut Pasal 493 KUHP, penjual yang menipu pembeli dengan menyerahkan barang lain selain yang ditentukan pembeli atau menipu tentang keadaan, sifat, maupun banyaknya barang diancam penjara paling lama 2 tahun atau denda paling banyak kategori IV (batas maksimal UU).",
            "reason": "Pasal 493 KUHP mensyaratkan adanya penipuan oleh penjual mengenai identitas, keadaan, sifat, atau jumlah barang yang diserahkan, bukan kekeliruan biasa tanpa niat menipu.",
            "missing_facts": [
                "Apakah penukaran barang tersebut dilakukan secara sengaja untuk menipu pembeli atau sekadar kekeliruan pengemasan?",
                "Apakah ada bukti kesepakatan mengenai spesifikasi barang yang semula dipilih dan barang yang diserahkan?",
            ],
            "evidence_ids": ["rag-v2:article:493:body:part-1"],
        },
    },
    {
        "split": "validation",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Penjual barang elektronik menyembunyikan fakta bahwa barangnya rusak parah agar saya mau membayar penuh, itu urusan perdata atau pidana KUHP?",
        "gold_ids": [
            "rag-v2:article:495:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-495:part-1",
        ],
        "preferred_distractors": ["rag-v2:article:493:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Perselisihan mutu biasa umumnya ditangani secara perdata, tetapi menurut Pasal 495 dan Penjelasan Pasal 495 KUHP, perbuatan dengan cara curang dalam perdagangan melalui pengakuan palsu atau tidak memberitahukan keadaan sebenarnya sehingga orang lain menderita kerugian ekonomi diancam penjara paling lama 1 tahun atau denda paling banyak kategori II (batas maksimal UU).",
            "reason": "Penjelasan Pasal 495 KUHP menegaskan ketentuan ini melindungi konsumen dari penjual yang memberi pengakuan palsu atau menyembunyikan sifat/keadaan barang sebenarnya hingga menimbulkan kerugian ekonomi.",
            "missing_facts": [
                "Apakah penjual benar-benar mengetahui kerusakan tersebut lalu sengaja menyembunyikannya atau memberi pengakuan palsu?",
                "Apakah kerugian ekonomi yang dialami pembeli muncul langsung akibat keterangan tidak benar tersebut?",
            ],
            "evidence_ids": [
                "rag-v2:article:495:body:part-1",
                "rag-v2:explanation:UU-1-2023:penjelasan:pasal-495:part-1",
            ],
        },
    },
    {
        "split": "validation",
        "style": "semi_formal",
        "question_type": "multi_turn_civil_resolution",
        "history": [
            (
                "Saya beli HP di toko tapi barang yang diterima beda dari yang saya pilih, itu cuma masalah jual beli atau pidana?",
                _hist_ans(
                    "needs_facts",
                    "Menurut Pasal 493 KUHP, penjual yang sengaja menipu pembeli dengan menyerahkan barang lain diancam penjara paling lama 2 tahun atau denda kategori IV.",
                    ["493"],
                    ["Apakah penukaran dilakukan sengaja untuk menipu atau kekeliruan pengemasan?"],
                ),
            ),
        ],
        "question": "Ternyata setelah saya cek ke tokonya, pegawainya salah ambil dus karena stoknya sebelahan dan mereka langsung mengganti dengan HP yang saya pilih.",
        "gold_ids": ["rag-v2:article:493:body:part-1"],
        "preferred_distractors": ["rag-v2:article:495:body:part-1"],
        "target": {
            "status": "supported",
            "summary": "Syukurlah masalahnya langsung terjelaskan. Berdasarkan Pasal 493 KUHP, ketentuan pidana tersebut ditujukan pada penjual yang menipu pembeli dalam penyerahan barang; karena ternyata itu murni kekeliruan pengambilan dus tanpa niat menipu dan sudah langsung diganti, unsur penipuan pada Pasal 493 tidak tampak terpenuhi dan persoalannya selesai secara perdata/layanan jual-beli.",
            "reason": "Pasal 493 KUHP mensyaratkan adanya perbuatan menipu pembeli, bukan kesalahan pengemasan tanpa kesengajaan yang segera diperbaiki.",
            "missing_facts": [],
            "evidence_ids": ["rag-v2:article:493:body:part-1"],
        },
    },
    {
        "split": "validation",
        "style": "semi_formal",
        "question_type": "civil_vs_criminal_needs_facts",
        "history": [],
        "question": "Kalau seseorang melukai orang lain sampai cacat berat saat bertengkar, apa hukumannya menurut KUHP?",
        "gold_ids": [
            "rag-v2:article:468:ayat-1:part-1",
            "rag-v2:article:468:ayat-2:part-2",
        ],
        "preferred_distractors": ["rag-v2:article:493:body:part-1"],
        "target": {
            "status": "needs_facts",
            "summary": "Menurut Pasal 468 ayat (1) dan ayat (2) KUHP, perbuatan melukai berat orang lain merupakan penganiayaan berat dengan ancaman pidana penjara paling lama 8 tahun, dan apabila mengakibatkan korban meninggal dunia ancamannya naik menjadi paling lama 10 tahun penjara (batas maksimal UU). Kepastian penerapannya tetap bergantung pada fakta kesengajaan melukai berat dan hasil pemeriksaan medis.",
            "reason": "Pasal 468 membedakan penganiayaan berat biasa dari penganiayaan berat yang berakibat kematian, serta mensyaratkan unsur melukai berat.",
            "missing_facts": [
                "Apakah luka yang dialami korban memenuhi kategori luka berat menurut pemeriksaan medis?",
                "Apakah perbuatan tersebut dilakukan dengan sengaja untuk melukai berat atau terjadi karena kecelakaan/pembelaan diri?",
            ],
            "evidence_ids": [
                "rag-v2:article:468:ayat-1:part-1",
                "rag-v2:article:468:ayat-2:part-2",
            ],
        },
    },
]
