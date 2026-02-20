#!/usr/bin/env bash
# scripts/stop.sh — Stop primer (backend + frontend)
# Usage: ./scripts/stop.sh

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PIDS_FILE="$ROOT/.pids"

if [ ! -f "$PIDS_FILE" ]; then
  echo "No .pids file found. primer may not be running, or was started manually."
  # Best-effort cleanup anyway
  pkill -f "uvicorn app.backend.main:app" 2>/dev/null && echo "Killed stray uvicorn process." || true
  pkill -f "vite" 2>/dev/null && echo "Killed stray vite process." || true
  exit 0
fi

read -r BACKEND_PID FRONTEND_PID < "$PIDS_FILE"

stop_pid() {
  local pid=$1
  local name=$2
  if kill -0 "$pid" 2>/dev/null; then
    kill "$pid"
    echo "Stopped $name (PID $pid)."
  else
    echo "$name (PID $pid) was not running."
  fi
}

stop_pid "$BACKEND_PID" "backend"
stop_pid "$FRONTEND_PID" "frontend"

rm -f "$PIDS_FILE"
echo "primer stopped."
