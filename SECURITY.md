# Security Policy

## Reporting a vulnerability

PrevDengue is an academic prototype, but we still take security seriously.

If you find a vulnerability (e.g. in the API, dependency handling, or a data
path), please **do not open a public issue**. Instead, open a private
[security advisory](https://github.com/salomaog2t/prevdengue/security/advisories/new)
on GitHub, or contact the maintainer through their GitHub profile.

Please include steps to reproduce and the potential impact. We aim to respond
within a reasonable time and will credit reporters who wish to be named.

## Scope & notes

- The bundled sample data is synthetic and contains no personal information.
- The development server (`flask run` / `python backend/scripts/run_api.py`) is
  for local use only. Deploy behind a production WSGI server (gunicorn) and a
  reverse proxy, and set `PREVDENGUE_CORS_ORIGINS` to your real origins.
- Model outputs are not official epidemiological guidance.
