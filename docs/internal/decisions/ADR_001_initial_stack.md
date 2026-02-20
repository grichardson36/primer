# ADR 001: Initial Stack Decision

Date: 2026-02-19
Status: Accepted

## Context

primer is a locally-run web application. It needs:
- Rich interactive graph visualization (node click, edge rendering, drag-to-create)
- Real-time graph updates when files change or proposals are active
- LLM API integration with streaming
- Local file system access and watching
- A local database for graph state caching
- Low setup friction for a solo builder

The product is local-first for v.0–v.1. The future monetization path (v.2+) is a hosted team tier requiring Postgres and multi-user auth. Stack decisions must not create migration cliffs.

## Decision

| Layer | Choice |
|---|---|
| Frontend | React 19 + Vite |
| Graph rendering | React Flow |
| Backend | Python 3.12 + FastAPI |
| Database | SQLite via SQLAlchemy |
| File watching | watchdog (Python) |
| LLM provider | Anthropic SDK (anthropic Python) |
| Diagram rendering | mermaid.js (npm) |
| Real-time | FastAPI WebSocket |
| Testing | pytest + Vitest + Playwright |

## Consequences

**Gets easier:**
- Anthropic SDK is Python-first — tight LLM integration with minimal glue code
- React Flow handles interactive graph canvas with minimal boilerplate
- SQLite requires zero setup; schema is portable to Postgres (SQLAlchemy abstracts the dialect)
- FastAPI is async-native; WebSocket support is built-in
- watchdog works on Windows, Mac, and Linux without configuration

**Gets harder:**
- Python backend + TypeScript frontend means two runtimes to manage in local dev
- SQLite is single-writer; concurrent access from multiple sessions could cause lock contention (not a v.0–v.1 issue; mitigated by session isolation)
- React Flow has known performance issues above ~1000 nodes (monitor; cluster if needed)
- SQLite → Postgres migration will be required at v.2; design schema to be portable now (no SQLite-specific types; add Alembic at v.1 end)

**Not chosen and why:**
- Node.js backend: Python chosen for Anthropic SDK quality and team familiarity
- D3.js instead of React Flow: React Flow faster to productive; D3 is v.2 option if React Flow limits hit
- Postgres now: unnecessary for local; adds setup friction; deferred to v.2
- Polling instead of WebSocket: polling would violate the <2s external edit detection KPI
