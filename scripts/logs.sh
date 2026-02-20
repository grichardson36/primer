#!/usr/bin/env bash
# scripts/logs.sh — Tail backend and frontend logs side by side
# Usage: ./scripts/logs.sh [backend|frontend]  (defaults to both)
# Requires: multitail (optional) or falls back to sequential tail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${1:-both}"

mkdir -p "$ROOT/logs"
touch "$ROOT/logs/backend.log" "$ROOT/logs/frontend.log"

case "$TARGET" in
  backend)
    echo "=== Backend log (Ctrl+C to stop) ==="
    tail -f "$ROOT/logs/backend.log"
    ;;
  frontend)
    echo "=== Frontend log (Ctrl+C to stop) ==="
    tail -f "$ROOT/logs/frontend.log"
    ;;
  *)
    echo "=== Tailing both logs (backend | frontend). Ctrl+C to stop. ==="
    echo "--- Run './scripts/logs.sh backend' or './scripts/logs.sh frontend' for one stream ---"
    echo ""
    tail -f "$ROOT/logs/backend.log" "$ROOT/logs/frontend.log"
    ;;
esac
