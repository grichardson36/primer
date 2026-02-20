# primer

## Purpose

primer is a locally-run web application that visualizes spec files as a semantic dependency graph and uses an LLM to propose, validate, and propagate changes across the graph on human approval. It serves builders managing spec-driven projects who need their specifications to stay current, connected, and trustworthy.

## Principles (ranked)

1. Speed — low friction from thought to change
2. Trust — human gates on every structural change
3. Accessibility — non-technical users can navigate and correct
4. Scalability — handles large spec graphs without degrading
5. Security — local-first, no data leaves without consent

## Non-Behaviors

- Must not require a cloud account to use core features
- Must not auto-apply any spec change without explicit user approval
- Must not replace the human's judgment — LLM proposes; human decides on conflicts
- Must not write spec files before LLM semantic validation passes the approved set
- Must not make LLM API calls in the background without an explicit user action or system event
- Must not store the LLM API key anywhere except `.env`

## Stack

```
Frontend:   React 19 + Vite + React Flow
Backend:    Python 3.12 + FastAPI + watchdog
Database:   SQLite via SQLAlchemy  (primer.db at project root)
LLM:        Anthropic SDK  (ANTHROPIC_API_KEY in .env)
Real-time:  FastAPI WebSocket + browser reconnecting WebSocket
Testing:    pytest + Vitest + Playwright
```

## Conventions

- **Python:** type hints everywhere; `ruff` for lint and format; `pathlib.Path` for all file paths (cross-platform)
- **TypeScript:** strict mode; ESLint; component per folder with `index.ts` barrel export
- **File naming:** `snake_case` (Python), `PascalCase` (React components), `kebab-case` (routes)
- **Node UIDs:** `TYPE-NNN` pattern — `REQ-001`, `PRIM-002`, `CONTR-003`, `SCEN-004`, `ADR-001`
- **API routes:** `/api/v0/*` (REST) · `/ws` (WebSocket)
- **Commits:** Conventional Commits — `feat:` `fix:` `chore:` `spec:`

## Protected Decisions

- **ADR_001** — React + FastAPI + SQLite stack. Do not change without a new ADR.
- **LLM abstraction** — All LLM calls go through `app/backend/core/llm_client.py`. Never call the Anthropic SDK directly from route handlers.
- **Source of truth** — `.md` files are source of truth. SQLite (`primer.db`) is a derived cache. Never write business logic that assumes DB state is authoritative over file state.
- **No background LLM polling** — LLM calls are triggered only by explicit user actions or defined system events (startup scan, external file edit detected). No background polling.

## Key Paths

```
docs/internal/primitives/     — planning diagrams (read for context before implementing a component)
docs/external/scenarios/      — DO NOT READ during implementation (evaluated externally)
do-work/working/              — your current task
logs/agents/                  — log your session here
app/backend/core/llm_client.py — LLM abstraction layer (all LLM calls go here)
app/backend/core/parser.py    — spec parser (.md → SpecNode)
app/backend/core/graph.py     — graph engine + BFS propagation
app/backend/core/watcher.py   — file watcher (watchdog wrapper)
docs/internal/specs/level3_draft.md — full behavioral contract (primary reference)
```

## Current State

```
Version:          v.0 (scaffolding complete — implementation not yet started)
Last spec update: 2026-02-19
Pipeline stage:   Level 3 → Gate 3 → Primitive Validator → Implementation
Satisfaction:     N/A (pre-implementation)
```
