"""Build and validate the conversational, 0%-boilerplate, multi-task/multi-turn SFT V5 candidate dataset.

Outputs strictly to data/sft/candidate/v5/ without modifying v1, v2, v3, v4, active RAG v2,
or any frozen benchmark. Uses active data/rag/v2/chunks.jsonl and exact chat-v10 runtime prompts.
"""

from __future__ import annotations

import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from kuhp_assistant.chat_engine import (
    ChatEngine,
    ChatHistoryPair,
    OUT_OF_SCOPE_FORBIDDEN_RE,
    PROMPT_VERSION,
    extract_articles,
    validate_chat_model_output,
)
from kuhp_assistant.engine import validate_model_output
from kuhp_assistant.hybrid_retrieval import HybridRetriever
from kuhp_assistant.rag_snapshot import Evidence, SnapshotCorpus, load_snapshot
from sft_v5_common import (
    BANNED_V3_BOILERPLATE,
    V5_LOSS_MASK_MODE,
    V5_MAX_LENGTH,
    format_article_refs,
    load_benchmark_exclusions,
    measure_completion_only_tokens,
    read_jsonl,
    runtime_v5_prompts,
    serialize_jsonl_row,
    sha256_file,
    sha256_text,
    validate_v5_records,
    write_bytes_if_changed,
)
from sft_v5_curated_data import (
    FLAGSHIP_LEGAL_SPECS,
    MULTI_TURN_LEGAL_SPECS,
    NEAR_MISS_SPECS,
    ROUTER_ASSISTANT_INFO_TRAIN,
    ROUTER_ASSISTANT_INFO_VALID,
    ROUTER_LEGAL_MULTITURN_TRAIN,
    ROUTER_LEGAL_MULTITURN_VALID,
    ROUTER_LEGAL_SINGLE_TRAIN,
    ROUTER_LEGAL_SINGLE_VALID,
    ROUTER_OOS_TRAIN,
    ROUTER_OOS_VALID,
    ROUTER_SMALL_TALK_TRAIN,
    ROUTER_SMALL_TALK_VALID,
)
from sft_v5_empathy_and_traps import (
    CIVIL_VS_CRIMINAL_LEGAL_SPECS,
    CIVIL_VS_CRIMINAL_ROUTER_TRAIN,
    CIVIL_VS_CRIMINAL_ROUTER_VALID,
    EMPATHETIC_ROUTER_OOS_TRAIN,
    EMPATHETIC_ROUTER_OOS_VALID,
    LEXICAL_TRAP_OOS_TRAIN,
    LEXICAL_TRAP_OOS_VALID,
    MISSING_CORE_KUHP_NEAR_MISS_TRAIN,
    MISSING_CORE_KUHP_NEAR_MISS_VALID,
)

V3_HANDOFF_FINAL = ROOT / "colab" / "kuhp-sft-colab-handoff-132d6a58" / "data" / "sft" / "final" / "v3"
V5_CANDIDATE_DIR = ROOT / "data" / "sft" / "candidate" / "v5"

FORCE_TRAIN_ARTICLES = {"486", "477", "479", "482", "483", "492", "458", "459", "466", "467", "521", "433", "391", "591", "603", "609", "610", "17", "20", "36"}
FORCE_VALID_ARTICLES = {"468", "493", "495"}

STOPWORDS_QUERY = {
    "apa", "apakah", "bagaimana", "berapa", "bisa", "boleh", "buat", "coba", "dalam", "dan",
    "dari", "dengan", "di", "gimana", "hal", "ini", "itu", "jadi", "jika", "kalau", "kapan",
    "ke", "kena", "ketentuan", "kuhp", "lalu", "lebih", "mana", "masih", "menurut", "misalnya",
    "nggak", "oleh", "orang", "pada", "perlu", "saja", "saya", "sebuah", "secara", "seorang",
    "seperti", "siapa", "snapshot", "soal", "sudah", "tanya", "tentang", "terhadap", "terkait",
    "tersebut", "tidak", "tolong", "untuk", "yang", "ya", "dong", "jelaskan", "tampilkan",
    "kutipan", "bunyi", "isi", "aturan", "berdasarkan", "hukum", "per", "2026", "12", "15",
    "mohon", "tuliskan", "bukan", "kesimpulan", "kasus", "sumber", "situasi", "relevan", "sih",
}

SEMI_FORMAL_OPENERS = (
    "Menurut {refs}, ",
    "Berdasarkan {refs}, ",
    "Merujuk pada {refs}, ",
    "Dalam {refs}, ",
    "Sesuai {refs}, ",
)

FORMAL_OPENERS = (
    "Berdasarkan {refs}, ",
    "Menurut rumusan {refs}, ",
    "Dalam ketentuan {refs}, ",
)

OOS_LEGAL_SUMMARIES = (
    "Maaf, bukti yang tersedia dalam konteks saat ini belum memuat ketentuan yang relevan untuk menjawab pertanyaan tersebut.",
    "Belum ada potongan pasal dalam bukti snapshot KUHP ini yang sesuai dengan topik yang Anda tanyakan, sehingga saya belum bisa menjawabnya.",
    "Dari bukti yang tersedia saat ini, saya belum menemukan ketentuan yang langsung mengatur hal yang Anda tanyakan.",
    "Topik yang Anda tanyakan belum didukung oleh bukti pasal dalam konteks saat ini, sehingga jawaban tidak dapat dipastikan dari snapshot ini.",
)

OOS_LEGAL_REASONS = (
    "Kandidat ketentuan dalam konteks membahas hal berbeda sehingga tidak dapat dijadikan dasar jawaban.",
    "Tidak ada pasal dalam konteks saat ini yang memuat unsur atau aturan yang ditanyakan pengguna.",
    "Potongan bukti yang tersedia tidak relevan secara langsung dengan ruang lingkup pertanyaan.",
    "Jawaban ditahan karena ketentuan yang tepat belum tersedia pada bukti konteks saat ini.",
)

