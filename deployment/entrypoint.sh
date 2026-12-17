#!/usr/bin/env bash
set -euo pipefail

cd /app/backend

echo "==> Running database migrations..."
flask db upgrade

echo "==> Running idempotent seed..."
python seed.py

echo "==> Starting Gunicorn on port ${PORT:-10000}..."
exec gunicorn -w 2 -b "0.0.0.0:${PORT:-10000}" --timeout 90 run:app
