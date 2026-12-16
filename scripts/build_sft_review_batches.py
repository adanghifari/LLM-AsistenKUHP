"""Create four balanced human-review worklists while keeping each article together."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/sft/candidate/v1"
OUT = ROOT / "audit/sft_curation_v1/review_batches"
SEED = "kuhp-sft-human-review-batches-v1-2026-12-16"
SESSIONS = 4


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    rows = []
    for split in ("train", "valid", "test"):
        rows.extend(read_jsonl(CANDIDATE / f"{split}.jsonl"))
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[str(row["source_article"])].append(row)

    def article_key(article: str) -> str:
        return hashlib.sha256(f"{SEED}|{article}".encode("utf-8")).hexdigest()

    ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), article_key(item[0])))
    assigned: list[list[dict[str, Any]]] = [[] for _ in range(SESSIONS)]
    article_assignments: list[list[str]] = [[] for _ in range(SESSIONS)]
    for article, article_rows in ordered:
        target = min(range(SESSIONS), key=lambda index: (len(assigned[index]), len(article_assignments[index]), index))
        assigned[target].extend(article_rows)
        article_assignments[target].append(article)

    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "status": "review_worklists_ready_pending_human_review",
        "training_ready": False,
        "candidate_records": len(rows),
        "session_count": SESSIONS,
        "assignment_policy": "greedy balance by record count; all candidate records for one article stay with one review session",
        "seed": SEED,
        "sessions": [],
    }
    all_ids = []
    for index, session_rows in enumerate(assigned, 1):
        session_rows.sort(key=lambda row: (article_key(str(row["source_article"])), int(row["source_qna_row"])))
        session_name = f"session_{index:02d}"
        tasks = []
        for row in session_rows:
            tasks.append({
                "candidate_id": row["id"],
                "source_qna_row": row["source_qna_row"],
                "source_article": row["source_article"],
                "split": row["split"],
                "question": row["question"],
                "evidence_ids": row["evidence_ids"],
                "target_token_count": row["target_token_count"],
                "review_status": "pending_human_review",
            })
        path = OUT / f"{session_name}.jsonl"
        path.write_text(
            "".join(json.dumps(task, ensure_ascii=False, separators=(",", ":")) + "\n" for task in tasks),
            encoding="utf-8",
            newline="\n",
        )
        all_ids.extend(task["candidate_id"] for task in tasks)
        manifest["sessions"].append({
            "session": session_name,
            "record_count": len(tasks),
            "article_count": len(article_assignments[index - 1]),
            "candidate_ids": [task["candidate_id"] for task in tasks],
        })

    if len(all_ids) != len(set(all_ids)) or len(all_ids) != len(rows):
        raise SystemExit("Review worklist coverage is not exactly once per candidate")
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(
        {
            "status": manifest["status"],
            "candidate_records": len(rows),
            "sessions": [
                {"session": item["session"], "records": item["record_count"], "articles": item["article_count"]}
                for item in manifest["sessions"]
            ],
        },
        ensure_ascii=False,
        indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
