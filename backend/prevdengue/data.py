"""Data acquisition and preparation.

The pipeline joins two **public, official, no-key** data sources for Manaus:

* **InfoDengue** (https://info.dengue.mat.br) — weekly dengue notifications
  aggregated from Brazil's SINAN system, plus temperature/humidity.
* **NASA POWER** (https://power.larc.nasa.gov) — real daily meteorology
  (corrected precipitation, 2 m temperature, 2 m relative humidity).

Both are merged on the **epidemiological week** (``YYYYWW``) to produce a tidy
weekly table::

    semana_epi, chuva_mm, umidade_pct, temp_c, casos_dengue

There is **no fabricated data and no target leakage**: every explanatory column
comes from an independent meteorological source, never derived from the case
counts it is meant to predict.

Network access is required to fetch. When offline, use the clearly-labelled
synthetic sample (see :mod:`prevdengue.sample`) via :func:`load_dataset`.
"""

from __future__ import annotations

import io

import pandas as pd

from . import config

# NASA POWER uses -999 as its "missing value" sentinel.
_NASA_FILL = -999.0
_HTTP_TIMEOUT = 60  # seconds


def _require_requests():
    try:
        import requests  # noqa: WPS433 (import inside function is intentional)
    except ImportError as exc:  # pragma: no cover - requests is a hard dependency
        raise ImportError(
            "The 'requests' package is required to fetch remote data. "
            "Install it with `pip install requests`."
        ) from exc
    return requests


def epi_week_from_dates(dates: pd.Series) -> pd.Series:
    """Return the epidemiological week as an integer ``YYYYWW``.

    Uses the ISO calendar (week starting Monday). This is a documented, ~1-day
    approximation of the Brazilian epidemiological week (which starts Sunday);
    it keeps NASA POWER aligned with InfoDengue's ``SE`` field for weekly joins.
    """
    iso = dates.dt.isocalendar()
    return (iso["year"] * 100 + iso["week"]).astype(int)


# --------------------------------------------------------------------------- #
# InfoDengue — cases (SINAN) + temperature/humidity
# --------------------------------------------------------------------------- #
def fetch_infodengue(
    geocode: int = config.IBGE_GEOCODE,
    start_year: int = 2014,
    end_year: int = 2024,
    disease: str = "dengue",
) -> pd.DataFrame:
    """Fetch weekly notifications for one municipality from the InfoDengue API.

    Returns columns ``semana_epi`` and ``casos_dengue`` plus the API's own
    ``temp_c``/``umidade_pct`` (used only as a fallback if NASA POWER is
    unavailable). One request per year keeps each response small and robust.
    """
    requests = _require_requests()
    frames = []
    for year in range(start_year, end_year + 1):
        params = {
            "geocode": geocode,
            "disease": disease,
            "format": "csv",
            "ew_start": 1,
            "ew_end": 53,
            "ey_start": year,
            "ey_end": year,
        }
        resp = requests.get(config.INFODENGUE_URL, params=params, timeout=_HTTP_TIMEOUT)
        resp.raise_for_status()
        year_df = pd.read_csv(io.StringIO(resp.text))
        if not year_df.empty:
            frames.append(year_df)

    if not frames:
        raise RuntimeError(
            f"InfoDengue returned no rows for geocode {geocode} ({start_year}-{end_year})."
        )

    raw = pd.concat(frames, ignore_index=True)
    out = pd.DataFrame(
        {
            "semana_epi": raw["SE"].astype(int),
            "casos_dengue": pd.to_numeric(raw["casos"], errors="coerce"),
            "temp_c": pd.to_numeric(raw.get("tempmed"), errors="coerce"),
            "umidade_pct": pd.to_numeric(raw.get("umidmed"), errors="coerce"),
        }
    )
    return out.dropna(subset=["casos_dengue"]).sort_values("semana_epi").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# NASA POWER — real precipitation, temperature and humidity
