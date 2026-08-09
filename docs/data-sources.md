# Data sources

PrevDengue joins two **public, official, no-key** data sources for Manaus
(Amazonas, Brazil), plus one optional hydrological source. Nothing is fabricated.

## 1. InfoDengue — dengue notifications (target)

- **What:** weekly dengue case counts aggregated from Brazil's SINAN system, by
  municipality, together with temperature and humidity summaries.
- **Endpoint:** `https://info.dengue.mat.br/api/alertcity`
- **Key parameters:** `geocode` (IBGE municipality code — Manaus = `1302603`),
  `disease=dengue`, `ew_start`/`ew_end` (epidemiological weeks), `ey_start`/`ey_end`
  (years), `format=csv`.
- **Columns used:** `SE` (epidemiological week `YYYYWW`) and `casos`. The API's own
  `tempmed`/`umidmed` are kept only as a fallback when NASA POWER is unavailable.
- **Attribution:** InfoDengue, Fundação Oswaldo Cruz (Fiocruz) & FGV.

## 2. NASA POWER — meteorology (features)

- **What:** real daily meteorology from satellite/reanalysis: corrected
  precipitation, 2 m temperature and 2 m relative humidity.
- **Endpoint:** `https://power.larc.nasa.gov/api/temporal/daily/point`
- **Parameters:** `PRECTOTCORR` (mm/day), `T2M` (°C), `RH2M` (%), a `latitude`/
  `longitude` point (Manaus ≈ `-3.10, -60.02`), a date range, `format=JSON`.
- **Aggregation:** daily values are rolled up to the epidemiological week —
  precipitation is **summed**, temperature and humidity are **averaged**.
- **Attribution:** NASA Langley Research Center (LaRC) POWER Project.

## 3. ANA / HidroWeb — Rio Negro river level (optional)

- **What:** daily river stage ("cota") of the Rio Negro at Manaus — a flood-pulse
  signal that plausibly affects vector breeding sites.
- **Format:** a semicolon-separated "Cotas" export (31 daily columns per month).
  `prevdengue.data.prepare_river_levels` melts it into a weekly mean.
- **Status:** optional extra feature, documented for future work.

## Joining on the epidemiological week

All sources are merged on the epidemiological week `YYYYWW`. NASA POWER daily
dates are converted with the **ISO calendar** (week starting Monday). This is a
documented ~1-day approximation of the Brazilian epidemiological week (which
starts Sunday); it keeps the weekly join simple and consistent. Refining this to
the exact Brazilian epi-week convention is a good future enhancement.

## Offline / synthetic sample

When there is no network access, the pipeline falls back to a **clearly-labelled
synthetic** sample (`backend/prevdengue/sample.py`). It is generated with the
correct causal direction (cases from lagged climate + seasonality + noise) and is
**never** presented as real data. See `backend/data/sample/README.md`.
