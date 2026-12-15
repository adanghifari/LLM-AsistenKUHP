"""Ask a question in the terminal, with or without the language model."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from kuhp_assistant.engine import Assistant  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--mode", choices=["source_only", "base", "finetuned"], default="source_only")
    parser.add_argument("--semantic-threshold", type=float, default=0.82)
    args = parser.parse_args()
    generator = None
    if args.mode != "source_only":
        from kuhp_assistant.model import HFGenerator

        generator = HFGenerator(args.model, args.adapter)
    answer = Assistant(generator, semantic_threshold=args.semantic_threshold).ask(
        args.question, "base" if args.mode == "source_only" else args.mode
    )
    print(json.dumps(answer.as_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