# --------------------------------------------------------------------------- #
def fetch_nasa_power(
    latitude: float = config.LATITUDE,
    longitude: float = config.LONGITUDE,
    start_year: int = 2014,
    end_year: int = 2024,
) -> pd.DataFrame:
    """Fetch daily meteorology from NASA POWER and aggregate to epi weeks.

    Returns columns ``semana_epi``, ``chuva_mm`` (weekly total precipitation),
    ``temp_c`` and ``umidade_pct`` (weekly means).
    """
    requests = _require_requests()
    params = {
        "parameters": "PRECTOTCORR,T2M,RH2M",
        "community": "AG",
        "latitude": latitude,
        "longitude": longitude,
        "start": f"{start_year}0101",
        "end": f"{end_year}1231",
        "format": "JSON",
    }
    resp = requests.get(config.NASA_POWER_URL, params=params, timeout=_HTTP_TIMEOUT)
    resp.raise_for_status()
    payload = resp.json()["properties"]["parameter"]

    daily = pd.DataFrame(
        {
            "date": pd.to_datetime(list(payload["PRECTOTCORR"].keys()), format="%Y%m%d"),
            "chuva_mm": list(payload["PRECTOTCORR"].values()),
            "temp_c": list(payload["T2M"].values()),
            "umidade_pct": list(payload["RH2M"].values()),
        }
    )
    daily = daily.replace(_NASA_FILL, pd.NA).dropna()
    daily["semana_epi"] = epi_week_from_dates(daily["date"])

    weekly = (
        daily.groupby("semana_epi")
        .agg(
            chuva_mm=("chuva_mm", "sum"),
            temp_c=("temp_c", "mean"),
            umidade_pct=("umidade_pct", "mean"),
        )
        .reset_index()
    )
    return weekly.round({"chuva_mm": 1, "temp_c": 1, "umidade_pct": 1})


# --------------------------------------------------------------------------- #
# Dataset assembly
# --------------------------------------------------------------------------- #
def build_dataset(
    start_year: int = 2014,
    end_year: int = 2024,
    use_nasa_power: bool = True,
    save: bool = True,
) -> pd.DataFrame:
    """Build the merged weekly dataset from real sources and (optionally) save it.

    When ``use_nasa_power`` is True, precipitation/temperature/humidity come from
    NASA POWER; otherwise the pipeline falls back to InfoDengue's own climate
    fields (no precipitation available in that case).
    """
    config.ensure_dirs()
    cases = fetch_infodengue(start_year=start_year, end_year=end_year)

    if use_nasa_power:
        weather = fetch_nasa_power(start_year=start_year, end_year=end_year)
        merged = cases[["semana_epi", "casos_dengue"]].merge(weather, on="semana_epi", how="inner")
    else:
        merged = cases.copy()
        merged["chuva_mm"] = pd.NA  # no precipitation source in fallback mode

    columns = [config.WEEK_COLUMN, *config.CLIMATE_COLUMNS, config.TARGET]
    merged = merged[columns].dropna().sort_values(config.WEEK_COLUMN).reset_index(drop=True)

    if save:
        merged.to_csv(config.DATASET_PATH, index=False)
    return merged


def load_dataset(prefer_real: bool = True) -> pd.DataFrame:
    """Load the processed real dataset, falling back to the synthetic sample.

    Raises a clear error only if neither file exists. The returned frame always
    has the canonical columns ``semana_epi, chuva_mm, umidade_pct, temp_c,
    casos_dengue``.
    """
    if prefer_real and config.DATASET_PATH.exists():
        return pd.read_csv(config.DATASET_PATH)
    if config.SAMPLE_DATASET_PATH.exists():
        return pd.read_csv(config.SAMPLE_DATASET_PATH)
    if config.DATASET_PATH.exists():
        return pd.read_csv(config.DATASET_PATH)
    raise FileNotFoundError(
        "No dataset found. Run `make data` to download real data, "
        "or `make sample` to generate the offline synthetic sample."
    )


# --------------------------------------------------------------------------- #
# Optional extra signal: Rio Negro river level (ANA / HidroWeb)
# --------------------------------------------------------------------------- #
def prepare_river_levels(csv_path, save_to: object | None = None) -> pd.DataFrame:
    """Parse an ANA/HidroWeb 'Cotas' export into weekly mean river level.

    Kept as an optional, documented feature source (flood pulse of the Rio Negro
    is a plausible hydrological driver of vector breeding sites). Returns columns
    ``semana_epi`` and ``cota_rio``.
    """
    raw = pd.read_csv(csv_path, sep=";", skiprows=13, encoding="latin1")
    raw = raw[raw["NivelConsistencia"] == 2]  # keep only consistency-reviewed rows
    raw["Data"] = pd.to_datetime(raw["Data"], format="%d/%m/%Y")

    cota_cols = [f"Cota{day:02d}" for day in range(1, 32)]
    long = raw[["Data", *cota_cols]].melt(
        id_vars=["Data"], value_vars=cota_cols, var_name="day_col", value_name="cota"
    )
    long["day"] = long["day_col"].str.replace("Cota", "", regex=False).astype(int)
    long["real_date"] = pd.to_datetime(
        long["Data"].dt.strftime("%Y-%m-") + long["day"].astype(str),
        format="%Y-%m-%d",
        errors="coerce",
    )
    long = long.dropna(subset=["real_date", "cota"])
    long["semana_epi"] = epi_week_from_dates(long["real_date"])

    weekly = long.groupby("semana_epi")["cota"].mean().reset_index()
    weekly = weekly.rename(columns={"cota": "cota_rio"})
    if save_to is not None:
        weekly.to_csv(save_to, index=False)
    return weekly