OOS_FOLLOWUP_PAIRS_TRAIN: list[tuple[str, str]] = [
    (
        "Kalau aturan soal tilang tidak pakai helm memang tidak ada di KUHP ini ya?",
        "Benar, pelanggaran lalu lintas seperti tilang tidak memakai helm diatur dalam undang-undang lalu lintas tersendiri, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Jadi prosedur penangkapan dan penahanan tersangka di KUHAP tidak ada di sini ya?",
        "Betul, prosedur penangkapan, penahanan, dan penyidikan merupakan materi hukum acara pidana (KUHAP) yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau cara menggugat cerai atau pembagian harta gono-gini juga tidak diatur di KUHP ya?",
        "Benar, perceraian dan pembagian harta bersama termasuk hukum perdata/perkawinan sehingga tidak tercakup dalam snapshot KUHP lokal ini.",
    ),
    (
        "Membuang sampah rumah tangga ke selokan atau sungai berarti memang tidak ada di snapshot KUHP ini?",
        "Ya, ketentuan khusus mengenai pembuangan sampah rumah tangga biasanya diatur dalam peraturan daerah atau aturan lingkungan hidup, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau syarat membuat laporan pajak atau SPT tahunan berarti di luar KUHP ya?",
        "Benar, kewajiban dan tata cara pelaporan pajak diatur dalam peraturan perpajakan, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau aturan pesangon karyawan yang di-PHK juga tidak ada di sini ya?",
        "Betul, hak pesangon dan pemutusan hubungan kerja termasuk ranah hukum ketenagakerjaan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Apakah syarat dan biaya perpanjangan SIM atau STNK ada di KUHP?",
        "Tidak, pengurusan SIM dan STNK merupakan aturan administrasi lalu lintas yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau sengketa pembagian warisan antar ahli waris berarti bukan materi KUHP ya?",
        "Benar, pembagian warisan merupakan materi hukum perdata/waris sehingga tidak diatur dalam snapshot KUHP lokal ini.",
    ),
    (
        "Bagaimana cara mengajukan praperadilan ke pengadilan negeri, apakah ada di snapshot ini?",
        "Prosedur praperadilan diatur dalam hukum acara pidana (KUHAP), jadi tidak tercakup dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau aturan balik nama sertifikat tanah di BPN tidak masuk KUHP ya?",
        "Betul, balik nama sertifikat tanah termasuk hukum agraria/pertanahan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Syarat pendirian PT atau CV melalui OSS berarti tidak dibahas di KUHP ya?",
        "Benar, pendirian badan usaha termasuk ranah hukum bisnis dan administrasi, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau aturan upah minimum provinsi (UMP) dan jam lembur karyawan tidak ada di KUHP ya?",
        "Betul, upah minimum dan ketentuan lembur diatur dalam peraturan ketenagakerjaan, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Apakah tata cara pembuatan paspor dan visa keluar negeri ada di KUHP?",
        "Tidak, layanan paspor dan visa termasuk aturan keimigrasian yang berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau mau mengurus KTP atau Kartu Keluarga yang hilang, aturannya tidak di KUHP ya?",
        "Benar, administrasi kependudukan seperti KTP dan Kartu Keluarga berada di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Jadi bunga pinjaman bank atau aturan kredit KPR juga tidak diatur di KUHP ya?",
        "Betul, perjanjian kredit dan bunga bank termasuk ranah hukum perdata serta perbankan, bukan materi snapshot KUHP lokal ini.",
    ),
    (
        "Kalau mekanisme banding dan kasasi di persidangan berarti masuk KUHAP, bukan KUHP ya?",
        "Benar, mekanisme upaya hukum banding dan kasasi merupakan hukum acara pidana (KUHAP) di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Apakah jadwal dan tata cara pemilu presiden ada di snapshot KUHP lokal ini?",
        "Tidak, penyelenggaraan dan tata cara pemilihan umum diatur dalam undang-undang pemilu tersendiri, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau sengketa merek dagang atau hak paten usaha berarti bukan di KUHP ya?",
        "Betul, perlindungan merek dagang dan paten diatur dalam undang-undang kekayaan intelektual, bukan dalam snapshot KUHP lokal ini.",
    ),
]

OOS_FOLLOWUP_PAIRS_VALID: list[tuple[str, str]] = [
    (
        "Kalau prosedur penyitaan barang bukti oleh penyidik berarti tidak tercakup di snapshot KUHP ini ya?",
        "Benar, tata cara penyitaan barang bukti diatur dalam hukum acara pidana (KUHAP), di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Apakah aturan hak cuti melahirkan bagi pekerja swasta tersedia di KUHP lokal ini?",
        "Tidak, hak cuti pekerja termasuk hukum ketenagakerjaan yang tidak tercakup dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau pengurusan akta nikah dan pencatatan perkawinan berarti di luar cakupan KUHP ya?",
        "Betul, pencatatan perkawinan merupakan ranah hukum perdata/administrasi kependudukan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Jadi tarif bea masuk barang impor dari luar negeri tidak diatur di KUHP ya?",
        "Benar, tarif bea masuk dan kepabeanan diatur dalam peraturan perpajakan serta kepabeanan, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau aturan izin mendirikan bangunan (PBG) rumah tinggal berarti bukan materi KUHP ya?",
        "Betul, perizinan bangunan termasuk hukum administrasi tata ruang dan peraturan daerah di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Apakah syarat mengurus BPJS Kesehatan mandiri ada dalam snapshot KUHP ini?",
        "Tidak, kepesertaan jaminan kesehatan diatur dalam regulasi jaminan sosial, bukan dalam snapshot KUHP lokal ini.",
    ),
    (
        "Kalau cara mendaftarkan hak cipta lagu atau buku berarti di luar KUHP lokal ini ya?",
        "Benar, pendaftaran hak cipta diatur dalam undang-undang hak cipta tersendiri, di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Apakah prosedur mediasi sengketa tanah di pengadilan perdata tersedia di KUHP ini?",
        "Tidak, mediasi perkara perdata merupakan materi hukum acara perdata dan pertanahan di luar cakupan snapshot KUHP lokal ini.",
    ),
    (
        "Kalau aturan parkir liar dan derek kendaraan oleh dinas perhubungan berarti tidak ada di KUHP ya?",
        "Benar, penertiban parkir liar diatur dalam peraturan daerah dan aturan lalu lintas, bukan dalam snapshot KUHP lokal ini.",
    ),
]

CONFIRM_REASONS = (
    "Konfirmasi tersebut merujuk langsung pada batasan unsur dan ketentuan pokok dalam {refs}.",
    "Penegasan ini mengikuti rumusan norma serta syarat pemberlakuan pada {refs}.",
    "Jawaban atas konfirmasi di atas disusun berdasarkan teks resmi {refs} pada snapshot aktif.",
    "Ketentuan pada {refs} menjadi batas acuan normatif, sementara penerapan konkretnya selalu lewat proses pembuktian hukum.",
    "Poin utama pada {refs} menegaskan ruang lingkup perbuatan dan batas ancaman sesuai teks undang-undang.",
    "Rujukan {refs} menjelaskan syarat normatif yang harus dipenuhi agar ketentuan tersebut dapat diterapkan.",
    "Penjelasan singkat di atas merangkum inti norma dari {refs} tanpa menambah asumsi di luar bukti.",
    "Seluruh unsur yang ditegaskan kembali di atas bersumber langsung dari {refs}.",
)


def compact_json(obj: dict[str, Any]) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def lowercase_first_safe(text: str) -> str:
    """Lowercase first letter unless it starts with an acronym/proper noun like KUHP, UU, Pasal, Rp, Ayat."""
    s = text.strip()
    if not s:
        return s
    first_word = re.match(r"[A-Za-zÀ-ÿ]+", s)
    if not first_word:
        return s
    w = first_word.group(0)
    if w.isupper() or w in {"Pasal", "Penjelasan", "Ayat", "Rp", "Indonesia", "Presiden", "Negara", "Mahkamah", "Pemerintah", "KUHP", "UU", "TNI", "Polri", "DPR", "MK"}:
        return s
    return s[0].lower() + s[1:]


