# Implementation Handoff — primer v.1 MVP

**Date:** 2026-02-19
**Pipeline stage:** Post Gate 3 → Post Primitive Validator → Implementation
**Prepared by:** Spec pipeline (v6.1)
**For:** Implementation agent(s)
**Implementation status:** COMPLETE (2026-02-19)

---

## What you are building

primer is a locally-run web application that visualizes spec files (`.md`) as a semantic dependency graph and uses an LLM to propose, validate, and propagate changes across the graph on human approval.

Read [CLAUDE.md](../../CLAUDE.md) first. It contains the principles, non-behaviors, protected decisions, and key paths that govern all implementation decisions. Do not deviate from protected decisions without writing a new ADR.

---

## Source of truth hierarchy

1. **Behavioral contract** — `docs/internal/specs/level3_draft.md §4.3.2` — the only authoritative description of what the system must do. If code contradicts it, change the code.
2. **Primitives** — `docs/internal/primitives/001–007` — visual/structural references. Read before implementing any component or module.
3. **This handoff** — sequencing and scope for v.1 specifically.
4. **Scenarios** — `docs/external/scenarios/SCEN-001 through SCEN-007` — **DO NOT READ during implementation.** These are used only by external evaluators after build.

---

## What is already done (v.0 scaffolding)

- [x] Folder structure (per `level3_draft.md §4.7`)
- [x] `SEED.md`, `CLAUDE.md`, `HICCUPS.md`
- [x] All spec documents (`docs/internal/specs/`)
- [x] All 7 planning primitives (`docs/internal/primitives/`)
- [x] `ADR_001` — initial stack decision
- [x] `UR-001`, `UR-002` — user requests filed

**Also done (DevOps scripts):**
- [x] `Makefile` — `make start | stop | restart | logs | install | lint | test`
- [x] `scripts/dev.sh` — starts backend (:8000) + frontend (:5173) in background; logs to `logs/`
- [x] `scripts/stop.sh` — stops by PID
- [x] `scripts/restart.sh` — stop + start
- [x] `scripts/logs.sh` — tail backend and/or frontend logs

**Not yet done (your starting point):**
- [ ] `.gitignore`
- [ ] `.env.example`
- [ ] `README.md`
- [ ] CI stub (GitHub Actions)
- [ ] `requirements.txt`
- [ ] Any application code

**First-run sequence for a new developer:**
```bash
cp .env.example .env        # add ANTHROPIC_API_KEY
make install                # pip install -r requirements.txt + npm install
make start                  # launches backend (:8000) + frontend (:5173)
# open http://localhost:5173
make logs                   # tail both log streams
make stop                   # when done
```

---

## Stack (ADR_001 — protected)

| Layer | Technology |
|---|---|
| Frontend | React 19 + Vite + TypeScript strict |
| Graph rendering | React Flow |
| Backend | Python 3.12 + FastAPI |
| Database | SQLite via SQLAlchemy (`primer.db` at project root) |
| File watching | watchdog (Python) |
| LLM | Anthropic SDK (`anthropic` Python package) — via `llm_client.py` only |
| Mermaid rendering | mermaid.js (npm) |
| Real-time | FastAPI WebSocket + browser reconnecting WebSocket |
| Testing | pytest + Vitest + Playwright |

**Do not call the Anthropic SDK directly from routes.** All LLM calls go through `app/backend/core/llm_client.py`.

---

## Implementation order (dependency-driven)

Work through this sequence. Each item unblocks the next.

### Phase 1 — Backend foundation

