"""V6 SFT data rules and Colab notebook, without loading a model or the search stack's weights."""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "scripts", ROOT / "src"):
    sys.path.insert(0, str(folder))

from build_sft_v6_candidate import (  # noqa: E402
    GENERATED_ROUTER_ID_RE,
    MISSING_PART_RE,
    cited_chunks,
    named_articles,
    question_as_query,
    read_xlsx_rows,
    team_target,
)
from sft_v6_common import mask_articles, sentences  # noqa: E402


class TeamAnswerTests(unittest.TestCase):
    def target(self, answer, articles=("476",), keep_rupiah=False, names=None):
        row = {"no": 1, "question": "q", "answer": answer, "articles": list(articles)}
        return team_target(row, keep_rupiah, names)

    def test_verdict_and_penalty_go_to_the_summary_with_the_article_named(self):
        target = self.target(
            "Dapat termasuk pencurian. Penjara paling lama 5 tahun atau denda paling banyak Rp500 juta."
        )
        self.assertEqual(target["status"], "supported")
        self.assertEqual(
            target["summary"],
            "Menurut Pasal 476 KUHP, dapat termasuk pencurian. "
            "Penjara paling lama 5 tahun atau denda paling banyak kategori V.",
        )
        self.assertEqual(target["reason"], "")
        self.assertEqual(target["missing_facts"], [])

    def test_rupiah_stays_when_the_question_asks_about_the_fine(self):
        target = self.target("Denda paling banyak Rp10 juta.", articles=("478",), keep_rupiah=True)
        self.assertIn("Rp10 juta", target["summary"])
        target = self.target("Dapat termasuk pencurian ringan. Denda paling banyak Rp10 juta.", articles=("478",))
        self.assertIn("Denda paling banyak kategori II.", target["summary"])

    def test_short_reply_keeps_its_word_and_names_the_article(self):
        target = self.target("Ya, dapat termasuk pencurian. Kunci yang tertinggal bukan izin.")
        self.assertEqual(target["summary"], "Ya, berdasarkan Pasal 476 KUHP, dapat termasuk pencurian.")
        self.assertEqual(target["reason"], "Kunci yang tertinggal bukan izin.")

    def test_questions_become_missing_facts_with_their_follow_up(self):
        target = self.target(
            "Dapat termasuk pencurian. Apakah totalnya lebih dari Rp500 ribu? Kalau tidak, bisa pencurian ringan.",
            articles=("476", "478"),
        )
        self.assertEqual(target["status"], "needs_facts")
        self.assertEqual(target["summary"], "Menurut Pasal 476 dan Pasal 478 KUHP, dapat termasuk pencurian.")
        self.assertEqual(
            target["missing_facts"], ["Apakah totalnya lebih dari Rp500 ribu? Kalau tidak, bisa pencurian ringan."]
        )

    def test_bare_hedge_gives_no_target(self):
        self.assertIsNone(self.target("Tergantung pasalnya. Apakah sepeda itu dipinjam?", articles=("476", "486")))
        self.assertIsNone(self.target("Belum bisa dipastikan. Apakah barangnya dititipkan?", articles=("476", "486")))
        self.assertIsNone(self.target("Tergantung apakah ia tahu. Jika tahu, dapat termasuk pencurian."))

    def test_offence_sentence_stays_in_the_summary_after_a_hedge(self):
        target = self.target(
            "Tidak otomatis bebas. Perbuatannya dapat termasuk pencurian ringan. Denda paling banyak Rp10 juta.",
            articles=("478",), names=["476", "478"],
        )
        self.assertEqual(
            target["summary"],
            "Tidak otomatis bebas. Berdasarkan Pasal 476 dan Pasal 478 KUHP, perbuatannya dapat termasuk pencurian "
            "ringan. Denda paling banyak kategori II.",
        )
        self.assertEqual(target["reason"], "")

    def test_the_article_holding_the_limit_is_named_with_the_offence(self):
        target = self.target(
            "Tidak, karena batas pencurian ringan Rp500 ribu. Jatuhnya ke pencurian biasa. Penjara paling lama 5 tahun.",
            names=["476", "478"],
        )
        self.assertTrue(target["summary"].startswith("Tidak, berdasarkan Pasal 476 dan Pasal 478 KUHP, karena batas"))
        self.assertIn("Jatuhnya ke pencurian biasa.", target["summary"])

    def test_article_already_named_in_the_summary_is_not_repeated(self):
        target = self.target("Pasal 476 tidak menyebut pengembalian barang sebagai alasan bebas.")
        self.assertEqual(target["summary"], "Pasal 476 tidak menyebut pengembalian barang sebagai alasan bebas.")

    def test_no_words_are_added_except_the_citation(self):
        answer = "Belum. Pencurian mensyaratkan ada barang yang diambil. Penjara paling lama 5 tahun."
        target = self.target(answer)
        words = " ".join([target["summary"], target["reason"], *target["missing_facts"]])
        self.assertEqual(
            sorted(words.replace("berdasarkan Pasal 476 KUHP, ", "").replace("Berdasarkan Pasal 476 KUHP, ", "").lower().split()),
            sorted(answer.lower().split()),
        )


