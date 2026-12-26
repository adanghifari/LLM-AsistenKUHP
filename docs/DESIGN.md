---
version: "DESIGN.md Pro — adapted for Asisten KUHP"
name: "Asisten Hukum KUHP Lokal (Visual Base: OpenAI Monochrome)"
analyzedBy: getdesign.md
license: "getdesign.md License — https://getdesign.md/license"
# Third-party analysis, not affiliated with OpenAI. Keep the analyzedBy and license lines when copying or sharing this file.
---

# Spesifikasi desain antarmuka Asisten KUHP

**Status:** spesifikasi desain website v1 yang menjadi acuan untuk implementasi lokal; bukti tampilan dan cakupan uji browser ada di [AUDIT.md](AUDIT.md). Spesifikasi mengadopsi sistem token visual monokrom editorial dari fondasi `getdesign.md` dan menyelaraskannya dengan [PRD.md](PRD.md), [DECISIONS.md](DECISIONS.md), [API.md](API.md), [AI_BEHAVIOR.md](AI_BEHAVIOR.md), dan [SECURITY.md](SECURITY.md).

**Pembaruan:** 17 Desember 2026.

**Pemilik kontrak:** kebutuhan [PRD.md](PRD.md), transport [API.md](API.md), keamanan [SECURITY.md](SECURITY.md), perilaku jawaban [AI_BEHAVIOR.md](AI_BEHAVIOR.md).

## 1. Penyelarasan dengan keputusan proyek

Fondasi visual mengambil karakter monokrom editorial (permukaan bersih, border `1px` tipis, elevasi datar, kontrol berbentuk pill atau radius lembut, dan fokus ring `#3b82f6`), namun **cakupan produk mengikuti keputusan tetap proyek**:

- **Satu halaman chat (`/`) tanpa login (`D-01`, `D-02`, `WEB-01`):** Tidak menggunakan `top-nav` multi-halaman, `/login`, `/business`, `pricing-tier-card`, `social-auth-button`, `hero-feature-card`, `story-card`, atau `footer` pemasaran dari acuan mentah.
- **Tema terang dan gelap (`D-06`, `WEB-07`):** Menambahkan pasangan token tema gelap dan sinkronisasi `prefers-color-scheme` yang disimpan per browser di `localStorage`.
- **Tipografi aman CSP (`SECURITY.md` §2):** Tidak memuat `OpenAI Sans` dari CDN eksternal karena demo memakai CSP ketat (`default-src 'self'`, `style-src 'self'`). Gunakan tumpukan font sans-serif sistem lokal.

## 2. Token visual dan tema

### Palet Tema Terang (`data-theme="light"`)

