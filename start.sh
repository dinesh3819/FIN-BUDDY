#!/usr/bin/env bash
# Starts the API (http://127.0.0.1:8001) and the web app (http://localhost:5173).
set -euo pipefail
cd "$(dirname "$0")"
[ -x backend/.venv/bin/uvicorn ] || { echo "Run ./setup.sh first"; exit 1; }

(cd backend && .venv/bin/uvicorn app.main:app --port 8001) &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT INT TERM

echo "Waiting for the API to start…"
for _ in $(seq 1 90); do
  curl -sf http://127.0.0.1:8001/api/health >/dev/null 2>&1 && break
  sleep 1
done
echo "API ready → open http://localhost:5173  (login: create an account, or admin / admin123)"
cd frontend && npm run dev