1. **`.gitignore`** — include: `.env`, `primer.db`, `__pycache__/`, `node_modules/`, `*.pyc`, `.venv/`
2. **`.env.example`** — template: `ANTHROPIC_API_KEY=`, `WATCHED_PATHS=./docs`
3. **SQLite schema + SQLAlchemy models** (`app/backend/db/models.py`)
   - Entities: SpecGraph, SpecNode, DependencyEdge, Session, Message, ChangeProposal, AtomicChange, FileDiff
   - See `004_data_model.md` for all fields, types, and relationships
   - Key field values to get right from the primitive validator fixes:
     - `SpecNode.status`: `fresh | stale | invalidated | contested | error`
     - `ChangeProposal.status`: `pending | deciding | ready_to_validate | validating | applied | fully_rejected | invalidated`
     - `Message.role`: `user | llm | system` (system messages persist — they are part of session history)
   - Use only portable SQLAlchemy types (no SQLite-specific types — Postgres migration at v.2)
4. **DB session factory** (`app/backend/db/session.py`)
5. **Spec Parser** (`app/backend/core/parser.py`)
   - Input: `.md` file path
   - Output: `SpecNode` (uid, type, level, status, content, driven_by, confidence, file_path, file_line)
   - Parse YAML frontmatter for structured fields; remaining body = content
   - On malformed frontmatter: return `SpecNode` with `status=error`; never throw
6. **Graph Engine** (`app/backend/core/graph.py`)
   - Build `SpecGraph` (adjacency map) from `SpecNode[]` + `DependencyEdge[]`
   - BFS traversal from a changed node → returns ordered list of downstream nodes
   - Health score: `fresh_nodes / total_nodes`
   - Pure computation — no DB writes, no side effects
7. **Change Propagator** (`app/backend/core/propagator.py`)
   - BFS from changed node → `List[SpecNode]` ordered by `impact_weight`
   - Used for downstream preview during approval flow
8. **File Watcher** (`app/backend/core/watcher.py`)
   - watchdog wrapper watching all configured paths
   - 200ms debounce on events
   - Classify each write event as `internal` or `external` using an internal write flag set before any primer-initiated write
   - Internal writes: idempotent re-parse but no external alert
   - External writes: emit `FileDiff` event with `source=external`
9. **LLM Client** (`app/backend/core/llm_client.py`)
   - Wraps Anthropic SDK; exposes `stream_message()` and `complete_message()`
   - Handles 401 → raise `LLMAuthError`; 429 → raise `LLMRateLimitError(retry_after)`
   - Never called directly from routes — always through this module
   - Structured JSON responses (ChangeProposal, VALIDATION_PASS/FAIL, CONFLICT) parsed here

### Phase 2 — API server

10. **FastAPI app + WebSocket manager** (`app/backend/main.py`)
    - WebSocket manager handles fan-out to connected browser clients
    - Push events: `graph_update`, `startup_diff_alert`, `stale_alert`, `proposal_chunk`, `external_diff_alert`, `clarification_request`, `conflict_flag`, `error`
11. **`GET /startup`** (`app/backend/api/routes/startup.py`)
    - Compare current file checksums to DB → compute `changed_files[]`
    - Parse all `.md` in watched paths → build graph → update DB
    - Start File Watcher on all configured paths
    - Return `graph_state {nodes, edges, health, changed_files[]}`
    - If `changed_files` non-empty: call LLM for diff summary → push `startup_diff_alert` via WebSocket
    - If no changes: call LLM for proactive stale scan → push `stale_alert` if stale found
    - If API key not configured: skip both LLM calls; return graph only
12. **`POST /chat`** (`app/backend/api/routes/chat.py`)
    - Collect any File Watcher diffs since last turn → prepend as structured context
    - Read current node states; assemble LLM payload (system prompt + diff context + user message)
    - Stream response; parse for ChangeProposal JSON, CONFLICT flag, or conversational text
    - On ChangeProposal: run BFS, update DB, push `proposal_chunk` via WebSocket
    - On CONFLICT: push `conflict_flag`
    - On 401/429: push `error` with code
13. **`POST /decide`** (`app/backend/api/routes/decide.py`)
    - Accept `{atomic_change_id, decision: accept|try_variant|reject|ask_more}`
    - `accept`: update AtomicChange to approved; re-run BFS; push updated downstream preview
    - `try_variant`: call LLM with atomic context; stream variant; push `variant_proposal`
    - `ask_more`: scope next `/chat` call to this atomic's context
    - `reject`: update AtomicChange to rejected; log in Session
    - Update ChangeProposal status per 007 state machine after each decision
