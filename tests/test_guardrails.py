import json
import unittest

from kuhp_assistant.engine import Assistant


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


if __name__ == "__main__":
    unittest.main()