class CleanupRuleTests(unittest.TestCase):
    def test_masking_makes_templates_match_across_articles(self):
        self.assertEqual(
            mask_articles("Menurut Pasal 476 ayat (1) dan ayat (2) KUHP, cukup."),
            mask_articles("Menurut  pasal 12 KUHP, cukup."),
        )

    def test_sentences_split_on_end_marks_only(self):
        self.assertEqual(sentences('Ya. Denda Rp1.000 juta? "Bisa".'), ["Ya.", "Denda Rp1.000 juta?", '"Bisa".'])

    def test_generated_router_rows_are_found_by_id(self):
        self.assertTrue(GENERATED_ROUTER_ID_RE.search("sft-v5-train-router-broad-0001"))
        self.assertTrue(GENERATED_ROUTER_ID_RE.search("sft-v5-valid-router-mt-broad-0003"))
        self.assertFalse(GENERATED_ROUTER_ID_RE.search("sft-v5-train-router-0004"))

    def test_question_as_query_drops_the_opener_and_quote_wording(self):
        self.assertEqual(
            question_as_query("Kalau bahas hal lain, apa hubungan banjir dengan  penanggulangannya?"),
            "Apa hubungan banjir dengan penanggulangannya?",
        )
        self.assertEqual(
            question_as_query("Mohon tuliskan kutipan Pasal 95 ayat (4) pada snapshot, bukan kesimpulan kasus."),
            "kutipan Pasal 95 ayat (4)",
        )
        self.assertEqual(
            question_as_query("Kalau bahas hal lain, tolong kutip teks Pasal 12 sesuai sumber, tanpa parafrase."),
            "kutipan Pasal 12",
        )

    def test_missing_part_wording_is_found(self):
        self.assertTrue(MISSING_PART_RE.search("Konteks tidak memuat ayat (1), jadi rinciannya belum jelas."))
        self.assertTrue(MISSING_PART_RE.search("Huruf c belum tersedia di sini."))
        self.assertFalse(MISSING_PART_RE.search("Pasal ini memuat dua unsur."))


class CitedChunkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from collections import defaultdict

        from kuhp_assistant.rag_snapshot import load_snapshot

        cls.by_article = defaultdict(list)
        for item in load_snapshot().evidence:
            cls.by_article[str(item.article).upper()].append(item)

    def cited(self, question, answer, articles, keep_rupiah=False):
        row = {"question": question, "answer": answer, "articles": articles}
        return [item.id for item in cited_chunks(row, answer, keep_rupiah, self.by_article)]

    def test_closed_yard_answer_cites_the_petty_theft_rule(self):
        ids = self.cited("Celana diambil dari halaman rumah berpagar.",
                         "Dapat termasuk pencurian biasa, karena diambil dari pekarangan tertutup.", ["476"])
        self.assertIn("rag-v2:article:478:body:part-1", ids)

    def test_petty_theft_answer_cites_the_theft_article_it_refers_to(self):
        ids = self.cited("Susu 230 ribu diambil.", "Dapat termasuk pencurian ringan.", ["478"])
        self.assertIn("rag-v2:article:476:body:part-1", ids)

    def test_fine_table_needs_a_fine_category_in_the_sources(self):
        ids = self.cited("Membunuh karena dendam, dendanya?", "Penjara paling lama 15 tahun.", ["458"], keep_rupiah=True)
        self.assertNotIn("rag-v2:article:79:ayat-1:part-1", ids)

    def test_letter_explanation_needs_its_term(self):
        night = self.cited("Rumah dibobol jam 2 pagi.", "Dapat termasuk pencurian dengan pemberatan.", ["477"])
        self.assertFalse(any("huruf-c" in eid for eid in night))
        tools = self.cited("Mesin jahit penjahit dicuri.", "Barang sumber mata pencaharian.", ["477"])
        self.assertTrue(any("huruf-c" in eid for eid in tools))

    def test_definition_is_found_from_the_question(self):
        ids = self.cited("Mata saya buta permanen setelah dipukul.",
                         "Dapat termasuk penganiayaan yang mengakibatkan luka berat.", ["466"])
        self.assertIn("rag-v2:article:155:body:part-1", ids)

    def test_named_articles_skip_the_fine_table_and_explanations(self):
        from kuhp_assistant.rag_snapshot import load_snapshot

        chunks = {item.id: item for item in load_snapshot().evidence}
        cited = [chunks[eid] for eid in (
            "rag-v2:article:478:body:part-1", "rag-v2:article:476:body:part-1",
            "rag-v2:explanation:UU-1-2023:penjelasan:pasal-476:part-1",
        )]
        self.assertEqual(named_articles(cited), ["476", "478"])