| Token | Nilai | Penggunaan |
| --- | --- | --- |
| `--bg-canvas` / `--bg-ambient` | `#f5f6f9` + gradasi radial pearl/silver statis | Latar kanvas netral bervariasi pencahayaan sangat halus agar permukaan kaca terlihat membaur |
| `--bg-reading-card` | `#ffffff` | Kartu sumber (`research-card`), gelembung pesan pengguna, tombol/item aktif sidebar desktop, callout, dan kotak status (tetap solid agar teks panjang tajam dan menghindari kaca-di-dalam-kaca) |
| `--bg-surface` / `--bg-surface-hover` | `#eceef3` / `#e1e5ed` | Permukaan fallback solid dan hover item daftar |
| `--border-hairline` | `#dce0e8` | Garis pemisah konten baca, border kartu sumber, dan fallback border |
| `--text-primary` | `#000000` | Judul, teks utama jawaban, isi pasal |
| `--text-secondary` | `#2d2f36` | Teks alasan, daftar fakta, label sekunder |
| `--text-muted` / `--text-caption` | `#464852` / `#52545e` | Keterangan, placeholder, metadata waktu/snapshot (kontras ≥ 6,4:1 bahkan pada titik ambient tergelap) |
| `--accent-primary` | `#000000` | Tombol kirim bulat tunggal aktif (`Kirim`) |
| `--accent-disabled` | `#707070` | Latar tombol kirim nonaktif (*ash*) |
| `--accent-on-primary` | `#ffffff` | Teks/ikon di atas `--accent-primary` |
| `--focus-ring` | `#3b82f6` | Outline fokus keyboard `2px` pada kontrol interaktif |
| `--glass-surface` / `--glass-bg` | `rgba(244,245,249,0.82)` / `rgba(248,249,252,0.56)` | Kaca struktural tenang untuk sidebar desktop (lebih stabil agar tidak terjadi kaca-di-dalam-kaca) dan header sticky (`blur(14px) saturate(160%)`) |
| `--glass-lens-bg` / `--glass-bevel-tint` / `--glass-rim-gradient` | `rgba(255,255,255,0.30)` + bevel `0.14` (`5px`) + rim anisotropik `1.5px` | Material **Liquid Glass v2 (lensa jernih)** pada composer mengambang, tombol kontrol, pemilih mode, chip saran, dialog (`--glass-bg-elevated: 0.68`), dan drawer mobile: pusat jernih (`--glass-lens-filter: blur(8px) saturate(195%) brightness(1.02) contrast(1.04)`), pita bevel tepi melengkung (`--glass-bevel-filter: blur(2.5px) saturate(210%) brightness(1.10) contrast(1.10)`), rim spekular arah berlawanan via `mask-composite: exclude` tanpa lapisan cat lebar (`--glass-sheen: none`), serta bayangan tepi rapat `--glass-lens-shadow` / `--glass-chip-shadow` |
| `--status-supported-bg` / `--text` | `#ecfdf5` / `#065f46` | Badge `supported` |
| `--status-warn-bg` / `--text` | `#fef9e7` / `#7c4a03` | Badge `needs_facts`, `source_only`, `validation_failed`, label arsip |
| `--status-muted-bg` / `--text` | `#eceef2` / `#2d2f36` | Badge `out_of_scope`, `unsupported_time` |
| `--status-error-bg` / `--text` | `#fef2f2` / `#991b1b` | Error koneksi/validasi/hapus dan pesan `failed` |

### Palet Tema Gelap (`data-theme="dark"`)

| Token | Nilai | Penggunaan |
| --- | --- | --- |
| `--bg-canvas` / `--bg-ambient` | `#0c0d10` + gradasi radial charcoal/perak netral statis | Latar kanvas charcoal netral tanpa semu biru agar kaca gelap bening tetap netral dan membaur |
| `--bg-reading-card` | `#16171d` | Kartu sumber (`research-card`), gelembung pesan pengguna, tombol/item aktif sidebar desktop, callout, dan kotak status (solid ber-kontras tinggi) |
| `--bg-surface` / `--bg-surface-hover` | `#171920` / `#252832` | Permukaan fallback solid dan hover item daftar |
| `--border-hairline` | `#292c35` | Garis pemisah konten baca dan kartu sumber |
| `--text-primary` | `#f4f4f6` | Judul, teks utama jawaban, isi pasal |
| `--text-secondary` | `#d4d6dc` | Teks alasan, daftar fakta, label sekunder |
| `--text-muted` / `--text-caption` | `#a6a9b4` / `#9ea2ad` | Metadata waktu/snapshot, placeholder, keterangan (kontras ≥ 6,7:1 pada titik ambient terterang) |
| `--accent-primary` | `#ffffff` | Tombol kirim bulat tunggal aktif |
| `--accent-disabled` | `#525560` | Latar tombol kirim nonaktif |
| `--accent-on-primary` | `#0c0d10` | Teks/ikon di atas `--accent-primary` |
| `--focus-ring` | `#60a5fa` | Outline fokus keyboard `2px` |
| `--glass-surface` / `--glass-bg` | `rgba(17,18,22,0.82)` / `rgba(15,16,20,0.56)` | Kaca struktural tenang untuk sidebar desktop dan header sticky (`blur(14px) saturate(160%)`) |
| `--glass-lens-bg` / `--glass-bevel-tint` / `--glass-rim-gradient` | `rgba(20,21,26,0.30)` + bevel `rgba(255,255,255,0.05)` + rim anisotropik `1.5px` | Material **Liquid Glass v2 charcoal (lensa jernih)** pada composer, tombol kontrol, pemilih mode, chip saran, dialog (`--glass-bg-elevated: 0.66`), dan drawer mobile: pusat jernih (`--glass-lens-filter: blur(9px) saturate(140%) brightness(1.14) contrast(1.06)`), pita bevel tepi (`--glass-bevel-filter: blur(2.5px) saturate(135%) brightness(1.26) contrast(1.12)`), rim spekular arah berlawanan tanpa semu abu metalik atau biru, serta `--glass-lens-shadow` rapat |
| `--status-supported-bg` / `--text` | `#064e3b` / `#d1fae5` | Badge `supported` |
| `--status-warn-bg` / `--text` | `#3b2306` / `#fde68a` | Badge `needs_facts`, `source_only`, `validation_failed`, label arsip |
| `--status-muted-bg` / `--text` | `#24262e` / `#e4e4e7` | Badge `out_of_scope`, `unsupported_time` |
| `--status-error-bg` / `--text` | `#450a0a` / `#fecaca` | Error koneksi/validasi/hapus dan pesan `failed` |

