"""Answer flow of chat-v11: refusal recheck, one repair attempt, and penalties copied from the source."""

import json
import unittest

from kuhp_assistant.chat_engine import REFUSAL_RECHECK_RELEVANCE, ChatEngine, validate_chat_model_output
from kuhp_assistant.claim_checks import unsupported_claims
from kuhp_assistant.hybrid_retrieval import SearchResult
from kuhp_assistant.legal_basis import build_legal_basis, extract_sanctions, load_fine_categories
from kuhp_assistant.rag_snapshot import load_snapshot
from tests.test_chat_engine import FakeGenerator, make_corpus, make_evidence, whitespace_token_counter


THEFT = make_evidence(
    "476",
    text=(
        "UU No. 1 Tahun 2023 tentang KUHP, Pasal 476\nSetiap Orang yang mengambil suatu Barang milik orang lain, "
        "dengan maksud untuk dimiliki secara melawan hukum, dipidana karena pencurian, dengan pidana penjara paling "
        "lama 5 (lima) tahun atau pidana denda paling banyak kategori V."
    ),
)
EMBEZZLEMENT = make_evidence(
    "486",
    text=(
        "UU No. 1 Tahun 2023 tentang KUHP, Pasal 486\nSetiap Orang yang secara melawan hukum memiliki suatu Barang "
        "milik orang lain, yang ada dalam kekuasaannya bukan karena Tindak Pidana, dipidana karena penggelapan, "
        "dengan pidana penjara paling lama 4 (empat) tahun atau pidana denda paling banyak kategori IV."
    ),
)
FINE_TABLE = make_evidence(
    "79",
    text=(
        "UU No. 1 Tahun 2023 tentang KUHP, Pasal 79\n(1) Pidana denda paling banyak ditetapkan berdasarkan:\n"
        "a. kategori I, Rp1.000.000,00 (satu juta rupiah);\nd. kategori IV, Rp200.000.000,00 (dua ratus juta rupiah);\n"
        "e. kategori V, Rp500.000.000,00 (lima ratus juta rupiah);"
    ),
)


class RankedRetriever:
    """Search double that reports how well the best source fits the question."""

    reranker = object()

    def __init__(self, evidence, relevance):
        self.evidence = tuple(evidence)
        self.relevance = relevance
        self.calls = []

    def search_many(self, queries, *, question, limit=None):
        self.calls.append((list(queries), question))
        return SearchResult(self.evidence, self.relevance)


def supported(summary, evidence, **extra):
    return json.dumps(
        {
            "status": "supported",
            "summary": summary,
            "reason": "Barang sudah ada pada pelaku sebelum dijual.",
            "missing_facts": [],
            "evidence_ids": [evidence.id],
            **extra,
        }
    )


def make_engine(retriever, answers, route):
    replies = iter(answers)
    generator = FakeGenerator(lambda *_: next(replies), route_fn=lambda *_: route)
    engine = ChatEngine(
        corpus=make_corpus((THEFT, EMBEZZLEMENT, FINE_TABLE)),
        retriever=retriever,
        generator=generator,
        token_counter=whitespace_token_counter,
    )
    return engine, generator


REFUSED = {"intent": "out_of_scope", "summary": "Urusan pinjam-meminjam berada di luar cakupan.", "retrieval_query": ""}
LEGAL = {"intent": "legal", "summary": "", "retrieval_query": "penggelapan barang pinjaman"}
STORY = "Teman saya meminjam motor saya lalu menjualnya"
GOOD = "Menurut Pasal 486 KUHP, perbuatan itu dapat termasuk penggelapan dengan penjara paling lama 4 tahun."


class RefusalRecheckTests(unittest.TestCase):
    def test_refusal_is_overruled_when_a_source_fits_the_question(self):
        retriever = RankedRetriever([EMBEZZLEMENT, THEFT], REFUSAL_RECHECK_RELEVANCE + 0.1)
        engine, generator = make_engine(retriever, [supported(GOOD, EMBEZZLEMENT)], REFUSED)

        answer = engine.answer_turn(STORY)

        self.assertEqual(answer["status"], "supported")
        self.assertEqual([item["article"] for item in answer["sources"]], ["486"])
        self.assertEqual(retriever.calls, [([STORY], STORY)])
        self.assertEqual(len(generator.calls), 2)

    def test_refusal_stands_when_no_source_fits(self):
        retriever = RankedRetriever([THEFT], REFUSAL_RECHECK_RELEVANCE - 0.1)
        engine, generator = make_engine(retriever, [], REFUSED)

        answer = engine.answer_turn("Bagaimana cara membuat nasi goreng?")

        self.assertEqual(answer["status"], "out_of_scope")
        self.assertEqual(answer["summary"], REFUSED["summary"])
        self.assertEqual(answer["sources"], [])
        self.assertEqual(len(generator.calls), 1)

    def test_router_refusal_is_kept_when_the_second_look_gives_no_valid_answer(self):
        retriever = RankedRetriever([EMBEZZLEMENT], 0.99)
        engine, generator = make_engine(retriever, ["bukan JSON", "tetap bukan JSON"], REFUSED)

        answer = engine.answer_turn(STORY)

        self.assertEqual(answer["status"], "out_of_scope")
        self.assertEqual(answer["summary"], REFUSED["summary"])
        self.assertEqual(len(generator.calls), 3)


    def test_unreadable_route_is_searched_before_giving_up(self):
        for relevance, status, model_calls in ((0.9, "supported", 2), (0.1, "validation_failed", 1)):
            with self.subTest(relevance=relevance):
                retriever = RankedRetriever([EMBEZZLEMENT], relevance)
                engine, generator = make_engine(retriever, [supported(GOOD, EMBEZZLEMENT)], {"intent": "tidak jelas"})

                answer = engine.answer_turn(STORY)

                self.assertEqual(answer["status"], status)
                self.assertEqual(retriever.calls, [([STORY], STORY)])
                self.assertEqual(len(generator.calls), model_calls)


