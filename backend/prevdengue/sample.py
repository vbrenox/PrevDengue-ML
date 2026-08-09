"""Synthetic sample generator — FOR OFFLINE TESTING AND DEMOS ONLY.

.. warning::

   The data produced here is **100% synthetic**. It is NOT real epidemiological
   or meteorological data and must never be presented as such. Its only purposes
   are (a) letting the pipeline, API and test suite run without network access,
   and (b) giving the dashboard something to show in an offline demo.

To keep it *scientifically honest* the generator obeys the real causal
direction: weekly climate is drawn from seasonal Manaus-like distributions
first, and dengue cases are then generated **from lagged climate + seasonality +
noise**. Climate is never derived from cases, so there is no target leakage — the
same failure that this refactor set out to remove from the original demo.

Reproduce real data instead with ``python -m scripts.fetch_data``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

_LAG_WEEKS = 4


def generate(start_year: int = 2018, end_year: int = 2024, seed: int = 42) -> pd.DataFrame:
    """Return a synthetic weekly dataset with the canonical columns."""
    rng = np.random.default_rng(seed)

    weeks = [
        year * 100 + week
        for year in range(start_year, end_year + 1)
        for week in range(1, 53)
    ]
    week_of_year = np.array([w % 100 for w in weeks])

    # Wet-season index: peaks around epidemiological week 10 (Feb-Mar in Manaus).
    wet = 0.5 * (1 + np.cos((week_of_year - 10) / 52 * 2 * np.pi))

    chuva = np.clip(15 + 150 * wet + rng.normal(0, 18, len(weeks)), 0, None)
    umidade = np.clip(76 + 12 * wet + rng.normal(0, 3, len(weeks)), 55, 99)
    temp = np.clip(29 - 2.0 * wet + rng.normal(0, 0.8, len(weeks)), 24, 34)

    # Cases respond to BOTH current-week climate (so the interactive serving
    # model has signal) AND climate ~4 weeks earlier (so the lag study is
    # meaningful), plus an annual seasonal term. Coefficients are balanced so no
    # single feature dominates.
    chuva_lag = pd.Series(chuva).shift(_LAG_WEEKS).bfill().to_numpy()
    umid_lag = pd.Series(umidade).shift(_LAG_WEEKS).bfill().to_numpy()
    season = 0.5 * (1 + np.cos((week_of_year - 14) / 52 * 2 * np.pi))

    intensity = (
        30
        + 1.1 * chuva              # current rainfall
        + 3.0 * (umidade - 76)     # current humidity
        + 6.0 * (temp - 27)        # current temperature
        + 1.6 * chuva_lag          # rainfall ~4 weeks earlier
        + 2.0 * (umid_lag - 76)    # humidity ~4 weeks earlier
        + 220 * season             # annual seasonality
    )
    intensity = np.clip(intensity, 5, None)
    casos = rng.poisson(intensity)

    return pd.DataFrame(
        {
            config.WEEK_COLUMN: weeks,
            "chuva_mm": np.round(chuva, 1),
            "umidade_pct": np.round(umidade, 1),
            "temp_c": np.round(temp, 1),
            config.TARGET: casos.astype(int),
        }
    )


def write_sample(path=None) -> pd.DataFrame:
    """Generate the sample and persist it (defaults to config.SAMPLE_DATASET_PATH)."""
    config.ensure_dirs()
    df = generate()
    df.to_csv(path or config.SAMPLE_DATASET_PATH, index=False)
    return df
