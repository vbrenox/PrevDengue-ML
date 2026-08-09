"""Honest model comparison.

Trains several candidate models on the same features and the same honest
protocol (chronological hold-out + time-series cross-validation) and reports how
each does — including the **seasonal-naive baseline**. The point is intellectual
honesty: a model earns its place only by beating that baseline.

Candidates:
- ``seasonal_naive`` — historical mean by week-of-year (the baseline to beat).
- ``linear`` — standardised ridge regression (a simple parametric reference).
- ``random_forest`` — the interactive serving model (native uncertainty band).
- ``hist_gradient_boosting`` — a strong gradient-boosting competitor.
"""

from __future__ import annotations

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import baselines, config, features, model


def candidate_estimators() -> dict[str, callable]:
    """Return ``{name: factory}`` for every model in the comparison."""
    return {
        "seasonal_naive": lambda: baselines.SeasonalNaiveRegressor(config.SEASONALITY_FEATURE),
        "linear": lambda: make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "random_forest": model._new_model,
        "hist_gradient_boosting": lambda: HistGradientBoostingRegressor(
            max_depth=6, learning_rate=0.08, max_iter=300, random_state=config.RANDOM_STATE
        ),
    }


def compare_models(df: pd.DataFrame, test_size: float = config.TEST_SIZE) -> dict:
    """Score every candidate and return a comparison report.

    Uses the serving feature set (climate + seasonality) so the seasonal-naive
    baseline has its week-of-year column. The winner is chosen by hold-out R².
    """
    X, y, feature_names = features.build_feature_matrix(df, use_seasonality=True, lag=0)

    results = {
        name: model.score_estimator(factory, X, y, test_size)
        for name, factory in candidate_estimators().items()
    }
    best = max(results, key=lambda n: results[n]["holdout"]["r2"])

    return {
        "features": feature_names,
        "n_samples": int(len(X)),
        "test_size": test_size,
        "split": "chronological",
        "models": results,
        "best_by_holdout_r2": best,
    }