### Perilaku Tema (`WEB-07`, `D-06`)

- Kunci `localStorage`: `kuhp.theme` dengan nilai `"system" | "light" | "dark"` (default `"system"`).
- Saat inisialisasi awal halaman, cocokkan `"system"` dengan `window.matchMedia("(prefers-color-scheme: dark)")` dan terapkan atribut `data-theme="light" | "dark"` pada `document.documentElement`.
- Perubahan pilihan di dialog pengaturan langsung memperbarui `data-theme` dan `localStorage` tanpa menyentuh database server.

### Tipografi, Radius, Spasi, dan Elevasi

- **Font sans (`@fontsource/inter` lokal, aman CSP):** `"Inter", "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif` dibundel ke aset lokal `'self'` dengan `font-feature-settings: "calt" 1, "liga" 1, "ss01" 1`.
- **Skala teks & tracking:** judul hero kosong `28–38px` (`500`, `line-height: 1.18`, `letter-spacing: -0.03em`), judul panel `16–20px` (`500`, `-0.014em` hingga `-0.02em`), isi jawaban utama `17px` (`400`, `1.65`, `-0.01em`), kontrol/tombol/label `14px` (`500`, `1.0`), metadata/caption `13px` (`500`, `1.25`).
- **Radius & batas kotak:** pill penuh (`9999px` / kapsul `28px` untuk search-pill) untuk seluruh tombol aksi sekunder, chip saran/mode, tombol ikon bulat (`40×40`), dan composer; `6px` (`--radius-sm`) untuk kartu sumber `research-card`, dialog/alert, dan item sidebar; `4px` (`--radius-xs`) untuk badge status/halaman.
- **Spasi, elevasi, & disiplin Liquid Glass v2:** kelipatan `4px` / `8px` (`8, 10, 12, 16, 20, 24, 32px`); konten baca (jawaban dan kartu sumber `--bg-reading-card`) tetap solid dengan hairline `1px` untuk keterbacaan teks panjang. Efek **Liquid Glass v2** memisahkan **lensa kontrol mengambang** (composer, tombol navigasi/aksi, pemilih mode `Select`, chip saran, dialog `20px`, dan drawer seluler) dari **sidebar desktop yang lebih tenang** (`--glass-surface` `0.82` dengan kontrol dalam solid untuk mencegah kaca-di-dalam-kaca). Pada composer, struktur dua zona CSS optik memisahkan inti lensa jernih (`.lensLayer`, `--glass-lens-bg` `0.30` + `--glass-lens-filter`), pita bevel perimeter `5px` (`.lensBevel` dengan `mask-composite: exclude` / `-webkit-mask-composite: xor` dan `--glass-bevel-filter`), serta rim spekular anisotropik `1.5px` (`::before` dengan `--glass-rim-gradient` terkonsentrasi pada bahu melengkung diagonal, tanpa lapisan sheen lebar), sementara teks, ikon, caret, dan focus ring berada di lapisan atas (`z-index: 3`) tetap tajam. Setiap aturan menulis `-webkit-backdrop-filter` sebelum `backdrop-filter` agar tidak dihapus minifier CSS. Kontainer ancestor `.workspace`/`.scrollArea` dipertahankan transparan tanpa properti backdrop root agar blur membaur terhadap konten di baliknya; `.scrollArea` menetapkan `scroll-padding-top: 108px` dan `scroll-padding-bottom: 140px` serta padding bawah pesan `44px` agar item terakhir dan elemen fokus selalu dapat digulir utuh di atas composer. Pada `@supports not (backdrop-filter: blur(1px))` dan `@media (prefers-reduced-transparency: reduce)`, seluruh permukaan beralih ke warna solid dengan filter dan rim dimatikan; efek ini merupakan pendekatan optik CSS murni (bukan renderer fisik refraksi native Apple).

