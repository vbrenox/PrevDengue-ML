#!/usr/bin/env python
"""Compare candidate models honestly and save a report + chart.

Trains seasonal-naive, linear, random forest and gradient boosting on the same
features and protocol (chronological hold-out + time-series CV), prints a table,
and writes artifacts/comparison.json and artifacts/model_comparison.png.

Usage:
    python backend/scripts/evaluate_models.py
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from prevdengue import config, data, evaluation  # noqa: E402


def main() -> None:
    prefer_real = config.DATASET_PATH.exists()
    df = data.load_dataset(prefer_real=prefer_real)
    source = "real:processed" if prefer_real else "synthetic:sample"
    print(f"Comparing models on {len(df)} weeks from {source}...\n")

    report = evaluation.compare_models(df)
    report["data_source"] = source

    print(f"{'model':>24} | {'holdout R2':>10} | {'MAE':>8} | {'CV R2 mean':>10}")
    print("-" * 62)
    for name, res in report["models"].items():
        cv = res["cross_validation"]["r2_mean"]
        cv_str = f"{cv:.3f}" if cv is not None else "n/a"
        marker = "  <- best" if name == report["best_by_holdout_r2"] else ""
        h = res["holdout"]
        print(f"{name:>24} | {h['r2']:>10.3f} | {h['mae']:>8.1f} | {cv_str:>10}{marker}")

    config.ensure_dirs()
    with open(config.COMPARISON_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    # Bar chart of hold-out R² per model.
    names = list(report["models"])
    r2s = [report["models"][n]["holdout"]["r2"] for n in names]
    colors = ["#28a745" if n == report["best_by_holdout_r2"] else "#00b4d8" for n in names]

    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=150)
    fig.patch.set_facecolor("#1a1a20")
    ax.set_facecolor("#1a1a20")
    ax.bar(names, r2s, color=colors)
    ax.set_ylabel("Hold-out R²")
    ax.set_title(f"Model comparison — Manaus ({source})", color="white", fontweight="bold")
    ax.axhline(0, color="#646b7a", linewidth=0.8)
    plt.xticks(rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(config.COMPARISON_CHART_PATH, facecolor=fig.get_facecolor())

    print(f"\nBest by hold-out R²: {report['best_by_holdout_r2']}")
    print(f"Saved report -> {config.COMPARISON_PATH}")
    print(f"Saved chart  -> {config.COMPARISON_CHART_PATH}")


if __name__ == "__main__":
    main()
