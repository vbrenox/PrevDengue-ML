# Architecture

PrevDengue is a small, modular system: a reproducible data/ML pipeline in Python,
a thin Flask API that serves a persisted model, and a static bilingual dashboard.

## Data & model pipeline

```mermaid
flowchart LR
    A[InfoDengue API<br/>weekly cases] --> C[merge on<br/>epidemiological week]
    B[NASA POWER API<br/>rain / temp / humidity] --> C
    C --> D[processed dataset<br/>data/processed/*.csv]
    D --> E[feature engineering<br/>seasonality + optional lags]
    E --> F[RandomForestRegressor<br/>chronological hold-out + CV]
    F --> G[artifacts/model.joblib]
    F --> H[artifacts/metrics.json<br/>honest R2 / MAE / thresholds]
    G --> I[Flask API]
    H --> I
    I --> J[Bilingual dashboard]
```

## Package layout

```
backend/prevdengue/         importable package
├── config.py               paths, geocode/lat-lon, feature contract, hyper-params
├── data.py                 fetch (InfoDengue + NASA POWER), merge, river parsing
├── features.py             seasonality + lag engineering (leakage-free)
├── model.py                train / evaluate / persist / predict / risk thresholds
├── sample.py               labelled SYNTHETIC generator (offline)
└── api.py                  Flask application factory

backend/scripts/            thin CLI wrappers (fetch, train, tune_lag, chart, api …)
backend/tests/              pytest suite (features, model, api, sample)
frontend/                   static dashboard (HTML/CSS/JS, Chart.js, jsPDF)
```

## API endpoints

| Method | Path           | Purpose                                            |
|--------|----------------|----------------------------------------------------|
| GET    | `/health`      | Liveness; whether a model is loaded; data source.  |
| GET    | `/api/metrics` | The honest `metrics.json` (R², MAE, CV, thresholds).|
| GET    | `/api/series`  | Real weekly rainfall/cases series for the chart.   |
| POST   | `/api/predict` | `{chuva, umidade, temp, semana?}` → cases + risk.  |

## Model design (and why the numbers are honest)

- **Serving model:** `RandomForestRegressor` over the three climate values a user
  can supply for a week (`chuva_mm`, `umidade_pct`, `temp_c`) **plus seasonality**
  (`semana_ano`, week-of-year). These are exactly the inputs the dashboard sends.
- **Evaluation:** a **chronological** hold-out (train on the past, test on the
  most recent weeks) — the fair way to measure a forecast — plus
  `TimeSeriesSplit` cross-validation for a stability band. Scores go to
  `metrics.json`; the dashboard reads them live instead of hard-coding a figure.
- **No target leakage:** every feature is a meteorological or calendar value.
  Nothing is derived from `casos_dengue`.
- **Research variant:** adding lagged climate (`--lag 4`) improves forecasting
  skill (see `scripts/tune_lag.py`) but needs historical context, so it is a
  documented study rather than the interactive serving model.

## Request sequence

The end-to-end request flow (browser → Flask → model → dashboard) is illustrated
in the sequence diagram:

<p align="center"><img src="Diagrama-Sequencia.png" width="820" alt="Sequence diagram"></p>
