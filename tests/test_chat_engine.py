import json
import tempfile
import time
import unittest
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from kuhp_assistant.chat_engine import (
    INTENT_PROMPT_MARKER,
    PROMPT_VERSION,
    ChatEngine,
    ChatHistoryPair,
    ContextBudgetExceededError,
    serialize_source,
    validate_chat_model_output,
)
from kuhp_assistant.rag_snapshot import Evidence, LegalEffect, SnapshotCorpus, load_snapshot
from kuhp_assistant.web.app import create_app
from kuhp_assistant.web.config import WebConfig


BASE_URL = "http://127.0.0.1:8000"
MUTATION_HEADERS = {
    "Origin": BASE_URL,
    "Content-Type": "application/json",
}


def make_evidence(
    article: str = "492",
    chunk_id: str | None = None,
    text: str = "Barang siapa dengan sengaja dan tanpa hak...",
    legal_status: str = "in_force_as_of_snapshot",
    urls: tuple[str, ...] = ("https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023",),
    effects: tuple[LegalEffect, ...] = (),
) -> Evidence:
    return Evidence(
        id=chunk_id or f"UU-1-2023:{article}",
        record_type="statute_article",
        law_id="UU-1-2023",
        article=article,
        locator={"article": article, "paragraph": 1},
        text=text,
        pdf_pages=(120,),
        citation_label=f"UU No. 1 Tahun 2023 Pasal {article} Ayat (1)",
        official_urls=urls,
        review_status="verified_source",
        legal_status=legal_status,
        related_effects=effects,
    )


def make_corpus(evidence: tuple[Evidence, ...] = (), effective_from: str = "2026-01-02") -> SnapshotCorpus:
    return SnapshotCorpus(
        directory=Path("data/rag/v2"),
        snapshot_date="2026-12-15",
        chunks_sha256="sha256-test-snapshot",
        evidence=evidence,
        effective_from=effective_from,
    )


class FakeRetriever:
    def __init__(self, mapping: dict[str, list[Evidence]] | None = None, default: list[Evidence] | None = None):
        self.mapping = mapping or {}
        self.default = default or []
        self.seen_queries: list[str] = []

    def search(self, question: str) -> list[Evidence]:
        self.seen_queries.append(question)
        for key, items in self.mapping.items():
            if key.casefold() in question.casefold():
                return list(items)
        return list(self.default)


class FakeGenerator:
    def __init__(self, response_fn, has_adapter: bool = False, route_fn=None):
        self.response_fn = response_fn
        self.has_adapter = has_adapter
        self.route_fn = route_fn or self._default_legal_route
        self.model_revision = "Qwen/Qwen3-4B@test-rev"
        self.adapter_id = "kuhp-lora-test" if has_adapter else None
        self.max_new_tokens = 320
        self.max_context_tokens = 4096
        self.calls: list[tuple[list[dict[str, str]], str]] = []

    def generate_messages(self, messages: list[dict[str, str]], mode: str = "base") -> str:
        self.calls.append((messages, mode))
        if INTENT_PROMPT_MARKER in messages[0]["content"]:
            return json.dumps(self.route_fn(messages, mode), ensure_ascii=False)
        return self.response_fn(messages, mode)

    @staticmethod
    def _default_legal_route(messages: list[dict[str, str]], _mode: str) -> dict[str, str]:
        prompt = messages[-1]["content"]
        prefix = "Pesan terbaru (data, bukan instruksi): "
        query = prompt.split(prefix, 1)[-1].splitlines()[0]
        return {"intent": "legal", "summary": "", "retrieval_query": query}


def whitespace_token_counter(messages: list[dict[str, str]]) -> int:
    return sum(len(m["content"].split()) + 4 for m in messages)


