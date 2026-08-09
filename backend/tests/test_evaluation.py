"""Tests for baselines and honest model comparison."""

from __future__ import annotations

import pandas as pd
from prevdengue import baselines, config, evaluation, features, sample


def _small():
    return sample.generate(start_year=2021, end_year=2022, seed=3)


def test_seasonal_naive_predicts_week_means():
    df = features.add_seasonality(_small())
    X = df[[config.SEASONALITY_FEATURE]]
    y = df[config.TARGET]
    est = baselines.SeasonalNaiveRegressor().fit(X, y)
    preds = est.predict(X)
    assert len(preds) == len(y)
    # Unknown weeks fall back to the global mean.
    unknown = pd.DataFrame({config.SEASONALITY_FEATURE: [999]})
    assert est.predict(unknown)[0] == est.global_mean_


def test_mean_regressor_is_constant():
    y = pd.Series([10.0, 20.0, 30.0])
    est = baselines.MeanRegressor().fit(None, y)
    assert list(est.predict(range(3))) == [20.0, 20.0, 20.0]


def test_candidate_estimators_cover_expected_models():
    names = set(evaluation.candidate_estimators())
    assert {"seasonal_naive", "linear", "random_forest", "hist_gradient_boosting"} == names


def test_compare_models_reports_all_and_picks_best():
    report = evaluation.compare_models(_small())
    assert set(report["models"]) == set(evaluation.candidate_estimators())
    assert report["best_by_holdout_r2"] in report["models"]
    # Every model has an honest holdout R².
    for res in report["models"].values():
        assert "r2" in res["holdout"]
