"""Generate verified training/validation curve plots and JSON summary from Colab run logs (V3-V6)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results" / "evaluation" / "training_curves"

RUNS = [
    {
        "version": "V3",
        "label": "V3 (132d6a58, T4, r=8, 2 mod)",
        "color": "#64748b",
        "log": ROOT / "colab/kuhp-sft-colab-handoff-132d6a58/audit/training_log.json",
        "cfg": ROOT / "colab/kuhp-sft-colab-handoff-132d6a58/audit/run_config.json",
        "adapter_cfg": ROOT / "colab/kuhp-sft-colab-handoff-132d6a58/best_adapter/adapter_config.json",
    },
    {
        "version": "V4",
        "label": "V4 (b4daf81b, A100, r=8, 2 mod)",
        "color": "#2563eb",
        "log": ROOT / "audit/sft_training_runs/kuhp-sft-v4-colab-b4daf81b/training_log.json",
        "cfg": ROOT / "audit/sft_training_runs/kuhp-sft-v4-colab-b4daf81b/run_config.json",
        "adapter_cfg": ROOT / "audit/sft_training_runs/kuhp-sft-v4-colab-b4daf81b/adapter_config.json",
    },
    {
        "version": "V5",
        "label": "V5 (883c24aa, A100, r=16, 7 mod)",
        "color": "#059669",
        "log": ROOT / "audit/sft_training_runs/kuhp-sft-v5-colab-883c24aa/training_log.json",
        "cfg": ROOT / "audit/sft_training_runs/kuhp-sft-v5-colab-883c24aa/run_config.json",
        "adapter_cfg": ROOT / "audit/sft_training_runs/kuhp-sft-v5-colab-883c24aa/adapter_config.json",
    },
    {
        "version": "V6",
        "label": "V6 (34977143, L4, r=16, 7 mod)",
        "color": "#dc2626",
        "log": ROOT / "audit/sft_training_runs/kuhp-sft-v6-colab-34977143/training_log.json",
        "cfg": ROOT / "audit/sft_training_runs/kuhp-sft-v6-colab-34977143/run_config.json",
        "adapter_cfg": ROOT / "audit/sft_training_runs/kuhp-sft-v6-colab-34977143/adapter_config.json",
    },
]


def ema(values: list[float], alpha: float = 0.08) -> np.ndarray:
    out = np.empty(len(values), dtype=np.float64)
    if not values:
        return out
    out[0] = values[0]
    for i in range(1, len(values)):
        out[i] = alpha * values[i] + (1.0 - alpha) * out[i - 1]
    return out


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "n/a"
    total = int(round(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}j {m:02d}m {s:02d}d" if h else f"{m}m {s:02d}d"


def load_run(spec: dict[str, Any]) -> dict[str, Any]:
    hist = json.loads(spec["log"].read_text(encoding="utf-8"))
    cfg = json.loads(spec["cfg"].read_text(encoding="utf-8"))
    train_pts = [x for x in hist if "loss" in x and "eval_loss" not in x]
    eval_pts = [x for x in hist if "eval_loss" in x]
    final_pt = next((x for x in reversed(hist) if "train_runtime" in x), {})

    best_eval = min(eval_pts, key=lambda x: float(x["eval_loss"]))
    dm = cfg.get("data_and_model", {})
    tr = cfg.get("trainer", {})
    hw = cfg.get("hardware", {})
    adapter_cfg = json.loads(spec["adapter_cfg"].read_text(encoding="utf-8")) if spec["adapter_cfg"].is_file() else {}
    return {
        "spec": spec,
        "train_pts": train_pts,
        "eval_pts": eval_pts,
        "summary": {
            "version": spec["version"],
            "run_id": cfg.get("run_id"),
            "status": cfg.get("status"),
            "gpu": hw.get("gpu_name") or hw.get("device_name"),
            "train_records": dm.get("train_records"),
            "valid_records": dm.get("valid_records"),
            "max_length": cfg.get("arguments", {}).get("max_length"),
            "loss_mask_mode": dm.get("loss_mask_mode") or "assistant_only",
            "lora_r": adapter_cfg.get("r"),
            "lora_alpha": adapter_cfg.get("lora_alpha"),
            "lora_target_modules": sorted(adapter_cfg.get("target_modules", [])),
            "total_steps": tr.get("global_step") or (train_pts[-1]["step"] if train_pts else None),
            "best_global_step": tr.get("best_global_step") or best_eval.get("step"),
            "initial_train_loss": round(float(train_pts[0]["loss"]), 6),
            "final_step_train_loss": round(float(train_pts[-1]["loss"]), 6),
            "mean_train_loss": round(float(final_pt["train_loss"]), 6) if "train_loss" in final_pt else None,
            "best_eval_loss": round(float(best_eval["eval_loss"]), 6),
            "best_eval_token_accuracy": round(float(best_eval.get("eval_mean_token_accuracy", 0.0)), 6),
            "final_train_token_accuracy": round(float(train_pts[-1].get("mean_token_accuracy", 0.0)), 6),
            "train_runtime_seconds": round(float(final_pt["train_runtime"]), 2) if "train_runtime" in final_pt else None,
            "train_runtime_human": format_duration(final_pt.get("train_runtime")),
            "eval_checkpoints": [
                {
                    "step": int(ep["step"]),
                    "epoch": round(float(ep["epoch"]), 4),
                    "eval_loss": round(float(ep["eval_loss"]), 6),
                    "eval_mean_token_accuracy": round(float(ep.get("eval_mean_token_accuracy", 0.0)), 6),
                }
                for ep in eval_pts
            ],
        },
    }


def plot_v6_detail(v6: dict[str, Any], out_path: Path) -> None:
    tpts = v6["train_pts"]
    epts = v6["eval_pts"]
    s = v6["summary"]

    steps = [int(p["step"]) for p in tpts]
    losses = [float(p["loss"]) for p in tpts]
    accs = [float(p["mean_token_accuracy"]) * 100.0 for p in tpts]
    lrs = [float(p["learning_rate"]) * 1e5 for p in tpts]
    gnorms = [float(p["grad_norm"]) if not math.isnan(float(p["grad_norm"])) else np.nan for p in tpts]

    eval_steps = [int(p["step"]) for p in epts]
    eval_losses = [float(p["eval_loss"]) for p in epts]
    eval_accs = [float(p["eval_mean_token_accuracy"]) * 100.0 for p in epts]

    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.edgecolor": "#cbd5e1",
            "axes.grid": True,
            "grid.color": "#e2e8f0",
            "grid.linestyle": "--",
            "grid.alpha": 0.8,
        }
    )

    fig, axes = plt.subplots(3, 1, figsize=(11, 11.5), dpi=180, sharex=True)
    fig.patch.set_facecolor("white")

    # Panel 1: Loss
    ax = axes[0]
    ax.plot(steps, losses, color="#fca5a5", linewidth=0.9, alpha=0.7, label="Train loss (per step)")
    ax.plot(steps, ema(losses, 0.08), color="#dc2626", linewidth=2.2, label="Train loss (EMA α=0,08)")
    ax.plot(
        eval_steps,
        eval_losses,
        color="#1d4ed8",
        marker="o",
        markersize=6,
        linewidth=2.0,
        label="Validation loss (tiap 100 step)",
    )
    best_step = int(s["best_global_step"])
    best_val = float(s["best_eval_loss"])
    ax.axvline(best_step, color="#15803d", linestyle=":", linewidth=1.6, alpha=0.9)
    ax.scatter([best_step], [best_val], color="#15803d", s=90, zorder=6, label=f"Best adapter (step {best_step}: {best_val:.4f})")
    ax.annotate(
        f"Best step {best_step}\nval_loss = {best_val:.4f}",
        xy=(best_step, best_val),
        xytext=(best_step - 215, best_val + 0.42),
        fontsize=9.5,
        fontweight="bold",
        color="#166534",
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "#f0fdf4", "edgecolor": "#86efac"},
        arrowprops={"arrowstyle": "->", "color": "#15803d", "lw": 1.3},
    )
    ax.set_ylabel("Loss")
    ax.set_ylim(0.0, 2.15)
    ax.set_title("1. Penurunan Training Loss & Validation Loss — Fine-Tuning V6 (Qwen3-4B QLoRA)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.95)

    # Panel 2: Mean Token Accuracy
    ax = axes[1]
    ax.plot(steps, accs, color="#86efac", linewidth=0.9, alpha=0.65, label="Train token accuracy (per step)")
    ax.plot(steps, ema(accs, 0.08), color="#059669", linewidth=2.2, label="Train token accuracy (EMA)")
    ax.plot(
        eval_steps,
        eval_accs,
        color="#1d4ed8",
        marker="s",
        markersize=5.5,
        linewidth=2.0,
        label="Validation token accuracy",
    )
    ax.axvline(best_step, color="#15803d", linestyle=":", linewidth=1.4, alpha=0.8)
    ax.set_ylabel("Token Accuracy (%)")
    ax.set_ylim(68, 100)
    ax.set_title("2. Perkembangan Mean Token Accuracy (Completion-Only)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.95)

    # Panel 3: Learning Rate & Gradient Norm
    ax = axes[2]
    ax.plot(steps, gnorms, color="#94a3b8", linewidth=0.9, alpha=0.65, label="Gradient norm (per step)")
    ax.plot(steps, ema([g if not np.isnan(g) else 0.0 for g in gnorms], 0.08), color="#475569", linewidth=1.8, label="Gradient norm (EMA)")
    ax.set_ylabel("Gradient Norm", color="#334155")
    ax.set_xlabel("Optimizer Step (2 Epoch = 744 Step; Batch 1 × Grad Accum 8)")
    ax.set_title("3. Stabilitas Gradient Norm & Jadwal Learning Rate (Warmup + Linear Decay)")

    ax_lr = ax.twinx()
    ax_lr.grid(False)
    ax_lr.plot(steps, lrs, color="#d97706", linewidth=2.0, linestyle="--", label="Learning rate (×10⁻⁵)")
    ax_lr.set_ylabel("Learning Rate (×10⁻⁵)", color="#b45309")
    ax_lr.tick_params(axis="y", labelcolor="#b45309")

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax_lr.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right", frameon=True, facecolor="white", framealpha=0.95)

    fig.suptitle(
        "Kurva Training Qwen3-4B QLoRA V6 (Run 34977143 · NVIDIA L4 · LoRA r=16/α=32 · 2.975 Train / 410 Valid)",
        fontsize=12.5,
        fontweight="bold",
        y=0.985,
    )
    fig.text(
        0.5,
        0.008,
        f"Sumber: audit/sft_training_runs/kuhp-sft-v6-colab-34977143/training_log.json | "
        f"Durasi: {s['train_runtime_human']} | Train loss awal→akhir: {s['initial_train_loss']:.4f}→{s['final_step_train_loss']:.4f} | "
        f"Best val loss: {s['best_eval_loss']:.4f} (step {best_step}, val acc {s['best_eval_token_accuracy']*100:.2f}%)",
        ha="center",
        fontsize=8.5,
        color="#475569",
    )
    fig.tight_layout(rect=(0.0, 0.025, 1.0, 0.965))
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_v3_to_v6_comparison(loaded_runs: list[dict[str, Any]], out_path: Path) -> None:
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.edgecolor": "#cbd5e1",
            "axes.grid": True,
            "grid.color": "#e2e8f0",
            "grid.linestyle": "--",
            "grid.alpha": 0.8,
        }
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), dpi=180)
    fig.patch.set_facecolor("white")

    # Left: Smoothed Train Loss vs Epoch (0 -> 2.0)
    for run in loaded_runs:
        spec = run["spec"]
        tpts = run["train_pts"]
        epochs = [float(p["epoch"]) for p in tpts]
        losses = [float(p["loss"]) for p in tpts]
        ax1.plot(epochs, ema(losses, 0.08), color=spec["color"], linewidth=2.1, label=spec["label"])
    ax1.set_title("Perbandingan Kurva Training Loss (EMA) V3–V6")
    ax1.set_xlabel("Epoch (0 → 2,0)")
    ax1.set_ylabel("Training Loss (Assistant/Completion-Only)")
    ax1.set_xlim(0.0, 2.02)
    ax1.set_ylim(0.0, 2.15)
    ax1.legend(loc="upper right", fontsize=8.8, frameon=True, facecolor="white", framealpha=0.95)

    # Right: Best Validation Loss & Token Accuracy Bar Comparison
    versions = [r["summary"]["version"] for r in loaded_runs]
    best_vals = [float(r["summary"]["best_eval_loss"]) for r in loaded_runs]
    best_accs = [float(r["summary"]["best_eval_token_accuracy"]) * 100.0 for r in loaded_runs]
    colors = [r["spec"]["color"] for r in loaded_runs]

    x = np.arange(len(versions))
    bars = ax2.bar(x, best_vals, width=0.52, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
    ax2.set_xticks(x)
    ax2.set_xticklabels(
        [
            f"{r['summary']['version']}\n(step {r['summary']['best_global_step']})"
            for r in loaded_runs
        ]
    )
    ax2.set_ylabel("Best Validation Loss (lebih rendah lebih baik)")
    ax2.set_ylim(0.0, 0.60)
    ax2.set_title("Best Validation Loss & Validation Token Accuracy (V3–V6)")

    for bar, val, acc in zip(bars, best_vals, best_accs):
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0,
            val + 0.015,
            f"{val:.4f}\n({acc:.2f}% acc)",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color="#0f172a",
        )

    fig.suptitle(
        "Evolusi Fine-Tuning Qwen3-4B QLoRA Asisten KUHP — Iterasi V3 hingga V6",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.012,
        "Catatan metodologi: V1/V2 tidak digabung ke grafik loss ini karena memakai konteks 1.024 token & masking berbeda.\n"
        "Tiap versi V3–V6 memakai set validasi bertahap yang berbeda sehingga angka loss mencerminkan konvergensi per eksperimen.",
        ha="center",
        fontsize=8.5,
        color="#475569",
    )
    fig.tight_layout(rect=(0.0, 0.065, 1.0, 0.94))
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    loaded = [load_run(spec) for spec in RUNS]

    v6 = next(r for r in loaded if r["summary"]["version"] == "V6")
    v6_png = OUT_DIR / "v6_34977143_training_curve.png"
    cmp_png = OUT_DIR / "v3_to_v6_loss_comparison.png"
    summary_json = OUT_DIR / "v3_to_v6_metrics_summary.json"

    plot_v6_detail(v6, v6_png)
    plot_v3_to_v6_comparison(loaded, cmp_png)

    payload = {
        "schema_version": 1,
        "note": (
            "Extracted directly from Colab training_log.json and run_config.json for V3-V6. "
            "V1/V2 are archived separately due to different 1,024-token context and loss masking."
        ),
        "runs": [r["summary"] for r in loaded],
        "artifacts": [
            str(v6_png.relative_to(ROOT).as_posix()),
            str(cmp_png.relative_to(ROOT).as_posix()),
        ],
    }
    summary_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("GENERATED:", v6_png)
    print("GENERATED:", cmp_png)
    print("GENERATED:", summary_json)


if __name__ == "__main__":
    main()