## 3. Tata letak satu halaman dan responsivitas

- **Desktop (`>= 1024px`, diuji pada `1440px` dan `1024px`):**
  - Grid 2 kolom penuh tinggi viewport (`100dvh`): sidebar kiri lebar tetap `280px` + kolom chat utama (`flex: 1; min-width: 0`).
  - Konten pesan dan composer dibatasi `max-width: 760px` dan dipusatkan secara horizontal dengan padding samping `24px`.
- **Tablet & Mobile (`< 1024px`, diuji pada `768px` dan `390px`):**
  - Sidebar tersembunyi menjadi drawer overlay dari kiri (`width: min(85vw, 300px)`) dengan backdrop semi-transparan.
  - Header atas chat menampilkan tombol buka sidebar (`aria-label="Buka daftar percakapan"`, `aria-expanded`), judul chat aktif, dan pemilih mode.
  - Tidak boleh ada scroll horizontal halaman (`scrollWidth <= innerWidth`) pada lebar `390px` maupun pada pembesaran teks/zoom `200%`.

## 4. Aturan judul percakapan (`API.md`, `DATA_MODEL.md`)

- Saat menekan **Chat baru** di UI, hanya reset tampilan lokal ke state kosong dengan judul header `"Chat baru"`. **Jangan** memanggil `POST /conversations` sebelum pengguna mengirim pesan pertama.
- Saat pesan pertama dikirim, backend membuat judul otomatis dari `content` pesan awal:
  1. Ganti setiap rangkaian whitespace (`\s+`, termasuk baris baru dan tab) menjadi satu spasi dan lakukan `trim()`.
  2. Hitung berdasarkan **Unicode code point** (bukan `len()` UTF-16 JavaScript).
  3. Jika panjangnya ≤ 60 code point, gunakan hasil tersebut. Jika lebih dari 60 code point, ambil **59 code point pertama diikuti `…`** (total tepat 60 code point, tanpa membelah pasangan surrogate).

## 5. Komponen dan alur interaksi

### A. Sidebar Riwayat (`WEB-03`, `WEB-04`)

- Tombol utilitas atas bergaya `button-outline` (`height: 40px`, `--radius-full`): **Chat baru** (ikon `+`), menjaga agar hanya ada **satu** CTA primer hitam solid di layar (tombol kirim pada composer).
- Daftar percakapan (`ConversationSummary[]`) diurutkan aktivitas terbaru (`updated_at` desc); setiap baris menampilkan judul (1 baris `text-overflow: ellipsis`) dan waktu relatif/lokal yang ringkas.
- Jika `next_cursor != null`, sediakan tombol **Muat lebih banyak** untuk halaman berikutnya.
- Tombol hapus SVG bersih (`40×40px`, `aria-label="Hapus percakapan <judul>"`) per baris membuka dialog konfirmasi hapus; nonaktif saat percakapan tersebut memiliki turn `pending` (atau menampilkan pesan ramah jika backend mengembalikan `409 conversation_busy`).
- Bagian bawah sidebar memuat tombol **Pengaturan & Info** serta catatan singkat: *"Riwayat tersimpan lokal di perangkat ini tanpa login."*

### B. Header Chat Mengambang, Keadaan Kosong & Pemilih Mode (`WEB-10`)

