"""Central configuration: paths, data sources, feature contract and model settings.

Everything that used to be a hard-coded magic number or a fragile ``../`` path
lives here, so the rest of the code stays declarative and the project can be run
from any working directory.
"""

from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths (resolved from this file, never from the current working directory)
# --------------------------------------------------------------------------- #
PACKAGE_DIR = Path(__file__).resolve().parent  # backend/prevdengue
BACKEND_DIR = PACKAGE_DIR.parent  # backend
REPO_ROOT = BACKEND_DIR.parent  # repository root

FRONTEND_DIR = REPO_ROOT / "frontend"
DATA_DIR = BACKEND_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLE_DIR = DATA_DIR / "sample"
ARTIFACTS_DIR = BACKEND_DIR / "artifacts"

# Canonical file locations produced/consumed by the pipeline.
DATASET_PATH = PROCESSED_DIR / "dengue_climate_manaus.csv"
SAMPLE_DATASET_PATH = SAMPLE_DIR / "dengue_climate_manaus_sample.csv"
MODEL_PATH = ARTIFACTS_DIR / "model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
CHART_PATH = ARTIFACTS_DIR / "series_chart.png"
COMPARISON_PATH = ARTIFACTS_DIR / "comparison.json"
COMPARISON_CHART_PATH = ARTIFACTS_DIR / "model_comparison.png"


def ensure_dirs() -> None:
    """Create the data/artifact directories if they do not exist yet."""
    for directory in (RAW_DIR, PROCESSED_DIR, SAMPLE_DIR, ARTIFACTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- #
# Study location — Manaus, Amazonas, Brazil
# --------------------------------------------------------------------------- #
CITY_NAME = "Manaus"
STATE = "AM"
IBGE_GEOCODE = 1302603  # 7-digit IBGE municipality code (InfoDengue key)
LATITUDE = -3.10  # NASA POWER point query
LONGITUDE = -60.02

# --------------------------------------------------------------------------- #
# Data-source endpoints (public, no API key required)
# --------------------------------------------------------------------------- #
INFODENGUE_URL = "https://info.dengue.mat.br/api/alertcity"
NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

# --------------------------------------------------------------------------- #
# Feature contract
# --------------------------------------------------------------------------- #
# The canonical (tidy) column names produced by the data pipeline.
TARGET = "casos_dengue"
CLIMATE_COLUMNS = ["chuva_mm", "umidade_pct", "temp_c"]
WEEK_COLUMN = "semana_epi"  # epidemiological week, YYYYWW (e.g. 202401)

# The interactive/serving contract: the three climate values a user can supply
# for a given week, plus seasonality (week-of-year, derived from the calendar).
# The richer research configuration (adding lags) is opt-in and documented in the
# README as the higher-accuracy forecasting variant.
SEASONALITY_FEATURE = "semana_ano"
SERVING_FEATURES = [*CLIMATE_COLUMNS, SEASONALITY_FEATURE]

# --------------------------------------------------------------------------- #
# Model hyper-parameters
# --------------------------------------------------------------------------- #
RANDOM_STATE = 42
TEST_SIZE = 0.2
N_ESTIMATORS = 300
MAX_DEPTH = 8  # cap depth to curb overfitting on a small series

# --------------------------------------------------------------------------- #
# Risk classification
# --------------------------------------------------------------------------- #
# Thresholds are DATA-DRIVEN: they are computed from the empirical distribution
# of weekly cases at training time (see model.compute_risk_thresholds) and stored
# in metrics.json. These defaults are only a fallback when no model is trained.
RISK_QUANTILES = (0.60, 0.85)  # attention >= p60, critical >= p85
DEFAULT_RISK_THRESHOLDS = {"attention": 150, "critical": 400}


def env(name: str, default: str) -> str:
    """Thin wrapper over ``os.environ`` so callers stay declarative."""
    return os.environ.get(name, default)
