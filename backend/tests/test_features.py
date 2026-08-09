"""Tests for feature engineering."""

from __future__ import annotations

from prevdengue import config, features


def test_base_features_are_climate_only(sample_df):
    X, y, names = features.build_feature_matrix(sample_df)
    assert names == config.CLIMATE_COLUMNS
    assert len(X) == len(y)
    assert not X.isnull().any().any()


def test_seasonality_adds_week_of_year(sample_df):
    X, _, names = features.build_feature_matrix(sample_df, use_seasonality=True)
    assert "semana_ano" in names
    assert X["semana_ano"].between(1, 53).all()


def test_lags_add_columns_and_drop_initial_rows(sample_df):
    X, _, names = features.build_feature_matrix(sample_df, lag=4)
    assert "chuva_mm_lag4" in names
    # 4 initial weeks are dropped because they have no history.
    assert len(X) == len(sample_df) - 4


def test_no_lagged_column_references_target(sample_df):
    _, _, names = features.build_feature_matrix(sample_df, use_seasonality=True, lag=4)
    assert all(config.TARGET not in name for name in names)
