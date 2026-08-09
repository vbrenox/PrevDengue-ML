"""Flask REST API that serves the trained model.

Endpoints
---------
``GET  /health``        liveness + whether a model is loaded.
``GET  /api/metrics``   the honest metrics.json (or 404 if untrained).
``POST /api/predict``   ``{"chuva":.., "umidade":.., "temp":..}`` -> prediction.

Security / robustness
---------------------
* Debug is **off** unless ``PREVDENGUE_DEBUG=1`` (never ``debug=True`` hard-coded).
* Host/port/CORS origins come from the environment.
* The model is loaded once at startup. If none exists, the app bootstraps from
  the offline synthetic sample so a demo works out of the box, and says so via
  ``data_source`` — it never silently pretends synthetic numbers are real.
"""

from __future__ import annotations

import logging
from datetime import date

from flask import Flask, jsonify, request
from flask_cors import CORS

from . import config, data, model, sample

logger = logging.getLogger("prevdengue.api")

# Map the dashboard's short input keys to the model's canonical feature names.
_INPUT_ALIASES = {
    "chuva": "chuva_mm",
    "umidade": "umidade_pct",
    "temp": "temp_c",
    "semana": "semana_ano",
}


def _current_epi_week() -> int:
    """Week of year (1-53) for today — the seasonality default when unspecified."""
    return date.today().isocalendar().week


class _State:
    """Holds the loaded model, feature list and metrics for the app instance."""

    def __init__(self) -> None:
        self.model = None
        self.features = []
        self.metrics = None

    @property
    def ready(self) -> bool:
        return self.model is not None

    def load_or_bootstrap(self) -> None:
        try:
            self.model, self.features = model.load()
            self.metrics = model.load_metrics()
            logger.info("Loaded trained model (%s features).", len(self.features))
            return
        except FileNotFoundError:
            logger.warning("No trained model found — bootstrapping from synthetic sample.")

        try:
            df = data.load_dataset(prefer_real=True)
            source = "real:processed"
        except FileNotFoundError:
            df = sample.write_sample()
            source = "synthetic:sample"

        mdl, metrics, feats = model.train_serving(df, data_source=source)
        model.save(mdl, metrics)
        self.model, self.features, self.metrics = mdl, feats, metrics


def _thresholds(state: _State) -> dict:
    if state.metrics and "risk_thresholds" in state.metrics:
        return state.metrics["risk_thresholds"]
    return config.DEFAULT_RISK_THRESHOLDS


def _parse_inputs(payload: dict) -> dict:
    """Translate request keys to feature names and coerce to sensible numbers."""
    values = {}
    for key, value in (payload or {}).items():
        name = _INPUT_ALIASES.get(key, key)
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if name == "semana_ano":
            values[name] = min(53.0, max(1.0, number))  # epidemiological week
        else:
            values[name] = max(0.0, number)  # non-negative climate
    return values


def create_app() -> Flask:
    """Application factory.

    When the ``frontend/`` directory is present it is served at ``/`` so a single
    process (e.g. one container) delivers both the API and the dashboard on the
    same origin — no CORS, no hard-coded API URL.
    """
    serve_frontend = config.FRONTEND_DIR.is_dir()
    app = Flask(
        __name__,
        static_folder=str(config.FRONTEND_DIR) if serve_frontend else None,
        static_url_path="",
    )
    origins = config.env("PREVDENGUE_CORS_ORIGINS", "*")
    CORS(app, resources={r"/api/*": {"origins": origins.split(",")}})

    state = _State()
    state.load_or_bootstrap()

    if serve_frontend:

        @app.get("/")
        def index():
            return app.send_static_file("index.html")

    @app.get("/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "model_loaded": state.ready,
                "city": config.CITY_NAME,
                "data_source": (state.metrics or {}).get("data_source", "unknown"),
            }
        )

    @app.get("/api/metrics")
    def metrics():
        if not state.metrics:
            return jsonify({"error": "Model has not been trained yet."}), 404
        return jsonify(state.metrics)

    @app.get("/api/series")
    def series():
        """Return the real weekly rainfall/cases series backing the chart."""
        try:
            df = data.load_dataset(prefer_real=True)
        except FileNotFoundError:
            return jsonify({"error": "No dataset available."}), 404
        prefer_real = config.DATASET_PATH.exists()
        recent = df.tail(120)
        return jsonify(
            {
                "data_source": "real" if prefer_real else "synthetic:sample",
                "weeks": recent[config.WEEK_COLUMN].astype(int).tolist(),
                "rainfall_mm": recent["chuva_mm"].round(1).tolist(),
                "cases": recent[config.TARGET].astype(int).tolist(),
            }
        )

    @app.post("/api/predict")
    def predict():
        if not state.ready:
            return jsonify({"success": False, "error": "Model unavailable."}), 503

        values = _parse_inputs(request.get_json(silent=True) or {})

        # Seasonality is auto-filled from the calendar when the client omits it.
        if "semana_ano" in state.features and "semana_ano" not in values:
            values["semana_ano"] = _current_epi_week()

        if not any(name in values for name in config.CLIMATE_COLUMNS):
            return jsonify({"success": False, "error": "Provide chuva, umidade and temp."}), 400

        cases, low, high = model.prediction_interval(state.model, state.features, values)
        thresholds = _thresholds(state)
        level = model.classify_risk(cases, thresholds)

        logger.info("prediction=%s [%s-%s] level=%s inputs=%s", cases, low, high, level, values)
        return jsonify(
            {
                "success": True,
                "cases": cases,
                "cases_formatted": f"{cases:,}",
                "interval": {"low": low, "high": high},
                "level": level,
                "thresholds": thresholds,
                "inputs": {name: values.get(name) for name in state.features},
                "model": {
                    "type": (state.metrics or {}).get("model_type", "RandomForestRegressor"),
                    "data_source": (state.metrics or {}).get("data_source", "unknown"),
                    "r2": (state.metrics or {}).get("holdout", {}).get("r2"),
                },
            }
        )

    return app


def main() -> None:
    """CLI entry point: ``python -m prevdengue.api`` (dev server only)."""
    logging.basicConfig(level=logging.INFO)
    app = create_app()
    debug = config.env("PREVDENGUE_DEBUG", "0") == "1"
    host = config.env("PREVDENGUE_HOST", "127.0.0.1")
    port = int(config.env("PREVDENGUE_PORT", "5000"))
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    main()
