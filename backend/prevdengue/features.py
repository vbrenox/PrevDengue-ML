"""Feature engineering.

Two optional, opt-in transformations on top of the raw climate columns:

* **Seasonality** — the week-of-year (1-53) captures the strong annual dengue
  cycle without leaking anything about the target.
* **Lags** — climate ``k`` weeks earlier, because there is a biological delay
  between favourable weather and reported cases (vector development + incubation
  + reporting). Lag experiments (see ``scripts/tune_lag.py``) point to ~4 weeks.

Every feature is a transformation of the *explanatory* variables or the calendar
only — never of :data:`prevdengue.config.TARGET`.
"""

from __future__ import annotations

from typing import List, Tuple

import pandas as pd

from . import config


def add_seasonality(df: pd.DataFrame, week_col: str = config.WEEK_COLUMN) -> pd.DataFrame:
    """Add ``semana_ano`` (week of year, 1-53) derived from ``YYYYWW``."""
    out = df.copy()
    out["semana_ano"] = out[week_col] % 100
    return out


def add_lags(df: pd.DataFrame, columns: List[str], lag: int = 4) -> Tuple[pd.DataFrame, List[str]]:
    """Add ``<col>_lag{lag}`` columns and return (frame, new column names).

    The frame must be sorted chronologically by the caller. Rows with no history
    (the first ``lag`` weeks) contain NaNs and should be dropped downstream.
    """
    out = df.copy()
    new_cols = []
    for col in columns:
        name = f"{col}_lag{lag}"
        out[name] = out[col].shift(lag)
        new_cols.append(name)
    return out, new_cols


def build_feature_matrix(
    df: pd.DataFrame,
    use_seasonality: bool = False,
    lag: int = 0,
) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
    """Return ``(X, y, feature_names)`` for the chosen configuration.

    * Base features are the climate columns (:data:`config.CLIMATE_COLUMNS`).
    * ``use_seasonality`` adds week-of-year.
    * ``lag > 0`` adds lagged climate features.

    The frame is sorted by epidemiological week first so lags are chronological.
    """
    frame = df.sort_values(config.WEEK_COLUMN).reset_index(drop=True)
    features = list(config.CLIMATE_COLUMNS)

    if use_seasonality:
        frame = add_seasonality(frame)
        features.append("semana_ano")

    if lag and lag > 0:
        frame, lag_cols = add_lags(frame, config.CLIMATE_COLUMNS, lag=lag)
        features.extend(lag_cols)

    frame = frame.dropna(subset=features + [config.TARGET]).reset_index(drop=True)
    X = frame[features]
    y = frame[config.TARGET]
    return X, y, features
