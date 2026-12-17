#!/usr/bin/env bash
set -euo pipefail

echo "==> Installing frontend dependencies & building Vue 2 production bundle..."
cd frontend
npm ci
npm run build
cd ..

echo "==> Installing Python backend dependencies..."
pip install --upgrade pip
pip install -r backend/requirements.txt

echo "==> Running database migrations & idempotent seed..."
cd backend
export FLASK_APP=run.py
flask db upgrade
python seed.py
cd ..

echo "==> Build complete!"
