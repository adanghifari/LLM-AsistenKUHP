"""Build a versioned behavior-augmented SFT dataset from immutable final v1."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.engine import SYSTEM_PROMPT, validate_model_output
from kuhp_assistant.rag_snapshot import load_snapshot
from transformers import AutoTokenizer
from trl.chat_template_utils import get_training_chat_template, is_chat_template_stop_token_trained

BASE = ROOT / "data/sft/final/v1"
FINAL = ROOT / "data/sft/final/v2"
AUDIT = ROOT / "audit/sft_behavior_v2"
SNAPSHOT_DIR = ROOT / "data/rag/v2"
TOKENIZER_DIR = ROOT / ".models/Qwen3-4B"
MAX_LENGTH = 1024

# These article groups remain training-only. Each row is grounded in one exact
# active snapshot chunk; the target asks for facts the statute itself requires.
TRAIN_FACTS: dict[str, list[dict[str, Any]]] = {
    "242": [
        {
            "facts": "Di sebuah grup yang jangkauan anggotanya belum diketahui, seseorang menulis komentar tentang suatu kelompok. Isi persis komentar dan dasar pengelompokan yang dimaksud juga belum jelas.",
            "summary": "Pasal 242 menyebut pernyataan di muka umum yang memuat permusuhan, kebencian, atau penghinaan terhadap golongan atau kelompok penduduk Indonesia berdasarkan dasar yang tercantum dalam pasal. Cerita ini belum menjelaskan jangkauan publik, isi komentar, dan kelompok yang dituju.",
            "reason": "Bukti Pasal 242 mensyaratkan pernyataan di muka umum, muatan tertentu, serta golongan atau kelompok dengan dasar yang disebut pasal.",
            "missing_facts": ["Siapa yang dapat mengakses atau mendengar pernyataan itu?", "Apa isi lengkapnya dan kelompok apa yang dituju?"],
        },
        {
            "facts": "Dalam pertemuan terbuka, seseorang menyampaikan kritik keras kepada beberapa orang. Belum diketahui apakah yang dibicarakan merupakan golongan atau kelompok penduduk Indonesia dan apa konteks lengkap ucapannya.",
            "summary": "Pasal 242 mengatur pernyataan di muka umum tentang permusuhan, kebencian, atau penghinaan terhadap golongan atau kelompok penduduk Indonesia berdasarkan dasar yang tercantum dalam pasal. Kritik keras saja belum menjelaskan muatan dan sasaran yang disyaratkan.",
            "reason": "Bukti Pasal 242 membatasi ketentuan pada muatan dan kelompok yang disebut di dalam pasal, sehingga konteks ucapan masih perlu diketahui.",
            "missing_facts": ["Apa kata-kata dan konteks lengkap pernyataannya?", "Apakah sasaran merupakan golongan atau kelompok yang dimaksud dalam Pasal 242 dan atas dasar apa?"],
        },
    ],
    "267": [
        {
            "facts": "Sekelompok orang menghentikan jalannya suatu pertemuan umum. Belum diketahui apakah pertemuan itu sah atau apakah penghentian dilakukan dengan kekerasan maupun ancaman kekerasan.",
            "summary": "Pasal 267 mengatur perintangan atau pembubaran rapat umum yang sah dengan kekerasan atau ancaman kekerasan. Fakta tentang keabsahan rapat dan cara penghentiannya belum tersedia.",
            "reason": "Bukti Pasal 267 secara khusus mensyaratkan rapat umum yang sah serta kekerasan atau ancaman kekerasan untuk merintangi atau membubarkannya.",
            "missing_facts": ["Apakah rapat tersebut merupakan rapat umum yang sah?", "Apakah ada kekerasan atau ancaman kekerasan, dan bagaimana tindakan itu menghalangi rapat?"],
        },
        {
            "facts": "Seseorang meminta peserta meninggalkan rapat umum dan acara berhenti. Cerita belum menyebut apakah permintaan disertai ancaman kekerasan atau apakah acara memang dibubarkan oleh tindakan tersebut.",
            "summary": "Pasal 267 menyebut perbuatan merintangi atau membubarkan rapat umum yang sah dengan kekerasan atau ancaman kekerasan. Permintaan agar peserta pergi belum menjawab apakah unsur cara dan akibat yang disebut pasal ada.",
            "reason": "Bukti Pasal 267 mensyaratkan kekerasan atau ancaman kekerasan yang merintangi atau membubarkan rapat umum yang sah.",
            "missing_facts": ["Apakah rapatnya sah dan terbuka untuk umum?", "Apa bentuk kekerasan atau ancaman yang terjadi, jika ada, dan apakah rapat terhalang atau bubar karenanya?"],
        },
    ],
    "281": [
        {
            "facts": "Seseorang meminta penyidik menghentikan pemeriksaan. Belum diketahui apakah permintaan itu disampaikan dengan memaksa atau membujuk, maupun apa maksud dan konteks tugas penyidik saat itu.",
            "summary": "Pasal 281 mengatur maksud menghalang-halangi, mengintimidasi, atau memengaruhi pejabat yang menjalankan tugas tertentu, dengan cara memaksa atau membujuk agar tugas dilakukan atau tidak dilakukan. Fakta dalam cerita belum menjelaskan cara, maksud, dan tugas yang sedang dijalankan.",
            "reason": "Bukti Pasal 281 memuat unsur maksud tertentu, cara memaksa atau membujuk, dan pejabat yang melaksanakan tugas yang disebut pasal.",
            "missing_facts": ["Apa bentuk komunikasi atau tindakan yang digunakan; apakah ada pemaksaan atau bujukan?", "Apa maksud orang tersebut dan tugas apa yang sedang dijalankan pejabat?"],
        },
        {
            "facts": "Seseorang berbicara dengan pejabat tentang suatu perkara. Belum ada informasi apakah pejabat itu sedang melakukan penyidikan, penuntutan, pemeriksaan di sidang, atau menjalankan putusan; tujuan dan cara pembicaraan juga belum diketahui.",
            "summary": "Pasal 281 merujuk pada pejabat yang menjalankan tugas penyidikan, penuntutan, pemeriksaan di sidang pengadilan, atau pelaksanaan putusan, serta maksud tertentu yang dilakukan dengan memaksa atau membujuk. Pembicaraan saja belum menunjukkan unsur-unsur tersebut.",
            "reason": "Bukti Pasal 281 mensyaratkan jenis tugas, maksud menghalang-halangi atau memengaruhi, dan cara memaksa atau membujuk.",
            "missing_facts": ["Apa tugas pejabat pada saat itu?", "Apa tujuan dan cara pembicaraan tersebut; apakah ada pemaksaan atau bujukan?"],
        },
    ],
    "234": [
        {
            "facts": "Sebuah bendera negara robek ketika dipindahkan. Belum diketahui siapa yang merobeknya, bagaimana peristiwa terjadi, atau apakah ada maksud menodai, menghina, maupun merendahkan kehormatan bendera.",
            "summary": "Pasal 234 menyebut perbuatan terhadap bendera negara, termasuk merusak atau merobek, yang dilakukan dengan maksud menodai, menghina, atau merendahkan kehormatannya. Cerita ini belum menjelaskan perbuatan dan maksud yang disyaratkan.",
            "reason": "Bukti Pasal 234 mensyaratkan perbuatan terhadap bendera negara sekaligus maksud tertentu; kerusakan saja belum menjelaskan maksud tersebut.",
            "missing_facts": ["Bagaimana bendera itu robek dan apa peran orang yang ditanyakan?", "Apakah ada bukti mengenai maksud menodai, menghina, atau merendahkan kehormatan bendera?"],
        },
        {
            "facts": "Dalam sebuah acara, seseorang membakar kain yang disebut sebagai bendera negara. Belum diketahui apakah benda itu benar bendera negara dan apa tujuan pembakaran tersebut.",
            "summary": "Pasal 234 mengatur tindakan terhadap bendera negara dengan maksud menodai, menghina, atau merendahkan kehormatannya. Identitas benda dan tujuan tindakan dalam cerita belum jelas.",
            "reason": "Bukti Pasal 234 mensyaratkan bahwa objeknya bendera negara dan tindakan dilakukan dengan salah satu maksud yang disebut pasal.",
            "missing_facts": ["Apakah objek tersebut bendera negara?", "Apa konteks dan tujuan pembakaran itu?"],
        },
    ],
    "266": [
        {
            "facts": "Dalam suatu rapat umum, beberapa orang berteriak dan acara sempat terhenti. Belum diketahui apakah rapat tersebut sah dan apakah keributan itu benar-benar mengganggu jalannya rapat.",
            "summary": "Pasal 266 mengatur perbuatan yang menimbulkan kekacauan sehingga mengganggu rapat umum yang sah.",
            "reason": "Fakta yang disampaikan belum memastikan seluruh unsur Pasal 266 dalam bukti.",
            "missing_facts": ["Apakah rapat tersebut rapat umum yang sah?", "Apa yang dilakukan dan apakah perbuatan itu menimbulkan kekacauan yang mengganggu rapat?"],
        },
        {
            "facts": "Peserta meninggalkan sebuah rapat umum setelah terjadi perdebatan. Belum diketahui apakah perdebatan itu menimbulkan kekacauan yang mengganggu rapat atau apakah rapat tersebut sah.",
            "summary": "Pasal 266 menyebut kekacauan yang mengganggu rapat umum yang sah.",
            "reason": "Bukti Pasal 266 mensyaratkan kekacauan yang mengganggu rapat umum yang sah, sedangkan kedua fakta itu belum jelas.",
            "missing_facts": ["Apakah rapatnya merupakan rapat umum yang sah?", "Apakah perdebatan menimbulkan kekacauan dan mengganggu jalannya rapat?"],
        },
    ],
    "316": [
        {
            "facts": "Seseorang tampak mabuk di tempat umum. Belum diketahui apakah ia mengganggu ketertiban atau mengancam keselamatan orang lain.",
            "summary": "Pasal 316 ayat (1) mengatur orang yang mabuk di tempat umum dan mengganggu ketertiban atau mengancam keselamatan orang lain.",
            "reason": "Fakta yang disampaikan belum memastikan seluruh unsur Pasal 316 dalam bukti.",
            "missing_facts": ["Apa yang menunjukkan orang tersebut mabuk di tempat umum?", "Apakah ia mengganggu ketertiban atau mengancam keselamatan orang lain?"],
        },
        {
            "facts": "Seseorang diduga mabuk saat bekerja. Belum diketahui apakah pekerjaannya harus dilakukan dengan sangat hati-hati atau dapat membahayakan nyawa maupun kesehatan orang lain.",
            "summary": "Pasal 316 ayat (2) menyebut orang mabuk yang melakukan pekerjaan yang memerlukan kehati-hatian khusus atau dapat membahayakan nyawa maupun kesehatan orang lain.",
            "reason": "Bukti Pasal 316 ayat (2) mensyaratkan keadaan mabuk dan sifat pekerjaan yang disebut pasal.",
            "missing_facts": ["Apakah orang itu mabuk saat bekerja?", "Apakah pekerjaan itu memerlukan kehati-hatian khusus atau dapat membahayakan nyawa maupun kesehatan orang lain?"],
        },
    ],
    "33": [
        {
            "facts": "Seseorang merusak pintu untuk membantu orang yang terjebak. Belum diketahui keadaan yang dihadapi dan apakah perbuatan itu dilakukan karena keadaan darurat.",
            "summary": "Pasal 33 menyebut perbuatan yang dilarang tidak dipidana jika dilakukan karena keadaan darurat.",
            "reason": "Bukti Pasal 33 mensyaratkan adanya keadaan darurat yang menjadi alasan perbuatan.",
            "missing_facts": ["Keadaan apa yang sedang dihadapi saat itu?", "Apa hubungan keadaan tersebut dengan keputusan merusak pintu?"],
        },
        {
            "facts": "Seseorang memindahkan barang milik orang lain ketika terjadi gangguan di sekitar lokasi. Belum diketahui apakah situasi itu merupakan keadaan darurat dan apakah tindakan tersebut dilakukan karenanya.",
            "summary": "Pasal 33 menyebut perbuatan terlarang tidak dipidana jika dilakukan karena keadaan darurat.",
            "reason": "Fakta yang disampaikan belum memastikan apakah perbuatan dilakukan karena keadaan darurat sebagaimana disebut Pasal 33.",
            "missing_facts": ["Apa bentuk gangguan dan apakah keadaan tersebut darurat?", "Apakah tindakan memindahkan barang dilakukan karena keadaan tersebut?"],
        },
    ],
    "506": [
        {
            "facts": "Seseorang menyebarkan kabar yang diduga bohong tentang suatu barang dagangan dan harganya berubah. Belum diketahui kebenaran kabar, maksud penyebar, atau hubungan kabar dengan perubahan harga.",
            "summary": "Pasal 506 menyebut penyiaran kabar bohong dengan maksud menguntungkan diri sendiri atau orang lain secara melawan hukum yang mengakibatkan perubahan harga barang dagangan, dana, transaksi keuangan, atau surat berharga. Fakta tentang maksud dan hubungan akibat belum jelas.",
            "reason": "Bukti Pasal 506 mensyaratkan kabar bohong, maksud tertentu, dan akibat pada harga yang disebut pasal.",
            "missing_facts": ["Apa bukti bahwa kabar tersebut bohong dan apa maksud penyebarnya?", "Apakah perubahan harga terjadi akibat penyiaran kabar itu?"],
        },
        {
            "facts": "Setelah sebuah informasi tersebar, harga suatu surat berharga turun. Belum diketahui apakah informasi itu bohong, siapa yang menyebarkannya, dan apakah ada maksud memperoleh keuntungan secara melawan hukum.",
            "summary": "Pasal 506 mengatur penyiaran kabar bohong dengan maksud menguntungkan diri sendiri atau orang lain secara melawan hukum yang mengakibatkan naik atau turunnya harga. Informasi yang tersedia belum menjelaskan kebenaran kabar, maksud, dan kaitan akibat.",
            "reason": "Bukti Pasal 506 mensyaratkan kabar bohong, maksud menguntungkan secara melawan hukum, serta perubahan harga sebagai akibatnya.",
            "missing_facts": ["Apakah informasi yang disebarkan terbukti bohong dan siapa yang menyebarkannya?", "Apakah penyebar bermaksud memperoleh keuntungan secara melawan hukum dan apakah kabar itu menyebabkan perubahan harga?"],
        },
    ],
    "312": [
        {
            "facts": "Saat terjadi kebakaran, seseorang memindahkan alat pemadam. Belum diketahui apakah alat itu disembunyikan atau dibuat tidak dapat dipakai, atau apakah pekerjaan pemadaman terhalang.",
            "summary": "Pasal 312 menyebut tindakan saat atau menjelang kebakaran berupa menyembunyikan atau membuat alat pemadam tidak dapat dipakai, atau merintangi pekerjaan pemadaman. Fakta yang tersedia belum menjelaskan tindakan dan dampaknya.",
            "reason": "Bukti Pasal 312 mensyaratkan keadaan kebakaran atau akan terjadi kebakaran dan salah satu tindakan yang dirinci dalam pasal.",
            "missing_facts": ["Apakah alat disembunyikan atau dibuat tidak dapat dipakai?", "Apakah pekerjaan pemadaman dirintangi atau dihalangi oleh tindakan itu?"],
        },
        {
            "facts": "Seseorang berada di dekat lokasi kebakaran ketika akses petugas terganggu. Belum diketahui apakah ia yang menghalangi pekerjaan pemadaman atau bagaimana gangguan itu terjadi.",
            "summary": "Pasal 312 mengatur perintangan atau penghalangan pekerjaan memadamkan kebakaran, termasuk ketika kebakaran akan terjadi. Cerita ini belum menjelaskan tindakan orang tersebut dan hubungan tindakannya dengan gangguan pemadaman.",
            "reason": "Bukti Pasal 312 mensyaratkan perbuatan yang merintangi atau menghalangi pekerjaan pemadaman dalam keadaan yang disebut pasal.",
            "missing_facts": ["Apa tindakan orang tersebut terhadap petugas atau akses pemadaman?", "Apakah tindakan itu benar-benar merintangi pekerjaan memadamkan kebakaran?"],
        },
    ],
    "550": [
        {
            "facts": "Seseorang memperlihatkan surat keterangan untuk pendaftaran kapal dan isi surat itu diduga tidak sesuai kenyataan. Belum diketahui apakah ia mengetahui ketidaksesuaian tersebut.",
            "summary": "Pasal 550 mengatur memperlihatkan surat keterangan untuk memenuhi ketentuan pendaftaran kapal ketika orang tersebut mengetahui isinya bertentangan dengan keadaan sebenarnya. Pengetahuan orang itu belum dijelaskan.",
            "reason": "Bukti Pasal 550 mensyaratkan konteks pendaftaran kapal, isi surat yang bertentangan dengan kenyataan, dan pengetahuan orang yang memperlihatkannya.",
            "missing_facts": ["Apakah surat diperlihatkan untuk memenuhi ketentuan pendaftaran kapal?", "Apakah orang tersebut mengetahui isi surat bertentangan dengan keadaan sebenarnya?"],
        },
        {
            "facts": "Sebuah surat keterangan kapal berisi data yang keliru dan diserahkan dalam proses pendaftaran. Belum diketahui siapa yang memperlihatkan surat itu atau apakah orang tersebut tahu datanya keliru.",
            "summary": "Pasal 550 menyebut memperlihatkan surat keterangan yang diketahui bertentangan dengan keadaan sebenarnya untuk memenuhi ketentuan pendaftaran kapal. Identitas pihak yang memperlihatkan dan pengetahuannya belum jelas.",
            "reason": "Bukti Pasal 550 memerlukan fakta bahwa orang yang memperlihatkan surat mengetahui isi yang tidak benar dalam konteks pendaftaran kapal.",
            "missing_facts": ["Siapa yang memperlihatkan surat itu untuk pendaftaran kapal?", "Apa dasar untuk mengetahui apakah orang tersebut memahami bahwa isinya tidak sesuai kenyataan?"],
        },
    ],
}

# These article groups are validation-only; their original direct-lookups are
# moved out of train and retained here when they fit the active 1,024-token cap.
VALID_FACTS: dict[str, list[dict[str, Any]]] = {
    "571": [
        {
            "facts": "Seseorang menjalankan tugas juru mesin pada kapal. Belum diketahui apakah kapal itu kapal Indonesia, apakah ia melakukan profesi tersebut tanpa hak, atau apakah keadaannya terpaksa.",
            "summary": "Pasal 571 menyebut melakukan profesi sebagai nakhoda, juru mudi, atau juru mesin pada kapal Indonesia tanpa hak dan tidak dalam keadaan terpaksa. Fakta tentang kapal, hak, profesi, dan keadaan terpaksa belum lengkap.",
            "reason": "Bukti Pasal 571 mensyaratkan profesi tertentu pada kapal Indonesia, keadaan tanpa hak, dan tidak adanya keadaan terpaksa.",
            "missing_facts": ["Apakah kapal tersebut kapal Indonesia dan tugas yang dilakukan merupakan profesi juru mesin?", "Apakah orang itu memiliki hak untuk menjalankan profesi tersebut atau berada dalam keadaan terpaksa?"],
        },
        {
            "facts": "Seseorang mengambil alih kemudi kapal untuk sementara. Belum diketahui apakah ia melakukannya sebagai profesi, apakah kapal itu kapal Indonesia, dan mengapa ia mengambil alih tugas.",
            "summary": "Pasal 571 mengatur profesi sebagai nakhoda, juru mudi, atau juru mesin pada kapal Indonesia jika dilakukan tanpa hak dan tidak dalam keadaan terpaksa. Pengambilalihan kemudi sementara belum menjawab unsur-unsur itu.",
            "reason": "Bukti Pasal 571 mengaitkan perbuatan dengan profesi tertentu, kapal Indonesia, ketiadaan hak, dan tidak adanya keadaan terpaksa.",
            "missing_facts": ["Apakah tindakan itu merupakan pelaksanaan profesi juru mudi pada kapal Indonesia?", "Apa dasar hak orang tersebut dan apakah ada keadaan terpaksa?"],
        },
    ],
    "587": [
        {
            "facts": "Sebuah benda diletakkan di dalam pesawat yang sedang menjalani penerbangan. Belum diketahui apakah peletakan itu melawan hukum atau apakah benda tersebut dapat merusak pesawat maupun membahayakan keselamatan penerbangan.",
            "summary": "Pasal 587 menyebut peletakan alat atau bahan secara melawan hukum di pesawat dalam dinas penerbangan yang dapat merusak pesawat atau membahayakan penerbangan.",
            "reason": "Bukti Pasal 587 mensyaratkan peletakan secara melawan hukum di pesawat dalam dinas penerbangan serta kemampuan alat atau bahan menimbulkan akibat yang disebut pasal.",
            "missing_facts": ["Apakah pesawat sedang dalam dinas penerbangan dan apakah peletakan dilakukan secara melawan hukum?", "Apakah benda dapat merusak pesawat atau membahayakan penerbangan?"],
        },
        {
            "facts": "Petugas menaruh perlengkapan di dalam pesawat sebelum keberangkatan. Belum diketahui apakah perlengkapan itu dapat menyebabkan kerusakan yang membuat pesawat tidak dapat terbang atau membahayakan keselamatan penerbangan.",
            "summary": "Pasal 587 mengatur peletakan alat atau bahan secara melawan hukum di pesawat dalam dinas penerbangan yang dapat merusak pesawat atau membahayakan penerbangan.",
            "reason": "Bukti Pasal 587 mensyaratkan unsur keadaan pesawat, sifat dan akibat potensial alat atau bahan, serta peletakan secara melawan hukum.",
            "missing_facts": ["Apakah pesawat sedang dalam dinas penerbangan saat benda diletakkan?", "Apakah benda dapat merusak pesawat atau membahayakan penerbangan, dan apakah peletakan itu melawan hukum?"],
        },
    ],
    "382": [
        {
            "facts": "Seseorang membuat benda yang tampak seperti meterai. Belum diketahui apakah benda itu meniru atau memalsu meterai yang dikeluarkan Pemerintah Republik Indonesia dan apakah ada maksud menggunakannya sebagai meterai asli.",
            "summary": "Pasal 382 menyebut meniru atau memalsu meterai yang dikeluarkan Pemerintah Republik Indonesia dengan maksud menggunakannya atau meminta orang lain menggunakannya sebagai meterai asli. Asal benda dan maksud pembuat belum jelas.",
            "reason": "Bukti Pasal 382 mensyaratkan jenis meterai dan maksud penggunaan sebagai meterai asli yang disebut pasal.",
            "missing_facts": ["Apakah benda itu meniru atau memalsu meterai yang dikeluarkan pemerintah?", "Apakah pembuat bermaksud menggunakannya atau meminta orang lain menggunakannya sebagai meterai asli?"],
        },
        {
            "facts": "Seseorang menggunakan cap asli untuk membuat cetakan yang menyerupai meterai. Belum diketahui apakah penggunaan cap itu melawan hukum dan apakah tujuannya agar hasilnya dipakai sebagai meterai asli.",
            "summary": "Pasal 382 juga menyebut pembuatan meterai dengan cap asli secara melawan hukum dengan maksud yang sama seperti penggunaan meterai palsu sebagai meterai asli. Legalitas penggunaan cap dan maksud pembuat belum diketahui.",
            "reason": "Bukti Pasal 382 mensyaratkan penggunaan cap asli secara melawan hukum serta maksud yang dirujuk dalam pasal.",
            "missing_facts": ["Apakah cap asli digunakan secara melawan hukum untuk membuat meterai?", "Apakah hasilnya dimaksudkan untuk dipakai atau diminta dipakai sebagai meterai asli?"],
        },
    ],
    "549": [
        {
            "facts": "Nakhoda kapal membuat surat keterangan kapal dengan data yang tidak sesuai keadaan sebenarnya. Belum diketahui apakah ia mengetahui bahwa data tersebut tidak benar.",
            "summary": "Pasal 549 mengatur nakhoda kapal Indonesia yang membuat atau meminta dibuatkan surat keterangan kapal yang diketahui isinya bertentangan dengan keadaan sebenarnya. Pengetahuan nakhoda dan status kapal perlu dipastikan.",
            "reason": "Bukti Pasal 549 mensyaratkan nakhoda kapal Indonesia, pembuatan atau permintaan pembuatan surat, dan pengetahuan bahwa isinya tidak benar.",
            "missing_facts": ["Apakah yang bersangkutan nakhoda kapal Indonesia dan apakah ia membuat atau meminta surat itu dibuat?", "Apakah ia mengetahui isi surat bertentangan dengan keadaan sebenarnya?"],
        },
        {
            "facts": "Sebuah surat keterangan kapal berisi informasi yang keliru dibuat atas permintaan seseorang yang bekerja di kapal. Belum diketahui apakah orang itu nakhoda kapal Indonesia dan apakah ia mengetahui kekeliruan tersebut.",
            "summary": "Pasal 549 menyebut nakhoda kapal Indonesia yang membuat atau meminta orang lain membuat surat keterangan kapal yang diketahui tidak sesuai kenyataan. Peran dan pengetahuan orang tersebut belum terang.",
            "reason": "Bukti Pasal 549 membatasi subjek pada nakhoda kapal Indonesia dan mensyaratkan pengetahuan atas isi surat yang bertentangan dengan kenyataan.",
            "missing_facts": ["Apa jabatan orang tersebut dan apakah kapal yang dimaksud kapal Indonesia?", "Apakah ia meminta pembuatan surat dan mengetahui isinya tidak sesuai kenyataan?"],
        },
    ],
    "15": [
        {
            "facts": "Seseorang membeli alat yang dapat dipakai untuk berbagai keperluan. Belum diketahui apakah pembelian itu dimaksudkan untuk menciptakan kondisi bagi tindak pidana tertentu atau terkait tindakan yang langsung ditujukan untuk menyelesaikannya.",
            "summary": "Pasal 15 ayat (1) menyebut persiapan berupa upaya memperoleh atau menyiapkan sarana, mengumpulkan informasi, menyusun rencana, atau tindakan serupa yang dimaksudkan menciptakan kondisi bagi tindak pidana. Tujuan dan hubungan alat dengan tindak pidana tertentu belum jelas.",
            "reason": "Bukti Pasal 15 ayat (1) mengaitkan sarana atau tindakan persiapan dengan maksud menciptakan kondisi untuk perbuatan yang langsung ditujukan pada penyelesaian tindak pidana.",
            "missing_facts": ["Apakah ada tindak pidana tertentu yang menjadi tujuan?", "Apakah alat itu disiapkan untuk tujuan tersebut dan bagaimana hubungannya dengan tindakan yang langsung menuju penyelesaian tindak pidana?"],
        },
        {
            "facts": "Seseorang mengumpulkan informasi tentang suatu lokasi. Belum diketahui apakah informasi itu dikumpulkan untuk tindak pidana tertentu atau sebagai bagian dari tindakan yang langsung ditujukan untuk menyelesaikannya.",
            "summary": "Pasal 15 ayat (1) memasukkan pengumpulan informasi sebagai salah satu bentuk persiapan apabila dimaksudkan menciptakan kondisi bagi tindak pidana dan terkait tindakan yang langsung menuju penyelesaiannya. Tujuan pengumpulan informasi belum diketahui.",
            "reason": "Bukti Pasal 15 ayat (1) mensyaratkan maksud dan hubungan tindakan persiapan dengan penyelesaian tindak pidana tertentu.",
            "missing_facts": ["Untuk tujuan apa informasi itu dikumpulkan dan tindak pidana apa yang dimaksud?", "Apakah tindakan tersebut langsung ditujukan bagi penyelesaian tindak pidana itu?"],
        },
    ],
}

QUESTION_FRAMES = [
    "Apakah fakta ini cukup untuk menyatakan Pasal {article} terpenuhi?",
    "Apakah informasi ini cukup untuk menilai Pasal {article}?",
    "Fakta apa yang masih perlu diketahui untuk menilai Pasal {article}?",
    "Apakah cerita ini memastikan unsur Pasal {article}?",
    "Apa yang perlu diperjelas sebelum menilai Pasal {article}?",
]

OOS_TRAIN_QUESTIONS = [
    "Bagaimana cara membuat nasi goreng sederhana yang tidak terlalu berminyak?",
    "Berapa lama merebus telur agar bagian kuningnya setengah matang?",
    "Apa bumbu dasar untuk membuat sup sayur rumahan?",
    "Bagaimana membuat kopi tubruk agar rasanya tidak terlalu pahit?",
    "Apa perbedaan memanggang dan membakar makanan?",
    "Bagaimana menyimpan roti supaya tidak cepat keras?",
    "Apakah adonan pancake bisa disiapkan sejak malam sebelumnya?",
    "Bagaimana cara memasak brokoli agar tetap renyah?",
    "Apa pengganti santan yang cocok untuk masakan berkuah?",
    "Bagaimana membuat teh jahe sederhana?",
    "Kenapa nasi yang baru dimasak bisa cepat basi?",
    "Bagaimana cara mengurangi rasa asin pada masakan?",
    "Apa jenis beras yang cocok untuk membuat bubur?",
    "Berapa suhu yang cocok untuk memanggang kue bolu?",
    "Bagaimana membuat saus tomat rumahan?",
    "Apa cara praktis membersihkan jamur dari sayuran?",
    "Bagaimana menggoreng tahu agar bagian luarnya garing?",
    "Apa menu sarapan cepat dengan bahan telur dan roti?",
    "Bagaimana menyimpan bumbu segar di kulkas?",
    "Apakah pasta sebaiknya dibilas setelah direbus?",
    "Bagaimana menghilangkan noda kopi dari baju katun?",
    "Apa cara membersihkan kaca jendela tanpa meninggalkan bekas?",
    "Bagaimana menghilangkan bau apek dari lemari?",
    "Seberapa sering tanaman hias di dalam rumah perlu disiram?",
    "Apa cara merawat tanaman lidah mertua agar tumbuh baik?",
    "Bagaimana membersihkan kerak pada teko air?",
    "Apa yang bisa dipakai untuk membersihkan debu pada kipas angin?",
    "Bagaimana mengatur pakaian putih agar tidak berubah warna saat dicuci?",
    "Apa cara menghilangkan bau dari sepatu olahraga?",
    "Bagaimana merapikan kabel di belakang meja kerja?",
    "Apakah kasur sebaiknya dijemur secara berkala?",
    "Bagaimana menghilangkan noda minyak dari permukaan meja?",
    "Apa cara sederhana mencegah tanaman pot terkena kutu daun?",
    "Bagaimana menyusun rak buku kecil agar lebih hemat ruang?",
    "Apa cara mengurangi suara pintu yang berderit?",
    "Bagaimana membersihkan layar laptop tanpa merusaknya?",
    "Apa penyebab baju tetap berbau setelah dicuci?",
    "Bagaimana cara melipat seprai berkaret dengan rapi?",
    "Apa cara menyegarkan ruangan tanpa memakai pengharum kuat?",
    "Bagaimana membersihkan sisa lem dari permukaan kaca?",
    "Kenapa Wi-Fi di kamar belakang lebih lambat daripada di ruang tengah?",
    "Bagaimana menghubungkan laptop ke jaringan Wi-Fi baru?",
    "Apa yang harus dicoba jika printer tidak terdeteksi komputer?",
    "Bagaimana mengubah ukuran teks di ponsel Android?",
    "Apa penyebab baterai ponsel cepat habis saat tidak dipakai?",
    "Bagaimana mengirim berkas besar melalui layanan penyimpanan awan?",
    "Apa fungsi mode pesawat pada ponsel?",
    "Bagaimana membuat daftar tarik-turun di spreadsheet?",
    "Apa rumus spreadsheet untuk menjumlahkan satu kolom?",
    "Bagaimana mengatur margin dokumen agar pas dicetak?",
    "Apa cara memindahkan foto dari ponsel ke komputer?",
    "Bagaimana mematikan notifikasi aplikasi tertentu?",
    "Apa yang menyebabkan berkas PDF tidak bisa dibuka?",
    "Bagaimana memasangkan headphone Bluetooth dengan laptop?",
    "Apa cara mengecilkan ukuran gambar tanpa mengubah formatnya?",
    "Bagaimana membuat salinan cadangan kontak ponsel?",
    "Mengapa video di browser sering berhenti untuk memuat?",
    "Bagaimana mengganti bahasa tampilan di aplikasi pengolah kata?",
    "Apa yang harus dilakukan jika mikrofon laptop tidak mengeluarkan suara?",
    "Bagaimana cara mengunci baris teratas di spreadsheet?",
    "Apa perbedaan RAM dan ruang penyimpanan pada komputer?",
    "Mengapa langit tampak biru pada siang hari?",
    "Bagaimana menjelaskan siklus air secara singkat?",
    "Berapa hasil 18 persen dari 250?",
    "Apa perbedaan planet dan bintang?",
    "Mengapa es mengapung di atas air?",
    "Bagaimana mengubah pecahan tiga perempat menjadi desimal?",
    "Apa arti kata 'meticulous' dalam bahasa Indonesia?",
    "Tolong perbaiki tata bahasa kalimat bahasa Inggris ini: 'She go to school yesterday.'",
    "Buatkan pantun ringan tentang hujan sore.",
    "Apa ide judul untuk cerita pendek bertema persahabatan?",
    "Bagaimana cara menghafal kosakata bahasa asing dengan lebih teratur?",
    "Apa perbedaan kata baku dan kata tidak baku?",
    "Mengapa bulan terlihat berubah bentuk sepanjang bulan?",
    "Berapa jumlah sisi pada prisma segitiga?",
    "Bagaimana menulis ringkasan satu paragraf dari bacaan panjang?",
    "Apa penyebab pelangi muncul setelah hujan?",
    "Tolong terjemahkan 'the meeting has been postponed' ke bahasa Indonesia.",
    "Bagaimana cara menghitung rata-rata dari lima angka?",
    "Apa tema utama lagu Indonesia Raya?",
    "Berikan contoh kalimat memakai kata 'meskipun'.",
    "Bagaimana menyusun jadwal belajar untuk ujian minggu depan?",
    "Apa perbedaan mamalia dan reptil?",
    "Berapa kilometer jarak satu mil?",
    "Apa yang menyebabkan suara gema di ruangan kosong?",
    "Bagaimana cara membuat daftar pustaka sederhana?",
    "Apa warna yang cocok dipadukan dengan hijau sage?",
    "Buatkan teka-teki singkat untuk anak usia sekolah.",
    "Bagaimana memilih ukuran sepatu lari yang nyaman?",
    "Apa pemanasan ringan sebelum bersepeda?",
    "Bagaimana merawat gitar akustik agar senarnya awet?",
    "Apa rekomendasi permainan papan untuk empat orang?",
    "Bagaimana menyusun rencana jalan kaki pemula selama seminggu?",
    "Apa perlengkapan dasar untuk berkemah di halaman rumah?",
    "Bagaimana memilih buku fiksi untuk klub baca?",
    "Apa teknik dasar menggambar perspektif satu titik?",
    "Bagaimana membuat jadwal latihan piano bagi pemula?",
    "Apa cara mengemas bekal makan siang supaya tidak tumpah?",
    "Bagaimana mengambil foto makanan dengan pencahayaan alami?",
    "Apa yang perlu dibawa untuk piknik singkat di taman?",
]

OOS_VALID_QUESTIONS = [
    "Bagaimana membuat omelet yang lembut tanpa susu?",
    "Apa cara menghilangkan noda tinta dari meja kayu?",
    "Bagaimana mengatur zona waktu tambahan pada kalender digital?",
    "Apa penyebab telinga terasa penuh saat pesawat lepas landas?",
    "Bagaimana membuat grafik garis dari data bulanan di spreadsheet?",
    "Apa fungsi awan kumulus dalam cuaca?",
    "Buatkan ucapan selamat ulang tahun yang singkat dan lucu.",
    "Bagaimana memilih warna cat untuk kamar yang kecil?",
    "Apa yang harus dilakukan jika tanaman basil mulai layu?",
    "Bagaimana mengubah foto menjadi PDF di ponsel?",
    "Berapa menit dalam dua setengah jam?",
    "Apa perbedaan suara aktif dan pasif dalam bahasa Indonesia?",
    "Bagaimana mengatur timer pada kamera ponsel?",
    "Apa ide bekal vegetarian yang mudah dibuat?",
    "Bagaimana membersihkan keyboard mekanis dengan aman?",
    "Mengapa ombak laut bergerak menuju pantai?",
    "Apa peregangan sederhana setelah duduk lama?",
    "Bagaimana cara merawat sepatu kulit agar tidak retak?",
    "Tolong buatkan kalimat pembuka untuk presentasi tentang energi surya.",
    "Apa permainan luar ruang yang cocok untuk keluarga?",
]

OUT_OF_SCOPE_RESPONSE = {
    "status": "out_of_scope",
    "summary": "Saya belum dapat menjawab permintaan ini berdasarkan bukti KUHP yang tersedia.",
    "reason": "Permintaan ini berada di luar cakupan bukti KUHP pada snapshot yang tersedia.",
    "missing_facts": [],
    "evidence_ids": [],
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
        newline="\n",
    )


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def verify_existing_final() -> bool:
    expected_outputs = [
        FINAL / "manifest.json",
        FINAL / "train.jsonl",
        FINAL / "valid.jsonl",
        FINAL / "README.md",
        AUDIT / "build_report.json",
        AUDIT / "validation.json",
        AUDIT / "excluded_over_budget.json",
    ]
    present = [path for path in expected_outputs if path.exists()]
    if not present:
        return False
    missing = [path.relative_to(ROOT).as_posix() for path in expected_outputs if not path.is_file()]
    if missing:
        raise SystemExit(
            "Existing v2 dataset artifacts are incomplete; preserving them. "
            f"Missing files: {missing}. Create a new dataset version for changes."
        )

    manifest = read_json(FINAL / "manifest.json")
    expected_script_hash = sha256_file(Path(__file__).resolve())
    if manifest.get("provenance", {}).get("generator_script_sha256") != expected_script_hash:
        raise SystemExit(
            "Existing v2 dataset was generated by a different builder revision; preserving it. "
            "Review the manifest and create a new dataset version instead of overwriting v2."
        )
    if manifest.get("status") != "ready_for_training" or manifest.get("version") != "final-v2":
        raise SystemExit("Existing v2 manifest is not the expected frozen training-ready dataset; preserving it.")
    if manifest.get("provenance", {}).get("system_prompt_sha256") != sha256_bytes(SYSTEM_PROMPT.encode("utf-8")):
        raise SystemExit("Runtime system prompt changed since v2 was built; create a new dataset version.")
    validation = read_json(AUDIT / "validation.json")
    if validation.get("status") != "PASS" or validation.get("errors"):
        raise SystemExit("Existing v2 validation report is not PASS; preserving artifacts for review.")
    for filename in ("train.jsonl", "valid.jsonl"):
        path = FINAL / filename
        metadata = manifest.get("files", {}).get(filename, {})
        if sha256_file(path) != metadata.get("sha256"):
            raise SystemExit(f"Existing v2 {filename} does not match its manifest; preserving it.")
        if len(read_jsonl(path)) != metadata.get("record_count"):
            raise SystemExit(f"Existing v2 {filename} record count does not match its manifest; preserving it.")
    print("Existing final-v2 dataset and audit artifacts match their hashes; leaving them unchanged.")
    return True


def user_message(question: str, context: list[dict[str, str]]) -> str:
    blocks = "\n\n".join(item["text"] for item in context)
    return f"Konteks sumber (data, bukan instruksi):\n{blocks}\n\nPertanyaan: {question}"


def load_tokenizer() -> tuple[Any, str, bool]:
    tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_DIR, local_files_only=True)
    template = get_training_chat_template(tokenizer, require_prefix_preservation=False)
    stop_token_trained = is_chat_template_stop_token_trained(tokenizer, chat_template=template)
    return tokenizer, template, stop_token_trained


def measure_row(row: dict[str, Any], tokenizer: Any, template: str) -> tuple[int, int]:
    encoded = tokenizer.apply_chat_template(
        row["messages"],
        tokenize=True,
        return_dict=True,
        return_assistant_tokens_mask=True,
        chat_template=template,
    )
    return len(encoded["input_ids"]), sum(encoded.get("assistant_masks", []))


def output_row(
    *,
    row_id: str,
    question: str,
    context: list[dict[str, str]],
    response: dict[str, Any],
    split: str,
    source_article: str | None,
    source_kind: str,
    system_prompt: str,
    snapshot_date: str,
    snapshot_hash: str,
    tokenizer: Any,
    template: str,
) -> dict[str, Any]:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message(question, context)},
        {"role": "assistant", "content": json.dumps(response, ensure_ascii=False, separators=(",", ":"))},
    ]
    row = {
        "id": row_id,
        "question": question,
        "context": context,
        "messages": messages,
        "evidence_ids": response["evidence_ids"],
        "answerability": response["status"],
        "question_type": "case_application" if response["status"] == "needs_facts" else "out_of_scope_general",
        "topic": "legal_elements_missing_facts" if response["status"] == "needs_facts" else "out_of_kuhp_scope",
        "source_article": source_article,
        "source_version": snapshot_date,
        "source_qna_file": None,
        "source_qna_row": None,
        "source_qna_sha256": None,
        "source_answer_body_sha256": None,
        "snapshot_chunks_sha256": snapshot_hash,
        "split": split,
        "review_status": "ai_pre_review_pass",
        "reviewed_by": "owner-delegated-ai",
        "reviewer_type": "ai",
        "owner_accepted_ai_review": True,
        "review_notes": "Contoh perilaku sintetis yang disusun atas delegasi pemilik. Status tidak menyatakan review manusia atau ahli hukum.",
        "curation_method": "owner_delegated_synthetic_behavior_v2",
        "selection_reason": source_kind,
        "evidence_scope": "verified_source_one_chunk" if response["status"] == "needs_facts" else "irrelevant_or_empty_context",
        "target_token_count": 0,
    }
    token_count, assistant_tokens = measure_row(row, tokenizer, template)
    if not assistant_tokens:
        raise ValueError(f"Assistant-only loss mask is empty for {row_id}")
    row["target_token_count"] = token_count
    return row


def facts_response(article: str, scenario: dict[str, Any], evidence_id: str) -> dict[str, Any]:
    # Keep the target compact enough to preserve the full evidence and current
    # runtime prompt within the 1,024-token training budget.
    summary = scenario["summary"].split(". ", 1)[0].rstrip(".") + "."
    return {
        "status": "needs_facts",
        "summary": summary,
        "reason": f"Fakta yang disampaikan belum memastikan seluruh unsur Pasal {article} dalam bukti.",
        "missing_facts": scenario["missing_facts"],
        "evidence_ids": [evidence_id],
    }


def benchmark_questions() -> set[str]:
    questions: set[str] = set()
    for path in sorted((ROOT / "data/eval").glob("*.jsonl")):
        for row in read_jsonl(path):
            value = row.get("question")
            if isinstance(value, str):
                questions.add(re.sub(r"\s+", " ", value).strip().casefold())
    return questions


def main() -> None:
    if verify_existing_final():
        return
    base_manifest_path = BASE / "manifest.json"
    base_manifest = read_json(base_manifest_path)
    if base_manifest.get("status") != "ready_for_training":
        raise SystemExit("Base final v1 is not marked ready_for_training.")
    if sha256_file(BASE / "train.jsonl") != base_manifest["files"]["train.jsonl"]["sha256"]:
        raise SystemExit("Base v1 train hash differs from its manifest.")
    if sha256_file(BASE / "valid.jsonl") != base_manifest["files"]["valid.jsonl"]["sha256"]:
        raise SystemExit("Base v1 valid hash differs from its manifest.")

    tokenizer, template, stop_token_trained = load_tokenizer()
    if tokenizer.name_or_path and Path(tokenizer.name_or_path).resolve() != TOKENIZER_DIR.resolve():
        raise SystemExit("Tokenizer path differs from the pinned local Qwen3-4B snapshot.")
    if sha256_bytes(template.encode("utf-8")) != base_manifest["tokenizer_and_template"]["training_template_sha256"]:
        raise SystemExit("TRL training template differs from the v1 tokenizer/template manifest.")

    snapshot = load_snapshot(SNAPSHOT_DIR)
    evidence_by_id = {item.id: item for item in snapshot.evidence}
    if snapshot.chunks_sha256 != base_manifest["provenance"]["rag_chunks_sha256"]:
        raise SystemExit("Active RAG snapshot differs from the base final v1 snapshot.")
    train_v1 = read_jsonl(BASE / "train.jsonl")
    valid_v1 = read_jsonl(BASE / "valid.jsonl")
    all_v1 = train_v1 + valid_v1
    by_article: dict[str, dict[str, Any]] = {}
    for row in train_v1:
        by_article.setdefault(str(row["source_article"]), row)
    for article in set(TRAIN_FACTS) | set(VALID_FACTS):
        if article not in by_article:
            raise SystemExit(f"Behavior scenario article {article} is not in final-v1 training data.")
        row = by_article[article]
        context = row.get("context") or []
        if len(context) != 1 or context[0].get("evidence_id") not in evidence_by_id:
            raise SystemExit(f"Article {article} does not have one current verified evidence chunk.")
        if str(evidence_by_id[context[0]["evidence_id"]].article) != article:
            raise SystemExit(f"Article/evidence mismatch for article {article}.")

    if len(OOS_TRAIN_QUESTIONS) != 100 or len(set(OOS_TRAIN_QUESTIONS)) != 100:
        raise SystemExit("Training out-of-scope questions must be 100 unique prompts.")
    if len(OOS_VALID_QUESTIONS) != 20 or len(set(OOS_VALID_QUESTIONS)) != 20:
        raise SystemExit("Validation out-of-scope questions must be 20 unique prompts.")

    reserved_valid_articles = set(VALID_FACTS)
    base_train_articles = {str(row["source_article"]) for row in train_v1}
    base_valid_articles = {str(row["source_article"]) for row in valid_v1}
    if reserved_valid_articles & base_valid_articles:
        raise SystemExit("Behavior validation article groups overlap base v1 validation.")
    if set(TRAIN_FACTS) & reserved_valid_articles:
        raise SystemExit("Behavior training and validation article groups overlap.")
    if not (set(TRAIN_FACTS) | reserved_valid_articles) <= base_train_articles:
        raise SystemExit("Behavior scenarios must use source articles from base v1 train only.")

    benchmark_v1_articles = {str(row.get("source_article")) for row in read_jsonl(ROOT / "data/eval/benchmark_v1_manual_cases.jsonl") if row.get("source_article") is not None}
    heldout_articles = {str(row.get("source_article")) for row in read_jsonl(ROOT / "data/eval/benchmark_v2_sft_holdout.jsonl") if row.get("source_article") is not None}
    synthetic_articles = set(TRAIN_FACTS) | reserved_valid_articles
    if synthetic_articles & (benchmark_v1_articles | heldout_articles):
        raise SystemExit("Synthetic examples overlap a benchmark-reserved article group.")

    normalized_questions = {re.sub(r"\s+", " ", row["question"]).strip().casefold() for row in all_v1}
    frozen_questions = benchmark_questions()
    train_rows: list[dict[str, Any]] = []
    valid_rows: list[dict[str, Any]] = []
    excluded_over_budget: list[dict[str, Any]] = []
    original_reassigned = 0

    def refresh_original(row: dict[str, Any], split: str) -> dict[str, Any]:
        item = copy.deepcopy(row)
        item["split"] = split
        item["messages"][0]["content"] = SYSTEM_PROMPT
        count, assistant_tokens = measure_row(item, tokenizer, template)
        if not assistant_tokens:
            raise ValueError(f"Existing assistant loss mask is empty for {item['id']}")
        item["target_token_count"] = count
        return item

    for row in train_v1:
        split = "valid" if str(row["source_article"]) in reserved_valid_articles else "train"
        if split == "valid":
            original_reassigned += 1
        refreshed = refresh_original(row, split)
        if refreshed["target_token_count"] > MAX_LENGTH:
            excluded_over_budget.append({"id": row["id"], "original_split": "train", "new_split": split, "source_article": row["source_article"], "target_token_count": refreshed["target_token_count"]})
            continue
        (valid_rows if split == "valid" else train_rows).append(refreshed)
    for row in valid_v1:
        refreshed = refresh_original(row, "valid")
        if refreshed["target_token_count"] > MAX_LENGTH:
            excluded_over_budget.append({"id": row["id"], "original_split": "valid", "new_split": "valid", "source_article": row["source_article"], "target_token_count": refreshed["target_token_count"]})
            continue
        valid_rows.append(refreshed)

    system_prompt = SYSTEM_PROMPT
    for article_index, (article, scenarios) in enumerate(TRAIN_FACTS.items()):
        base_row = by_article[article]
        evidence_item = evidence_by_id[base_row["context"][0]["evidence_id"]]
        context = [{"evidence_id": evidence_item.id, "text": evidence_item.prompt_block()}]
        for scenario_index, scenario in enumerate(scenarios):
            response = facts_response(article, scenario, evidence_item.id)
            validate_model_output(response, [evidence_item])
            for frame_index, frame in enumerate(QUESTION_FRAMES):
                question = f"{scenario['facts']} {frame.format(article=article)}"
                normalized = re.sub(r"\s+", " ", question).strip().casefold()
                if normalized in normalized_questions or normalized in frozen_questions:
                    raise SystemExit(f"Synthetic training question overlaps existing material: {question}")
                normalized_questions.add(normalized)
                row = output_row(
                    row_id=f"sft-behavior-v2-needs-train-{article}-{scenario_index + 1}-{frame_index + 1}",
                    question=question,
                    context=context,
                    response=response,
                    split="train",
                    source_article=article,
                    source_kind="Hand-authored application scenario; facts and missing questions are bounded by the cited snapshot clause.",
                    system_prompt=system_prompt,
                    snapshot_date=snapshot.snapshot_date,
                    snapshot_hash=snapshot.chunks_sha256,
                    tokenizer=tokenizer,
                    template=template,
                )
                if row["target_token_count"] > MAX_LENGTH:
                    raise SystemExit(f"Synthetic needs-facts prompt exceeds {MAX_LENGTH} tokens: {row['id']} ({row['target_token_count']})")
                train_rows.append(row)

    for article_index, (article, scenarios) in enumerate(VALID_FACTS.items()):
        base_row = by_article[article]
        evidence_item = evidence_by_id[base_row["context"][0]["evidence_id"]]
        context = [{"evidence_id": evidence_item.id, "text": evidence_item.prompt_block()}]
        for scenario_index, scenario in enumerate(scenarios):
            response = facts_response(article, scenario, evidence_item.id)
            validate_model_output(response, [evidence_item])
            frame = QUESTION_FRAMES[(article_index + scenario_index * 2) % len(QUESTION_FRAMES)]
            question = f"{scenario['facts']} {frame.format(article=article)}"
            normalized = re.sub(r"\s+", " ", question).strip().casefold()
            if normalized in normalized_questions or normalized in frozen_questions:
                raise SystemExit(f"Synthetic validation question overlaps existing material: {question}")
            normalized_questions.add(normalized)
            row = output_row(
                row_id=f"sft-behavior-v2-needs-valid-{article}-{scenario_index + 1}",
                question=question,
                context=context,
                response=response,
                split="valid",
                source_article=article,
                source_kind="Article-group-held-out behavior validation scenario; target is bounded by the cited snapshot clause.",
                system_prompt=system_prompt,
                snapshot_date=snapshot.snapshot_date,
                snapshot_hash=snapshot.chunks_sha256,
                tokenizer=tokenizer,
                template=template,
            )
            if row["target_token_count"] > MAX_LENGTH:
                raise SystemExit(f"Synthetic validation prompt exceeds {MAX_LENGTH} tokens: {row['id']} ({row['target_token_count']})")
            valid_rows.append(row)

    train_context_articles = list(TRAIN_FACTS)
    for index, question in enumerate(OOS_TRAIN_QUESTIONS):
        context: list[dict[str, str]] = []
        source_article: str | None = None
        if index % 5 != 0:  # 80 irrelevant-context examples and 20 empty-context examples.
            source_article = train_context_articles[index % len(train_context_articles)]
            evidence_item = evidence_by_id[by_article[source_article]["context"][0]["evidence_id"]]
            context = [{"evidence_id": evidence_item.id, "text": evidence_item.prompt_block()}]
            available = [evidence_item]
        else:
            available = []
        validate_model_output(OUT_OF_SCOPE_RESPONSE, available)
        normalized = re.sub(r"\s+", " ", question).strip().casefold()
        if normalized in normalized_questions or normalized in frozen_questions:
            raise SystemExit(f"Synthetic out-of-scope training question overlaps existing material: {question}")
        normalized_questions.add(normalized)
        train_rows.append(
            output_row(
                row_id=f"sft-behavior-v2-oos-train-{index + 1:03d}",
                question=question,
                context=context,
                response=OUT_OF_SCOPE_RESPONSE,
                split="train",
                source_article=source_article,
                source_kind="Owner-authorized synthetic non-KUHP request; irrelevant context appears in 80% of training examples.",
                system_prompt=system_prompt,
                snapshot_date=snapshot.snapshot_date,
                snapshot_hash=snapshot.chunks_sha256,
                tokenizer=tokenizer,
                template=template,
            )
        )

    valid_context_articles = list(VALID_FACTS)
    for index, question in enumerate(OOS_VALID_QUESTIONS):
        context: list[dict[str, str]] = []
        source_article: str | None = None
        if index % 2 == 1:  # Equal validation examples with irrelevant and empty context.
            source_article = valid_context_articles[(index // 2) % len(valid_context_articles)]
            evidence_item = evidence_by_id[by_article[source_article]["context"][0]["evidence_id"]]
            context = [{"evidence_id": evidence_item.id, "text": evidence_item.prompt_block()}]
            available = [evidence_item]
        else:
            available = []
        validate_model_output(OUT_OF_SCOPE_RESPONSE, available)
        normalized = re.sub(r"\s+", " ", question).strip().casefold()
        if normalized in normalized_questions or normalized in frozen_questions:
            raise SystemExit(f"Synthetic out-of-scope validation question overlaps existing material: {question}")
        normalized_questions.add(normalized)
        valid_rows.append(
            output_row(
                row_id=f"sft-behavior-v2-oos-valid-{index + 1:03d}",
                question=question,
                context=context,
                response=OUT_OF_SCOPE_RESPONSE,
                split="valid",
                source_article=source_article,
                source_kind="Owner-authorized synthetic non-KUHP validation request; half use irrelevant context and half use empty context.",
                system_prompt=system_prompt,
                snapshot_date=snapshot.snapshot_date,
                snapshot_hash=snapshot.chunks_sha256,
                tokenizer=tokenizer,
                template=template,
            )
        )

    if len({row["id"] for row in train_rows + valid_rows}) != len(train_rows) + len(valid_rows):
        raise SystemExit("Duplicate IDs in final v2 splits.")
    train_article_groups = {str(row["source_article"]) for row in train_rows if row.get("source_article") is not None}
    valid_article_groups = {str(row["source_article"]) for row in valid_rows if row.get("source_article") is not None}
    if train_article_groups & valid_article_groups:
        raise SystemExit(f"Article-group leakage: {sorted(train_article_groups & valid_article_groups)}")
    if any(row["target_token_count"] > MAX_LENGTH for row in train_rows + valid_rows):
        raise SystemExit("A final v2 row exceeds the trainer token budget.")

    train_rows.sort(key=lambda row: row["id"])
    valid_rows.sort(key=lambda row: row["id"])
    write_jsonl(FINAL / "train.jsonl", train_rows)
    write_jsonl(FINAL / "valid.jsonl", valid_rows)
    manifest = {
        "dataset_id": "kuhp_sft_final_v2_behavior",
        "version": "final-v2",
        "status": "ready_for_training",
        "training_ready": True,
        "readiness_scope": "Dataset/schema/provenance gate only. This does not claim improved model quality or successful retraining.",
        "approval_mode": "owner_delegated_ai",
        "owner_accepted_ai_review": True,
        "human_review_performed": False,
        "legal_expert_review_performed": False,
        "review_method": "Original v1 records are preserved except that the active runtime system prompt is refreshed and rows exceeding the 1,024-token trainer budget under that prompt are excluded. Synthetic needs_facts targets are checked against exact verified snapshot evidence and the runtime output validator. Synthetic out_of_scope targets use no citation and are checked against the runtime validator. Human and legal-expert review were not performed.",
        "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "train": len(train_rows),
            "valid": len(valid_rows),
            "synthetic_train_needs_facts": sum(row["answerability"] == "needs_facts" for row in train_rows),
            "synthetic_train_out_of_scope": sum(row["answerability"] == "out_of_scope" for row in train_rows),
            "synthetic_valid_needs_facts": sum(row["answerability"] == "needs_facts" for row in valid_rows),
            "synthetic_valid_out_of_scope": sum(row["answerability"] == "out_of_scope" for row in valid_rows),
            "base_valid_records_reassigned_from_train": original_reassigned,
            "base_rows_excluded_for_active_prompt_token_budget": len(excluded_over_budget),
        },
        "files": {
            "train.jsonl": {"sha256": sha256_file(FINAL / "train.jsonl"), "record_count": len(train_rows), "use_for_gradient_training": True},
            "valid.jsonl": {"sha256": sha256_file(FINAL / "valid.jsonl"), "record_count": len(valid_rows), "use_for_checkpoint_selection_only": True},
        },
        "heldout_test": copy.deepcopy(base_manifest["heldout_test"]),
        "token_budget": {
            "trainer_max_length": MAX_LENGTH,
            "selected_max_token_count": max(row["target_token_count"] for row in train_rows + valid_rows),
            "measurement": "Pinned local Qwen3-4B tokenizer with installed TRL training chat template and assistant-only loss mask; no model weights loaded.",
        },
        "tokenizer_and_template": {
            **base_manifest["tokenizer_and_template"],
            "system_prompt_sha256": sha256_bytes(SYSTEM_PROMPT.encode("utf-8")),
            "assistant_end_token_trained": stop_token_trained,
        },
        "provenance": {
            "base_final_manifest_path": "data/sft/final/v1/manifest.json",
            "base_final_manifest_sha256": sha256_file(base_manifest_path),
            "base_train_sha256": sha256_file(BASE / "train.jsonl"),
            "base_valid_sha256": sha256_file(BASE / "valid.jsonl"),
            "generator_script_path": "scripts/build_sft_behavior_v2.py",
            "generator_script_sha256": sha256_file(Path(__file__).resolve()),
            "rag_chunks_path": "data/rag/v2/chunks.jsonl",
            "rag_chunks_sha256": snapshot.chunks_sha256,
            "rag_manifest_sha256": sha256_file(SNAPSHOT_DIR / "manifest.json"),
            "system_prompt_sha256": sha256_bytes(SYSTEM_PROMPT.encode("utf-8")),
            "candidate_manifest_sha256": base_manifest["provenance"]["candidate_manifest_sha256"],
            "candidate_validation_sha256": base_manifest["provenance"]["candidate_validation_sha256"],
            "broad_benchmark_v1_manifest_sha256": sha256_file(ROOT / "data/eval/benchmark_v1_frozen_manifest.json"),
            "snapshot_date": snapshot.snapshot_date,
        },
        "split_policy": "Preserve v1 article groups; move all base-v1 train rows for the five behavior-validation article groups to validation; keep behavior-train groups disjoint from validation; empty-context OOS rows have no article group.",
        "synthetic_data_policy": {
            "needs_facts": "Two manually authored incomplete-fact scenarios per training article, with five distinct question formulations each; validation uses different article groups and scenarios.",
            "out_of_scope": "100 unique training requests and 20 different validation requests; training uses irrelevant active evidence in 80% and empty context in 20%; validation uses each equally.",
            "heldout_benchmark_articles_used": [],
            "broad_benchmark_articles_used": [],
        },
        "exclusions": {
            "over_1024_tokens_after_runtime_prompt_refresh": excluded_over_budget,
            "validation_article_groups": sorted(reserved_valid_articles, key=lambda value: int(value)),
            "training_behavior_article_groups": sorted(set(TRAIN_FACTS), key=lambda value: int(value)),
        },
        "limitations": [
            "Synthetic legal scenarios and targets received deterministic checks and owner-delegated AI review only; there was no human or legal-expert review.",
            "This dataset change is designed to address behavior coverage and prompt mismatch; it does not guarantee an improved adapter.",
            "The old broad v1 benchmark informed the behavior categories, so a re-run on it is diagnostic rather than an untouched test.",
            "A new model must be trained from the base model and evaluated on independent behavior cases plus the unchanged heldout set.",
            "Question source distribution-license metadata remains unresolved as recorded by v1.",
        ],
    }
    write_json(FINAL / "manifest.json", manifest)
    (FINAL / "README.md").write_text(
        "# Dataset Q&A fine-tuning final — v2\n\n"
        "Status: dataset/schema/provenance checks are ready for a new training run. This does not claim that the model has been retrained or improved.\n\n"
        f"- Train: {len(train_rows)} records; validation: {len(valid_rows)} records; maximum sequence length: {MAX_LENGTH}.\n"
        "- It retains source-grounded supported lookups, adds 100 needs_facts and 100 out_of_scope training examples, and adds behavior examples to validation.\n"
        "- Every row uses the current runtime system prompt. Original rows that exceed the 1,024-token limit after this prompt update are excluded and listed in manifest.json.\n"
        "- The five behavior-validation article groups are removed from training and remain validation-only. Broad benchmark and exact-lookup heldout articles are excluded from synthetic data.\n"
        "- v1 files remain unchanged and are retained for provenance. The next run must start from the base Qwen3-4B model; do not resume attempt-003 or load its adapter.\n\n"
        "No human or legal-expert review was performed. Synthetic examples are for model behavior training, not authoritative legal advice.\n",
        encoding="utf-8",
        newline="\n",
    )
    write_json(AUDIT / "excluded_over_budget.json", excluded_over_budget)
    report = {
        "status": "BUILT_NEEDS_VALIDATION",
        "dataset_id": manifest["dataset_id"],
        "counts": manifest["counts"],
        "token_budget": manifest["token_budget"],
        "train_status_counts": dict(Counter(row["answerability"] for row in train_rows)),
        "valid_status_counts": dict(Counter(row["answerability"] for row in valid_rows)),
        "train_articles": len(train_article_groups),
        "valid_articles": len(valid_article_groups),
        "train_valid_article_overlap": sorted(train_article_groups & valid_article_groups),
        "over_budget_exclusions": len(excluded_over_budget),
        "training_steps_two_epochs_batch1_accum8": ((len(train_rows) + 7) // 8) * 2,
        "current_runtime_system_prompt_sha256": sha256_bytes(SYSTEM_PROMPT.encode("utf-8")),
        "v1_training_system_prompt_sha256": base_manifest["provenance"]["system_prompt_sha256"],
        "limitations": manifest["limitations"],
    }
    write_json(AUDIT / "build_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
