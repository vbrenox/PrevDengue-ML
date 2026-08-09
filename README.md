# PrevDengue

**Climate-informed dengue nowcasting for Manaus (Amazonas, Brazil).**

[![CI](https://github.com/salomaog2t/prevdengue/actions/workflows/ci.yml/badge.svg)](https://github.com/salomaog2t/prevdengue/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)

🌐 **English** · [Português](README.pt-BR.md)

PrevDengue is a decision-support prototype that estimates weekly dengue
notifications from meteorological conditions, to help public-health and civil-
defence teams anticipate epidemic pressure. It began as an MVP during the
**Rocket de Férias** program at **FPFtech Escola Tecnológica**, and has been
rebuilt around **real, public data** and **honest, reproducible metrics**.

<p align="center">
  <img src="docs/dashboard.png" width="900" alt="PrevDengue dashboard">
</p>

> ⚠️ **Academic prototype.** Predictions are illustrative and are **not** official
> epidemiological guidance. Dengue is genuinely hard to predict from climate
> alone — see [Honest metrics](#honest-metrics).

## Why this project is different

Most student dengue demos quietly invent their climate data. This one does not:

- **Real data, two official sources.** Case counts come from **InfoDengue**
  (Brazil's SINAN-based system); rainfall, temperature and humidity come from
  **NASA POWER**. They are merged by epidemiological week. No fabricated inputs.
- **No target leakage.** Every feature is meteorological or calendar-based —
  never derived from the case count it predicts.
- **Honest evaluation.** A chronological hold-out (train on the past, test on the
  future) plus time-series cross-validation, and an explicit comparison against a
  **seasonal-naive baseline** — a model earns its place only by beating that.
- **Uncertainty, not false precision.** Every prediction ships an 80% range from
  the spread across the forest's trees, shown in the dashboard and the PDF.
- **Fully reproducible & offline.** One command fetches real data; a clearly-
  labelled synthetic sample and vendored JS libraries (no CDN) let everything —
  pipeline, API and dashboard — run with no internet at all.

## Quickstart

### Option A — Docker (one command)

```bash
docker compose up          # builds, trains on the synthetic sample, serves everything
# then open http://localhost:5000/
```

### Option B — local (Python)

No internet or API keys needed — uses the labelled synthetic sample.

```bash
git clone https://github.com/salomaog2t/prevdengue.git
cd prevdengue
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
make setup            # install the package + dev tools
make sample           # generate the offline synthetic dataset
make train            # train the model, write artifacts/metrics.json
make api              # serve API + dashboard at http://127.0.0.1:5000
```

Open **http://127.0.0.1:5000/** — Flask serves the dashboard on the same origin as
the API. (You can also open `frontend/index.html` directly; it falls back to
calling the API on `localhost:5000`.)

## Using real data

```bash
make data             # download real InfoDengue + NASA POWER data (needs internet)
make train            # retrain on the real dataset
make chart            # optional: render the rainfall-vs-cases chart
```

`make data` writes `backend/data/processed/dengue_climate_manaus.csv`; `make
train` then trains on it automatically and records honest metrics.

## Honest metrics

The dashboard badge shows the **live** metric from `metrics.json`, and labels the
data source. Two very different numbers, kept distinct on purpose:

- **On the synthetic sample** the pipeline cleanly recovers the injected signal
  (high R²). That is a *sanity check of the code*, not a claim about the world —
  the badge marks it `demo (synthetic data)`.
- **On real data**, weekly dengue is only partly explained by climate. Expect a
  **modest, honest baseline** (early experiments landed around **R² ≈ 0.27**);
  seasonality and a ~4-week climate **lag** are what move the needle (run `make
  lag` to see the study). Reproduce the exact figure with `make data && make
  train` — it is written to `artifacts/metrics.json`, not hard-coded here.

This honesty is the point: an inflated R² is easy to fake and easy for a reviewer
to catch.

## How it works

The three climate variables drive the vector's biology:

| Variable | Unit | Biological role |
|----------|------|-----------------|
| Rainfall | mm | Creates standing-water breeding sites for *Aedes aegypti*. |
| Relative humidity | % | Raises adult-mosquito survival and dispersal. |
| Mean temperature | °C | Speeds the vector's development and viral replication. |

Add **seasonality** (week of year) and an optional **lag**, feed a
`RandomForestRegressor`, attach an **80% uncertainty band**, and classify the
result into a data-driven traffic-light (normal / attention / critical).

The random forest is not assumed to be best — it is **compared** against a
seasonal-naive baseline, ridge regression and gradient boosting on the same
honest protocol (`make` target `python backend/scripts/evaluate_models.py`):

<p align="center">
  <img src="docs/model-comparison.png" width="620" alt="Model comparison (synthetic sample)">
</p>

- Architecture & API reference → [`docs/architecture.md`](docs/architecture.md)
- Data sources & licensing → [`docs/data-sources.md`](docs/data-sources.md)
- Model card (intended use, limitations, ethics) → [`docs/model-card.md`](docs/model-card.md)

<p align="center">
  <img src="docs/sample-series.png" width="760" alt="Rainfall vs cases (synthetic sample)">
</p>

## Project structure

```
prevdengue/
├── backend/
│   ├── prevdengue/     config · data · features · model · baselines · evaluation · sample · api
│   ├── scripts/        CLI wrappers (fetch, train, tune_lag, evaluate_models, chart, api …)
│   ├── data/           raw · processed · sample (synthetic, committed)
│   └── tests/          pytest suite
├── frontend/           bilingual dashboard + vendored JS (no CDN)
├── docs/               architecture, data sources, model card, images
├── Dockerfile · docker-compose.yml       one-command run
├── pyproject.toml · requirements*.txt · Makefile · .pre-commit-config.yaml
├── .github/            CI workflow, issue/PR templates
└── README.md · README.pt-BR.md · CONTRIBUTING.md · CHANGELOG.md · CITATION.cff · LICENSE
```

## Tech stack

Python · Flask · scikit-learn · pandas · NumPy · joblib · Matplotlib · gunicorn ·
Docker · ruff · pytest · HTML5/CSS3/JS (ES6+) · Chart.js · jsPDF · GitHub Actions.

## Roadmap

- Exact Brazilian epidemiological-week alignment (currently ISO-week approximation).
- Integrate the Rio Negro flood-pulse (ANA/HidroWeb) as an extra feature.
- Serve the lagged forecasting model with rolling historical context.
- Add more municipalities via their IBGE geocodes.
- Explore count models (Poisson / negative-binomial) and conformal intervals.

## Acknowledgements

Built during the **Rocket de Férias** program at **FPFtech Escola Tecnológica**.
Data by **InfoDengue** (Fiocruz & FGV) and **NASA POWER** (NASA LaRC).

## License

[MIT](LICENSE). Model outputs are an academic prototype, not official
epidemiological guidance.
