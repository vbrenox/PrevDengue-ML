# Model Card — PrevDengue

A short, honest model card following the spirit of Mitchell et al. (2019).

## Model details
- **Task:** weekly regression — estimate dengue notifications for a municipality
  from meteorological conditions.
- **Architecture:** `RandomForestRegressor` (scikit-learn) for serving, chosen for
  a good accuracy/robustness trade-off and a native uncertainty band (spread
  across trees). Compared against a seasonal-naive baseline, ridge regression and
  gradient boosting (`scripts/evaluate_models.py`).
- **Serving features:** weekly rainfall (`chuva_mm`), relative humidity
  (`umidade_pct`), mean temperature (`temp_c`), and week-of-year (`semana_ano`).
- **Research variant:** adds ~4-week lagged climate, which improves forecasting
  skill but needs historical context (not exposed interactively).
- **Version / provenance:** see `artifacts/metrics.json` (`trained_at`,
  `data_source`, feature importances) produced by each training run.

## Intended use
- **Primary:** an educational / decision-support **prototype** illustrating how
  climate relates to dengue incidence, and a template for reproducible epi-ML.
- **Users:** students, researchers, and public-health teams exploring the method.
- **Out of scope:** this is **not** a validated clinical or operational forecast.
  Do not use it as the sole basis for resource allocation or public messaging.

## Training data
- **Cases:** InfoDengue (SINAN-based), weekly, by IBGE municipality.
- **Weather:** NASA POWER (daily rainfall/temperature/humidity → weekly).
- Merged on the epidemiological week. See [`data-sources.md`](data-sources.md).
- **No fabricated inputs; no target leakage** — every feature is meteorological or
  calendar-based, never derived from the case count.

## Metrics
- Reported with a **chronological hold-out** (train on the past, test on the most
  recent weeks) plus `TimeSeriesSplit` cross-validation. The live figures are in
  `artifacts/metrics.json`; the comparison table is in `artifacts/comparison.json`.
- **Honesty note:** on real data, weekly dengue is only partly explained by
  climate. Expect a **modest** hold-out R² (early experiments ≈ 0.27), and only a
  small margin over the seasonal-naive baseline. That margin — not a headline
  R² — is the honest measure of the model's value.

## Limitations
- Climate is one driver among many (population immunity, serotype dynamics,
  interventions, mobility, reporting delays) that the model does not see.
- The epidemiological week uses an ISO-week approximation (~1 day off the
  Brazilian convention).
- Trained per-municipality (default Manaus); transfer to other cities is untested.
- The committed sample data is **synthetic** and for testing only.

## Ethical considerations
- Dengue predictions can influence public health decisions. Overconfident or
  wrong forecasts can misallocate scarce resources. The dashboard therefore shows
  an **uncertainty band** and a prominent "not official guidance" disclaimer, and
  the project refuses to inflate its accuracy.
- Data is aggregate and contains no personal information.

## How to reproduce
```bash
make data      # real InfoDengue + NASA POWER
make train     # writes artifacts/metrics.json
make lag       # lag study
python backend/scripts/evaluate_models.py   # model comparison
```
