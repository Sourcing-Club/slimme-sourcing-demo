#!/usr/bin/env bash
# Start Slimme Sourcing op macOS/Linux:  ./start.sh
set -e
cd "$(dirname "$0")"
export NEXT_TELEMETRY_DISABLED=1
[ -d backend/.venv ] || python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -q -r backend/requirements.txt
[ -d frontend/node_modules ] || (cd frontend && npm install --no-fund --no-audit)
backend/.venv/bin/python backend/run.py &
BACK=$!
trap "kill $BACK 2>/dev/null" EXIT
cd frontend && npm run dev
