# Copilot Instructions for sample_backend

These guidelines help AI coding agents work productively in this repo.

## Project Overview
- Framework: Flask app exposing three endpoints in `app.py`.
- Purpose: Demonstrate structured logging for Azure Container Apps; logs go to stdout for Azure Monitor/Log Analytics ingestion.
- Run modes: Local dev with `python app.py` or Docker/Gunicorn; `docker-compose.yml` maps `8000:8000`.

## Architecture & Logging
- Request lifecycle: `@before_request` creates a request-scoped `CustomLogger` with context (request id, method, path, remote addr, user agent) and stores it in a `ContextVar`. `@after_request` logs completion and clears the logger.
- Logger access: Use `get_logger()` inside request handlers to retrieve the current `CustomLogger`. Avoid creating a new `CustomLogger` inside handlers unless you have a special case.
- Structured JSON logs: Implemented by `StructuredJsonFormatter` in `custom_logger.py`. Logs are single-line JSON objects with base fields plus merged custom dimensions.
- Levels: Root logger is configured at INFO in `CustomLogger.__init__`. DEBUG logs are suppressed by default; change level deliberately if needed for troubleshooting.
- Don’ts: Do not use `print`; always log via `CustomLogger` methods (`info`, `warning`, `error`, `debug`, `critical`).

## Key Files
- `app.py`: Flask app, request hooks, and endpoints (`/`, `/check`, `/logs/test`).
- `custom_logger.py`: Request-scoped logger backed by Python `logging` with ContextVar; JSON formatter merges `custom_dimensions` into the top-level log object.
- `Dockerfile`: Production image using Python 3.11 and Gunicorn; binds to `PORT` (default 8000).
- `docker-compose.yml`: Local dev service with hot-reload volume mount and env vars (`FLASK_ENV`, `FLASK_DEBUG`, `PORT`, `ENVIRONMENT`).
- `requirements.txt`: Minimal Flask + Gunicorn deps; JSON logger not used (custom formatter is).

## Developer Workflows
- Local (Python): `python app.py` (honors `HOST`, `PORT`, `FLASK_DEBUG`). Default binds to `0.0.0.0:5000` unless `PORT` is set.
- Local (Docker): `docker build -t flask-logging-demo .` then `docker run -p 8000:8000 flask-logging-demo`.
- Local (Compose): `docker compose up --build` (maps 8000). Stop with `docker compose down`.
- Health check: `GET /` returns basic health JSON. Logging tests: `GET /check` (high-volume structured logs) and `GET /logs/test` (all levels + structured fields).

## Conventions & Patterns
- Request-scoped context: Use `get_logger()` to include request context automatically; add fields via keyword args.
- Extra data: Pass structured fields as kwargs; they are merged into JSON output, e.g. `logger.info("Processed batch", numbers_up_to=i)`.
- Errors: Use `logger.error(msg, exc_info=True, ...)` to capture stack traces and context.
- Performance: Measure with `time.time()` and log `execution_time_seconds` as shown in `after_request` and `/check`.
- Environment: Prefer `ENVIRONMENT`, `PORT`, `FLASK_DEBUG`; avoid hardcoding ports.

## Adding an Endpoint (Example)
```python
from flask import jsonify
from custom_logger import get_logger

@app.route('/users/<int:user_id>')
def get_user(user_id):
    logger = get_logger()
    logger.info("Fetching user", user_id=user_id)
    try:
        # ... your logic ...
        result = {"id": user_id, "name": "Alice"}
        logger.info("User fetched", user_id=user_id)
        return jsonify(result)
    except Exception as e:
        logger.error("Failed to fetch user", user_id=user_id, exc_info=True)
        return jsonify({"error": str(e)}), 500
```

## Docker/Deploy Notes
- Gunicorn entrypoint: `gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 120 --access-logfile - --error-logfile - app:app` (stdout/stderr so Azure can collect logs).
- Azure Container Apps: See `README.md` for `az containerapp` commands and optional Log Analytics integration. Ensure `--target-port 8000` and `--ingress external` for public endpoints.

## Gotchas
- DEBUG logs won’t appear unless you change the root logger level; do this intentionally and revert afterward.
- Always call `get_logger()` within the request context; outside of requests, it falls back to a default logger with `source=default`.
- High-volume logs in `/check` are intentional for testing ingestion/throughput; avoid similar loops in normal endpoints.
