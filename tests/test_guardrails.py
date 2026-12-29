import json
import unittest
from types import SimpleNamespace

import numpy as np

from kuhp_assistant.engine import Assistant, validate_model_output
from kuhp_assistant.hybrid_retrieval import HybridRetriever
from kuhp_assistant.snapshot_engine import SnapshotAssistant


def generator_payload(**overrides):
    payload = {
        "status": "supported",
        "summary": "Pasal 476 mengatur pencurian.",
        "reason": "Teks pasal menyebut pengambilan Barang milik orang lain.",
        "missing_facts": [],
        "evidence_ids": ["UU-1-2023:476"],
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False)


def fake_evidence():
    return SimpleNamespace(
        id="UU-1-2023:458",
        law_id="UU-1-2023",
        article="458",
        text="Teks sumber.",
        pdf_pages=(),
        official_url="",
        legal_status="in_force_as_of_snapshot",
        related_effects=(),
        record_type="statute_article",
        locator={},
        prompt_block=lambda: "ID bukti: UU-1-2023:458\nPasal 458\nTeks sumber.",
    )


class FakeRetriever:
    def __init__(self, evidence):
        self.evidence = evidence
        self.seen_questions = []

    def search(self, question):
        self.seen_questions.append(question)
        return self.evidence


class GuardrailTests(unittest.TestCase):
    def test_explicit_article_is_retrieved(self):
        answer = Assistant().ask("Apa isi Pasal 476?")
        self.assertEqual(answer.status, "source_only")
        self.assertEqual([item.article for item in answer.sources], ["476"])

    def test_unknown_explicit_article_is_not_replaced(self):
        answer = Assistant().ask("Apa isi Pasal 999?")
        self.assertEqual(answer.status, "out_of_scope")
        self.assertEqual(answer.sources, [])

    def test_specialized_article_is_found_when_asked(self):
        answer = Assistant().ask("Apa ketentuan pencurian ringan?")
        self.assertIn("478", [item.article for item in answer.sources])

    def test_out_of_scope_scenario_abstains(self):
        answer = Assistant().ask("Kalau saya membuang sampah di sungai, kena apa?")
        self.assertEqual(answer.status, "out_of_scope")

    def test_older_event_abstains(self):
        answer = Assistant().ask("Pencurian terjadi pada tahun 2024; aturan apa yang berlaku?")
        self.assertEqual(answer.status, "unsupported_time")

    def test_valid_model_answer_uses_registry_source(self):
        answer = Assistant(generator=lambda *_: generator_payload()).ask("Apa isi Pasal 476?")
        self.assertEqual(answer.status, "supported")
        self.assertEqual([item.id for item in answer.sources], ["UU-1-2023:476"])

    def test_invented_citation_is_rejected(self):
        answer = Assistant(generator=lambda *_: generator_payload(evidence_ids=["UU-1-2023:999"])).ask("Apa isi Pasal 476?")
        self.assertEqual(answer.status, "validation_failed")
        self.assertEqual([item.article for item in answer.sources], ["476"])

    def test_invented_sentence_is_rejected(self):
        answer = Assistant(generator=lambda *_: generator_payload(summary="Pasti dipenjara 99 tahun.")).ask("Apa isi Pasal 476?")
        self.assertEqual(answer.status, "validation_failed")

    def test_needs_facts_requires_question(self):
        answer = Assistant(generator=lambda *_: generator_payload(status="needs_facts")).ask("Apa isi Pasal 476?")
        self.assertEqual(answer.status, "validation_failed")

    def test_concrete_scenario_can_request_missing_facts(self):
        answer = Assistant(
            generator=lambda *_: generator_payload(
                status="needs_facts",
                summary="Aturan terkait dapat dibahas, tetapi penerapannya belum jelas.",
                reason="Belum diketahui apakah barang diambil tanpa izin.",
                missing_facts=["Apakah pemilik memberi izin untuk mengambil ponsel itu?"],
            )
        ).ask("Teman saya mengambil ponsel; apakah dia pasti bersalah?")
        self.assertEqual(answer.status, "needs_facts")


