# primer — dev commands
# Usage: make <target>
# Requires: bash, uvicorn, npm

.PHONY: start stop restart logs install lint test help

help:
	@echo ""
	@echo "  make start    — Start backend + frontend"
	@echo "  make stop     — Stop both"
	@echo "  make restart  — Stop then start"
	@echo "  make logs     — Tail both logs"
	@echo "  make install  — Install all dependencies (backend + frontend)"
	@echo "  make lint     — Run ruff (backend) + eslint (frontend)"
	@echo "  make test     — Run pytest + vitest"
	@echo ""

start:
	@bash scripts/dev.sh

stop:
	@bash scripts/stop.sh

restart:
	@bash scripts/restart.sh

logs:
	@bash scripts/logs.sh

install:
	@echo "Installing backend dependencies..."
	pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	cd app/frontend && npm install
	@echo "Done. Copy .env.example to .env and add your ANTHROPIC_API_KEY."

lint:
	@echo "Running ruff..."
	ruff check app/backend
	@echo "Running eslint..."
	cd app/frontend && npm run lint

test:
	@echo "Running pytest..."
	pytest app/backend/tests -v
	@echo "Running vitest..."
	cd app/frontend && npm run test