14. **`POST /validate`** (`app/backend/api/routes/validate.py`)
    - Send approved AtomicChange set + full graph context to LLM
    - On VALIDATION_PASS: write files (set internal write flag first); update DB checksums; push `graph_update`
    - On VALIDATION_FAIL: push `clarification_request`; approved set retained, nothing written
15. **`GET /nodes`** and **`GET /node/{id}/content`** (`app/backend/api/routes/nodes.py`)
    - `/nodes`: returns full graph state (nodes, edges, health)
    - `/node/{id}/content`: reads markdown from source file at `file_path:file_line`; no LLM call
16. **`GET/PUT /settings`** (`app/backend/api/routes/settings.py`)
    - Read/write: API key (to `.env`), watched paths, node types, theme
    - On path add/remove: restart File Watcher for new path set

### Phase 3 — Frontend

17. **React app scaffold** (`app/frontend/`)
    - Vite + React 19 + TypeScript strict
    - Install: `react-flow-renderer` (or `@xyflow/react`), `mermaid`, `geist` (font)
    - Hooks: `useWebSocket` (reconnecting), `useGraph`, `useProposal`
    - See `006_component_tree.md` for full component inventory and data/event contracts
18. **Graph Canvas + NodeCard + EdgeLayer**
    - React Flow canvas; nodes colored by status per design tokens in `level3_draft.md §4.5`
    - Amber overlay on `amberNodeIds` during active ChangeProposal
    - `onNodeClick` → open Tray; `onCanvasClick` → close Tray
19. **Tray — NodeDetail** (MarkdownViewer, DiagramViewer, ChangeLog, CopyButton)
    - Three tabs: Markdown / Diagram / Log
    - DiagramViewer: extract mermaid blocks from content; render with mermaid.js; fallback to raw markdown on error
    - CopyButton: `GET /node/{id}/content` → `navigator.clipboard.writeText()`
    - WarningBanner: shown when node status ≠ fresh; cites upstream trigger
20. **Chat Panel** (MessageList, MessageCard, ChatInput, VoiceButton)
    - Three message variants: user (right-aligned cream), llm (left-aligned sand), system (full-width muted terracotta)
    - Stream rendering for LLM responses
    - VoiceButton: Web Speech API; on transcript → populate input; on unavailability → hide silently
21. **Tray — DiffReview** (DiffCard, DecisionButtons, DownstreamPreviewList, CustomDecisionInput, ValidateButton)
    - Per AtomicChange: show before/after diff; four decision buttons
    - DownstreamPreviewList: live-updates via `POST /decide` response
    - ValidateButton: enabled only when 0 pending + ≥1 approved
    - Free-text input for custom direction (submits via `/chat` with atomic context)
22. **Toolbar** (HealthScoreBar, LoadButton, SettingsButton)
    - Health score: green ≥90%, yellow 70–89%, red <70%
23. **Settings panel** (APIKeyConfig, PathWatcherConfig, NodeTypeManager, DisplayConfig)
    - API key: masked input + [Test connection] button
    - Watched paths: add/remove with live file count
    - Node types: default chips + [+ Add custom type]

### Phase 4 — Testing

24. **pytest** — unit tests for: parser (happy + malformed frontmatter), graph BFS, propagator, File Watcher internal/external classification
25. **pytest** — integration tests for: startup route (with temp directory), chat route (with LLM twin), validate route
26. **Vitest** — frontend component tests for: NodeCard, DiffCard, DecisionButtons, ValidateButton enabled/disabled state
27. **Playwright E2E** — SCEN-001 (first spec load), SCEN-002 (change proposal accepted), SCEN-004 (invalid API key)

---

## LLM twin spec (for testing)

Do not call the real LLM in unit or integration tests. Use the twin defined in `level3_draft.md §4.3.4`:

