# PrevDengue — common developer commands.
# Usage: make <target>   (run from the repository root)

PYTHON ?= python

.PHONY: help setup sample data train lag chart api test lint clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

setup:  ## Install the package with dev dependencies
	$(PYTHON) -m pip install -e ".[dev]"

sample:  ## Generate the offline SYNTHETIC sample dataset
	$(PYTHON) backend/scripts/make_sample.py

data:  ## Download REAL data (InfoDengue + NASA POWER) — needs internet
	$(PYTHON) backend/scripts/fetch_data.py

train:  ## Train the serving model and write metrics.json
	$(PYTHON) backend/scripts/train_model.py

lag:  ## Run the climate-lag experiment
	$(PYTHON) backend/scripts/tune_lag.py

chart:  ## Render the rainfall-vs-cases chart PNG
	$(PYTHON) backend/scripts/make_chart.py

api:  ## Run the development API server (http://127.0.0.1:5000)
	$(PYTHON) backend/scripts/run_api.py

test:  ## Run the test suite
	$(PYTHON) -m pytest -q

lint:  ## Byte-compile all sources as a lightweight lint
	$(PYTHON) -m compileall -q backend/prevdengue backend/scripts

clean:  ## Remove caches and regenerated artifacts
	rm -rf backend/artifacts backend/prevdengue.egg-info .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