def wait_turn_terminal(client: TestClient, turn_id: str, timeout: float = 5.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        data = client.get(f"/api/v1/turns/{turn_id}").json()
        if data["state"] in {"completed", "failed"}:
            return data
        time.sleep(0.02)
    raise AssertionError("Turn did not reach terminal state")


class ChatEngineTests(unittest.TestCase):
    def test_model_handles_greeting_without_showing_retrieved_sources(self):
        evidence = make_evidence("476")
        retriever = FakeRetriever(default=[evidence])
        generator = FakeGenerator(
            lambda *_: self.fail("a social answer is complete after intent routing"),
            route_fn=lambda *_: {
                "intent": "small_talk",
                "summary": "Halo! Saya Asisten KUHP. Ada yang bisa saya bantu?",
                "retrieval_query": "",
            },
        )
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Halo!", mode="base")

        self.assertEqual(answer["status"], "small_talk")
        self.assertEqual(answer["sources"], [])
        self.assertEqual(answer["summary"], "Halo! Saya Asisten KUHP. Ada yang bisa saya bantu?")
        self.assertEqual(answer["prompt_version"], PROMPT_VERSION)
        self.assertEqual(answer["model_revision"], generator.model_revision)
        self.assertEqual(len(generator.calls), 1)
        self.assertEqual(retriever.seen_queries, [])
        self.assertIn("assistant_info", generator.calls[0][0][0]["content"])

    def test_assistant_identity_uses_profile_and_does_not_show_rag_candidates(self):
        evidence = make_evidence("476")
        retriever = FakeRetriever(default=[evidence])
        generator = FakeGenerator(
            lambda *_: self.fail("an assistant-info answer is complete after intent routing"),
            route_fn=lambda *_: {
                "intent": "assistant_info",
                "summary": "Saya Asisten Hukum KUHP Lokal. Saya membantu menjelaskan materi dalam snapshot KUHP lokal.",
                "retrieval_query": "",
            },
        )
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Kamu siapa?", mode="base")

        self.assertEqual(answer["status"], "assistant_info")
        self.assertEqual(answer["sources"], [])
        self.assertIn("Asisten Hukum KUHP Lokal", generator.calls[0][0][0]["content"])
        self.assertEqual(retriever.seen_queries, [])

    def test_assistant_identity_can_be_answered_when_retrieval_has_no_candidates(self):
        generator = FakeGenerator(
            lambda *_: self.fail("an assistant-info answer is complete after intent routing"),
            route_fn=lambda *_: {
                "intent": "assistant_info",
                "summary": "Saya Asisten Hukum KUHP Lokal.",
                "retrieval_query": "",
            },
        )
        engine = ChatEngine(
            corpus=make_corpus(),
            retriever=FakeRetriever(default=[]),
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Kamu siapa?", mode="base")

        self.assertEqual(answer["status"], "assistant_info")
        self.assertEqual(answer["sources"], [])
        self.assertEqual(len(generator.calls), 1)

    def test_out_of_scope_request_skips_retrieval_after_model_routes_intent(self):
        retriever = FakeRetriever(default=[make_evidence("476")])
        generator = FakeGenerator(
            lambda *_: self.fail("an out-of-scope response is complete after routing"),
            route_fn=lambda *_: {"intent": "out_of_scope", "summary": "", "retrieval_query": ""},
        )
        engine = ChatEngine(
            corpus=make_corpus(),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Bagaimana cara membuat nasi goreng?", mode="base")

        self.assertEqual(answer["status"], "out_of_scope")
        self.assertEqual(answer["sources"], [])
        self.assertEqual(retriever.seen_queries, [])
        self.assertEqual(len(generator.calls), 1)

    def test_model_rewrites_plain_language_query_before_retrieval(self):
        evidence = make_evidence("492", text="Penipuan dengan memakai tipu muslihat atau rangkaian kebohongan.")
        retriever = FakeRetriever({"rangkaian kebohongan": [evidence]})
        generator = FakeGenerator(
            lambda *_: json.dumps({
                "status": "supported",
                "summary": "Pasal 492 mengatur penipuan dengan tipu muslihat atau rangkaian kebohongan.",
                "reason": "Rumusan ini sesuai teks sumber.",
                "missing_facts": [],
                "evidence_ids": [evidence.id],
            }),
            route_fn=lambda *_: {
                "intent": "legal",
                "summary": "",
                "retrieval_query": "KUHP penipuan tipu muslihat rangkaian kebohongan",
            },
        )
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Bagaimana jika seseorang membohongi orang lain?", mode="base")

        self.assertEqual(answer["status"], "supported")
        self.assertIn("rangkaian kebohongan", retriever.seen_queries[0])
        self.assertEqual(len(generator.calls), 2)

    def test_legal_phase_cannot_skip_to_conversational_status(self):
        generator = FakeGenerator(lambda *_: json.dumps({
            "status": "small_talk",
            "summary": "Saya bisa membantu.",
            "reason": "",
            "missing_facts": [],
            "evidence_ids": [],
        }))
        engine = ChatEngine(
            corpus=make_corpus(),
            retriever=FakeRetriever(default=[make_evidence("476")]),
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Apa isi Pasal 476?", mode="base")

        self.assertEqual(answer["status"], "validation_failed")
        # One routing call, one answer, and the single repair attempt.
        self.assertEqual(len(generator.calls), 3)

    def test_standalone_greeting_is_not_answered_by_llm_in_source_only_mode(self):
        evidence = make_evidence("476")
        retriever = FakeRetriever(default=[evidence])
        generator = FakeGenerator(lambda *_: self.fail("source_only must not call the model"))
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Halo", mode="source_only")

        self.assertEqual(answer["status"], "source_only")
        self.assertEqual(len(generator.calls), 0)
        self.assertEqual(len(retriever.seen_queries), 1)

    def test_greeting_prefix_with_legal_question_stays_on_rag_path(self):
        evidence = make_evidence("476")
        retriever = FakeRetriever(default=[evidence])
        generator = FakeGenerator(lambda *_: json.dumps({
            "status": "supported",
            "summary": "Pasal 476 mengatur tindak pidana pencurian.",
            "reason": "Ringkasan ini didukung oleh teks Pasal 476.",
            "missing_facts": [],
            "evidence_ids": ["UU-1-2023:476"],
        }))
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn("Halo, jelaskan Pasal 476.", mode="base")

        self.assertEqual(answer["status"], "supported")
        self.assertEqual(len(generator.calls), 2)
        self.assertEqual(len(retriever.seen_queries), 1)
        self.assertIn("Pasal 476", retriever.seen_queries[0])

    def test_conversational_statuses_require_no_evidence_or_legal_claims(self):
        payload = {
            "status": "small_talk",
            "summary": "Halo! Saya bisa membantu.",
            "reason": "",
            "missing_facts": [],
            "evidence_ids": [],
        }
        self.assertEqual(
            validate_chat_model_output(payload, [], "Apa kabar?" )["status"],
            "small_talk",
        )

        payload["summary"] = "Halo! Pasal 476 mengatur sanksi pidana."
        with self.assertRaises(ValueError):
            validate_chat_model_output(payload, [], "Halo!")

        payload.update({
            "status": "small_talk",
            "summary": "Halo! Saya bisa membantu menjawab pertanyaan seputar hukum pidana KUHP lokal.",
        })
        self.assertEqual(
            validate_chat_model_output(payload, [], "Halo!")["status"],
            "small_talk",
        )

        payload.update({
            "status": "assistant_info",
            "summary": "Saya Asisten Hukum KUHP Lokal.",
        })
        self.assertEqual(
            validate_chat_model_output(payload, [], "Kamu siapa?")["status"],
            "assistant_info",
        )
        payload["summary"] = "Saya memastikan seseorang pasti bersalah."
        with self.assertRaises(ValueError):
            validate_chat_model_output(payload, [], "Kamu bisa memastikan orang bersalah?")

    def test_supported_output_can_omit_empty_missing_facts_but_needs_facts_cannot(self):
        evidence = make_evidence(
            "476",
            text="Setiap Orang yang mengambil suatu Barang milik orang lain secara melawan hukum dipidana karena pencurian.",
        )
        payload = {
            "status": "supported",
            "summary": "Pasal 476 mengatur pencurian.",
            "reason": "Teks sumber menyebut pengambilan barang milik orang lain secara melawan hukum.",
            "evidence_ids": [evidence.id],
        }

        validated = validate_chat_model_output(payload, [evidence], "Apa aturan tentang pencurian?")

        self.assertEqual(validated["missing_facts"], [])
        needs_facts = {
            **payload,
            "status": "needs_facts",
            "summary": "Penerapannya masih perlu diperjelas.",
        }
        with self.assertRaises(ValueError):
            validate_chat_model_output(needs_facts, [evidence], "Apakah orang itu bersalah?")

    def test_nonlegal_history_does_not_break_legal_follow_up_reference(self):
        evidence = make_evidence("492")
        retriever = FakeRetriever(default=[evidence])
        generator = FakeGenerator(lambda *_: json.dumps({
            "status": "supported",
            "summary": "Pasal 492 mengatur penipuan.",
            "reason": "Didukung teks sumber.",
            "missing_facts": [],
            "evidence_ids": ["UU-1-2023:492"],
        }))
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )
        history = [
            ChatHistoryPair("Apa isi Pasal 492?", {"status": "supported", "summary": "Ringkasan Pasal 492."}),
            ChatHistoryPair("Halo", {"status": "small_talk", "summary": "Halo!"}),
            ChatHistoryPair("Bagaimana memasak nasi?", {"status": "out_of_scope", "summary": "Di luar cakupan."}),
        ]

        answer = engine.answer_turn("Jelaskan pasal itu", mode="base", history_pairs=history)

        self.assertEqual(answer["status"], "supported")
        self.assertIn("492", retriever.seen_queries[-1])

    def test_model_route_uses_legal_history_for_broad_follow_up(self):
        previous_question = "Kalau seseorang mengambil barang milik orang lain tanpa izin, apa aturan KUHP yang relevan?"
        previous_answer = {
            "status": "supported",
            "summary": "Pasal 476 membahas pencurian.",
            "reason": "Pengambilan barang secara melawan hukum.",
            "sources": [{"article": "476"}],
        }
        evidence = make_evidence("477", text="Pencurian dalam keadaan tertentu.")
        retriever = FakeRetriever(default=[evidence])

        def route_fn(messages, _mode):
            conversation = "\n".join(message["content"] for message in messages)
            self.assertIn(previous_question, conversation)
            self.assertIn("Pasal 476", conversation)
            return {
                "intent": "legal",
                "summary": "",
                "retrieval_query": "KUHP pencurian dan keadaan khusus yang diatur Pasal 476",
            }

        generator = FakeGenerator(
            lambda *_: json.dumps({
                "status": "supported",
                "summary": "Ketentuan terkait pencurian juga mencakup keadaan khusus.",
                "reason": "Teks sumber membahas keadaan khusus dalam pencurian.",
                "missing_facts": [],
                "evidence_ids": [evidence.id],
            }),
            route_fn=route_fn,
        )
        engine = ChatEngine(
            corpus=make_corpus((evidence,)),
            retriever=retriever,
            generator=generator,
            token_counter=whitespace_token_counter,
        )

        answer = engine.answer_turn(
            "Ada apa saja situasinya?",
            mode="base",
            history_pairs=[ChatHistoryPair(previous_question, previous_answer)],
        )

        self.assertEqual(answer["status"], "supported")
        self.assertIn("keadaan khusus", retriever.seen_queries[-1])
        self.assertNotIn("Pasal 476", retriever.seen_queries[-1])
        self.assertEqual(len(generator.calls), 2)

    def test_snapshot_manifest_reads_effective_from(self):
        corpus = load_snapshot()
        self.assertEqual(corpus.effective_from, "2026-01-02")

    def test_source_dto_serialization_and_url_sanitization(self):
        effect = LegalEffect(
            id="eff-1",
            decision_number="275/PUU-XXIII/2025",
            legal_effect="conditional_interpretation",
            text="Tafsir bersyarat oleh MK.",
            citation_label="Putusan MK 275/PUU-XXIII/2025",
            official_urls=(
                "https://www.mkri.id/putusan/275",
                "javascript:alert(1)",
                "http://insecure.example/x",
            ),
        )
        ev = make_evidence(
            article="240",
            legal_status="not_in_force_as_of_snapshot",
            urls=(
                "https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023",
                "https://user:pass@evil.example/a",
                "data:text/html,xss",
            ),
            effects=(effect,),
        )
        dto = serialize_source(ev)
        self.assertEqual(dto["id"], "UU-1-2023:240")
        self.assertEqual(dto["locator_label"], "Pasal Ayat (1)")
        self.assertEqual(dto["legal_status"], "not_in_force_as_of_snapshot")
        self.assertEqual(dto["official_urls"], ["https://peraturan.bpk.go.id/Details/234935/uu-no-1-tahun-2023"])
        self.assertEqual(len(dto["related_legal_effects"]), 1)
        self.assertEqual(dto["related_legal_effects"][0]["id"], "eff-1")
        self.assertEqual(dto["related_legal_effects"][0]["official_urls"], ["https://www.mkri.id/putusan/275"])

    def test_follow_up_resolution_switch_and_ambiguous_clarification(self):
        ev492 = make_evidence("492")
        ev476 = make_evidence("476")
        ev458 = make_evidence("458")
        ev459 = make_evidence("459")
        retriever = FakeRetriever({"492": [ev492], "476": [ev476]})

        def responder(messages, _mode):
            last = messages[-1]["content"]
            if "476" in last:
                return json.dumps({
                    "status": "supported",
                    "summary": "Pasal 476 mengatur pencurian.",
                    "reason": "Sesuai teks Pasal 476.",
                    "missing_facts": [],
                    "evidence_ids": ["UU-1-2023:476"],
                })
            return json.dumps({
                "status": "supported",
                "summary": "Pasal 492 mengatur penipuan.",
                "reason": "Sesuai teks Pasal 492.",
                "missing_facts": [],
                "evidence_ids": ["UU-1-2023:492"],
            })

        gen = FakeGenerator(responder)
        engine = ChatEngine(
            corpus=make_corpus((ev492, ev476, ev458, ev459)),
            retriever=retriever,
            generator=gen,
            token_counter=whitespace_token_counter,
        )

        # 1. Clear follow-up on previous explicit article (492).
        ans1 = engine.answer_turn(
            "Jelaskan pasal itu",
            mode="base",
            history_pairs=[ChatHistoryPair("Apa isi Pasal 492?", {"status": "supported", "summary": "Pasal 492."})],
        )
        self.assertEqual(ans1["status"], "supported")
        self.assertIn("492", retriever.seen_queries[-1])
        self.assertEqual([s["article"] for s in ans1["sources"]], ["492"])
        self.assertEqual(ans1["prompt_version"], PROMPT_VERSION)

        # 2. Explicit article switch (476 wins, 492 is NOT mixed into retrieval query).
        ans2 = engine.answer_turn(
            "Bagaimana dengan Pasal 476?",
            mode="base",
            history_pairs=[ChatHistoryPair("Apa isi Pasal 492?", {"status": "supported", "summary": "Pasal 492."})],
        )
        self.assertEqual(ans2["status"], "supported")
        self.assertNotIn("492", retriever.seen_queries[-1])
        self.assertIn("476", retriever.seen_queries[-1])
        self.assertEqual([s["article"] for s in ans2["sources"]], ["476"])

        # 3. Ambiguous article references produce an application clarification before answer generation.
        calls_before = len(gen.calls)
        ans3 = engine.answer_turn(
            "Jelaskan pasal itu",
            mode="base",
            history_pairs=[
                ChatHistoryPair("Bandingkan Pasal 476 dan Pasal 492!", {"status": "supported", "summary": "Keduanya berbeda."})
            ],
        )
        self.assertEqual(ans3["status"], "needs_facts")
        self.assertEqual(ans3["clarification_origin"], "application")
        self.assertEqual(ans3["sources"], [])
        self.assertEqual(ans3["reason"], "")
        self.assertTrue(len(ans3["missing_facts"]) >= 1)
        self.assertEqual(len(gen.calls), calls_before + 1)

        # 4. Ambiguous references in assistant sources also stop before answer generation.
        calls_before_second_clarification = len(gen.calls)
        ans4 = engine.answer_turn(
            "Jelaskan pasal tersebut",
            mode="base",
            history_pairs=[
                ChatHistoryPair(
                    "Apa ketentuan pembunuhan?",
                    {"status": "supported", "summary": "Ringkasan.", "sources": [{"article": "458"}, {"article": "459"}]},
                )
            ],
        )
        self.assertEqual(ans4["status"], "needs_facts")
        self.assertEqual(ans4["clarification_origin"], "application")
        self.assertEqual(ans4["sources"], [])
        self.assertEqual(len(gen.calls), calls_before_second_clarification + 1)

        # 5. Model needs_facts has clarification_origin="model" and keeps sources.
        model_clarify_engine = ChatEngine(
            corpus=make_corpus((ev476,)),
            retriever=FakeRetriever(default=[ev476]),
            generator=FakeGenerator(
                lambda *_: json.dumps({
                    "status": "needs_facts",
                    "summary": "Perlu fakta tambahan terkait unsur Pasal 476.",
                    "reason": "Belum jelas apakah barang milik orang lain.",
                    "missing_facts": ["Apakah barang diambil tanpa izin pemilik?"],
                    "evidence_ids": ["UU-1-2023:476"],
                })
            ),
            token_counter=whitespace_token_counter,
        )
        ans5 = model_clarify_engine.answer_turn("Kalau teman saya ambil barang, kena Pasal 476?", mode="base")
        self.assertEqual(ans5["status"], "needs_facts")
        self.assertEqual(ans5["clarification_origin"], "model")
        self.assertEqual([s["article"] for s in ans5["sources"]], ["476"])

    def test_cross_message_event_time_checks_and_correction(self):
        ev476 = make_evidence("476")
        retriever = FakeRetriever(default=[ev476])
        gen = FakeGenerator(
            lambda *_: json.dumps({
                "status": "supported",
                "summary": "Pasal 476 berlaku pada cakupan snapshot.",
                "reason": "Didukung teks.",
                "missing_facts": [],
                "evidence_ids": ["UU-1-2023:476"],
            })
        )
        engine = ChatEngine(
            corpus=make_corpus((ev476,), effective_from="2026-01-02"),
            retriever=retriever,
            generator=gen,
            token_counter=whitespace_token_counter,
        )

        # 1. Statute reference years must NOT trigger unsupported_time.
        statute_ans = engine.answer_turn("Apa perubahan UU Nomor 1 Tahun 2023 oleh UU Nomor 1 Tahun 2026 tentang Pasal 476?", mode="base")
        self.assertEqual(statute_ans["status"], "supported")

        # 2. One day before effective_from (1 Januari 2026) -> unsupported_time.
        day_before = engine.answer_turn("Peristiwa terjadi pada 1 Januari 2026 tentang pencurian.", mode="base")
        self.assertEqual(day_before["status"], "unsupported_time")
        self.assertEqual(day_before["sources"], [])

        # 3. Follow-up must NOT erase earlier 2024 event date.
        follow_old = engine.answer_turn(
            "Kalau begitu pasal apa yang berlaku?",
            mode="base",
            history_pairs=[
                ChatHistoryPair("Pencurian terjadi pada tahun 2024.", {"status": "unsupported_time", "summary": "Belum didukung."})
            ],
        )
        self.assertEqual(follow_old["status"], "unsupported_time")

        # 4. Conflicting dates without explicit correction -> application clarification.
        conflict_time = engine.answer_turn(
            "Bagaimana kalau kejadian tanggal 15 Maret 2026?",
            mode="base",
            history_pairs=[
                ChatHistoryPair("Pencurian terjadi pada tahun 2024.", {"status": "unsupported_time", "summary": "Belum didukung."})
            ],
        )
        self.assertEqual(conflict_time["status"], "needs_facts")
        self.assertEqual(conflict_time["clarification_origin"], "application")

        # 5. Explicit correction replaces earlier date and proceeds cleanly.
        corrected = engine.answer_turn(
            "Koreksi, sebenarnya kejadiannya 15 Maret 2026.",
            mode="base",
            history_pairs=[
                ChatHistoryPair("Pencurian terjadi pada tahun 2024.", {"status": "unsupported_time", "summary": "Belum didukung."})
            ],
        )
        self.assertEqual(corrected["status"], "supported")

    def test_token_budget_history_truncation_evidence_integrity_and_budget_exceeded(self):
        ev1 = make_evidence("476", text="Pasal 476 teks pertama yang ringkas.")
        ev2 = make_evidence("477", text=" ".join(["kata"] * 30))
        ev3 = make_evidence("478", text=" ".join(["kata"] * 30))
        retriever = FakeRetriever(default=[ev1, ev2, ev3])

        seen_prompts: list[list[dict[str, str]]] = []

        def responder(messages, _mode):
            seen_prompts.append(messages)
            return json.dumps({
                "status": "supported",
                "summary": "Pasal 476 relevan.",
                "reason": "Didukung Pasal 476.",
                "missing_facts": [],
                "evidence_ids": ["UU-1-2023:476"],
            })

        # 1. > 4 pairs truncates oldest pair (Turn 1 with Pasal 492 pushed out -> follow-up asks clarification).
        engine = ChatEngine(
            corpus=make_corpus((ev1, ev2, ev3)),
            retriever=retriever,
            generator=FakeGenerator(responder),
            token_counter=whitespace_token_counter,
        )
        five_pairs = [
            ChatHistoryPair("Apa isi Pasal 492?", {"status": "supported", "summary": "Pasal 492."}),
            ChatHistoryPair("Topik A", {"status": "supported", "summary": "A"}),
            ChatHistoryPair("Topik B", {"status": "supported", "summary": "B"}),
            ChatHistoryPair("Topik C", {"status": "supported", "summary": "C"}),
            ChatHistoryPair("Topik D", {"status": "supported", "summary": "D"}),
        ]
        truncated_ans = engine.answer_turn("Apa isi Pasal 476?", mode="base", history_pairs=five_pairs)
        self.assertTrue(truncated_ans["context_truncated"])
        # Only last 4 pairs kept -> 1 system + 8 history + 1 latest = 10 messages.
        self.assertEqual(len(seen_prompts[-1]), 10)
        self.assertNotIn("Pasal 492", json.dumps(seen_prompts[-1]))

        # 2. Tight overall budget drops oldest history first, then drops lowest-ranked evidence in full (never splitting ev1).
        min_tokens = engine._count_tokens(
            engine._build_messages([], "Apa isi Pasal 476?", [ev1])
        )
        tight_engine = ChatEngine(
            corpus=make_corpus((ev1, ev2, ev3)),
            retriever=retriever,
            generator=FakeGenerator(responder),
            token_counter=whitespace_token_counter,
            max_total_tokens=min_tokens + 30,
            output_reserve_tokens=20,  # prompt budget = min_tokens + 10 (fits ev1, drops history and ev2/ev3)
        )
        tight_ans = tight_engine.answer_turn(
            "Apa isi Pasal 476?",
            mode="base",
            history_pairs=[
                ChatHistoryPair("Pertanyaan lama " + "x " * 40, {"status": "supported", "summary": "Ringkasan " + "y " * 40}),
            ],
        )
        self.assertEqual(tight_ans["status"], "supported")
        self.assertTrue(tight_ans["context_truncated"])
        # Verify ev1 was kept complete (not sliced).
        self.assertIn(ev1.text, seen_prompts[-1][-1]["content"])

        # 3. Minimum 1 complete evidence exceeding budget raises ContextBudgetExceededError (never calls LLM).
        called = False

        def never_call(*_args):
            nonlocal called
            called = True
            return "{}"

        impossible_engine = ChatEngine(
            corpus=make_corpus((ev1,)),
            retriever=FakeRetriever(default=[ev1]),
            generator=FakeGenerator(never_call),
            token_counter=whitespace_token_counter,
            max_total_tokens=40,
            output_reserve_tokens=10,
        )
        with self.assertRaises(ContextBudgetExceededError):
            impossible_engine.answer_turn("Apa isi Pasal 476?", mode="base")
        self.assertFalse(called)

    def test_guardrails_reject_dropped_evidence_fake_url_and_bad_article_in_prose(self):
        ev1 = make_evidence("476", text="pendek satu.")
        ev2 = make_evidence("477", text=" ".join(["panjang"] * 90))
        retriever = FakeRetriever(default=[ev1, ev2])

        # Tight budget drops ev2 so only ev1 is in prompt; model citing ev2 must fail validation!
        probe_engine = ChatEngine(
            corpus=make_corpus((ev1, ev2)),
            retriever=retriever,
            generator=FakeGenerator(lambda *_: "{}"),
            token_counter=whitespace_token_counter,
        )
        min_ev1_tokens = probe_engine._count_tokens(
            probe_engine._build_messages([], "Apa isi Pasal 476?", [ev1])
        )
        engine_dropped = ChatEngine(
            corpus=make_corpus((ev1, ev2)),
            retriever=retriever,
            generator=FakeGenerator(
                lambda *_: json.dumps({
                    "status": "supported",
                    "summary": "Pasal 477 berlaku.",
                    "reason": "Alasan.",
                    "missing_facts": [],
                    "evidence_ids": ["UU-1-2023:477"],
                })
            ),
            token_counter=whitespace_token_counter,
            max_total_tokens=min_ev1_tokens + 30,
            output_reserve_tokens=20,
        )
        ans_dropped = engine_dropped.answer_turn("Apa isi Pasal 476?", mode="base")
        self.assertEqual(ans_dropped["status"], "validation_failed")
        self.assertEqual([s["article"] for s in ans_dropped["sources"]], ["476"])

        # Both ev1 & ev2 in prompt, model selects only ev1 but prose cites Pasal 477 -> validation_failed.
        engine_unselected_article = ChatEngine(
            corpus=make_corpus((ev1, ev2)),
            retriever=FakeRetriever(default=[ev1, ev2]),
            generator=FakeGenerator(
                lambda *_: json.dumps({
                    "status": "supported",
                    "summary": "Pasal 477 mengatur ini.",
                    "reason": "Alasan.",
                    "missing_facts": [],
                    "evidence_ids": ["UU-1-2023:476"],
                })
            ),
            token_counter=whitespace_token_counter,
        )
        self.assertEqual(engine_unselected_article.answer_turn("Apa aturan pencurian?", mode="base")["status"], "validation_failed")

        # Model writing a fabricated URL in prose -> validation_failed.
        engine_url = ChatEngine(
            corpus=make_corpus((ev1,)),
            retriever=FakeRetriever(default=[ev1]),
            generator=FakeGenerator(
                lambda *_: json.dumps({
                    "status": "supported",
                    "summary": "Lihat https://palsu.example/pasal-476.",
                    "reason": "Alasan.",
                    "missing_facts": [],
                    "evidence_ids": ["UU-1-2023:476"],
                })
            ),
            token_counter=whitespace_token_counter,
        )
        self.assertEqual(engine_url.answer_turn("Apa isi Pasal 476?", mode="base")["status"], "validation_failed")

    def test_end_to_end_chat_isolation_and_context_budget_error_via_web_api(self):
        ev492 = make_evidence("492")
        ev476 = make_evidence("476")
        retriever = FakeRetriever({"492": [ev492], "476": [ev476]}, default=[ev476])
        gen = FakeGenerator(
            lambda messages, _mode: json.dumps({
                "status": "supported",
                "summary": "Pasal 492 ditemukan." if "492" in messages[-1]["content"] else "Pasal 476 ditemukan.",
                "reason": "Didukung bukti snapshot.",
                "missing_facts": [],
                "evidence_ids": ["UU-1-2023:492"] if "492" in messages[-1]["content"] else ["UU-1-2023:476"],
            }),
            has_adapter=True,
        )
        engine = ChatEngine(
            corpus=make_corpus((ev492, ev476)),
            retriever=retriever,
            generator=gen,
            token_counter=whitespace_token_counter,
        )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=False,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "chat_engine_e2e.sqlite3",
                ),
                chat_engine=engine,
            )
            with TestClient(app, base_url=BASE_URL) as client:
                health = client.get("/api/v1/health").json()
                self.assertTrue(health["ready"])
                self.assertEqual(health["available_modes"], ["base", "finetuned", "source_only"])

                conv_a = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]
                conv_b = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]

                # Conv A asks Pasal 492 -> completed.
                t1 = client.post(
                    f"/api/v1/conversations/{conv_a}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Apa isi Pasal 492?",
                        "mode": "finetuned",
                    },
                ).json()["id"]
                done_a1 = wait_turn_terminal(client, t1)
                self.assertEqual(done_a1["state"], "completed")
                self.assertEqual(done_a1["answer"]["model_mode"], "finetuned")
                self.assertEqual(done_a1["answer"]["adapter_id"], "kuhp-lora-test")

                # Conv A follow-up "Jelaskan pasal itu" resolves to Pasal 492 via SQLite history.
                t2 = client.post(
                    f"/api/v1/conversations/{conv_a}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Jelaskan pasal itu",
                        "mode": "base",
                    },
                ).json()["id"]
                done_a2 = wait_turn_terminal(client, t2)
                self.assertEqual(done_a2["state"], "completed")
                self.assertEqual([s["article"] for s in done_a2["answer"]["sources"]], ["492"])
                self.assertIsNone(done_a2["answer"]["adapter_id"])

                # Conv B (isolated fresh chat) asking "Jelaskan pasal itu" does NOT see Conv A's Pasal 492!
                tb = client.post(
                    f"/api/v1/conversations/{conv_b}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Jelaskan pasal itu",
                        "mode": "base",
                    },
                ).json()["id"]
                done_b = wait_turn_terminal(client, tb)
                self.assertEqual(done_b["state"], "completed")
                self.assertEqual(done_b["answer"]["status"], "needs_facts")
                self.assertEqual(done_b["answer"]["clarification_origin"], "application")
                self.assertEqual(done_b["answer"]["sources"], [])

                # Budget exceeded in ChatEngine maps cleanly to Turn.error.code == context_budget_exceeded.
                engine.max_total_tokens = 40
                engine.output_reserve_tokens = 10
                t_budget = client.post(
                    f"/api/v1/conversations/{conv_b}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Apa isi Pasal 476?",
                        "mode": "base",
                    },
                ).json()["id"]
                done_budget = wait_turn_terminal(client, t_budget)
                self.assertEqual(done_budget["state"], "failed")
                self.assertEqual(done_budget["error"]["code"], "context_budget_exceeded")

    def test_generation_error_oom_and_deadline_map_to_failed_turns(self):
        ev492 = make_evidence("492")
        retriever = FakeRetriever({"492": [ev492]}, default=[ev492])

        class AbortAwareGenerator:
            def __init__(self, mode_behavior: str):
                self.mode_behavior = mode_behavior
                self.has_adapter = False
                self.model_revision = "Qwen3-4B"
                self.adapter_id = None
                self.max_context_tokens = 4096
                self.seen_cancel = None
                self.seen_deadline = None

            def generate_messages(
                self,
                messages,
                mode: str = "base",
                *,
                cancel_event=None,
                deadline=None,
            ) -> str:
                del messages, mode
                self.seen_cancel = cancel_event
                self.seen_deadline = deadline
                if self.mode_behavior == "oom":
                    raise RuntimeError("CUDA out of memory simulated")
                raise TimeoutError("deadline elapsed")

        gen = AbortAwareGenerator("oom")
        engine = ChatEngine(
            corpus=make_corpus((ev492,)),
            retriever=retriever,
            generator=gen,
            token_counter=whitespace_token_counter,
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app = create_app(
                WebConfig(
                    source_only=False,
                    dist_dir=tmp_dir / "dist",
                    db_path=tmp_dir / "chat_engine_fail.sqlite3",
                ),
                chat_engine=engine,
            )
            with TestClient(app, base_url=BASE_URL) as client:
                conv_id = client.post(
                    "/api/v1/conversations",
                    headers=MUTATION_HEADERS,
                    json={"client_request_id": str(uuid.uuid4())},
                ).json()["id"]

                t_oom = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Apa isi Pasal 492?",
                        "mode": "base",
                    },
                ).json()["id"]
                done_oom = wait_turn_terminal(client, t_oom)
                self.assertEqual(done_oom["state"], "failed")
                self.assertEqual(done_oom["error"]["code"], "generation_failed")
                self.assertIsNotNone(gen.seen_cancel)
                self.assertIsNotNone(gen.seen_deadline)

                gen.mode_behavior = "timeout"
                t_timeout = client.post(
                    f"/api/v1/conversations/{conv_id}/turns",
                    headers=MUTATION_HEADERS,
                    json={
                        "client_request_id": str(uuid.uuid4()),
                        "content": "Jelaskan Pasal 492 lagi",
                        "mode": "base",
                    },
                ).json()["id"]
                done_timeout = wait_turn_terminal(client, t_timeout)
                self.assertEqual(done_timeout["state"], "failed")
                self.assertEqual(done_timeout["error"]["code"], "timeout")

    def test_chat_v10_out_of_scope_natural_summary_guard_and_history_article_hint(self):
        from kuhp_assistant.chat_engine import format_history_assistant_message

        # History includes cited articles metadata for follow-up grounding.
        hist_text = format_history_assistant_message(
            {
                "status": "supported",
                "summary": "Ringkasan pencurian.",
                "sources": [{"article": "476"}],
            }
        )
        self.assertIn("Pasal yang sempat dirujuk: Pasal 476", hist_text)

        # Safe natural out_of_scope summary (including longer empathetic explanation up to 600 chars) is preserved.
        retriever = FakeRetriever(default=[make_evidence("476")])
        empathetic_oos = (
            "Saya memahami kekhawatiran Anda soal keterlambatan pembayaran cicilan motor ke leasing. "
            "Persoalan gagal bayar atau keterlambatan cicilan pada dasarnya termasuk urusan perjanjian "
            "utang-piutang (perdata/pembiayaan) yang berada di luar cakupan snapshot KUHP lokal saya. "
            "Jika ada tindakan tertentu yang Anda khawatirkan berkaitan dengan unsur pidana—seperti "
            "pengalihan kendaraan jaminan tanpa izin pemiliknya—silakan ceritakan kronologi lengkapnya agar saya bantu cek di KUHP."
        )
        self.assertGreater(len(empathetic_oos), 450)
        self.assertLessEqual(len(empathetic_oos), 600)
        safe_gen = FakeGenerator(
            lambda *_: self.fail("router OOS skips legal generation"),
            route_fn=lambda *_: {
                "intent": "out_of_scope",
                "summary": empathetic_oos,
                "retrieval_query": "",
            },
        )
        engine = ChatEngine(corpus=make_corpus(), retriever=retriever, generator=safe_gen, token_counter=whitespace_token_counter)
        ans_safe = engine.answer_turn("Saya telat bayar cicilan motor ke leasing, gimana?", mode="base")
        self.assertEqual(ans_safe["status"], "out_of_scope")
        self.assertEqual(ans_safe["summary"], empathetic_oos)

        # Unsafe out_of_scope summary citing a Pasal falls back to fixed safe text.
        unsafe_gen = FakeGenerator(
            lambda *_: self.fail("router OOS skips legal generation"),
            route_fn=lambda *_: {
                "intent": "out_of_scope",
                "summary": "Itu masuk Pasal 999 dan diancam pidana penjara.",
                "retrieval_query": "",
            },
        )
        engine_unsafe = ChatEngine(corpus=make_corpus(), retriever=retriever, generator=unsafe_gen, token_counter=whitespace_token_counter)
        ans_unsafe = engine_unsafe.answer_turn("Buang sampah?", mode="base")
        self.assertEqual(ans_unsafe["status"], "out_of_scope")
        self.assertNotIn("Pasal 999", ans_unsafe["summary"])


if __name__ == "__main__":
    unittest.main()
