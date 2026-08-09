#!/usr/bin/env python
"""Experiment: how does the climate lag affect honest holdout skill?

Reproduces the lag-tuning study on whichever dataset is available, using the
chronological holdout (not a random split), so the comparison is fair.

Usage:
    python backend/scripts/tune_lag.py
"""

from __future__ import annotations

from prevdengue import config, data, model


def main() -> None:
    prefer_real = config.DATASET_PATH.exists()
    df = data.load_dataset(prefer_real=prefer_real)
    source = "real:processed" if prefer_real else "synthetic:sample"
    print(f"Lag study on {len(df)} weeks from {source} (seasonality on):\n")

    print(f"{'lag (weeks)':>12} | {'holdout R2':>10} | {'CV R2 mean':>10}")
    print("-" * 40)
    for lag in [0, 2, 3, 4, 5, 6, 8]:
        result = model.evaluate(df, use_seasonality=True, lag=lag)
        cv_mean = result["cross_validation"]["r2_mean"]
        cv_str = f"{cv_mean:.3f}" if cv_mean is not None else "  n/a"
        print(f"{lag:>12} | {result['holdout']['r2']:>10.3f} | {cv_str:>10}")


if __name__ == "__main__":
    main()
