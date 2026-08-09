"""Tests for the data helpers and the synthetic sample (no network required)."""

from __future__ import annotations

import pandas as pd

from prevdengue import config, data, sample


def test_sample_has_canonical_columns(sample_df):
    expected = {config.WEEK_COLUMN, *config.CLIMATE_COLUMNS, config.TARGET}
    assert expected.issubset(sample_df.columns)
    assert len(sample_df) > 100


def test_sample_is_deterministic():
    a = sample.generate(seed=1)
    b = sample.generate(seed=1)
    pd.testing.assert_frame_equal(a, b)


def test_sample_has_no_target_leakage(sample_df):
    """Climate must NOT be a deterministic function of same-week cases.

    Rain and same-week cases should be only weakly correlated (the causal link is
    lagged), unlike the original fabricated data where rain was derived directly
    from the case count.
    """
    corr = sample_df["chuva_mm"].corr(sample_df["casos_dengue"])
    assert abs(corr) < 0.95


def test_sample_cases_respond_to_lagged_rain(sample_df):
    """Cases should correlate positively with rain ~4 weeks earlier."""
    df = sample_df.sort_values(config.WEEK_COLUMN)
    lagged = df["chuva_mm"].shift(4)
    corr = lagged.corr(df["casos_dengue"])
    assert corr > 0.1


def test_epi_week_from_dates():
    # Mid-year dates map cleanly; the ISO year is used so the value is YYYYWW.
    weeks = data.epi_week_from_dates(pd.to_datetime(pd.Series(["2024-06-10", "2024-06-17"])))
    assert weeks.tolist() == [202424, 202425]


def test_epi_week_handles_iso_year_boundary():
    # 2024-12-30 is Monday of ISO week 1, 2025 -> the ISO year must roll over.
    week = data.epi_week_from_dates(pd.to_datetime(pd.Series(["2024-12-30"]))).iloc[0]
    assert week == 202501


def test_load_dataset_falls_back_to_sample():
    sample.write_sample()  # only the sample exists in the isolated tmp dir
    df = data.load_dataset(prefer_real=True)
    assert config.TARGET in df.columns
