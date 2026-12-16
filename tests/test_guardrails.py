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
        article="458",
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

    def test_individual_scenario_cannot_get_unqualified_answer(self):
        answer = Assistant(generator=lambda *_: generator_payload()).ask("Teman saya mengambil ponsel; apakah dia pasti bersalah?")
        self.assertEqual(answer.status, "validation_failed")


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


if __name__ == "__main__":
    unittest.main()
