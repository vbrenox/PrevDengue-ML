"""Shared pytest fixtures.

An autouse fixture redirects all data/artifact paths into a temporary directory
so tests never touch the real ``backend/data`` or ``backend/artifacts`` folders.
"""

from __future__ import annotations

import pytest

from prevdengue import config, sample


@pytest.fixture(autouse=True)
def _isolate_paths(tmp_path, monkeypatch):
    """Point every configured path at a throwaway tmp directory."""
    raw = tmp_path / "raw"
    processed = tmp_path / "processed"
    sample_dir = tmp_path / "sample"
    artifacts = tmp_path / "artifacts"

    monkeypatch.setattr(config, "RAW_DIR", raw)
    monkeypatch.setattr(config, "PROCESSED_DIR", processed)
    monkeypatch.setattr(config, "SAMPLE_DIR", sample_dir)
    monkeypatch.setattr(config, "ARTIFACTS_DIR", artifacts)
    monkeypatch.setattr(config, "DATASET_PATH", processed / "dataset.csv")
    monkeypatch.setattr(config, "SAMPLE_DATASET_PATH", sample_dir / "sample.csv")
    monkeypatch.setattr(config, "MODEL_PATH", artifacts / "model.joblib")
    monkeypatch.setattr(config, "METRICS_PATH", artifacts / "metrics.json")
    monkeypatch.setattr(config, "CHART_PATH", artifacts / "chart.png")
    config.ensure_dirs()
    yield


@pytest.fixture
def sample_df():
    """A small deterministic synthetic dataset."""
    return sample.generate(start_year=2020, end_year=2023, seed=7)
