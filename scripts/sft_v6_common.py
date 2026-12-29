"""Paths, limits and text rules shared by the V6 SFT build, check and Colab steps.

Only the standard library and project modules without search dependencies are imported here, so the
Colab bundle can check the data without the retrieval stack.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from lay_eval_common import read_jsonl

ROOT = Path(__file__).resolve().parents[1]
V5_DIR = ROOT / "colab" / "kuhp-sft-v5-colab-handoff-883c24aa" / "data" / "sft" / "final" / "v5"
TEAM_TABLE = ROOT / "data" / "sft" / "source" / "v6" / "lay_qa_team_v1.jsonl"
CANDIDATE_DIR = ROOT / "data" / "sft" / "candidate" / "v6"
FINAL_DIR = ROOT / "data" / "sft" / "final" / "v6"
LAY_SUITES = (ROOT / "data" / "eval" / "lay_dev_v1.jsonl", ROOT / "data" / "eval" / "lay_final_v1.jsonl")

PROMPT_VERSION = "chat-v11"
V6_MAX_LENGTH = 3584
LOSS_MASK_MODE = "final_assistant_completion_only"
# Old benchmarks keep their questions out of training, but these articles may now be taught (D-25).
ALLOWED_BENCHMARK_ARTICLES = frozenset({"476", "478", "487", "494", "79", "262"})
# A sentence after the first, or a whole reason, repeated this often is filler.
FILLER_SENTENCE_REPEATS = 10
FILLER_REASON_REPEATS = 5
# A repeated reason is a template only when it is used for this many different articles.
TEMPLATE_REASON_ARTICLES = 3
# Char-ngram score at which a question counts as a near copy of an old benchmark question.
BENCHMARK_WORDING_LIMIT = 0.60
# A training question this close in wording to a lay test question is not allowed.
LAY_WORDING_LIMIT = 0.40

SENTENCE_RE = re.compile(r"(?<=[.?!])\s+(?=[A-Z\"(])")


def sentences(text: str) -> list[str]:
    return [part.strip() for part in SENTENCE_RE.split(text.strip()) if part.strip()]


def mask_articles(text: str) -> str:
    """Lowercase text with article references replaced by '#', so templates match across articles."""
    text = re.sub(r"\s+", " ", text.casefold())
    text = re.sub(
        r"\b(?:penjelasan )?pasal \d+[a-z]?(?: ayat \(\d+\)(?:,? (?:dan )?ayat \(\d+\))*)?(?: huruf [a-z])?(?: kuhp)?",
        "#",
        text,
    )
    return re.sub(r"#(?:(?:,| dan| serta)? #)*", "#", text).strip()


def test_questions() -> list[dict[str, Any]]:
    """Every lay test question with the articles it requires. Used only to keep tests out of training."""
    return [
        {"id": f"{case['id']}#{index}", "question": turn["question"],
         "articles": {article for group in turn["required_articles"] for article in group}}
        for path in LAY_SUITES
        for case in read_jsonl(path)
        for index, turn in enumerate(case["turns"], 1)
    ]
