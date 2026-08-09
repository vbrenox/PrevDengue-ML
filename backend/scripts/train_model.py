#!/usr/bin/env python
"""Train the model, evaluate it honestly, and persist model + metrics.

Loads the real processed dataset if present, otherwise the synthetic sample.
Writes artifacts/model.joblib and artifacts/metrics.json.

By default it trains the interactive SERVING model (climate + seasonality),
which matches what the dashboard can supply. ``--lag`` produces the research
variant, which is NOT servable interactively (it needs historical context) —
use it to study forecasting skill, not to back the API.

Usage:
    python backend/scripts/train_model.py                 # serving model
    python backend/scripts/train_model.py --lag 4         # research variant
"""

from __future__ import annotations

import argparse
import json

from prevdengue import config, data, model


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-seasonality", action="store_true", help="drop the week-of-year feature"
    )
    parser.add_argument(
        "--lag", type=int, default=0, help="research variant: add lagged climate features (weeks)"
    )
    args = parser.parse_args()

    prefer_real = config.DATASET_PATH.exists()
    df = data.load_dataset(prefer_real=prefer_real)
    source = "real:processed" if prefer_real else "synthetic:sample"
    print(f"Training on {len(df)} weeks from {source}...")

    mdl, metrics, features = model.train(
        df,
        use_seasonality=not args.no_seasonality,
        lag=args.lag,
        data_source=source,
    )
    model.save(mdl, metrics)

    print(f"Features: {features}")
    print(json.dumps({"holdout": metrics["holdout"], "cv": metrics["cross_validation"]}, indent=2))
    print(f"Saved model  -> {config.MODEL_PATH}")
    print(f"Saved metrics -> {config.METRICS_PATH}")


if __name__ == "__main__":
    main()