def strip_boilerplate_reason(
    reason: str,
    status: str,
    refs: str,
    style: str,
    rng: random.Random,
) -> str:
    """Replace any stiff/repetitive V3 boilerplate reason with a natural, varied, grounded explanation."""
    cleaned = reason.strip()
    lower = cleaned.casefold()
    is_banned = (
        not cleaned
        or any(b in lower for b in BANNED_V3_BOILERPLATE)
        or "belum tersedia atau tidak relevan" in lower
        or "memerlukan sumber khusus yang tidak tersedia" in lower
        or "tidak membatasi" in lower
        or len(cleaned) < 20
    )
    if not is_banned:
        return cleaned

    if status == "out_of_scope":
        return rng.choice(OOS_LEGAL_REASONS)
    if status == "needs_facts":
        templates = (
            f"Penerapan {refs} bergantung pada kepastian unsur dan fakta kejadian konkret yang belum lengkap.",
            f"Unsur-unsur dalam {refs} perlu dicocokkan lebih dulu dengan fakta spesifik yang ditanyakan pada klarifikasi.",
            f"Sebelum mengaitkan kasus konkret dengan {refs}, fakta penentu di atas perlu dipastikan terlebih dahulu.",
            f"Kelengkapan fakta terkait pelaku, cara perbuatan, atau syarat dalam {refs} menentukan apakah pasal ini berlaku.",
        )
        return rng.choice(templates)
    if style == "formal_exact":
        templates = (
            f"Rumusan tersebut merujuk langsung pada norma yang tercantum dalam {refs} pada snapshot aktif.",
            f"Isi ketentuan di atas diambil sesuai cakupan dan redaksi pokok {refs}.",
            f"Norma dan batasan unsur dalam jawaban ini bersumber langsung dari {refs}.",
        )
        return rng.choice(templates)

    templates = (
        f"Rincian unsur dan batasan pemberlakuan dalam jawaban ini merujuk langsung pada {refs}.",
        f"Penjelasan tersebut mengikuti syarat dan ruang lingkup yang ditetapkan dalam {refs}.",
        f"Penerapan ketentuan pada {refs} tetap bergantung pada terpenuhinya unsur yang disebutkan di bukti sumber.",
        f"Cakupan perbuatan dan akibat hukum di atas bersesuaian dengan ketentuan pada {refs}.",
        f"Ketentuan pada {refs} menetapkan batasan unsur secara spesifik agar tidak disamaratakan dengan perbuatan lain.",
    )
    return rng.choice(templates)


def transform_v3_row_to_v5(
    target: dict[str, Any],
    evidences: list[Evidence],
    question: str,
    question_type: str,
    style: str,
    rng: random.Random,
) -> dict[str, Any]:
    """Transform a verified V3 row into natural V5 style with explicit opening article citation and 0% boilerplate."""
    status = target["status"]
    summary = str(target["summary"]).strip()
    reason = str(target["reason"]).strip()
    missing_facts = list(target.get("missing_facts", []))
    evidence_ids = list(target.get("evidence_ids", []))

    if status == "out_of_scope":
        if OUT_OF_SCOPE_FORBIDDEN_RE.search(summary) or "belum cukup untuk menjawab" in summary.casefold() or "belum mendukung" in summary.casefold():
            summary = rng.choice(OOS_LEGAL_SUMMARIES)
        reason = strip_boilerplate_reason(reason, "out_of_scope", "", style, rng)
        return {
            "status": "out_of_scope",
            "summary": summary,
            "reason": reason,
            "missing_facts": [],
            "evidence_ids": [],
        }

    gold_evs = [ev for ev in evidences if ev.id in set(evidence_ids)]
    refs = format_article_refs(gold_evs)
    gold_arts = {ev.article.upper() for ev in gold_evs if ev.article}

    # Clean PDF-extracted artifacts from V3 summaries (all linebreaks, double spaces, leading "(7) ", "Setiap Orang", "sumber mengatur").
    summary = re.sub(r"\s+", " ", summary).strip()
    summary = re.sub(r"^\(\d+\)\s+", "", summary)
    summary = re.sub(r"\b[Ss]etiap\s+Orang\b", "setiap orang", summary)
    summary = re.sub(r"\bsumber\s+mengatur\b", "ketentuan ini mengatur", summary, flags=re.IGNORECASE)
    reason = re.sub(r"\s+", " ", reason).strip()

    mentioned = set(extract_articles(summary))

    # Ensure ALL cited articles appear naturally right at the opening of summary.
    if not gold_arts.issubset(mentioned):
        opener = rng.choice(FORMAL_OPENERS if style == "formal_exact" else SEMI_FORMAL_OPENERS).format(refs=refs)
        summary = opener + lowercase_first_safe(summary)

    # For needs_facts, make the conversational caveat clear if missing.
    if status == "needs_facts" and not any(w in summary.casefold() for w in ("belum bisa dipastikan", "perlu", "bergantung", "fakta", "jelas")):
        summary = summary.rstrip(".") + ". Namun, penerapannya pada kasus konkret ini masih bergantung pada beberapa fakta tambahan yang perlu dipastikan."

    reason = strip_boilerplate_reason(reason, status, refs, style, rng)
    return {
        "status": status,
        "summary": summary,
        "reason": reason,
        "missing_facts": missing_facts,
        "evidence_ids": evidence_ids,
    }


def make_abstractive_router_query(question: str, gold_evs: list[Evidence]) -> str:
    """Create a clean concept-oriented retrieval query (NOT a verbatim copy with noise words)."""
    explicit = extract_articles(question)
    if explicit:
        tokens = [
            w for w in re.findall(r"[a-zA-Z0-9]+", question.casefold())
            if len(w) > 2 and w not in STOPWORDS_QUERY
        ]
        art_prefix = " ".join(f"Pasal {a}" for a in explicit[:2])
        extra = " ".join(dict.fromkeys(tokens[:6]))
        return f"{art_prefix} {extra}".strip()

    # Pull domain keywords from the question + gold chunk text (without leaking article numbers!).
    q_words = [
        w for w in re.findall(r"[a-zA-ZÀ-ÿ]+", question.casefold())
        if len(w) > 3 and w not in STOPWORDS_QUERY
    ]
    src_words: list[str] = []
    if gold_evs:
        body = re.sub(r"\bpasal\s+\d+[a-z]?\b", " ", gold_evs[0].text, flags=re.IGNORECASE)
        body = re.sub(r"\bayat\s*\(\d+\)", " ", body, flags=re.IGNORECASE)
        for w in re.findall(r"[a-zA-ZÀ-ÿ]+", body.casefold()):
            if len(w) > 4 and w not in STOPWORDS_QUERY and w not in {"setiap", "dipidana", "pidana", "paling", "banyak", "kategori", "sebagaimana", "dimaksud", "dengan", "karena", "adalah", "ketentuan"}:
                src_words.append(w)
    combined = list(dict.fromkeys(q_words[:5] + src_words[:6]))[:9]
    query = " ".join(combined).strip()
    return query if len(query) >= 6 else "ketentuan tindak pidana KUHP"


def build_legal_messages(
    engine: ChatEngine,
    history: list[tuple[str, dict[str, Any]]],
    question: str,
    evidences: list[Evidence],
    target: dict[str, Any],
) -> list[dict[str, str]]:
    pairs = [ChatHistoryPair(user_content=u, assistant_answer=a) for u, a in history]
    msgs = engine._build_messages(pairs, question, evidences)
    msgs.append({"role": "assistant", "content": compact_json(target)})
    return msgs


