"""Search used by chat-v11, with small fakes instead of the embedding model and the reranker."""

import unittest
from types import SimpleNamespace

import numpy as np

from kuhp_assistant.hybrid_retrieval import HybridRetriever, SearchSettings, is_empty_explanation


def chunk(chunk_id, article, body, record_type="statute_article", paragraph=None):
    return SimpleNamespace(
        id=chunk_id,
        article=article,
        record_type=record_type,
        text=f"UU No. 1 Tahun 2023 tentang KUHP, Pasal {article}\n{body}",
        locator={"paragraph": paragraph} if paragraph else {},
    )


EVIDENCE = (
    chunk("476-note", "476", "Cukup jelas.", "statute_explanation"),
    chunk("476", "476", "mengambil barang milik orang lain"),
    chunk("477-1", "477", "pencurian ternak", paragraph=1),
    chunk("477-2", "477", "pencurian malam hari bersekutu", paragraph=2),
    chunk("486-note", "486", "barang titipan", "statute_explanation"),
    chunk("486", "486", "memiliki barang yang ada dalam kekuasaannya"),
)


class Words:
    """Scores a text by the number of words it shares with the query."""

    def get_scores(self, tokens):
        return [sum(token in item.text.casefold() for token in tokens) for item in EVIDENCE]


class Lay:
    wording = {"486": "motor pinjaman digadaikan"}

    def lexical_order(self, query):
        return ["486"] if "gadai" in query else []

    def semantic_order(self, _vector):
        return []


class Reranker:
    def __init__(self, scores):
        self.scores = scores
        self.question = None

    def score(self, question, passages):
        self.question = question
        self.passages = list(passages)
        return [next((s for key, s in self.scores.items() if key in text), 0.0) for text in passages]


def make_retriever(**options):
    retriever = HybridRetriever.__new__(HybridRetriever)
    retriever.top_k = 5
    retriever.evidence = EVIDENCE
    retriever.bm25 = Words()
    retriever.vectors = np.zeros((len(EVIDENCE), 2), dtype=np.float32)
    retriever.model = SimpleNamespace(encode=lambda texts, **_: np.zeros((len(texts), 2), dtype=np.float32))
    retriever.lay_index = options.get("lay_index")
    retriever.reranker = options.get("reranker")
    retriever.settings = SearchSettings()
    return retriever


class SearchManyTests(unittest.TestCase):
    def ids(self, retriever, *queries, **options):
        return [item.id for item in retriever.search_many(queries, question=queries[0], **options).evidence]

    def test_empty_explanations_are_never_returned(self):
        self.assertTrue(is_empty_explanation(EVIDENCE[0]))
        self.assertFalse(is_empty_explanation(EVIDENCE[4]))
        self.assertNotIn("476-note", self.ids(make_retriever(), "barang orang lain"))
        self.assertNotIn("476-note", self.ids(make_retriever(), "Apa isi Pasal 476?"))

    def test_named_article_comes_first_with_its_paragraph_and_a_few_others(self):
        found = self.ids(make_retriever(), "Apa isi Pasal 477 ayat (2)?")
        self.assertEqual(found[:2], ["477-2", "477-1"])
        self.assertLessEqual(len(found), 4)
        self.assertEqual(self.ids(make_retriever(), "Apa isi Pasal 486?")[0], "486")

    def test_unknown_article_is_not_replaced_by_another_one(self):
        self.assertEqual(self.ids(make_retriever(), "Apa isi Pasal 999 tentang barang?"), [])

    def test_everyday_wording_lifts_the_right_article(self):
        query = "motor pinjaman malah di-gadai"
        self.assertNotEqual(make_retriever().search_many([query], question=query).evidence[0].article, "486")
        found = make_retriever(lay_index=Lay()).search_many([query], question=query)
        self.assertEqual(found.evidence[0].article, "486")

    def test_reranker_orders_the_hits_and_reports_relevance(self):
        reranker = Reranker({"kekuasaannya": 0.8, "ternak": 0.3})
        result = make_retriever(reranker=reranker).search_many(["barang", "pencurian"], question="motor saya dijual")
        self.assertEqual(result.evidence[0].id, "486")
        self.assertEqual(result.relevance, 0.8)
        self.assertEqual(reranker.question, "motor saya dijual")
        self.assertIsNone(make_retriever().search_many(["barang"], question="barang").relevance)

    def test_reranker_also_reads_the_everyday_wording(self):
        reranker = Reranker({"digadaikan": 0.9, "ternak": 0.3})
        result = make_retriever(reranker=reranker, lay_index=Lay()).search_many(["barang"], question="motor saya")
        self.assertEqual(result.evidence[0].article, "486")
        self.assertTrue(any(text.endswith("Contoh: motor pinjaman digadaikan") for text in reranker.passages))
        self.assertNotIn("digadaikan", result.evidence[0].text)

    def test_broad_article_list_query_prefers_distinct_statute_articles(self):
        result = make_retriever().search_many(
            ["pencurian barang orang lain"],
            question="kalau pasal tentang pencurian ada di pasal berapa aja?",
            limit=3,
        )
        articles = [item.article for item in result.evidence]
        self.assertEqual(len(articles), len(set(articles)))
        self.assertTrue(all(item.record_type == "statute_article" for item in result.evidence))


if __name__ == "__main__":
    unittest.main()
