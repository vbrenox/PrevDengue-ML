#!/usr/bin/env python
"""Run the development API server.

For production, prefer a WSGI server, e.g.:
    gunicorn --chdir backend "prevdengue.api:create_app()"

Usage:
    python backend/scripts/run_api.py
Environment:
    PREVDENGUE_HOST (default 127.0.0.1), PREVDENGUE_PORT (5000),
    PREVDENGUE_DEBUG (0/1), PREVDENGUE_CORS_ORIGINS (comma-separated, default *)
"""

from __future__ import annotations

from prevdengue.api import main

if __name__ == "__main__":
    main()