class RepairTests(unittest.TestCase):
    def test_rejected_answer_gets_one_more_attempt_with_the_reason(self):
        wrong = GOOD.replace("4 tahun", "5 tahun")
        retriever = RankedRetriever([EMBEZZLEMENT, THEFT], 0.9)
        engine, generator = make_engine(
            retriever, [supported(wrong, EMBEZZLEMENT), supported(GOOD, EMBEZZLEMENT)], LEGAL
        )
        trace = {}

        answer = engine.answer_turn(STORY, trace=trace)

        self.assertEqual(answer["status"], "supported")
        self.assertIn("4 tahun", answer["summary"])
        first, second = generator.calls[1][0], generator.calls[2][0]
        self.assertEqual(second[:-1], first[:-1])
        self.assertTrue(second[-1]["content"].startswith(first[-1]["content"]))
        self.assertIn("angka pidana", second[-1]["content"])
        self.assertNotIn("5 tahun", second[-1]["content"][len(first[-1]["content"]) :])
        self.assertIn("5 tahun", trace["drafts"][0]["rejected"])
        self.assertIsNone(trace["drafts"][1]["rejected"])

    def test_second_rejection_withholds_the_answer(self):
        wrong = supported(GOOD.replace("4 tahun", "9 tahun"), EMBEZZLEMENT)
        engine, generator = make_engine(RankedRetriever([EMBEZZLEMENT], 0.9), [wrong, wrong], LEGAL)

        answer = engine.answer_turn(STORY)

        self.assertEqual(answer["status"], "validation_failed")
        self.assertEqual(answer["legal_basis"], [])
        self.assertNotIn("9 tahun", answer["summary"])
        self.assertEqual(len(generator.calls), 3)


class ClaimTests(unittest.TestCase):
    def check(self, summary, question=STORY):
        return validate_chat_model_output(json.loads(supported(summary, EMBEZZLEMENT)), [EMBEZZLEMENT, THEFT], question)

    def test_penalty_of_an_uncited_candidate_is_rejected(self):
        self.check("Menurut Pasal 486 KUHP, penjara paling lama 4 tahun atau denda kategori IV.")
        for wrong in ("penjara paling lama 5 tahun", "denda paling banyak kategori V", "pidana mati"):
            with self.subTest(wrong), self.assertRaises(ValueError):
                self.check(f"Menurut Pasal 486 KUHP, ancamannya {wrong}.")

    def test_numbers_from_the_story_are_facts_but_never_penalties(self):
        question = "Adik saya umur 16 tahun menjual HP pinjaman seharga 300 ribu, apa hukumannya?"
        self.check("Menurut Pasal 486 KUHP, HP seharga Rp300.000 itu dijual oleh anak berumur 16 tahun.", question)
        for wrong in ("penjara paling lama 16 tahun", "denda Rp300.000"):
            with self.subTest(wrong), self.assertRaises(ValueError):
                self.check(f"Menurut Pasal 486 KUHP, ancamannya {wrong}.", question)

    def test_correcting_the_number_in_a_question_is_allowed(self):
        cited, question = EMBEZZLEMENT.text, "Berarti maksimal 5 tahun ya?"
        self.assertEqual(unsupported_claims("Bukan 5 tahun, melainkan penjara paling lama 4 tahun.", cited, question), [])
        self.assertEqual(unsupported_claims("Betul, penjara paling lama 5 tahun.", cited, question), ["5 tahun"])


