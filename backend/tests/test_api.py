"""Tests for the Flask API (bootstraps from the synthetic sample)."""

from __future__ import annotations

import pytest
from prevdengue.api import create_app


@pytest.fixture
def client():
    app = create_app()  # bootstraps + trains on the synthetic sample in tmp dir
    app.config.update(TESTING=True)
    return app.test_client()


def test_health_reports_model_loaded(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["data_source"] == "synthetic:sample"


def test_metrics_endpoint_exposes_holdout(client):
    body = client.get("/api/metrics").get_json()
    assert "holdout" in body and "r2" in body["holdout"]
    assert body["target"] == "casos_dengue"


def test_predict_happy_path(client):
    resp = client.post("/api/predict", json={"chuva": 140, "umidade": 90, "temp": 31})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert isinstance(body["cases"], int)
    assert body["level"] in {"normal", "attention", "critical"}
    assert body["model"]["data_source"] == "synthetic:sample"
    # Uncertainty band is present and brackets the point estimate.
    assert body["interval"]["low"] <= body["cases"] <= body["interval"]["high"]


def test_series_endpoint_returns_aligned_arrays(client):
    body = client.get("/api/series").get_json()
    assert len(body["weeks"]) == len(body["cases"]) == len(body["rainfall_mm"])
    assert body["data_source"].startswith(("real", "synthetic"))


def test_predict_rejects_empty_payload(client):
    resp = client.post("/api/predict", json={})
    assert resp.status_code == 400
    assert resp.get_json()["success"] is False


def test_predict_higher_climate_gives_higher_or_equal_risk(client):
    low = client.post("/api/predict", json={"chuva": 5, "umidade": 60, "temp": 26}).get_json()
    high = client.post("/api/predict", json={"chuva": 200, "umidade": 95, "temp": 32}).get_json()
    order = {"normal": 0, "attention": 1, "critical": 2}
    assert order[high["level"]] >= order[low["level"]]
