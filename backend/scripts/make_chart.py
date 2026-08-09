#!/usr/bin/env python
"""Render the rainfall-vs-cases time series to a PNG artifact.

Uses whichever dataset is available (real preferred, sample otherwise) and
annotates the source in the subtitle so a synthetic chart is never mistaken
for real data.

Usage:
    python backend/scripts/make_chart.py
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # headless backend for CI/servers
import matplotlib.pyplot as plt  # noqa: E402

from prevdengue import config, data  # noqa: E402


def main() -> None:
    prefer_real = config.DATASET_PATH.exists()
    df = data.load_dataset(prefer_real=prefer_real)
    source = "real data (InfoDengue + NASA POWER)" if prefer_real else "SYNTHETIC sample"
    x = range(len(df))

    plt.style.use("dark_background")
    fig, ax1 = plt.subplots(figsize=(11, 5), dpi=150)
    fig.patch.set_facecolor("#1a1a20")
    ax1.set_facecolor("#1a1a20")

    ax1.bar(x, df["chuva_mm"], color="#00b4d8", alpha=0.5, label="Rainfall (mm)")
    ax1.set_xlabel("Epidemiological weeks (chronological)")
    ax1.set_ylabel("Rainfall (mm)", color="#00b4d8")
    ax1.tick_params(axis="y", labelcolor="#00b4d8")

    ax2 = ax1.twinx()
    ax2.plot(x, df["casos_dengue"], color="#ff4d4d", linewidth=2, label="Dengue cases")
    ax2.set_ylabel("Dengue notifications", color="#ff4d4d")
    ax2.tick_params(axis="y", labelcolor="#ff4d4d")

    ax1.set_title(
        f"Manaus — rainfall vs dengue cases\nsource: {source}",
        color="white",
        fontweight="bold",
    )

    config.ensure_dirs()
    fig.tight_layout()
    fig.savefig(config.CHART_PATH, facecolor=fig.get_facecolor())
    print(f"Saved chart -> {config.CHART_PATH}  (source: {source})")


if __name__ == "__main__":
    main()
