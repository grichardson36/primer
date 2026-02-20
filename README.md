# primer

A locally-run web application that visualizes spec files (`.md`) as a semantic dependency graph and uses an LLM to propose, validate, and propagate changes across the graph on human approval.

## What it does

- **Load** your spec directory and see a live semantic dependency graph with health indicators
- **Chat** with an LLM to propose changes to any spec node
- **Review** proposed changes as atomic diffs with downstream impact previews
- **Approve** each change individually; the LLM validates the approved set for semantic consistency before anything is written to disk
- **Watch** external file edits — the graph updates automatically when you edit `.md` files directly

## Requirements

- Python 3.12+
- Node.js 20+
- An Anthropic API key (get one at [console.anthropic.com](https://console.anthropic.com))

## Setup

### 1. Clone and configure

```bash
git clone <repo>
cd spec_driven_development
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=sk-ant-...
```

### 2. Backend

```bash
# Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r app/backend/requirements.txt

# Start the API server
uvicorn app.backend.main:app --reload
# Runs at http://localhost:8000
```

### 3. Frontend

```bash
cd app/frontend
npm install
npm run dev
# Runs at http://localhost:5173
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

## Configuration

All configuration lives in `.env` at the project root:

| Variable | Description | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Your Anthropic API key | (required for LLM features) |
| `WATCHED_PATHS` | Comma-separated paths to watch for `.md` files | `./docs` |
| `LLM_MODEL` | Anthropic model to use | `claude-opus-4-6` |

You can also configure paths and the API key in the Settings panel (⚙) inside the app.

## Usage

1. **On startup**: primer compares your `.md` files against the last-known state and shows any changes in the Chat panel.
2. **Click any node** on the graph to inspect its content, diagram, and change log.
3. **Chat** to propose changes — e.g. "Update the auth model in BONES §4.3 to use JWT tokens."
4. **Review each proposed change** in the Tray and accept, reject, or request a variant.
5. **Validate** when you're done — the LLM checks the approved set for consistency before writing.

## Development

### Running tests

```bash
# Backend
pytest app/backend/tests/ -v

# Frontend
cd app/frontend && npm test

# E2E (requires both servers running)
cd app/frontend && npx playwright test
```

### Linting

```bash
# Backend
ruff check app/backend/

# Frontend
cd app/frontend && npm run lint
```

## Architecture

```
app/
├── backend/
│   ├── core/          — parser, graph engine, propagator, file watcher, LLM client
│   ├── db/            — SQLAlchemy models + session factory (primer.db)
│   └── api/routes/    — FastAPI route handlers
└── frontend/
    └── src/
        ├── components/ — React components (one folder per component)
        └── hooks/      — useWebSocket, useGraph, useProposal
```

The `.md` files on disk are the source of truth. SQLite (`primer.db`) is a derived cache that the system rebuilds from files on startup.

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + Vite + TypeScript strict |
| Graph | @xyflow/react (React Flow) |
| Backend | Python 3.12 + FastAPI |
| Database | SQLite via SQLAlchemy |
| File watching | watchdog (Python) |
| LLM | Anthropic SDK (claude-opus-4-6 default) |
| Diagrams | mermaid.js |
| Real-time | FastAPI WebSocket + browser reconnecting WebSocket |
| Testing | pytest + Vitest + Playwright |

## License

MIT
