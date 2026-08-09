"""Tests for training, evaluation, persistence and risk classification."""

from __future__ import annotations

from prevdengue import config, model


def test_evaluate_returns_honest_metric_keys(sample_df):
    result = model.evaluate(sample_df, use_seasonality=True, lag=4)
    assert result["split"] == "chronological"
    assert isinstance(result["holdout"]["r2"], float)
    assert result["holdout"]["mae"] >= 0
    assert "cross_validation" in result


def test_train_save_load_roundtrip(sample_df):
    mdl, metrics, feats = model.train(sample_df, data_source="synthetic:test")
    model.save(mdl, metrics)

    loaded, loaded_feats = model.load()
    assert loaded_feats == feats
    stored = model.load_metrics()
    assert stored["data_source"] == "synthetic:test"
    assert stored["risk_thresholds"]["critical"] >= stored["risk_thresholds"]["attention"]


def test_predict_is_non_negative_integer(sample_df):
    mdl, _, feats = model.train(sample_df)
    value = model.predict(mdl, feats, {"chuva_mm": 120, "umidade_pct": 88, "temp_c": 30})
    assert isinstance(value, int) and value >= 0


def test_predict_clamps_missing_features_to_zero(sample_df):
    mdl, _, feats = model.train(sample_df)
    # No features supplied -> defaults to 0, still a valid non-negative prediction.
    assert model.predict(mdl, feats, {}) >= 0


def test_classify_risk_boundaries():
    thresholds = {"attention": 100, "critical": 300}
    assert model.classify_risk(50, thresholds) == "normal"
    assert model.classify_risk(100, thresholds) == "attention"
    assert model.classify_risk(300, thresholds) == "critical"


def test_risk_thresholds_are_ordered(sample_df):
    thresholds = model.compute_risk_thresholds(sample_df[config.TARGET])
    assert thresholds["attention"] <= thresholds["critical"]


def test_prediction_interval_brackets_point(sample_df):
    mdl, _, feats = model.train_serving(sample_df)
    values = {"chuva_mm": 150, "umidade_pct": 90, "temp_c": 30, "semana_ano": 8}
    point, low, high = model.prediction_interval(mdl, feats, values)
    assert 0 <= low <= point <= high
    assert all(isinstance(v, int) for v in (point, low, high))


def test_train_records_baseline_comparison(sample_df):
    _, metrics, _ = model.train_serving(sample_df)
    assert metrics["baseline"]["type"] == "seasonal_naive"
    assert "r2" in metrics["baseline"]["holdout"]
