#!/usr/bin/env bash
# One-time setup for macOS / Linux. Requires Python 3.10+ and Node.js 18+.
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-}
if [ -z "$PY" ]; then
  for c in python3.12 python3.11 python3.13 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then PY=$c; break; fi
  done
fi
[ -n "$PY" ] || { echo "Python 3.10+ not found (set PYTHON=/path/to/python)"; exit 1; }
command -v npm >/dev/null || { echo "Node.js / npm not found — install Node 18+"; exit 1; }

echo "==> Backend: creating virtualenv with $PY"
cd backend
"$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements-dev.txt
echo "==> Training NLU models (about 30 seconds)"
.venv/bin/python -m scripts.train_models > /dev/null
cd ..

echo "==> Frontend: installing packages"
(cd frontend && npm install --silent)

echo
echo "Setup complete. Start the app with:  ./start.sh"
echo "Optional DistilBERT ensemble:         see README → 'Optional: DistilBERT'"
