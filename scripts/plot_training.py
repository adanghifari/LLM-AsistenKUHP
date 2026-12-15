"""Plot train and validation losses saved by scripts/train.py."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="Path to training_log.json")
    parser.add_argument("--output", type=Path, default=Path("results/training_loss.png"))
    args = parser.parse_args()

    import matplotlib.pyplot as plt

    history = json.loads(args.log.read_text(encoding="utf-8"))
    train = [(item["step"], item["loss"]) for item in history if "loss" in item and "step" in item]
    valid = [(item["step"], item["eval_loss"]) for item in history if "eval_loss" in item and "step" in item]
    if not train:
        raise ValueError("Training log has no loss values")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot([step for step, _ in train], [loss for _, loss in train], marker="o", label="Train loss")
    if valid:
        ax.plot([step for step, _ in valid], [loss for _, loss in valid], marker="s", label="Validation loss")
    ax.set(xlabel="Step", ylabel="Loss", title="QLoRA training loss")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180)
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