class TeamTableTests(unittest.TestCase):
    def test_xlsx_rows_are_read_without_extra_packages(self):
        sheet = (
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Pertanyaan</t></is></c></row>'
            '<row r="2"><c r="A2"><v>1</v></c><c r="D2" t="s"><v>1</v></c></row>'
            "</sheetData></worksheet>"
        )
        strings = (
            '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            "<si><t>No</t></si><si><t>476 atau 486</t></si></sst>"
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.xlsx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("xl/worksheets/sheet1.xml", sheet)
                archive.writestr("xl/sharedStrings.xml", strings)
            self.assertEqual(read_xlsx_rows(path), [["No", "Pertanyaan", "", ""], ["1", "", "", "476 atau 486"]])


class FinalFileTests(unittest.TestCase):
    def test_every_final_row_has_the_same_columns_and_the_trainer_loader_reads_them(self):
        from prepare_sft_v6_colab import FINAL_COLUMNS, check_trainer_can_load, final_row

        messages = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                    {"role": "assistant", "content": "a"}]
        common = {"split": "train", "question_type": "q", "question": "q", "messages": messages,
                  "review_status": "ai_pre_review_pass", "reviewer_type": "ai", "reviewed_by": "x",
                  "training_ready": True}
        v5_router = {"id": "sft-v5-train-router-0001", "task_type": "router", **common}
        context = [{"evidence_id": "e", "article": "476", "record_type": "statute_article", "role": "gold",
                    "source_text_sha256": "h"}]
        team_legal = {"id": "sft-v6-train-team-legal-001", "task_type": "legal_answer", "style": "semi_formal",
                      "source_article_ids": ["476"], "context": context, "source": "team_table_lay_qa_v1",
                      "source_row": 1, **common}
        rows = [final_row(v5_router, 10, 2)] * 1500 + [final_row(team_legal, 12, 3)] * 5
        self.assertTrue(all(tuple(row) == FINAL_COLUMNS for row in rows))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "train.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            self.assertEqual(check_trainer_can_load({"train": path}), {"train": len(rows)})

    def test_an_unknown_column_stops_the_prepare_step(self):
        from prepare_sft_v6_colab import final_row

        with self.assertRaises(AssertionError):
            final_row({"id": "x", "new_field": 1}, 1, 1)


class NotebookTests(unittest.TestCase):
    def test_v6_notebook_uses_v6_settings_and_keeps_both_gates(self):
        from package_colab_v6 import build_notebook

        notebook = json.loads(build_notebook("a" * 64, {"train": 10, "valid": 2}, 3))
        code = "\n".join("".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code")
        for expected in (
            "'--max-length', '3584'",
            "'--save-steps', '50', '--eval-steps', '100'",
            "'--early-stopping-patience', '3', '--keep-eval-adapters', '3'",
            "OWNER_ACCEPTS_AI_REVIEW = False",
            "RUN_TRAINING = False",
            "kuhp_colab_v6_bundle.zip",
            "runtime.unassign()",
            "ALLOW_T4 = False",
            "adapter_model.safetensors",
            "handoff_zip.with_suffix('.zip.tmp')",
        ):
            self.assertIn(expected, code)
        self.assertNotIn("final/v5", code)


if __name__ == "__main__":
    unittest.main()