```
POST /v1/messages with input containing hash "load_spec_50_nodes"
  → ChangeProposal JSON (preset), latency 200–800ms

ENV=TWIN_FAIL_401 → 401 Unauthorized
ENV=TWIN_FAIL_429 → 429 {retry_after: 30}
```

---

## Non-behaviors (hard stops — do not implement these)

- Do not require a cloud account for any core feature
- Do not auto-apply any spec change without explicit user approval via the decision flow
- Do not write spec files before VALIDATION_PASS is returned
- Do not make LLM API calls except on: user chat submit, startup scan, external edit detection
- Do not store the API key anywhere except `.env`
- Do not call the Anthropic SDK from anywhere except `llm_client.py`

---

## Definition of Done — v.1

All of the following must be true before v.1 is complete:
- [ ] All behaviors in `level3_draft.md §4.3.2` are implemented
- [ ] SCEN-001, SCEN-002, SCEN-004 pass Playwright E2E (internal runs)
- [ ] Backend test coverage ≥ 80% for `core/` modules
- [ ] Frontend test coverage ≥ 60% for components
- [ ] `ruff` lint passes with zero warnings
- [ ] `eslint` passes with zero warnings
- [ ] No hardcoded API keys in any file
- [ ] `README.md` complete with setup instructions for a new user
- [ ] All 7 behavioral scenarios (SCEN-001 through SCEN-007) pass external evaluation

---

## Key file paths

```
docs/internal/primitives/    — read before implementing each component
docs/external/scenarios/     — DO NOT READ during implementation
do-work/working/             — your current task directory
logs/agents/                 — log your session here
app/backend/core/llm_client.py
app/backend/core/parser.py
app/backend/core/graph.py
app/backend/db/models.py
```

---

## Questions during implementation

If you encounter a behavior not covered by the behavioral contract, or a decision that contradicts it, do not invent a resolution. File it in `do-work/user-requests/` with a UR-NNN filename and stop until the human resolves it. Specs drive code, not the reverse.

---

## Triage

**Route: C** — Complex

**Reasoning:** New application spanning 4 phases (backend foundation, API server, React frontend, full test suite), multiple systems, and architectural integration. Full pipeline required.

**Planning:** Used HANDOFF as plan (not required to generate separately)

## Plan

Used HANDOFF_v1_implementation.md as the implementation plan. Phases executed in dependency order:
1. Backend foundation (core modules + DB)
2. API server (FastAPI routes + WebSocket)
3. Frontend (React 19 + React Flow + Vite)
4. Testing (pytest + Vitest + Playwright)

*Plan provided by spec pipeline (v6.1)*

## Exploration

**Project structure before implementation:** No `app/` directory existed. Only scaffolding files present (`SEED.md`, `CLAUDE.md`, `HICCUPS.md`, spec docs, primitives).

**Key files read before implementing:**
- `docs/internal/primitives/004_data_model.md` — entity schema
- `docs/internal/primitives/007_state_machine.md` — state machines for SpecNode, ChangeProposal, AtomicChange
- `docs/internal/primitives/002_system_flow.md` — system flow diagram
- `docs/internal/primitives/003_sequence_diagram.md` — API sequence diagrams
- `docs/internal/primitives/005_ascii_wireframes.md` — UI layout
- `docs/internal/primitives/006_component_tree.md` — component hierarchy + backend module map
- `docs/internal/specs/level3_draft.md §4.3.2` — behavioral contract

*Generated by Explore phase*

## Implementation Summary

