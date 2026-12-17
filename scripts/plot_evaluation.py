"""Plot paired base/finetuned metrics from evaluate_snapshot.py output."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


QUALITY_METRICS = [
    ("status_accuracy", "Status accuracy"),
    ("macro_category_status_accuracy", "Macro category status accuracy"),
    ("retrieval_gold_hit_rate_at_k", "Retrieval hit rate@k"),
    ("retrieval_gold_recall_at_k", "Retrieval recall@k"),
    ("retrieval_mrr_at_k", "Retrieval MRR@k"),
    ("citation_precision", "Citation precision"),
    ("citation_recall", "Citation recall"),
    ("answer_text_exact_match", "Exact answer text"),
    ("answer_text_token_f1", "Answer text word F1"),
    ("validation_failure_rate", "Validation failure rate (lower is better)"),
]
LATENCY_METRICS = [
    ("median_answer_latency_seconds", "Median latency"),
    ("p90_answer_latency_seconds", "P90 latency"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metrics", type=Path, help="Paired *_metrics.json from a frozen benchmark run")
    parser.add_argument("--output-dir", type=Path, default=Path("results/evaluation/plots"))
    args = parser.parse_args()

    metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
    required_modes = {"base", "finetuned"}
    if not required_modes.issubset(metrics):
        raise SystemExit("Metrics must contain both 'base' and 'finetuned'; baseline-only data cannot show a comparison.")

    import matplotlib.pyplot as plt
    import numpy as np

    args.output_dir.mkdir(parents=True, exist_ok=True)
    modes = ["base", "finetuned"]
    colors = ["#64748b", "#0f766e"]

    available_quality = [
        (key, label) for key, label in QUALITY_METRICS
        if all(metrics[mode].get(key) is not None for mode in modes)
    ]
    if available_quality:
        x = np.arange(len(available_quality))
        width = 0.36
        fig, ax = plt.subplots(figsize=(11, 5.5))
        for index, mode in enumerate(modes):
            values = [metrics[mode][key] for key, _ in available_quality]
            bars = ax.bar(x + (index - 0.5) * width, values, width, label=mode, color=colors[index])
            ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=8)
        ax.set_xticks(x, [label for _, label in available_quality], rotation=15, ha="right")
        ax.set_ylim(0, 1.12)
        ax.set_ylabel("Score")
        ax.set_title("RAG benchmark quality: base vs fine-tuned")
        ax.grid(axis="y", alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.output_dir / "quality_comparison.png", dpi=180)
        plt.close(fig)

    available_latency = [
        (key, label) for key, label in LATENCY_METRICS
        if all(metrics[mode].get(key) is not None for mode in modes)
    ]
    if available_latency:
        x = np.arange(len(available_latency))
        width = 0.36
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for index, mode in enumerate(modes):
            values = [metrics[mode][key] for key, _ in available_latency]
            bars = ax.bar(x + (index - 0.5) * width, values, width, label=mode, color=colors[index])
            ax.bar_label(bars, fmt="%.2fs", padding=3, fontsize=8)
        ax.set_xticks(x, [label for _, label in available_latency])
        ax.set_ylabel("Seconds")
        ax.set_title("Answer latency: base vs fine-tuned")
        ax.grid(axis="y", alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.output_dir / "latency_comparison.png", dpi=180)
        plt.close(fig)

    common_categories = sorted(
        set(metrics["base"].get("by_category", {}))
        & set(metrics["finetuned"].get("by_category", {}))
    )
    status_categories = [
        category for category in common_categories
        if metrics["base"]["by_category"][category].get("status_accuracy") is not None
        and metrics["finetuned"]["by_category"][category].get("status_accuracy") is not None
    ]
    if status_categories:
        x = np.arange(len(status_categories))
        width = 0.36
        fig, ax = plt.subplots(figsize=(max(9, len(status_categories) * 1.25), 5.5))
        for index, mode in enumerate(modes):
            values = [metrics[mode]["by_category"][category]["status_accuracy"] for category in status_categories]
            bars = ax.bar(x + (index - 0.5) * width, values, width, label=mode, color=colors[index])
            ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=8)
        ax.set_xticks(x, status_categories, rotation=35, ha="right")
        ax.set_ylim(0, 1.12)
        ax.set_ylabel("Status accuracy")
        ax.set_title("Routing accuracy by benchmark category")
        ax.grid(axis="y", alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.output_dir / "category_status_comparison.png", dpi=180)
        plt.close(fig)

    print(f"Saved evaluation plots to {args.output_dir}")


if __name__ == "__main__":
    main()
