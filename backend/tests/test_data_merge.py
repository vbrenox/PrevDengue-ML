"""Test the dataset merge logic without hitting the network (fetchers mocked)."""

from __future__ import annotations

import pandas as pd
from prevdengue import config, data


def test_build_dataset_merges_cases_and_weather_on_epi_week(monkeypatch):
    cases = pd.DataFrame(
        {
            "semana_epi": [202401, 202402, 202403],
            "casos_dengue": [100, 200, 300],
            "temp_c": [28.0, 28.5, 29.0],
            "umidade_pct": [80.0, 82.0, 84.0],
        }
    )
    # NASA POWER covers only two of the three weeks -> inner join keeps those two.
    weather = pd.DataFrame(
        {
            "semana_epi": [202402, 202403],
            "chuva_mm": [120.0, 45.0],
            "temp_c": [27.9, 29.1],
            "umidade_pct": [88.0, 79.0],
        }
    )
    monkeypatch.setattr(data, "fetch_infodengue", lambda **_: cases)
    monkeypatch.setattr(data, "fetch_nasa_power", lambda **_: weather)

    merged = data.build_dataset(save=False)

    assert list(merged.columns) == [config.WEEK_COLUMN, *config.CLIMATE_COLUMNS, config.TARGET]
    assert merged[config.WEEK_COLUMN].tolist() == [202402, 202403]
    # Rainfall comes from NASA POWER, cases from InfoDengue.
    assert merged.loc[merged["semana_epi"] == 202402, "chuva_mm"].iloc[0] == 120.0
    assert merged.loc[merged["semana_epi"] == 202402, "casos_dengue"].iloc[0] == 200
