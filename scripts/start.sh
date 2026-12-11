#!/bin/sh
# Container entrypoint: migrate, prepare the demo (when DEMO_SEED=true),
# then serve the API and dashboard.
set -e

alembic upgrade head
python -m backend.app.etl.prepare_demo
exec uvicorn backend.app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*"
