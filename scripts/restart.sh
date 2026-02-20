#!/usr/bin/env bash
# scripts/restart.sh — Restart primer (stop then start)
# Usage: ./scripts/restart.sh

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Restarting primer..."
"$ROOT/scripts/stop.sh"
sleep 1
"$ROOT/scripts/dev.sh"
