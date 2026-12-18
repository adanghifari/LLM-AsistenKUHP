# Prompt siap pakai setelah training Colab

Salin prompt ini ke asisten Codex setelah handoff ZIP hasil Colab berada di komputer lokal. Ganti path ZIP sesuai lokasi sebenarnya. Prompt ini meminta verifikasi dan evaluasi; jangan menjalankan training baru.

````text
Kita melanjutkan eksperimen fine-tuning KUHP yang sudah selesai di Google Colab. Handoff ZIP ada di:
<PATH-LENGKAP-ke-kuhp-sft-colab-handoff-RUNID.zip>

Selesaikan alur setelah training secara hati-hati: audit handoff, impor adapter bila provenance lulus, evaluasi base-vs-adapter, simpan hasil per kasus/grafik, dan dokumentasikan. Jangan menjalankan training atau mengubah dataset/benchmark beku.

Sebelum perubahan apa pun:
1. Baca README.md, AGENTS.md, docs/AGENTS.md, docs/PRE_FINETUNING_READINESS.md, docs/FINETUNING_EXPERIMENT.md, colab/README.md, dan docs/DECISIONS.md.
2. Periksa git status, branch, HEAD, ZIP yang diberikan, dan file manifest yang terikat ke run. Pertahankan pekerjaan lokal yang sudah ada; jangan reset, commit, atau push.
3. Gunakan bukti aktual dari ZIP dan working tree. Jangan menganggap contoh atau hasil dari run terdahulu sebagai hasil run ini.

Verifikasi handoff:
1. Catat SHA-256 ZIP. Jalankan scripts/import_colab_handoff.py --check-only terlebih dahulu. Pastikan status run completed/full, global_step sesuai jadwal, failure null, adapter terbaik tersedia, hash data/bundle/script cocok, dan isi ZIP cocok dengan HANDOFF.json.
2. Jika pemeriksaan ketat gagal hanya karena hash manifest cache backbone berbeda, bandingkan pinned model revision lalu jalankan semua pemeriksaan ukuran file, hash LFS yang tersedia, config/tokenizer/index, dan shard. Gunakan opsi --allow-pinned-revision-manifest-mismatch hanya jika repository importer secara eksplisit mendukungnya dan seluruh verifikasi terkait lulus. Simpan mismatch di receipt; jangan menyebut seluruh snapshot identik. Tolak mismatch revision, dataset, skrip, adapter, atau metadata run.
3. Impor ke path baru tanpa menimpa adapter/receipt yang ada. Catat path adapter dan receipt.

Evaluasi A/B:
1. Pilih dua benchmark sesuai versi dataset/run dan manifest-nya: heldout exact-lookup utama serta benchmark behavior supplemental yang independen. Pastikan heldout tidak dipakai melatih atau memilih checkpoint.
2. Jalankan scripts/evaluate_snapshot.py secara berpasangan pada base Qwen yang revision-nya dipatok dan adapter validation-terbaik. Gunakan konfigurasi identik: RAG snapshot, prompt, top-k, max token, dan decoding. Gunakan direktori hasil unik yang membawa run ID; jangan menimpa hasil lama.
3. Verifikasi jumlah ID per mode, ID unik/tidak hilang, hash benchmark dan RAG, metadata revision, status, validation errors, sitasi, retrieval, latency, dan metrik teks bila tersedia. Tinjau raw output untuk semua kasus yang berubah/gagal. Bedakan validation_failed dari prediksi status model.
4. Hasilkan plot loss dari training_log.json dan plot perbandingan dari metrics evaluator. Simpan raw JSONL, metrics JSON, run metadata, grafik, serta checksum di results/evaluation/<RUN-ID>/.

Dokumentasi:
1. Tulis laporan A/B baru di results/evaluation/ dengan identitas run, provenance, konfigurasi, hasil train/validation, tabel base-vs-adapter, kasus berubah/gagal, checksum, batas interpretasi, dan tindak lanjut.
2. Perbarui docs/FINETUNING_EXPERIMENT.md, docs/PRE_FINETUNING_READINESS.md, docs/AUDIT.md (nomor bagian baru), README.md, dan colab/README.md. Tambahkan hasil terbaru sebagai catatan baru; jangan menghapus riwayat v1 atau menulis ulang hasil benchmark terdahulu.
3. Nyatakan bahwa loss/token accuracy dan metrik otomatis bukan penilaian kebenaran hukum. Cantumkan jumlah review manual sebenarnya; jangan mengklaim review ahli jika belum dilakukan. Laporkan keterbatasan ukuran benchmark, perubahan sitasi, model manifest, dan runtime.
4. Pastikan tautan lokal/Markdown valid dan jalankan git diff --check. Jangan commit atau push.

Di akhir, ringkas status handoff/import, hasil kedua benchmark dengan delta, file hasil/laporan yang dibuat, pemeriksaan yang dijalankan, serta batas atau pekerjaan review yang masih terbuka. Jika salah satu gerbang provenance gagal, jangan evaluasi adapter tersebut; laporkan alasan dan teruskan pekerjaan dokumentasi yang tidak bergantung padanya.
````

Workflow ini dipakai untuk memproses handoff `776c2996`; hasil aktualnya ada di [laporan A/B v2](../results/evaluation/colab_behavior_v2_776c2996_ab_report.md). Prompt ini disimpan untuk menjaga alur yang sama tetap bisa diulang pada handoff selanjutnya.
