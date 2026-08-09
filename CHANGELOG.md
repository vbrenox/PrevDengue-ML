# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/) and the project follows
[Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026

First open-source, internationally-oriented release. This is a substantial,
honesty-focused rewrite of the original hackathon MVP.

### Added
- **Real, reproducible data pipeline** — fetches official weekly dengue
  notifications from **InfoDengue** and real meteorology (rainfall, temperature,
  humidity) from **NASA POWER**, merged by epidemiological week
  (`backend/prevdengue/data.py`).
- **Honest evaluation** — chronological hold-out split plus `TimeSeriesSplit`
  cross-validation; all scores written to `artifacts/metrics.json`.
- **Model persistence** — the API loads a saved model instead of retraining on
  every boot; risk thresholds are derived from the data distribution.
- **Clearly-labelled synthetic sample** for fully-offline runs and tests, with
  the correct causal direction (cases generated *from* climate, no leakage).
- **Bilingual dashboard (PT/EN)** with a language toggle; the accuracy badge and
  risk thresholds are read live from the model instead of being hard-coded.
- Python package layout, `pyproject.toml`, pinned dependencies, `Makefile`,
  test suite (`pytest`), GitHub Actions CI, `LICENSE` (MIT), `CONTRIBUTING`.

### Changed
- Flask API refactored into an application factory with `/health`,
  `/api/metrics`, `/api/series` and `/api/predict`; debug disabled by default and
  configuration read from environment variables.
- Documentation rewritten in English and Portuguese with transparent metrics and
  documented data sources.

### Removed / Fixed
- **Removed fabricated climate data with target leakage.** The previous
  `processar_sinan.py` invented temperature/humidity with `np.random` and derived
  rainfall from the case counts, producing an inflated R² (~0.95). This has been
  replaced by the real data pipeline and an honest, labelled synthetic sample.
- Removed the `Math.random()` front-end chart in favour of the real
  `/api/series` endpoint.
- Reconciled inconsistent accuracy claims (README R²=0.95 vs badge R²=0.89) —
  the dashboard now shows the real, current metric.
