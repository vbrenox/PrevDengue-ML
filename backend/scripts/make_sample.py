#!/usr/bin/env python
"""Generate the offline SYNTHETIC sample dataset.

The output is clearly-labelled synthetic data for tests and offline demos only
(see prevdengue/sample.py). It is not real epidemiological data.

Usage:
    python backend/scripts/make_sample.py
"""

from __future__ import annotations

from prevdengue import config, sample


def main() -> None:
    df = sample.write_sample()
    print(f"Wrote {len(df)} synthetic weeks -> {config.SAMPLE_DATASET_PATH}")
    print("NOTE: synthetic data — not for scientific or epidemiological use.")
    print(df.head())


if __name__ == "__main__":
    main()