def build_router_messages(
    engine: ChatEngine,
    history: list[tuple[str, dict[str, Any]]],
    question: str,
    target: dict[str, str],
) -> list[dict[str, str]]:
    pairs = [ChatHistoryPair(user_content=u, assistant_answer=a) for u, a in history]
    msgs = engine._build_router_messages(pairs, question, question)
    msgs.append({"role": "assistant", "content": compact_json(target)})
    return msgs


def make_context_meta(evidences: list[Evidence], gold_ids: set[str]) -> list[dict[str, Any]]:
    return [
        {
            "evidence_id": ev.id,
            "article": ev.article,
            "record_type": ev.record_type,
            "role": "gold" if ev.id in gold_ids else "distractor",
            "source_text_sha256": sha256_text(ev.text),
        }
        for ev in evidences
    ]


def fit_evidences_under_budget(
    engine: ChatEngine,
    tokenizer: Any,
    history: list[tuple[str, dict[str, Any]]],
    question: str,
    gold_evs: list[Evidence],
    distractor_evs: list[Evidence],
    target: dict[str, Any],
    rng: random.Random,
) -> tuple[list[Evidence], list[dict[str, str]], int, int] | None:
    """Order gold + distractors naturally and drop whole distractors only if needed to fit <= 3,072 tokens."""
    working_dist = list(distractor_evs)
    while True:
        combined = list(gold_evs) + list(working_dist)
        if not combined:
            return None
        rng.shuffle(combined)
        msgs = build_legal_messages(engine, history, question, combined, target)
        total_tok, comp_tok = measure_completion_only_tokens({"id": "probe", "messages": msgs}, tokenizer)
        if total_tok <= V5_MAX_LENGTH:
            return combined, msgs, total_tok, comp_tok
        if working_dist:
            working_dist.pop()
        else:
            return None


