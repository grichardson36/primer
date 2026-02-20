#!/usr/bin/env bash
# scripts/dev.sh — Start primer (backend + frontend)
# Usage: ./scripts/dev.sh
# Logs: logs/backend.log, logs/frontend.log

set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PIDS_FILE="$ROOT/.pids"

if [ -f "$PIDS_FILE" ]; then
  echo "primer appears to be running already. Run './scripts/stop.sh' first, or check .pids."
  exit 1
fi

# Load env
if [ -f "$ROOT/.env" ]; then
  export $(grep -v '^#' "$ROOT/.env" | xargs)
else
  echo "Warning: no .env file found. Copy .env.example to .env and add your API key."
fi

mkdir -p "$ROOT/logs"

echo "Starting backend (FastAPI on :8000)..."
cd "$ROOT"
uvicorn app.backend.main:app --reload --host 127.0.0.1 --port 8000 \
  >> "$ROOT/logs/backend.log" 2>&1 &
BACKEND_PID=$!

echo "Starting frontend (Vite on :5173)..."
cd "$ROOT/app/frontend"
npm run dev >> "$ROOT/logs/frontend.log" 2>&1 &
FRONTEND_PID=$!

echo "$BACKEND_PID $FRONTEND_PID" > "$ROOT/.pids"
cd "$ROOT"

echo ""
echo "primer is running."
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000"
echo "  Logs:     logs/backend.log | logs/frontend.log"
echo ""
echo "Stop with: ./scripts/stop.sh"
echo "Tail logs: ./scripts/logs.sh"
