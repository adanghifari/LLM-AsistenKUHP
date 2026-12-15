"""Inspect E5 similarity scores on the retrieval development set."""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.corpus import load_articles  # noqa: E402
from kuhp_assistant.retrieval import SemanticIndex  # noqa: E402


def main() -> None:
    cases_path = ROOT / "data" / "eval" / "dev_queries.jsonl"
    cases = [json.loads(line) for line in cases_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    index = SemanticIndex(load_articles())
    rows = []
    for case in cases:
        ranked = index.scores(case["question"])
        rows.append({
            "id": case["id"],
            "expected_ids": case["gold_evidence_ids"],
            "top": [{"score": round(score, 4), "id": article.id} for score, article in ranked[:3]],
        })
    target = ROOT / "results" / "semantic_dev_scores.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(f"{row['id']} expected={row['expected_ids']} top={row['top']}")
    print(f"Saved {target}")


if __name__ == "__main__":
    main()