def main() -> None:
    os.environ.setdefault("KUHP_EMBED_DEVICE", "cpu")
    rng = random.Random(20261220)
    corpus = load_snapshot()
    retriever = HybridRetriever(corpus)
    chunk_by_id = {ev.id: ev for ev in corpus.evidence}
    exclusions = load_benchmark_exclusions(corpus)
    engine = ChatEngine(corpus=corpus, retriever=None, generator=None)
    prompts = runtime_v5_prompts(corpus)

    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(ROOT / ".models" / "Qwen3-4B", local_files_only=True)

    # Load V3 rows for broad 290-article factual coverage, keeping strict split & benchmark isolation.
    v3_train = read_jsonl(V3_HANDOFF_FINAL / "train.jsonl")
    v3_valid = read_jsonl(V3_HANDOFF_FINAL / "valid.jsonl")

    article_split_map: dict[str, str] = {}
    for art in FORCE_TRAIN_ARTICLES:
        if art not in exclusions["articles"]:
            article_split_map[art] = "train"
    for art in FORCE_VALID_ARTICLES:
        if art not in exclusions["articles"]:
            article_split_map[art] = "validation"

    for split_name, rows in (("train", v3_train), ("validation", v3_valid)):
        for row in rows:
            for art in row.get("source_article_ids", []):
                a = str(art).upper()
                if a in exclusions["articles"] or a in article_split_map:
                    continue
                article_split_map[a] = split_name

    # Assign ALL remaining non-benchmark KUHP articles deterministically to train (~88%) or validation (~12%)
    # so real HybridRetriever lexical traps (e.g., bankruptcy/pailit, pencabutan izin/hak, berkendaraan)
    # are mined into near_miss_hard_negative with strict train/validation isolation and 0 benchmark overlap.
    unassigned_articles = sorted({
        ev.article.upper()
        for ev in corpus.evidence
        if ev.article and ev.article.upper() not in exclusions["articles"] and ev.article.upper() not in article_split_map
    })
    for idx, art in enumerate(unassigned_articles):
        article_split_map[art] = "validation" if (idx % 8 == 7) else "train"

    # Distractor pools strictly isolated by split and excluding all frozen benchmark articles.
    pool_by_split: dict[str, list[Evidence]] = {"train": [], "validation": []}
    for ev in corpus.evidence:
        art = ev.article.upper()
        if art in exclusions["articles"] or len(ev.text) > 950:
            continue
        sp = article_split_map.get(art)
        if sp in pool_by_split:
            pool_by_split[sp].append(ev)

    def pick_distractors(split: str, exclude_ids: set[str], exclude_articles: set[str], count: int) -> list[Evidence]:
        cands = [
            ev for ev in pool_by_split[split]
            if ev.id not in exclude_ids and ev.article.upper() not in exclude_articles
        ]
        rng.shuffle(cands)
        chosen: list[Evidence] = []
        used_arts: set[str] = set()
        for ev in cands:
            if ev.article.upper() in used_arts:
                continue
            chosen.append(ev)
            used_arts.add(ev.article.upper())
            if len(chosen) >= count:
                break
        return chosen

    lexical_trap_stats: Counter[str] = Counter()

    def mine_real_lexical_traps(
        split: str,
        question: str,
        count: int = 5,
        exclude_articles: set[str] | None = None,
    ) -> list[Evidence]:
        """Mine REAL production lexical-trap KUHP chunks via HybridRetriever while preserving strict split & benchmark isolation."""
        blocked_arts = {a.upper() for a in (exclude_articles or set())}
        raw_hits = retriever.search(question, limit=30)
        chosen: list[Evidence] = []
        used_ids: set[str] = set()
        used_arts: set[str] = set(blocked_arts)
        for ev in raw_hits:
            art = ev.article.upper()
            if not art or art in exclusions["articles"] or art in blocked_arts:
                continue
            if article_split_map.get(art) != split:
                continue
            if len(ev.text) > 950 or art in used_arts or ev.id in used_ids:
                continue
            chosen.append(ev)
            used_ids.add(ev.id)
            used_arts.add(art)
            lexical_trap_stats["real_retriever_chunks"] += 1
            if len(chosen) >= count:
                break
        if len(chosen) < count:
            extras = pick_distractors(split, used_ids, used_arts, count - len(chosen))
            chosen.extend(extras)
            lexical_trap_stats["fallback_pool_chunks"] += len(extras)
        return chosen

    records: list[dict[str, Any]] = []
    counters: Counter[str] = Counter()
    dropped_over_budget = 0

    def next_id(split: str, prefix: str) -> str:
        key = f"{split}:{prefix}"
        counters[key] += 1
        return f"sft-v5-{split}-{prefix}-{counters[key]:04d}"

    # ------------------------------------------------------------------
    # PART A: Stage 1 Router — Small Talk, Assistant Info, Natural OOS, Everyday Abstractions, Multi-Turn
    # ------------------------------------------------------------------
    for split, items in (("train", ROUTER_SMALL_TALK_TRAIN), ("validation", ROUTER_SMALL_TALK_VALID)):
        for q, summary in items:
            target = {"intent": "small_talk", "summary": summary, "retrieval_query": ""}
            msgs = build_router_messages(engine, [], q, target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            records.append({
                "id": next_id(split, "router"),
                "split": split,
                "task_type": "router",
                "question_type": "router_small_talk",
                "question": q,
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    for split, items in (("train", ROUTER_ASSISTANT_INFO_TRAIN), ("validation", ROUTER_ASSISTANT_INFO_VALID)):
        for q, summary in items:
            target = {"intent": "assistant_info", "summary": summary, "retrieval_query": ""}
            msgs = build_router_messages(engine, [], q, target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            records.append({
                "id": next_id(split, "router"),
                "split": split,
                "task_type": "router",
                "question_type": "router_assistant_info",
                "question": q,
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    all_router_oos_train = list(ROUTER_OOS_TRAIN) + list(EMPATHETIC_ROUTER_OOS_TRAIN)
    all_router_oos_valid = list(ROUTER_OOS_VALID) + list(EMPATHETIC_ROUTER_OOS_VALID)
    seen_router_oos_q: set[str] = set()
    for split, items in (("train", all_router_oos_train), ("validation", all_router_oos_valid)):
        for q, summary in items:
            nq = re.sub(r"\s+", " ", q).strip().casefold()
            if nq in seen_router_oos_q:
                continue
            seen_router_oos_q.add(nq)
            target = {"intent": "out_of_scope", "summary": summary, "retrieval_query": ""}
            msgs = build_router_messages(engine, [], q, target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            records.append({
                "id": next_id(split, "router"),
                "split": split,
                "task_type": "router",
                "question_type": "router_out_of_scope",
                "question": q,
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    # Everyday-story semantic abstractions (including civil-vs-criminal gray-area stories!)
    all_router_legal_train = list(ROUTER_LEGAL_SINGLE_TRAIN) + list(CIVIL_VS_CRIMINAL_ROUTER_TRAIN)
    all_router_legal_valid = list(ROUTER_LEGAL_SINGLE_VALID) + list(CIVIL_VS_CRIMINAL_ROUTER_VALID)
    seen_router_legal_q: set[str] = set()
    for split, items in (("train", all_router_legal_train), ("validation", all_router_legal_valid)):
        for q, rq in items:
            nq = re.sub(r"\s+", " ", q).strip().casefold()
            if nq in seen_router_legal_q:
                continue
            seen_router_legal_q.add(nq)
            target = {"intent": "legal", "summary": "", "retrieval_query": rq}
            msgs = build_router_messages(engine, [], q, target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            records.append({
                "id": next_id(split, "router"),
                "split": split,
                "task_type": "router",
                "question_type": "router_legal_abstraction",
                "question": q,
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    for split, items in (("train", ROUTER_LEGAL_MULTITURN_TRAIN), ("validation", ROUTER_LEGAL_MULTITURN_VALID)):
        for spec in items:
            target = {"intent": spec["intent"], "summary": spec["summary"], "retrieval_query": spec["retrieval_query"]}
            msgs = build_router_messages(engine, spec["history"], spec["question"], target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            records.append({
                "id": next_id(split, "router"),
                "split": split,
                "task_type": "router",
                "question_type": "router_multiturn",
                "question": spec["question"],
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    # ------------------------------------------------------------------
    # PART B: Curated Flagship Single-Turn Legal Specs
    # ------------------------------------------------------------------
    for spec in FLAGSHIP_LEGAL_SPECS:
        split = spec["split"]
        gold_evs = [chunk_by_id[eid] for eid in spec["gold_ids"]]
        gold_ids = set(spec["gold_ids"])
        gold_arts = {ev.article.upper() for ev in gold_evs}
        pref_dist = [chunk_by_id[eid] for eid in spec.get("preferred_distractors", []) if eid in chunk_by_id and eid not in gold_ids]
        extra_dist = pick_distractors(split, gold_ids | {e.id for e in pref_dist}, gold_arts | {e.article.upper() for e in pref_dist}, max(0, 4 - len(gold_evs) - len(pref_dist)))
        fitted = fit_evidences_under_budget(engine, tokenizer, [], spec["question"], gold_evs, pref_dist + extra_dist, spec["target"], rng)
        assert fitted is not None, f"Curated flagship over budget: {spec['question']}"
        evs, msgs, tot, comp = fitted
        records.append({
            "id": next_id(split, "legal-flagship"),
            "split": split,
            "task_type": "legal_answer",
            "style": spec.get("style", "semi_formal"),
            "question_type": spec["question_type"],
            "question": spec["question"],
            "source_article_ids": sorted(gold_arts),
            "context": make_context_meta(evs, gold_ids),
            "messages": msgs,
            "target_token_count": tot,
            "completion_token_count": comp,
        })

    # ------------------------------------------------------------------
    # PART C: Curated Multi-Turn Legal Specs (Confirmation, Contrast, Correction, Needs-Facts, OOS)
    # ------------------------------------------------------------------
    for spec in MULTI_TURN_LEGAL_SPECS:
        split = spec["split"]
        gold_evs = [chunk_by_id[eid] for eid in spec["gold_ids"]]
        gold_ids = set(spec["gold_ids"])
        gold_arts = {ev.article.upper() for ev in gold_evs}
        pref_dist = [chunk_by_id[eid] for eid in spec.get("preferred_distractors", []) if eid in chunk_by_id and eid not in gold_ids]
        extra_dist = pick_distractors(split, gold_ids | {e.id for e in pref_dist}, gold_arts | {e.article.upper() for e in pref_dist}, max(0, 4 - len(gold_evs) - len(pref_dist)))
        fitted = fit_evidences_under_budget(engine, tokenizer, spec["history"], spec["question"], gold_evs, pref_dist + extra_dist, spec["target"], rng)
        assert fitted is not None, f"Curated multi-turn over budget: {spec['question']}"
        evs, msgs, tot, comp = fitted
        records.append({
            "id": next_id(split, "legal-mt"),
            "split": split,
            "task_type": "legal_answer",
            "style": spec.get("style", "semi_formal"),
            "question_type": f"multi_turn_{spec['subtype']}",
            "question": spec["question"],
            "source_article_ids": sorted(gold_arts),
            "context": make_context_meta(evs, gold_ids),
            "messages": msgs,
            "target_token_count": tot,
            "completion_token_count": comp,
        })

    # ------------------------------------------------------------------
    # PART C2: Civil/Accidental vs Criminal Disambiguation Specs (Single-Turn & Multi-Turn)
    # ------------------------------------------------------------------
    for spec in CIVIL_VS_CRIMINAL_LEGAL_SPECS:
        split = spec["split"]
        gold_evs = [chunk_by_id[eid] for eid in spec["gold_ids"]]
        gold_ids = set(spec["gold_ids"])
        gold_arts = {ev.article.upper() for ev in gold_evs}
        pref_dist = [chunk_by_id[eid] for eid in spec.get("preferred_distractors", []) if eid in chunk_by_id and eid not in gold_ids]
        extra_dist = pick_distractors(split, gold_ids | {e.id for e in pref_dist}, gold_arts | {e.article.upper() for e in pref_dist}, max(0, 4 - len(gold_evs) - len(pref_dist)))
        fitted = fit_evidences_under_budget(engine, tokenizer, spec.get("history", []), spec["question"], gold_evs, pref_dist + extra_dist, spec["target"], rng)
        assert fitted is not None, f"Civil-vs-criminal spec over budget: {spec['question']}"
        evs, msgs, tot, comp = fitted
        records.append({
            "id": next_id(split, "legal-civil"),
            "split": split,
            "task_type": "legal_answer",
            "style": spec.get("style", "semi_formal"),
            "question_type": spec["question_type"],
            "question": spec["question"],
            "source_article_ids": sorted(gold_arts),
            "context": make_context_meta(evs, gold_ids),
            "messages": msgs,
            "target_token_count": tot,
            "completion_token_count": comp,
        })

    # ------------------------------------------------------------------
    # PART D: Near-Miss Hard Negatives & REAL HybridRetriever Lexical-Trap OOS Top-5
    # ------------------------------------------------------------------
    for spec in NEAR_MISS_SPECS:
        split = spec["split"]
        dist_evs = [chunk_by_id[eid] for eid in spec["distractor_ids"] if eid in chunk_by_id and chunk_by_id[eid].article.upper() not in exclusions["articles"]]
        target = {
            "status": "out_of_scope",
            "summary": spec["summary"],
            "reason": spec["reason"],
            "missing_facts": [],
            "evidence_ids": [],
        }
        fitted = fit_evidences_under_budget(engine, tokenizer, [], spec["question"], [], dist_evs, target, rng)
        assert fitted is not None, f"Near-miss over budget: {spec['question']}"
        evs, msgs, tot, comp = fitted
        records.append({
            "id": next_id(split, "legal-nearmiss"),
            "split": split,
            "task_type": "legal_answer",
            "style": "semi_formal",
            "question_type": "near_miss_hard_negative",
            "question": spec["question"],
            "source_article_ids": [],
            "context": make_context_meta(evs, set()),
            "messages": msgs,
            "target_token_count": tot,
            "completion_token_count": comp,
        })

    seen_trap_q: set[str] = {re.sub(r"\s+", " ", r["question"]).strip().casefold() for r in records if r["task_type"] == "legal_answer"}
    for split, items in (("train", LEXICAL_TRAP_OOS_TRAIN), ("validation", LEXICAL_TRAP_OOS_VALID)):
        for q, summary, reason in items:
            nq = re.sub(r"\s+", " ", q).strip().casefold()
            if nq in seen_trap_q:
                continue
            seen_trap_q.add(nq)
            dist_evs = mine_real_lexical_traps(split, q, count=5)
            target = {
                "status": "out_of_scope",
                "summary": summary,
                "reason": reason,
                "missing_facts": [],
                "evidence_ids": [],
            }
            fitted = fit_evidences_under_budget(engine, tokenizer, [], q, [], dist_evs, target, rng)
            if fitted is None:
                dropped_over_budget += 1
                continue
            evs, msgs, tot, comp = fitted
            records.append({
                "id": next_id(split, "legal-nearmiss"),
                "split": split,
                "task_type": "legal_answer",
                "style": "semi_formal",
                "question_type": "near_miss_hard_negative",
                "question": q,
                "source_article_ids": [],
                "context": make_context_meta(evs, set()),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    # Also add missing-core-article KUHP near-miss rows (real KUHP questions with core articles excluded!)
    for split, items in (("train", MISSING_CORE_KUHP_NEAR_MISS_TRAIN), ("validation", MISSING_CORE_KUHP_NEAR_MISS_VALID)):
        for q, excluded_arts, summary, reason in items:
            nq = re.sub(r"\s+", " ", q).strip().casefold()
            if nq in seen_trap_q:
                continue
            seen_trap_q.add(nq)
            dist_evs = mine_real_lexical_traps(split, q, count=5, exclude_articles=excluded_arts)
            target = {
                "status": "out_of_scope",
                "summary": summary,
                "reason": reason,
                "missing_facts": [],
                "evidence_ids": [],
            }
            fitted = fit_evidences_under_budget(engine, tokenizer, [], q, [], dist_evs, target, rng)
            if fitted is None:
                dropped_over_budget += 1
                continue
            evs, msgs, tot, comp = fitted
            records.append({
                "id": next_id(split, "legal-nearmiss-core"),
                "split": split,
                "task_type": "legal_answer",
                "style": "semi_formal",
                "question_type": "near_miss_missing_core_kuhp",
                "question": q,
                "source_article_ids": [],
                "context": make_context_meta(evs, set()),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    # Also add top-5 Stage 2 OOS rows from ALL ROUTER_OOS questions mined with REAL HybridRetriever lexical traps
    for split, items in (("train", all_router_oos_train), ("validation", all_router_oos_valid)):
        for q, summary in items:
            nq = re.sub(r"\s+", " ", q).strip().casefold()
            if nq in seen_trap_q:
                continue
            seen_trap_q.add(nq)
            dist_evs = mine_real_lexical_traps(split, q, count=5)
            target = {
                "status": "out_of_scope",
                "summary": summary,
                "reason": rng.choice(OOS_LEGAL_REASONS),
                "missing_facts": [],
                "evidence_ids": [],
            }
            fitted = fit_evidences_under_budget(engine, tokenizer, [], q, [], dist_evs, target, rng)
            if fitted is None:
                dropped_over_budget += 1
                continue
            evs, msgs, tot, comp = fitted
            records.append({
                "id": next_id(split, "legal-oos"),
                "split": split,
                "task_type": "legal_answer",
                "style": "semi_formal",
                "question_type": "insufficient_evidence_top5",
                "question": q,
                "source_article_ids": [],
                "context": make_context_meta(evs, set()),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    # ------------------------------------------------------------------
    # PART E: Transform ALL ~1,650 Verified Broad-KUHP V3 Rows into V5
    #   - ~8% formal_exact (only for explicit quote/exact_article_lookup requests)
    #   - ~92% semi_formal (always citing all gold articles at opening, 0% boilerplate!)
    # ------------------------------------------------------------------
    broad_pool_for_mt: dict[str, list[dict[str, Any]]] = {"train": [], "validation": []}
    seen_broad_q: set[str] = {r["question"].strip().casefold() for r in records}

    for orig_split, v3_rows in (("train", v3_train), ("validation", v3_valid)):
        for idx, row in enumerate(v3_rows):
            orig_target = json.loads(row["messages"][-1]["content"])
            gold_ids = list(orig_target.get("evidence_ids", []))
            if any(eid not in chunk_by_id for eid in gold_ids):
                continue
            gold_evs = [chunk_by_id[eid] for eid in gold_ids]
            gold_arts = {ev.article.upper() for ev in gold_evs if ev.article}
            if gold_arts & exclusions["articles"]:
                continue

            # Determine split strictly by article isolation map
            assigned_splits = {article_split_map.get(a, orig_split) for a in gold_arts}
            if len(assigned_splits) > 1:
                continue
            split = next(iter(assigned_splits)) if assigned_splits else orig_split

            # Verify question does not overlap frozen benchmarks
            question = str(row.get("question", "")).strip()
            if not question:
                continue
            norm_q = re.sub(r"\s+", " ", question).strip().casefold()
            if norm_q in exclusions["questions"] or norm_q in seen_broad_q:
                continue

            qtype = str(row.get("question_type", "plain_language"))
            # Keep ~8% as formal_exact (specifically on exact_article_lookup), rest semi_formal.
            style = "formal_exact" if (qtype == "exact_article_lookup" and idx % 3 == 0) else "semi_formal"

            # Rebase existing context chunks that exist in data/rag/v2 and are safe for this split
            ctx_evs: list[Evidence] = []
            seen_eids: set[str] = set(gold_ids)
            for citem in row.get("context", []):
                cid = citem.get("evidence_id")
                if not cid or cid in seen_eids or cid not in chunk_by_id:
                    continue
                cev = chunk_by_id[cid]
                if cev.article.upper() in exclusions["articles"]:
                    continue
                if article_split_map.get(cev.article.upper()) not in {None, split}:
                    continue
                ctx_evs.append(cev)
                seen_eids.add(cid)

            if len(gold_evs) + len(ctx_evs) < 3:
                ctx_evs.extend(
                    pick_distractors(
                        split,
                        seen_eids,
                        gold_arts | {e.article.upper() for e in ctx_evs},
                        3 - (len(gold_evs) + len(ctx_evs)),
                    )
                )

            v5_target = transform_v3_row_to_v5(
                orig_target,
                gold_evs + ctx_evs,
                question,
                qtype,
                style,
                rng,
            )
            try:
                validate_model_output(v5_target, gold_evs if gold_evs else ctx_evs)
                validate_chat_model_output(v5_target, gold_evs if gold_evs else ctx_evs, question)
            except ValueError:
                continue
            fitted = fit_evidences_under_budget(engine, tokenizer, [], question, gold_evs, ctx_evs[:3], v5_target, rng)
            if fitted is None:
                dropped_over_budget += 1
                continue

            evs, msgs, tot, comp = fitted
            seen_broad_q.add(norm_q)
            rec = {
                "id": next_id(split, "legal-broad"),
                "split": split,
                "task_type": "legal_answer",
                "style": style,
                "question_type": qtype,
                "question": question,
                "source_article_ids": sorted(gold_arts),
                "context": make_context_meta(evs, set(gold_ids)),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            }
            records.append(rec)

            if v5_target["status"] == "supported" and gold_evs:
                broad_pool_for_mt[split].append({
                    "question": question,
                    "target": v5_target,
                    "gold_evs": gold_evs,
                    "gold_arts": sorted(gold_arts),
                    "refs": format_article_refs(gold_evs),
                })

    # ------------------------------------------------------------------
    # PART F: Broad Multi-Turn Legal Conversations (~900 rows: Confirmation, Topic Shift, OOS Follow-up)
    # ------------------------------------------------------------------
    confirm_prompts = (
        "Berarti ketentuan pada {refs} itu berlaku selama unsur-unsurnya terpenuhi ya?",
        "Jadi intinya aturan di {refs} ini menetapkan syarat dan batasan seperti tadi ya?",
        "Kalau begitu, rujukan utamanya memang {refs} ya? Bisa tegaskan ulang intinya secara singkat?",
        "Berarti poin penting dari {refs} itu sesuai yang baru saja dijelaskan ya?",
    )
    confirm_openers = (
        "Betul, menurut {refs}, ",
        "Ya, tepat — berdasarkan {refs}, ",
        "Benar, merujuk pada {refs}, ",
        "Tepat sekali, sesuai {refs}, ",
    )

    for split, mt_limit_confirm, mt_limit_shift, mt_limit_oos in (
        ("train", 340, 340, 120),
        ("validation", 45, 45, 18),
    ):
        pool = list(broad_pool_for_mt[split])
        rng.shuffle(pool)

        # 1) Broad confirmation follow-ups
        created = 0
        for item in pool:
            if created >= mt_limit_confirm:
                break
            refs = item["refs"]
            q_confirm = rng.choice(confirm_prompts).format(refs=refs)
            hist_ans = {
                "status": "supported",
                "summary": item["target"]["summary"],
                "reason": item["target"]["reason"],
                "missing_facts": [],
                "sources": [{"article": a} for a in item["gold_arts"]],
            }
            # Rewrite confirmation summary so it directly affirms and clarifies rather than copying Turn 1 verbatim!
            base_body = re.sub(
                r"^(?:Menurut|Berdasarkan|Merujuk pada|Dalam|Sesuai)\s+[^,]+,\s*",
                "",
                item["target"]["summary"],
            )
            conf_summary = (
                rng.choice(confirm_openers).format(refs=refs)
                + lowercase_first_safe(base_body).rstrip(".")
                + ". Penerapannya pada perkara konkret tetap bergantung pada pembuktian seluruh unsur di proses hukum."
            )
            conf_target = {
                "status": "supported",
                "summary": conf_summary,
                "reason": rng.choice(CONFIRM_REASONS).format(refs=refs),
                "missing_facts": [],
                "evidence_ids": list(item["target"]["evidence_ids"]),
            }
            dist = pick_distractors(split, set(item["target"]["evidence_ids"]), set(item["gold_arts"]), 2)
            fitted = fit_evidences_under_budget(
                engine, tokenizer, [(item["question"], hist_ans)], q_confirm, item["gold_evs"], dist, conf_target, rng
            )
            if fitted is None:
                dropped_over_budget += 1
                continue
            evs, msgs, tot, comp = fitted
            records.append({
                "id": next_id(split, "legal-mt-confirm"),
                "split": split,
                "task_type": "legal_answer",
                "style": "semi_formal",
                "question_type": "multi_turn_confirmation",
                "question": q_confirm,
                "source_article_ids": item["gold_arts"],
                "context": make_context_meta(evs, set(item["target"]["evidence_ids"])),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })
            created += 1

        # 2) Broad topic-shift follow-ups (Article A -> Article B, never repeating Turn 1!)
        rng.shuffle(pool)
        created = 0
        for i in range(len(pool) - 1):
            if created >= mt_limit_shift:
                break
            prev_item = pool[i]
            curr_item = pool[i + 1]
            if set(prev_item["gold_arts"]) & set(curr_item["gold_arts"]):
                continue
            hist_ans = {
                "status": "supported",
                "summary": prev_item["target"]["summary"],
                "reason": prev_item["target"]["reason"],
                "missing_facts": [],
                "sources": [{"article": a} for a in prev_item["gold_arts"]],
            }
            q_shift = "Kalau topik lain, " + lowercase_first_safe(curr_item["question"])
            dist = pick_distractors(split, set(curr_item["target"]["evidence_ids"]), set(curr_item["gold_arts"]), 2)
            fitted = fit_evidences_under_budget(
                engine, tokenizer, [(prev_item["question"], hist_ans)], q_shift, curr_item["gold_evs"], dist, curr_item["target"], rng
            )
            if fitted is None:
                dropped_over_budget += 1
                continue
            evs, msgs, tot, comp = fitted
            records.append({
                "id": next_id(split, "legal-mt-shift"),
                "split": split,
                "task_type": "legal_answer",
                "style": "semi_formal",
                "question_type": "multi_turn_topic_shift",
                "question": q_shift,
                "source_article_ids": curr_item["gold_arts"],
                "context": make_context_meta(evs, set(curr_item["target"]["evidence_ids"])),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })
            created += 1

        # 3) Broad multi-turn natural OOS follow-ups (strictly disjoint train vs validation questions!)
        oos_pairs = OOS_FOLLOWUP_PAIRS_TRAIN if split == "train" else OOS_FOLLOWUP_PAIRS_VALID
        rng.shuffle(pool)
        created = 0
        for i, item in enumerate(pool):
            if created >= mt_limit_oos:
                break
            oos_q, oos_sum = oos_pairs[i % len(oos_pairs)]
            hist_ans = {
                "status": "supported",
                "summary": item["target"]["summary"],
                "reason": item["target"]["reason"],
                "missing_facts": [],
                "sources": [{"article": a} for a in item["gold_arts"]],
            }
            oos_target = {
                "status": "out_of_scope",
                "summary": oos_sum,
                "reason": rng.choice(OOS_LEGAL_REASONS),
                "missing_facts": [],
                "evidence_ids": [],
            }
            dist = pick_distractors(split, set(), set(), 4)
            fitted = fit_evidences_under_budget(
                engine, tokenizer, [(item["question"], hist_ans)], oos_q, [], dist, oos_target, rng
            )
            if fitted is None:
                dropped_over_budget += 1
                continue
            evs, msgs, tot, comp = fitted
            records.append({
                "id": next_id(split, "legal-mt-oos"),
                "split": split,
                "task_type": "legal_answer",
                "style": "semi_formal",
                "question_type": "multi_turn_oos_confirmation",
                "question": oos_q,
                "source_article_ids": [],
                "context": make_context_meta(evs, set()),
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })
            created += 1

        # 4) Broad abstractive Stage 1 Router rows (single-turn + multi-turn)
        router_cap_single = 280 if split == "train" else 42
        router_cap_mt = 140 if split == "train" else 22
        rng.shuffle(pool)
        for item in pool[:router_cap_single]:
            rq = make_abstractive_router_query(item["question"], item["gold_evs"])
            target = {"intent": "legal", "summary": "", "retrieval_query": rq}
            msgs = build_router_messages(engine, [], item["question"], target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            if tot > V5_MAX_LENGTH:
                dropped_over_budget += 1
                continue
            records.append({
                "id": next_id(split, "router-broad"),
                "split": split,
                "task_type": "router",
                "question_type": "router_broad_abstractive",
                "question": item["question"],
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

        for i in range(min(router_cap_mt, len(pool) - 1)):
            prev_item = pool[i]
            curr_item = pool[i + 1]
            hist_ans = {
                "status": "supported",
                "summary": prev_item["target"]["summary"],
                "reason": prev_item["target"]["reason"],
                "missing_facts": [],
                "sources": [{"article": a} for a in prev_item["gold_arts"]],
            }
            if i % 3 == 0:
                oos_q, oos_sum = oos_pairs[i % len(oos_pairs)]
                target = {"intent": "out_of_scope", "summary": oos_sum, "retrieval_query": ""}
                q_mt = oos_q
            else:
                q_mt = "Kalau bahas hal lain, " + lowercase_first_safe(curr_item["question"])
                rq = make_abstractive_router_query(curr_item["question"], curr_item["gold_evs"])
                target = {"intent": "legal", "summary": "", "retrieval_query": rq}
            msgs = build_router_messages(engine, [(prev_item["question"], hist_ans)], q_mt, target)
            tot, comp = measure_completion_only_tokens({"id": "p", "messages": msgs}, tokenizer)
            if tot > V5_MAX_LENGTH:
                dropped_over_budget += 1
                continue
            records.append({
                "id": next_id(split, "router-mt-broad"),
                "split": split,
                "task_type": "router",
                "question_type": "router_multiturn_broad",
                "question": q_mt,
                "messages": msgs,
                "target_token_count": tot,
                "completion_token_count": comp,
            })

    # Validate ENTIRE V5 candidate dataset against chat-v10 production guards + zero-boilerplate + benchmark isolation
    validation = validate_v5_records(records, corpus, prompts_by_task=prompts)

    train_rows = [r for r in records if r["split"] == "train"]
    valid_rows = [r for r in records if r["split"] == "validation"]
    rng.shuffle(train_rows)
    rng.shuffle(valid_rows)

    V5_CANDIDATE_DIR.mkdir(parents=True, exist_ok=True)
    router_prompt_path = V5_CANDIDATE_DIR / "system_prompt_router.txt"
    legal_prompt_path = V5_CANDIDATE_DIR / "system_prompt_legal_answer.txt"
    write_bytes_if_changed(router_prompt_path, prompts["router"].encode("utf-8"))
    write_bytes_if_changed(legal_prompt_path, prompts["legal_answer"].encode("utf-8"))

    train_path = V5_CANDIDATE_DIR / "train.jsonl"
    valid_path = V5_CANDIDATE_DIR / "validation.jsonl"
    write_bytes_if_changed(train_path, b"".join(serialize_jsonl_row(r) for r in train_rows))
    write_bytes_if_changed(valid_path, b"".join(serialize_jsonl_row(r) for r in valid_rows))

    def _stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
        toks = sorted(r["target_token_count"] for r in rows)
        return {
            "total": len(rows),
            "by_task": dict(Counter(r["task_type"] for r in rows)),
            "by_question_type": dict(Counter(r["question_type"] for r in rows)),
            "by_style": dict(Counter(r.get("style", "router") for r in rows)),
            "multi_turn_rows": sum(1 for r in rows if len(r["messages"]) > 3),
            "token_min": toks[0],
            "token_median": toks[len(toks) // 2],
            "token_max": toks[-1],
        }

    validation_report = {
        "status": "CANDIDATE_VALIDATED_PENDING_OWNER_SAMPLE_REVIEW",
        "dataset_id": "kuhp-sft-v5-conversational",
        "version": "5",
        "prompt_version": PROMPT_VERSION,
        "loss_mask_mode": V5_LOSS_MASK_MODE,
        "max_length": V5_MAX_LENGTH,
        "dropped_over_budget_during_build": dropped_over_budget,
        "excluded_over_budget": 0,
        "lexical_trap_mining": dict(lexical_trap_stats),
        "train_stats": _stats(train_rows),
        "validation_stats": _stats(valid_rows),
        "validation": validation,
    }
    val_path = V5_CANDIDATE_DIR / "validation.json"
    write_bytes_if_changed(val_path, (json.dumps(validation_report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    rag_chunks_rel = "data/rag/v2/chunks.jsonl"
    manifest = {
        "dataset_id": "kuhp-sft-v5-conversational",
        "version": "5",
        "status": "candidate_pending_owner_sample_review",
        "training_ready": False,
        "prompt_version": PROMPT_VERSION,
        "loss_mask_mode": V5_LOSS_MASK_MODE,
        "recommended_lora": {
            "option": "B",
            "r": 16,
            "alpha": 32,
            "dropout": 0.05,
            "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        },
        "rag_chunks_path": rag_chunks_rel,
        "rag_chunks_sha256": sha256_file(ROOT / rag_chunks_rel),
        "system_prompts": {
            "router": {
                "path": "data/sft/candidate/v5/system_prompt_router.txt",
                "sha256": sha256_file(router_prompt_path),
            },
            "legal_answer": {
                "path": "data/sft/candidate/v5/system_prompt_legal_answer.txt",
                "sha256": sha256_file(legal_prompt_path),
            },
        },
        "files": {
            p.name: {"sha256": sha256_file(p), "size_bytes": p.stat().st_size}
            for p in (train_path, valid_path, val_path, router_prompt_path, legal_prompt_path)
        },
    }
    write_bytes_if_changed(
        V5_CANDIDATE_DIR / "manifest.json",
        (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )

    print(json.dumps(validation_report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