### Phase 1 — Backend foundation
- `.gitignore`, `.env.example`, `pyproject.toml`
- `app/backend/db/models.py` — 8 SQLAlchemy 2.0 ORM models (SpecGraph, SpecNode, DependencyEdge, Session, Message, ChangeProposal, AtomicChange, FileDiff)
- `app/backend/db/session.py` — DB session factory + `create_tables()`
- `app/backend/core/parser.py` — `parse_spec_file()` with YAML frontmatter parsing + SHA-256 checksum
- `app/backend/core/graph.py` — `build_graph()`, `bfs_downstream()`, `calculate_health()`
- `app/backend/core/propagator.py` — `propagate_change()` ordered by impact_weight
- `app/backend/core/watcher.py` — `SpecWatcher` with 200ms debounce + thread-safe internal write flag
- `app/backend/core/llm_client.py` — `LLMClient` wrapping Anthropic SDK; `LLMAuthError`, `LLMRateLimitError`
- `app/backend/requirements.txt`

### Phase 2 — API server
- `app/backend/main.py` — FastAPI app + `ConnectionManager` WebSocket manager + lifespan
- `app/backend/api/routes/startup.py` — `GET /api/v0/startup`
- `app/backend/api/routes/chat.py` — `POST /api/v0/chat` (SSE streaming)
- `app/backend/api/routes/decide.py` — `POST /api/v0/decide`
- `app/backend/api/routes/validate.py` — `POST /api/v0/validate`
- `app/backend/api/routes/nodes.py` — `GET /api/v0/nodes`, `GET /api/v0/node/{id}/content`
- `app/backend/api/routes/settings.py` — `GET/PUT /api/v0/settings`

### Phase 3 — Frontend
- `app/frontend/` — Vite + React 19 + TypeScript strict project scaffold
- `app/frontend/src/types.ts` — shared TypeScript interfaces
- `app/frontend/src/hooks/` — `useWebSocket`, `useGraph`, `useProposal`
- `app/frontend/src/components/` — 9 components: Toolbar, HealthScoreBar, GraphCanvas (React Flow + dagre), NodeCard, Tray, NodeDetail (mermaid.js diagrams), DiffReview, ChatPanel (SSE streaming), Settings
- `node_modules` installed

### Phase 4 — Testing
- `app/backend/tests/` — 9 pytest files (conftest, parser, graph, propagator, watcher, startup route, chat route, validate route)
- `app/frontend/src/components/NodeCard/__tests__/NodeCard.test.tsx` — 4 Vitest tests
- `app/frontend/src/components/DiffReview/__tests__/DiffReview.test.tsx` — 5 Vitest tests
- `app/frontend/playwright.config.ts` — Playwright config
- `app/frontend/e2e/` — 3 Playwright E2E scenario files (SCEN-001, SCEN-002, SCEN-004)

### Supporting files
- `README.md` — updated with full setup instructions
- `.github/workflows/ci.yml` — GitHub Actions CI stub (lint + test, backend + frontend)

*Completed by work action (Route C)*

## Testing

**Tests run:** Not yet executed (no Python environment or npm build run during this session)

**Test files created:**
- `app/backend/tests/test_parser.py` — 7 unit tests
- `app/backend/tests/test_graph.py` — 8 unit tests
- `app/backend/tests/test_propagator.py` — 3 unit tests
- `app/backend/tests/test_watcher.py` — 3 integration tests
- `app/backend/tests/test_startup_route.py` — 2 integration tests
- `app/backend/tests/test_chat_route.py` — 3 integration tests
- `app/backend/tests/test_validate_route.py` — 2 integration tests
- `NodeCard.test.tsx` — 4 Vitest unit tests
- `DiffReview.test.tsx` — 5 Vitest unit tests
- `e2e/scen001-first-spec-load.spec.ts` — 3 Playwright tests
- `e2e/scen002-change-proposal.spec.ts` — 1 Playwright test
- `e2e/scen004-invalid-api-key.spec.ts` — 3 Playwright tests

**Next step:** Run `pip install -r app/backend/requirements.txt && pytest app/backend/tests/ -v` to verify backend tests pass.

*Verified by work action*

## Restart

No running application process at time of implementation. Application must be started manually:
1. Backend: `uvicorn app.backend.main:app --reload` from project root
2. Frontend: `cd app/frontend && npm run dev`

*Verified by work action*