class ExpandedSnapshotScopeTests(unittest.TestCase):
    def test_retriever_searches_topic_outside_previous_whitelist(self):
        retriever = HybridRetriever.__new__(HybridRetriever)
        retriever.top_k = 2
        retriever.evidence = (
            SimpleNamespace(id="a", article="458"),
            SimpleNamespace(id="b", article="459"),
            SimpleNamespace(id="c", article="476"),
        )

        class FakeBM25:
            @staticmethod
            def get_scores(_tokens):
                return np.asarray([3.0, 2.0, 1.0], dtype=np.float32)

        class FakeEncoder:
            @staticmethod
            def encode(*_args, **_kwargs):
                return np.asarray([[1.0, 0.0]], dtype=np.float32)

        retriever.bm25 = FakeBM25()
        retriever.model = FakeEncoder()
        retriever.vectors = np.asarray(
            [[0.9, 0.1], [0.8, 0.2], [0.1, 0.9]], dtype=np.float32
        )
        found = retriever.search("Apa aturan KUHP tentang pembunuhan?")
        self.assertEqual([item.article for item in found], ["458", "459"])

    def test_law_reference_years_do_not_trigger_older_event_guard(self):
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([fake_evidence()])
        assistant.generator = None

        answer = assistant.ask("Apa perbedaan UU Nomor 1 Tahun 2023 dan UU Nomor 1 Tahun 2026 tentang KUHP?")

        self.assertEqual(answer.status, "source_only")
        self.assertEqual(len(assistant.retriever.seen_questions), 1)

    def test_older_event_date_is_rejected_before_retrieval(self):
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([fake_evidence()])
        assistant.generator = None

        answer = assistant.ask("Pencurian terjadi pada tahun 2024; aturan apa yang berlaku?")

        self.assertEqual(answer.status, "unsupported_time")
        self.assertEqual(assistant.retriever.seen_questions, [])

    def test_general_snapshot_topic_reaches_retrieval_and_can_answer(self):
        evidence = fake_evidence()
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([evidence])
        assistant.generator = lambda *_: generator_payload(summary="Pasal 458 mengatur pembunuhan.", evidence_ids=["UU-1-2023:458"])

        answer = assistant.ask("Apa ketentuan KUHP tentang pembunuhan?")

        self.assertEqual(answer.status, "supported")
        self.assertEqual(assistant.retriever.seen_questions, ["Apa ketentuan KUHP tentang pembunuhan?"])
        self.assertEqual([item.id for item in answer.sources], ["UU-1-2023:458"])

    def test_general_legal_question_about_perpetrator_is_not_misread_as_personal_scenario(self):
        evidence = fake_evidence()
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([evidence])
        assistant.generator = lambda *_: generator_payload(
            summary="Ketentuan merumuskan konteks serangan dan pengetahuan pelaku.",
            evidence_ids=["UU-1-2023:458"],
        )

        answer = assistant.ask(
            "Dalam tindak pidana terhadap kemanusiaan, bagaimana konteks serangan dan pengetahuan pelaku dirumuskan?"
        )

        self.assertEqual(answer.status, "supported")

    def test_personal_scenario_preserves_model_needs_facts_decision(self):
        evidence = fake_evidence()
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([evidence])
        assistant.generator = lambda *_: generator_payload(
            status="needs_facts",
            summary="Seseorang melakukan perbuatan tertentu.",
            reason="Fakta penerapan yang menentukan belum dijelaskan.",
            missing_facts=["Apa perbuatan konkret yang dilakukan dan dalam keadaan apa?"],
            evidence_ids=["UU-1-2023:458"],
        )

        answer = assistant.ask("Jika seseorang melakukan perbuatan itu, apakah ia pasti bersalah?")

        self.assertEqual(answer.status, "needs_facts")

    def test_case_using_ia_preserves_model_needs_facts_decision(self):
        evidence = fake_evidence()
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([evidence])
        assistant.generator = lambda *_: generator_payload(
            status="needs_facts",
            summary="Keterlibatan seseorang perlu dilihat dari peran dan fakta yang tersedia.",
            reason="Arahan yang disebutkan belum menjelaskan keseluruhan perannya.",
            missing_facts=["Apa bentuk arahan dan hubungan orang tersebut dengan perbuatan utama?"],
            evidence_ids=["UU-1-2023:458"],
        )

        answer = assistant.ask(
            "Pemilik manfaat diduga mengirim arahan kepada pegawai. Apakah ia otomatis termasuk pelaku?"
        )

        self.assertEqual(answer.status, "needs_facts")

    def test_model_out_of_scope_response_returns_no_irrelevant_sources(self):
        evidence = fake_evidence()
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([evidence])
        assistant.generator = lambda *_: generator_payload(
            status="out_of_scope", summary="Tidak didukung.", evidence_ids=[]
        )

        answer = assistant.ask("Bagaimana prosedur mengajukan banding?")

        self.assertEqual(answer.status, "out_of_scope")
        self.assertEqual(answer.sources, [])

    def test_scenario_can_abstain_as_out_of_scope(self):
        evidence = fake_evidence()
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([evidence])
        assistant.generator = lambda *_: generator_payload(
            status="out_of_scope", summary="Tidak didukung.", evidence_ids=[]
        )

        answer = assistant.ask("Kalau saya membuang sampah di sungai, kena apa?")

        self.assertEqual(answer.status, "out_of_scope")
        self.assertEqual(answer.sources, [])

    def test_out_of_scope_status_cannot_cite_retrieved_chunks(self):
        payload = json.loads(
            generator_payload(status="out_of_scope", evidence_ids=["UU-1-2023:476"])
        )
        with self.assertRaises(ValueError):
            validate_model_output(payload, [fake_evidence()])


    def test_source_supported_cross_reference_is_not_rejected(self):
        evidence = SimpleNamespace(
            id="UU-1-2023:16",
            article="16",
            prompt_block=lambda: (
                "ID bukti: UU-1-2023:16\nPasal 16\n"
                "Persiapan tidak dipidana sebagaimana dimaksud dalam Pasal 15 ayat (1)."
            ),
        )
        payload = json.loads(generator_payload(
            summary="Pasal 16 merujuk pada Pasal 15 ayat (1).",
            evidence_ids=["UU-1-2023:16"],
        ))
        self.assertEqual(validate_model_output(payload, [evidence]), payload)

    def test_unverified_cross_reference_is_rejected(self):
        payload = json.loads(generator_payload(
            summary="Pasal 999 mengatur hal ini.",
            evidence_ids=["UU-1-2023:458"],
        ))
        with self.assertRaisesRegex(ValueError, "Invented article number"):
            validate_model_output(payload, [fake_evidence()])

    def test_statute_year_is_not_mistaken_for_punishment_duration(self):
        payload = json.loads(generator_payload(
            summary="Ketentuan dalam snapshot ini berlaku.",
            reason="Berdasarkan UU Nomor 1 Tahun 2023 tentang KUHP.",
            evidence_ids=["UU-1-2023:458"],
        ))
        self.assertEqual(validate_model_output(payload, [fake_evidence()]), payload)


    def test_exact_source_duration_is_allowed_but_unsupported_duration_is_rejected(self):
        evidence = SimpleNamespace(
            id="UU-1-2023:458",
            article="458",
            text="Pidana penjara paling lama 10 (sepuluh) tahun.",
            prompt_block=lambda: (
                "ID bukti: UU-1-2023:458\nPasal 458\n"
                "Pidana penjara paling lama 10 (sepuluh) tahun."
            ),
        )
        supported = json.loads(generator_payload(
            summary="Pidana penjara paling lama 10 (sepuluh) tahun.",
            evidence_ids=["UU-1-2023:458"],
        ))
        unsupported = json.loads(generator_payload(
            summary="Ancaman pidana penjara paling lama 99 tahun.",
            evidence_ids=["UU-1-2023:458"],
        ))
        self.assertEqual(validate_model_output(supported, [evidence]), supported)
        with self.assertRaisesRegex(ValueError, "duration not present in evidence"):
            validate_model_output(unsupported, [evidence])

    def test_numeric_duration_matches_source_with_parenthesized_indonesian_spelling(self):
        evidence = SimpleNamespace(
            id="UU-1-2023:512",
            article="512",
            text="Pidana penjara paling lama 10 (sepuluh) tahun.",
            prompt_block=lambda: (
                "ID bukti: UU-1-2023:512\nPasal 512\n"
                "Pidana penjara paling lama 10 (sepuluh) tahun."
            ),
        )
        payload = json.loads(generator_payload(
            summary="Ancaman pidananya penjara paling lama 10 tahun.",
            evidence_ids=["UU-1-2023:512"],
        ))
        self.assertEqual(validate_model_output(payload, [evidence]), payload)

    def test_numeric_duration_with_different_value_or_unit_is_rejected(self):
        evidence = SimpleNamespace(
            id="UU-1-2023:512",
            article="512",
            text="Pidana penjara paling lama 10 (sepuluh) tahun.",
            prompt_block=lambda: (
                "ID bukti: UU-1-2023:512\nPasal 512\n"
                "Pidana penjara paling lama 10 (sepuluh) tahun."
            ),
        )
        for statement in (
            "Ancaman pidananya penjara paling lama 9 tahun.",
            "Ancaman pidananya penjara paling lama 10 bulan.",
        ):
            with self.subTest(statement=statement):
                payload = json.loads(generator_payload(
                    summary=statement,
                    evidence_ids=["UU-1-2023:512"],
                ))
                with self.assertRaisesRegex(ValueError, "duration not present in evidence"):
                    validate_model_output(payload, [evidence])


    def test_source_supported_money_is_allowed_but_unsupported_amount_is_rejected(self):
        evidence = SimpleNamespace(
            id="UU-1-2023:458",
            article="458",
            text="Denda paling banyak Rp 5.000,00.",
            prompt_block=lambda: "ID bukti: UU-1-2023:458\nPasal 458\nDenda paling banyak Rp 5.000,00.",
        )
        supported = json.loads(generator_payload(
            summary="Denda paling banyak Rp 5.000,00.",
            evidence_ids=["UU-1-2023:458"],
        ))
        unsupported = json.loads(generator_payload(
            summary="Denda paling banyak Rp 99.000,00.",
            evidence_ids=["UU-1-2023:458"],
        ))
        self.assertEqual(validate_model_output(supported, [evidence]), supported)
        with self.assertRaisesRegex(ValueError, "monetary amount not present in evidence"):
            validate_model_output(unsupported, [evidence])

    def test_validation_diagnostics_are_saved_but_not_exposed_to_ui(self):
        raw = generator_payload(
            summary="Pasal 999 mengatur hal ini.",
            evidence_ids=["UU-1-2023:458"],
        )
        assistant = SnapshotAssistant.__new__(SnapshotAssistant)
        assistant.date = "2026-12-15"
        assistant.retriever = FakeRetriever([fake_evidence()])
        assistant.generator = lambda *_: raw

        answer = assistant.ask("Apa isi Pasal 458?")

        self.assertEqual(answer.status, "validation_failed")
        self.assertIn("Invented article number", answer.validation_error)
        self.assertEqual(answer.raw_model_output, raw)
        self.assertNotIn("validation_error", answer.as_dict())
        self.assertNotIn("raw_model_output", answer.as_dict())

    def test_hybrid_rrf_ignores_zero_bm25_scores(self):
        import numpy as np
        from kuhp_assistant.hybrid_retrieval import HybridRetriever

        retriever = HybridRetriever.__new__(HybridRetriever)
        retriever.top_k = 2
        ev_match = SimpleNamespace(id="UU-1-2023:476", article="476", text="pencurian barang milik orang lain")
        ev_zero_a = SimpleNamespace(id="UU-1-2023:606", article="606", text="ketentuan lain tidak berkaitan")
        ev_zero_b = SimpleNamespace(id="UU-1-2023:607", article="607", text="aturan lain sama sekali")
        retriever.evidence = (ev_zero_a, ev_zero_b, ev_match)

        class FakeBM25:
            def get_scores(self, _tokens):
                return [0.0, 0.0, 4.8]

        class FakeEncoder:
            def encode(self, _texts, **_kwargs):
                return np.asarray([[1.0, 0.0]], dtype=np.float32)

        retriever.bm25 = FakeBM25()
        retriever.model = FakeEncoder()
        # Semantic ranks zero-BM25 docs slightly above ev_match; only ev_match has positive BM25.
        retriever.vectors = np.asarray([[0.77, 0.0], [0.76, 0.0], [0.75, 0.0]], dtype=np.float32)

        hits = retriever.search("pencurian handphone", limit=2)
        self.assertEqual(hits[0].article, "476")

    def test_hybrid_multi_article_explicit_lookup_interleaves_all_mentioned_articles(self):
        from kuhp_assistant.hybrid_retrieval import HybridRetriever

        retriever = HybridRetriever.__new__(HybridRetriever)
        retriever.top_k = 4
        ev_476_a = SimpleNamespace(id="476-a", article="476", locator={}, text="pencurian biasa")
        ev_476_b = SimpleNamespace(id="476-b", article="476", locator={}, text="penjelasan pencurian")
        ev_477_a = SimpleNamespace(id="477-a", article="477", locator={}, text="pencurian pemberatan 1")
        ev_477_b = SimpleNamespace(id="477-b", article="477", locator={}, text="pencurian pemberatan 2")
        retriever.evidence = (ev_476_a, ev_476_b, ev_477_a, ev_477_b)

        hits = retriever.search("Apa perbedaan Pasal 476 dan Pasal 477 KUHP?", limit=4)
        self.assertEqual([h.id for h in hits], ["476-a", "477-a", "476-b", "477-b"])


if __name__ == "__main__":
    unittest.main()