- Header atas mengambang (`position: sticky`, tinggi `64px`, permukaan **Liquid Glass monokrom** `--glass-bg` di atas area scroll) menampilkan judul percakapan aktif dan pemilih `Mode` pill (`base`, `finetuned`, `source_only`).
- Pada keadaan kosong (`messages.length === 0`), area tengah memusatkan tajuk display editorial, satu baris keterangan cakupan snapshot (`UU 1/2023 & UU 1/2026`), search-pill composer mengambang, dan 3 **`category-chip`** saran pertanyaan tanpa kotak abu-abu mengambang kaku.
- Hanya tampilkan/aktifkan mode yang ada pada `available_modes` dari `GET /health`. Jika hanya `source_only` yang tersedia, beri label jelas bahwa LLM tidak dijalankan.
- Jika `health.ready === false` (misalnya `components.model === "loading"` atau `retrieval === "error"`), tampilkan strip status aman di bawah header dan nonaktifkan kirim hingga ada mode siap.

### C. Composer Pesan (`WEB-05`)

- `<textarea>` multiline yang tumbuh otomatis hingga tinggi maksimal wajar (~160px) lalu scroll internal.
- **Keyboard:** `Enter` (tanpa `Shift`) mengirim pesan; `Shift+Enter` menyisipkan baris baru; abaikan `Enter` saat komposisi IME aktif (`event.nativeEvent.isComposing || event.keyCode === 229`).
- **Validasi input:** hitung panjang dengan `[...text.trim()].length` (Unicode code point); batas maksimal `1000`. Tampilkan penghitung saat mendekati/melewati batas (mis. `>= 850` code point).
- Cegah pengiriman jika hasil `trim()` kosong, melewati `1000` code point, `active_turn` masih `pending`, atau `inference_busy === true`.
- **Pertahankan draft:** jika pengiriman gagal (`409`, `503`, `422`, `413`, atau error jaringan), isi composer **tidak** boleh hilang.

### D. Pesan, Jawaban Terstruktur, dan Salin (`WEB-05`, `WEB-06`, `AI_BEHAVIOR.md`)

- **Pesan pengguna:** menampilkan teks pengguna apa adanya dalam gelembung `--bg-surface` (`border-radius: 20px`). Jika `turn_state === "failed"`, tampilkan penanda kegagalan ringkas dengan pesan aman sesuai `turn_error_code`.
- **Pesan asisten (`AnswerDTO`):**
  - Render sebagai aliran teks editorial langsung di atas `--bg-canvas` (tanpa border kotak luar berlapis, dipisah `1px hairline` antar-turn); **dilarang** memakai `dangerouslySetInnerHTML` atau merender HTML mentah model.
  - Jika payload jawaban gagal diparse (termasuk via validator runtime `parseValidAnswer`) atau `answer_schema_version` tidak dikenal, tampilkan blok error aman: `"Jawaban tersimpan tidak dapat dibaca"` tanpa menghapus record.
  - Urutan isi respons:
    1. **Bar status:** badge status domain sesuai label di [AI_BEHAVIOR.md](AI_BEHAVIOR.md) §5 + caption `snapshot_date` & `model_mode`; status `small_talk` menampilkan `Dijawab model` tanpa tanggal/sumber hukum.
    2. **Peringatan opsional:** callout berborder kiri `2px` pada `--bg-surface` jika `model_mode === "source_only"`, `status === "validation_failed"`, `context_truncated === true` (`"Sebagian riwayat tidak digunakan untuk jawaban ini."`), atau jika `answer.snapshot_date` berbeda dari `/health` aktif (`"Jawaban memakai snapshot arsip YYYY-MM-DD."`).
    3. **Ringkasan (`summary`):** paragraf utama (`17px`, `line-height: 1.65`).
    4. **Alasan (`reason`):** bagian terpisah bila tidak kosong.
    5. **Yang perlu dipastikan (`missing_facts`):** daftar berpoin bila tidak kosong.
    6. **Aksi bawah respons:** tombol pill `button-secondary` **Salin** + tombol buka/tutup **Sumber pasal (N)** bila `sources.length > 0`.
- **Perilaku Salin (`WEB-05`, `T-06`):**
  - Menyalin `summary`, `reason` (bila ada), `missing_facts` (bila ada), serta daftar sitasi terbaca dari `sources` (`citation_label`, `locator_label`, `pdf_pages`, dan seluruh `official_urls` tervalidasi).
  - Ubah label menjadi `"Tersalin"` selama 2 detik bila sukses (`aria-live="polite"`); bila `navigator.clipboard.writeText` ditolak/gagal, tampilkan pesan ramah agar pengguna menyalin manual tanpa melempar error ke UI.

