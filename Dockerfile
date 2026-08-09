# PrevDengue — single-container image serving the API and the dashboard.
#
#   docker build -t prevdengue .
#   docker run -p 5000:5000 prevdengue
#   open http://localhost:5000/
#
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PREVDENGUE_HOST=0.0.0.0 \
    PREVDENGUE_PORT=5000

WORKDIR /app

# Install the package (scientific wheels are prebuilt on PyPI — no build tools needed).
COPY pyproject.toml requirements.txt requirements-dev.txt ./
COPY backend/ ./backend/
COPY frontend/ ./frontend/
RUN pip install --no-cache-dir -e . gunicorn

# Bake a ready-to-serve model trained on the offline synthetic sample so the
# container answers immediately. For real data, run `make data && make train`
# and rebuild, or mount backend/artifacts as a volume.
RUN python backend/scripts/make_sample.py && python backend/scripts/train_model.py

EXPOSE 5000

# Lightweight liveness check.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:5000/health').status==200 else 1)"

# Gunicorn serves the Flask app factory; Flask serves the dashboard at /.
CMD ["gunicorn", "-b", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "prevdengue.api:create_app()"]
