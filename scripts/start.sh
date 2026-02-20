#!/bin/sh
# Start primer — backend + frontend
set -e

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Backend: activate venv if present, then start uvicorn
if [ -d "$PROJECT_ROOT/.venv" ]; then
  PYTHON="$PROJECT_ROOT/.venv/Scripts/python"
  if [ ! -f "$PYTHON" ]; then
    PYTHON="$PROJECT_ROOT/.venv/bin/python"
  fi
else
  PYTHON=python
fi

echo "Starting backend..."
cd "$PROJECT_ROOT"
$PYTHON -m uvicorn app.backend.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

# Frontend
echo "Starting frontend..."
cd "$PROJECT_ROOT/app/frontend"
npm run dev -- --host &
FRONTEND_PID=$!
echo "Frontend PID: $FRONTEND_PID"

echo "Both services started."
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173"

wait
