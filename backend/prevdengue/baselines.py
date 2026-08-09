"""Honest reference baselines.

A machine-learning model is only worth deploying if it beats a simple, sensible
baseline. For weekly dengue the obvious one is **seasonal-naive**: predict, for a
given epidemiological week, the historical average number of cases in that
week-of-year. If the fancy model cannot beat that, the honest thing is to say so.

Both estimators follow the scikit-learn ``fit``/``predict`` contract so they can
be dropped straight into the same evaluation harness as every other model.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


class SeasonalNaiveRegressor:
    """Predict the historical mean of the target for each week-of-year.

    Expects the seasonality column (``semana_ano``) to be present in ``X``.
    Unseen weeks fall back to the global training mean.
    """

    def __init__(self, week_column: str = config.SEASONALITY_FEATURE):
        self.week_column = week_column
        self.week_means_: dict = {}
        self.global_mean_: float = 0.0

    def fit(self, X: pd.DataFrame, y) -> SeasonalNaiveRegressor:
        weeks = np.asarray(X[self.week_column])
        y = np.asarray(y, dtype=float)
        self.global_mean_ = float(y.mean())
        self.week_means_ = {int(w): float(y[weeks == w].mean()) for w in np.unique(weeks)}
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        weeks = np.asarray(X[self.week_column])
        return np.array([self.week_means_.get(int(w), self.global_mean_) for w in weeks])


class MeanRegressor:
    """The most naive baseline: always predict the training mean."""

    def __init__(self):
        self.mean_: float = 0.0

    def fit(self, X, y) -> MeanRegressor:
        self.mean_ = float(np.asarray(y, dtype=float).mean())
        return self

    def predict(self, X) -> np.ndarray:
        return np.full(len(X), self.mean_)