class LegalBasisTests(unittest.TestCase):
    def test_answer_carries_the_penalty_wording_and_the_fine_in_rupiah(self):
        engine, _ = make_engine(RankedRetriever([EMBEZZLEMENT], 0.9), [supported(GOOD, EMBEZZLEMENT)], LEGAL)

        basis = engine.answer_turn(STORY)["legal_basis"]

        self.assertEqual(len(basis), 1)
        self.assertEqual(basis[0]["article"], "486")
        self.assertIn("paling lama 4 tahun", basis[0]["sanctions"][0]["text"])
        self.assertEqual(basis[0]["fines"][0]["maximum"], "Rp200.000.000,00")
        self.assertEqual(basis[0]["fines"][0]["source_label"], "Pasal 79 ayat (1) huruf d")

    def test_question_about_the_fine_puts_the_rupiah_table_in_the_prompt(self):
        retriever = RankedRetriever([EMBEZZLEMENT], 0.9)
        for question, expected in (("Dendanya berapa rupiah kalau motor pinjaman dijual?", True), (STORY, False)):
            with self.subTest(question):
                engine, generator = make_engine(retriever, [supported(GOOD, EMBEZZLEMENT)], LEGAL)
                engine.answer_turn(question)
                self.assertEqual("Rp200.000.000,00" in generator.calls[1][0][-1]["content"], expected)

    def test_penalties_of_the_real_corpus(self):
        evidence = load_snapshot().evidence
        fines = load_fine_categories(evidence)
        self.assertEqual({key: value.maximum for key, value in fines.items()}["V"], "Rp500.000.000,00")
        self.assertEqual(len(fines), 8)

        def basis(article):
            return build_legal_basis([item for item in evidence if item.article == article], fines)

        murder = [item for block in basis("458") for item in block["sanctions"]]
        self.assertEqual([item["paragraph"] for item in murder], [1, 2, 3])
        self.assertIn("paling lama 15 tahun", murder[0]["text"])
        self.assertIn("seumur hidup", murder[2]["text"])
        witness = [item for block in basis("285") for item in block["sanctions"]]
        self.assertEqual([item["condition"] for item in witness], ["bagi perkara pidana", "bagi perkara lain"])

        offences = [
            item for item in evidence
            if item.record_type == "statute_article" and item.article.isdigit() and int(item.article) >= 188
        ]
        with_penalty = [item for item in offences if extract_sanctions(item.text)]
        self.assertGreater(len(with_penalty), 400)


class CrossReferenceAndStatuteQuotesTests(unittest.TestCase):
    def test_cross_references_inside_selected_evidence_are_allowed_but_unselected_rejected(self):
        pasal_470 = make_evidence(
            "470",
            text=(
                "UU No. 1 Tahun 2023 tentang KUHP, Pasal 470\n"
                "Tindak Pidana sebagaimana dimaksud dalam Pasal 466 sampai dengan Pasal 469, "
                "pidananya dapat ditambah 1/3 (satu per tiga), jika Tindak Pidana tersebut dilakukan "
                "terhadap Pejabat."
            ),
        )
        unselected_476 = make_evidence("476")
        valid_payload = {
            "status": "supported",
            "summary": (
                "Menurut Pasal 470 KUHP, tindak pidana pada Pasal 466 sampai Pasal 469 "
                "pidananya dapat ditambah 1/3 jika dilakukan terhadap Pejabat."
            ),
            "reason": "",
            "missing_facts": [],
            "evidence_ids": [pasal_470.id],
        }
        validated = validate_chat_model_output(valid_payload, [pasal_470, unselected_476], "kalau bunyi pasal 470?")
        self.assertEqual(validated["evidence_ids"], [pasal_470.id])

        bad_payload = {
            **valid_payload,
            "summary": "Menurut Pasal 470 dan Pasal 476 KUHP, pidananya dapat ditambah 1/3.",
        }
        with self.assertRaisesRegex(ValueError, "selected evidence_ids"):
            validate_chat_model_output(bad_payload, [pasal_470, unselected_476], "kalau bunyi pasal 470?")

    def test_statute_quotes_appear_for_wording_requests_and_stay_empty_for_story_questions(self):
        pasal_476 = make_evidence("476")
        companion_477 = make_evidence("477")
        engine, _ = make_engine(
            RankedRetriever([pasal_476, companion_477], 0.9),
            [
                json.dumps(
                    {
                        "status": "supported",
                        "summary": "Berdasarkan Pasal 476 KUHP, pencurian diatur dengan ancaman pidana.",
                        "reason": "",
                        "missing_facts": [],
                        "evidence_ids": [pasal_476.id, companion_477.id],
                    }
                )
            ],
            LEGAL,
        )
        wording_answer = engine.answer_turn("bunyi pasal 476 tuh kaya gimana?")
        self.assertEqual(len(wording_answer["statute_quotes"]), 1)
        self.assertEqual(wording_answer["statute_quotes"][0]["article"], "476")
        self.assertEqual(wording_answer["statute_quotes"][0]["text"], pasal_476.text)

        engine2, _ = make_engine(
            RankedRetriever([EMBEZZLEMENT], 0.9),
            [supported(GOOD, EMBEZZLEMENT)],
            LEGAL,
        )
        story_answer = engine2.answer_turn(STORY)
        self.assertEqual(story_answer["statute_quotes"], [])


if __name__ == "__main__":
    unittest.main()
