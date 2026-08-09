"""Model training, evaluation, persistence and inference.

Design choices that keep the reported numbers *honest*:

* **Chronological holdout** — the last ``TEST_SIZE`` fraction of weeks is the
  test set. For a forecasting problem this is the fair way to measure skill;
  a random split would let the model peek at the future.
* **Time-series cross-validation** — ``TimeSeriesSplit`` gives a stability band
  (mean ± std) instead of a single lucky number.
* **Everything is logged** to ``metrics.json``: the frontend badge and the README
  read the real numbers from there instead of hard-coding a headline figure.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import TimeSeriesSplit

from . import baselines, config, features

# The interactive/serving configuration: the three climate values a user can
# supply for a given week, plus seasonality (week-of-year). Lags are excluded
# here because they require historical context the dashboard user does not have;
# they belong to the research variant (see scripts/tune_lag.py).
SERVING_KWARGS = {"use_seasonality": True, "lag": 0}


def _new_model() -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=config.N_ESTIMATORS,
        max_depth=config.MAX_DEPTH,
        random_state=config.RANDOM_STATE,
        n_jobs=-1,
    )


def compute_risk_thresholds(y: pd.Series) -> dict[str, float]:
    """Derive attention/critical thresholds from the empirical case distribution."""
    p_attention, p_critical = config.RISK_QUANTILES
    return {
        "attention": float(round(y.quantile(p_attention), 1)),
        "critical": float(round(y.quantile(p_critical), 1)),
    }


def classify_risk(cases: float, thresholds: dict[str, float]) -> str:
    """Map a predicted case count to ``normal`` / ``attention`` / ``critical``."""
    if cases >= thresholds["critical"]:
        return "critical"
    if cases >= thresholds["attention"]:
        return "attention"
    return "normal"


def _chronological_split(X: pd.DataFrame, y: pd.Series, test_size: float):
    n_test = max(1, int(round(len(X) * test_size)))
    split = len(X) - n_test
    return X.iloc[:split], X.iloc[split:], y.iloc[:split], y.iloc[split:]


def score_estimator(
    make_estimator, X: pd.DataFrame, y: pd.Series, test_size: float = config.TEST_SIZE
) -> dict:
    """Score any estimator factory on a chronological hold-out + time-series CV.

    ``make_estimator`` is a zero-arg callable returning a fresh, unfitted model,
    so each fold gets an independent instance. Returns ``{holdout, cross_validation}``.
    """
    X_train, X_test, y_train, y_test = _chronological_split(X, y, test_size)
    est = make_estimator()
    est.fit(X_train, y_train)
    preds = est.predict(X_test)

    holdout = {
        "r2": float(round(r2_score(y_test, preds), 4)),
        "mae": float(round(mean_absolute_error(y_test, preds), 2)),
        "rmse": float(round(root_mean_squared_error(y_test, preds), 2)),
    }

    # Stability band via time-series CV (guard against tiny datasets).
    n_splits = min(5, max(2, len(X) // 15))
    cv_scores = []
    if len(X) >= n_splits + 1:
        tscv = TimeSeriesSplit(n_splits=n_splits)
        for tr, te in tscv.split(X):
            m = make_estimator()
            m.fit(X.iloc[tr], y.iloc[tr])
            cv_scores.append(r2_score(y.iloc[te], m.predict(X.iloc[te])))
    cv = {
        "r2_mean": float(round(np.mean(cv_scores), 4)) if cv_scores else None,
        "r2_std": float(round(np.std(cv_scores), 4)) if cv_scores else None,
        "n_splits": len(cv_scores),
    }
    return {"holdout": holdout, "cross_validation": cv}


def evaluate(
    df: pd.DataFrame,
    use_seasonality: bool = False,
    lag: int = 0,
    test_size: float = config.TEST_SIZE,
) -> dict:
    """Train on the chronological training window and score on the future window.

    Returns a metrics dict (never touches the persisted model). Used by scripts
    and tests to report skill without side effects.
    """
    X, y, feature_names = features.build_feature_matrix(df, use_seasonality, lag)
    scored = score_estimator(_new_model, X, y, test_size)
    return {
        "features": feature_names,
        "n_samples": int(len(X)),
        "split": "chronological",
        "test_size": test_size,
        **scored,
    }


def train(
    df: pd.DataFrame,
    use_seasonality: bool = False,
    lag: int = 0,
    data_source: str = "unknown",
) -> tuple[RandomForestRegressor, dict, list[str]]:
    """Evaluate, then fit the final model on *all* data for deployment.

    Returns ``(model, metrics, feature_names)``. The metrics dict is
    JSON-serialisable and includes the honest holdout scores, CV band, risk
    thresholds and provenance.
    """
    metrics = evaluate(df, use_seasonality=use_seasonality, lag=lag)

    X, y, feature_names = features.build_feature_matrix(df, use_seasonality, lag)
    model = _new_model()
    model.fit(X, y)  # final model uses every observation

    metrics.update(
        {
            "model_type": "RandomForestRegressor",
            "target": config.TARGET,
            "city": config.CITY_NAME,
            "data_source": data_source,
            "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "risk_thresholds": compute_risk_thresholds(y),
            "feature_importances": {
                name: float(round(imp, 4))
                for name, imp in zip(feature_names, model.feature_importances_)
            },
        }
    )

    # Honest reference point: score the seasonal-naive baseline on the same split
    # so the model's added value is explicit (needs the seasonality feature).
    if config.SEASONALITY_FEATURE in feature_names:
        baseline = score_estimator(baselines.SeasonalNaiveRegressor, X, y)
        metrics["baseline"] = {"type": "seasonal_naive", "holdout": baseline["holdout"]}

    return model, metrics, feature_names


def train_serving(df: pd.DataFrame, data_source: str = "unknown"):
    """Train the interactive/serving model (climate + seasonality, no lag)."""
    return train(df, data_source=data_source, **SERVING_KWARGS)


def save(model: RandomForestRegressor, metrics: dict) -> None:
    """Persist the fitted model and its metrics side by side."""
    config.ensure_dirs()
    joblib.dump({"model": model, "features": metrics["features"]}, config.MODEL_PATH)
    with open(config.METRICS_PATH, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, ensure_ascii=False, indent=2)


def load() -> tuple[RandomForestRegressor, list[str]]:
    """Load the persisted model bundle. Raises if it has not been trained yet."""
    if not config.MODEL_PATH.exists():
        raise FileNotFoundError(f"No trained model at {config.MODEL_PATH}. Run `make train`.")
    bundle = joblib.load(config.MODEL_PATH)
    return bundle["model"], bundle["features"]


def load_metrics() -> dict | None:
    """Return the stored metrics dict, or ``None`` if the model is untrained."""
    if not config.METRICS_PATH.exists():
        return None
    with open(config.METRICS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def predict(
    model: RandomForestRegressor, feature_names: list[str], values: dict[str, float]
) -> int:
    """Predict weekly cases from a ``{feature: value}`` mapping.

    Missing features default to 0; extra keys are ignored. The result is clamped
    at 0 (negative case counts are meaningless).
    """
    row = [[float(values.get(name, 0.0)) for name in feature_names]]
    X = pd.DataFrame(row, columns=feature_names)
    prediction = model.predict(X)[0]
    return int(max(0, round(prediction)))


def prediction_interval(
    model: RandomForestRegressor,
    feature_names: list[str],
    values: dict[str, float],
    lower: float = 0.1,
    upper: float = 0.9,
) -> tuple[int, int, int]:
    """Return ``(point, low, high)`` case estimates with an uncertainty band.

    For a random forest the spread across individual trees gives a cheap,
    honest interval (the 10th–90th percentile by default). Non-ensemble models
    fall back to a point estimate with a zero-width band. All values are clamped
    at 0.
    """
    row = [[float(values.get(name, 0.0)) for name in feature_names]]
    X = pd.DataFrame(row, columns=feature_names)

    estimators = getattr(model, "estimators_", None)
    if estimators is not None:
        # Individual trees were fitted on arrays; pass numpy to avoid the
        # "feature names" warning and to stay fast.
        Xv = X.to_numpy()
        per_tree = np.array([est.predict(Xv)[0] for est in estimators])
        point = float(per_tree.mean())
        low = float(np.quantile(per_tree, lower))
        high = float(np.quantile(per_tree, upper))
    else:
        point = low = high = float(model.predict(X)[0])

    clamp = lambda v: int(max(0, round(v)))  # noqa: E731
    return clamp(point), clamp(low), clamp(high)