### E. Panel Sumber Pasal (`SourceDTO`, `research-card`)

- Daftar kartu datar `6px` (`--bg-surface`, bebas kotak bersarang) di bawah jawaban.
- Tiap kartu `SourceDTO` menampilkan:
  - Header: `citation_label`, `law_id`, `Pasal {article}`, `locator_label`, serta halaman PDF (`pdf_pages`, atau `"tidak berlaku"` bila kosong).
  - Badge `legal_status`: bedakan jelas `in_force_as_of_snapshot` vs `not_in_force_as_of_snapshot` (*"Tidak mempunyai kekuatan hukum mengikat pada snapshot"*) vs `operative_as_of_snapshot`, serta catatan tambahan bila ada `related_legal_effects`.
  - Kutipan teks sumber (`text`) berborder kiri `2px` langsung di atas permukaan `research-card` tanpa membungkusnya ke kotak tambahan.
  - Blok `related_legal_effects` (dipisah `1px hairline` atas: nomor putusan, jenis efek hukum, `citation_label`, ringkasan teks, tautan resmi putusan).
  - Tautan `official_urls`: hanya render URL berskema `https://` (`new URL(u).protocol === "https:"`), buka dengan `target="_blank" rel="noopener noreferrer"`, disertai keterangan singkat `(membuka situs eksternal resmi)`. Abaikan URL non-https.

### F. Pemrosesan, Polling, dan Dialog (`WEB-08`, `WEB-11`)

- Saat turn `pending`: tampilkan kartu proses di bawah pesan user dengan titik beranimasi, skeleton dekoratif dan durasi `mm:ss`. Judul tahap memakai `role="status"` / `aria-live="polite"`; timer memakai `role="timer"` dan `aria-live="off"` agar tidak diumumkan tiap detik. Tahap aktual mengikuti `Turn.progress_phase`: menyiapkan pemrosesan, memahami pertanyaan, mencari sumber KUHP, menyusun jawaban, atau memeriksa bukti dan jawaban. Tanpa metadata tahap, gunakan label menyiapkan pemrosesan. Tahap yang tidak dijalankan (misalnya retrieval untuk sapaan) tidak ditampilkan. Tidak ada persentase buatan, token mentah, atau penalaran internal. Setelah 45 detik tampilkan keterangan bahwa pemrosesan lokal dapat membutuhkan waktu lebih lama. Timer berhenti saat kartu dilepas pada completed/failed atau pindah chat; membuka kembali chat memakai timestamp server. Animasi/skeleton tidak mengukur kemajuan.
- Polling `GET /api/v1/turns/{id}` setiap `1000 ms`; saat error jaringan gunakan backoff `1s, 2s, 4s, 10s`. Hentikan polling saat `completed`/`failed` atau pengguna berpindah ke chat lain; saat membuka chat yang masih punya `active_turn` atau koneksi pulih, muat detail chat dan lanjutkan polling.
- **Dialog Konfirmasi Hapus & Dialog Pengaturan:** gunakan elemen `<dialog>` / `role="dialog" aria-modal="true"`, tutup via tombol Tutup/Batal atau tombol `Escape`, dan pastikan fokus keyboard kembali ke tombol pemicu setelah dialog atau drawer ditutup.

## 6. Aksesibilitas dan gerak (`WEB-11`, `T-08`)

- Semua tombol ikon (buka sidebar, tutup drawer, kirim, salin, hapus, pengaturan) wajib memiliki `aria-label` yang jelas dalam bahasa Indonesia.
- Navigasi keyboard penuh (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape`) tanpa jebakan fokus di luar modal terbuka.
- Kontras teks terhadap latar minimal `4,5:1` di tema terang maupun tema gelap.
- Interaksi memakai transisi `opacity`, `background-color`, dan `border-color` berdurasi `120-180 ms`. Indikator pending memakai pulse opacity berulang `1,4-1,8 s`; animasi dinonaktifkan pada `@media (prefers-reduced-motion: reduce)` dengan titik dan skeleton tetap terlihat statis.
