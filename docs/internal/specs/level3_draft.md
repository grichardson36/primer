# Level 3 Draft — primer

*Agent-generated from Gate 2 corrections. Human resolves Ambiguity Warnings at Gate 3.*
*Date: 2026-02-19 | Pipeline stage: Level 3 → Gate 3*

---

## §4.1 Use Case

**Analogue seed:** Obsidian for living specifications

**Problem → Solution:**
Specs exist across disconnected contexts, drift from reality, and lack graph structure to show how a change in one node ripples downstream — so teams either maintain rigid systems (hard to keep current) or nothing at all. In under 5 minutes, a user can load their spec directory, see a live semantic dependency graph, propose a change via LLM chat, and approve visual diffs that propagate across affected nodes.

**Users:**

| User | Role |
|---|---|
| Builder | Primary — manages a spec-driven project; technical or non-technical |
| LLM (claude-sonnet-4-6) | Secondary — proposes changes, validates semantics, flags staleness |

**User Stories:**
1. As a builder, I want to load my spec directory and immediately see a semantic dependency graph with health indicators, so I can understand where my spec needs attention without reading every file.
2. As a builder, I want to click any node and read its markdown or rendered diagram, so I can inspect current content without leaving the graph view.
3. As a builder, I want to propose a change via LLM chat and see which downstream nodes are affected before I commit, so I make informed decisions about cascading impact.
4. As a builder, I want to approve each proposed change atomically and have the LLM validate the approved set for semantic consistency before anything is written, so I maintain trust and control at every step.
5. As a builder, I want the app to notify me when a spec file is edited externally and show me what changed and what downstream nodes are now stale, so the graph always reflects reality even when I edit files directly.
6. As a builder, I want to copy a node's content to clipboard so I can quickly share a specific spec with someone outside the program.

**Stakeholder Map:**

| Role | Who | Veto? | Updates |
|---|---|---|---|
| Product owner / decision-maker | Grant | Yes | Continuous (self-dogfooding) |
| Primary user | Grant | — | Continuous |

**Success Metrics / KPIs:**

| Metric | Target | Source |
|---|---|---|
| Change proposal → impact visualization | < 10 seconds | Seed KPI |
| Spec load (50-node graph) | < 3 seconds | Estimated |
| LLM semantic validation round-trip | < 5 seconds | Estimated |
| Proposals passing validation without clarification | ≥ 80% | Estimated |
| File Watcher external diff detection latency | < 2 seconds | Estimated |

**Monetization Strategy:**
Open source core (local-first, MIT license). Future v.2+: hosted team tier with shared graph, multi-user gates, and cloud sync. Revenue via team subscriptions.

**Budget / Cost Model:**
$20/month ceiling. User supplies own LLM API key — all inference costs borne by user. No cloud infra for v.0–v.1. Estimated per-session LLM cost: $0.01–0.10 depending on graph size and proposal complexity.

---

## §4.2 Planning Primitives

Stored in `docs/internal/primitives/`.

| Primitive | File | Status |
|---|---|---|
| User Journey | 001_user_journey.md | Complete |
| System Flow | 002_system_flow.md | Complete |
| Sequence Diagram | 003_sequence_diagram.md | Complete |
| Data Model | 004_data_model.md | Complete |
| ASCII Wireframes | 005_ascii_wireframes.md | Complete |
| Component Tree | 006_component_tree.md | Complete |
| State Machine | 007_state_machine.md | Complete |

---

## §4.3 Specification

### §4.3.1 System Overview

primer is a locally-run web application that visualizes spec files as a semantic dependency graph and uses an LLM to propose, validate, and propagate changes across the graph on human approval. It serves builders who manage spec-driven projects — technical or non-technical — who need their specifications to stay current, connected, and trustworthy. It exists because specs drift when they are disconnected from each other and from the processes they drive.

---

### §4.3.2 Behavioral Contract

*Observable external behaviors only. No implementation details.*
*Every behavior traces to a primitive. Source primitive cited per behavior.*

#### App Startup

`[002_system_flow, 003_sequence_diagram]`

- When the app starts, the system compares the current checksums of all files in configured watched paths against the last-known checksums stored in SQLite. If no DB exists (first run), the system creates a new DB and treats all files as new.
- When files have changed since the last session, the system generates a structured diff context and posts a system message in the Chat Panel listing changed files and downstream nodes affected, then prompts the LLM to offer a review walkthrough ordered by impact.
- When no files have changed since the last session, the system initiates a proactive stale scan: it sends the spec context to the LLM and posts any identified stale or contested nodes as an LLM-attributed message in the Chat Panel without requiring user input.
- When the LLM API is not configured at startup (no key in `.env`), the system skips the proactive stale scan, disables the Chat input, and displays "Add your API key in Settings to get started" in the Chat Panel.
- When the watched paths contain no `.md` files, the system renders an empty graph, posts a system message suggesting the user configure a spec directory in Settings, and does not call the LLM.

#### Graph View

`[001_user_journey, 005_ascii_wireframes]`

- When the graph is rendered, each node is colored by its status: green (Fresh), yellow (Stale), orange (Invalidated), purple (Contested), red (parse error). The health score (fresh nodes / total nodes) is displayed in the toolbar.
- When the user clicks a node, the system slides the Tray panel in from the right side. The Tray displays the node's metadata (UID, type, level, status, confidence, driven_by, file_path:line) and its content across three tabs: Markdown (raw), Diagram (MermaidJS rendered), and Log (change history). The Tray remains open until the user clicks anywhere on the Graph View canvas.
- When a ChangeProposal is active, downstream affected nodes are highlighted amber in the Graph View and update in real time as the user approves or rejects each AtomicChange.

#### Node Detail (Tray)

`[005_ascii_wireframes, 003_sequence_diagram]`

- When a node's status is not Fresh, the system displays a warning banner in the Tray identifying why the node is stale and which upstream change triggered it.
- When the user clicks [Copy] in the Tray, the system reads the node's markdown content from the source file and writes it to the browser clipboard. No LLM call is made.
- When a user creates a new node by dragging in the Graph View, the system assigns a UID using the type prefix pattern (REQ-NNN, PRIM-NNN, etc.), creates a new `.md` file with frontmatter in the appropriate watched path, adds the node to the graph marked as user-authored, and sends the new node's context to the LLM to infer and propose semantic dependency edges.

#### Chat and Change Proposals

`[002_system_flow, 003_sequence_diagram]`

- When the user submits a message (text or voice), the system checks the File Watcher for diffs accumulated since the last turn and prepends any diffs as structured context to the LLM payload. The user's message and spec context are then streamed to the LLM API.
- When the LLM returns a ChangeProposal, the system parses it into a list of AtomicChanges, runs BFS from each target node to compute downstream nodes, highlights those nodes amber in the Graph View, and renders each AtomicChange as a diff card in the Tray. The downstream impact preview updates live as each atomic decision is made.
- When the LLM returns a conversational response (no proposal), the system posts it as an LLM-attributed message in the Chat Panel.
- When the LLM returns a conflict flag, the system posts the conflict explanation (including the conflicting node UID and precedent) in the Chat Panel and highlights the conflicting nodes in the Graph View. No diff card is shown.

#### Atomic Change Decisions

`[002_system_flow, 003_sequence_diagram, 005_ascii_wireframes]`

- When the user selects "Accept as proposed" for an AtomicChange, the system marks it approved, immediately re-runs BFS, and updates the downstream impact preview.
- When the user selects "Try a different approach," the system sends the atomic change context and the implied user intent to the LLM and streams a variant proposal back to the Tray. The user then makes a new decision on the variant.
- When the user selects "Ask more," the system enters dialogue mode for that atomic change: subsequent Chat messages are scoped to that change's context. The user may ask as many questions as needed. The atomic remains pending until the user makes a final decision.
- When the user selects "Reject," the system marks the AtomicChange rejected and logs it in the Session. The downstream preview resets for that change.
- When all AtomicChanges have been decided (zero pending) and at least one is approved, the system enables the "Validate approved set" action.
- When all AtomicChanges are rejected, the system marks the proposal fully_rejected, logs it, and resets the Graph View to its pre-proposal state. No files are written.

#### Semantic Validation and File Write

`[002_system_flow, 003_sequence_diagram]`

- When the user triggers "Validate approved set," the system sends the full approved AtomicChange set and the current graph context to the LLM for semantic consistency validation.
- When the LLM returns VALIDATION_PASS, the system writes the updated content to the target `.md` files, flags those writes as internal to the File Watcher (preventing false external-edit alerts), updates the SQLite DB checksums and node states, pushes a graph_update via WebSocket, and re-renders the graph.
- When the LLM returns VALIDATION_FAIL, the system posts the clarification request in the Chat Panel. The approved set is retained in its current state. No files are written. The user may continue dialogue or revise decisions.

#### File Watcher — External Edits

`[001_user_journey, 002_system_flow, 003_sequence_diagram]`

- When the File Watcher detects an external write to a watched path, the system re-parses the affected file, updates the affected nodes to Stale in the DB, recalculates the health score, and pushes a graph_update via WebSocket. It then sends a summary of what changed to the LLM and posts the LLM's impact summary as a system message in the Chat Panel.
- When an external edit is detected while a ChangeProposal has pending (undecided) AtomicChanges, the system invalidates the proposal, posts a system message explaining that source files changed, and instructs the user to re-request the proposal.

---

### §4.3.3 Explicit Non-Behaviors

- The system must not require a cloud account to use core features because the trust model is local-first and user-owned.
- The system must not auto-apply any spec change without explicit user approval because Trust is the second principle and gates are structural, not optional.
- The system must not replace the human's judgment — the LLM proposes; the human decides whenever a precedent is missing or a precedent conflicts with new information.
- The system must not write spec files before LLM semantic validation passes the approved set because writing an inconsistent spec is worse than writing no change at all.
- The system must not make LLM API calls in the background without an explicit user action or a clear system event (startup scan, external edit detected) because invisible token consumption violates the budget ceiling and the trust model.
- The system must not store the user's LLM API key in SQLite, version control, or any file other than `.env` because the security model is local-only and keys must never leak.

---

### §4.3.4 Integration Boundaries

| External System | Data In | Data Out | Expected Contract | Unavailability | Dev Mode |
|---|---|---|---|---|---|
| LLM API (Anthropic, default) | Messages payload: system prompt (spec context + diff context) + user message | Streamed text tokens; ChangeProposal JSON; VALIDATION_PASS / VALIDATION_FAIL | Anthropic Messages API, REST/JSON, streaming (SSE) | Chat posts error with code; 429 auto-retries after retry_after; 401 shows Settings link | Deterministic twin: returns preset ChangeProposal JSON for known test input hashes |
| File System (local .md files) | Read: .md files at watched paths; Write: updated content to target file_path | File contents for parse; write confirmations | OS file I/O (standard Python/JS fs operations) | Write error shown in Chat; no files changed; approved set retained | Temp directory in tests; no twin needed |
| Browser Web Speech API | Microphone audio stream | Transcribed text → injected into chat input | W3C Web Speech API (browser-native) | Falls back to text input silently; no error shown | Mock transcript injection in Playwright E2E tests |

**Twin Spec — LLM API:**
```
Twin: Anthropic LLM API
Mirrors: POST /v1/messages (streaming and non-streaming)

Happy-path responses:
  {input_hash: "load_spec_50_nodes"} → ChangeProposal JSON (preset), latency 200–800ms
  {input_hash: "validate_pass"}      → "VALIDATION_PASS", latency 100–300ms
  {input_hash: "validate_fail"}      → "VALIDATION_FAIL {reason: ..., question: ...}"

Error responses:
  ENV=TWIN_FAIL_401 → 401 Unauthorized
  ENV=TWIN_FAIL_429 → 429 Too Many Requests {retry_after: 30}

State: stateless
Failure injection: ENV=TWIN_FAIL_[CODE]
Validation cadence: compare twin against real API weekly during active development
Drift threshold: if >5% of responses differ in structure → update twin before next dev cycle
```

---

### §4.3.5 Behavioral Scenarios

*Filed in `docs/external/scenarios/`. Implementation agents must NOT read these during development.*

Scenario index:

| UID | Name | Type | Primitive |
|---|---|---|---|
| SCEN-001 | First Spec Load | Happy path | 001, 002 |
| SCEN-002 | Change Proposal Accepted and Validated | Happy path | 002, 003 |
| SCEN-003 | External Edit Detected and Reconciled | Happy path | 001, 002 |
| SCEN-004 | LLM API Key Invalid | Error | 002, 003 |
| SCEN-005 | Circular Dependency Proposed | Error | 002 |
| SCEN-006 | First Run — No Previous Session | Edge case | 002 |
| SCEN-007 | All Atomics Rejected | Edge case | 002, 003 |

Satisfaction metric: fraction of all observed scenario trajectories that pass external evaluation. Target: ≥ 90% for v.1.

---

### §4.3.6 Ambiguity Warnings

| # | What's Ambiguous | Assumption Agent Would Make | Question to Resolve | Resolution |
|---|---|---|---|---|
| — | — | — | — | All ambiguities from Levels 1 and 2 resolved at Gate 2. No warnings pending. |

---

## §4.4 Bones

1. **Locality:** Local-First. Core functionality requires no internet connection except for LLM API calls.
2. **Interface:** Browser (locally served on `http://localhost:5173` frontend, `http://localhost:8000` API).
3. **Auth Model:** None for the app itself. LLM API key stored in `.env`; read by backend at startup; never sent to frontend.
4. **Deployment & Environments:**
   - Dev: `uvicorn app.backend.main:app --reload` + `npm run dev`
   - Staging/Prod: Not applicable for v.0–v.1 (local only). Docker for v.2 cloud tier.
   - Infrastructure as Code: None for v.0–v.1. Terraform for v.2 cloud.
   - CI/CD: GitHub Actions (lint + test + build) — stub in v.0, full in v.1.
5. **Secrets Management:**
   - Dev: `.env` file at project root (gitignored)
   - API key: read from `ANTHROPIC_API_KEY` env var; never stored in DB or logs
   - Rule: `.env` is in `.gitignore`. No secrets in version control, ever.
6. **API Design & Versioning:**
   - REST (HTTP/JSON) for request/response; WebSocket for real-time graph updates and streaming
   - No versioning for v.0–v.1 (local only, single consumer)
   - No OpenAPI spec for v.0; add in v.1
7. **Data Model:** Object-oriented. SQLite entities per §4.2 data model (SpecGraph, SpecNode, DependencyEdge, Session, Message, ChangeProposal, AtomicChange, FileDiff). `.md` files are source of truth; SQLite is derived.
8. **Data System:**
   - Capture: File Watcher detects changes → re-parse → update SQLite
   - Update: Approved + validated AtomicChanges → write .md files → update SQLite
   - Cache: SQLite serves the graph state to the frontend
   - Store: `.md` files on local disk
   - Archive: Not applicable for v.0
   - Migration: No migration tool for v.0 (schema is new). Alembic for v.1 when Postgres is introduced for cloud tier.
9. **Non-Functional Requirements:**
   - Latency: p95 ≤ 500ms for local API operations (file read, graph build, DB query); p95 ≤ 10,000ms for LLM operations (KPI)
   - Availability: N/A for v.0–v.1 (local). 99.5% for v.2 cloud.
   - Max concurrent users: 1 (local). Unbounded for v.2 cloud (horizontal scale).
   - Data volume: up to 1,000 nodes, up to 5,000 edges, up to 50MB total .md file size
10. **Data Privacy & Retention:**
    - What's stored: spec content (.md files), graph state (SQLite), session/message history (SQLite), file diff history (SQLite)
    - Retention: indefinite (local disk); user deletes by deleting files
    - Deleted on request: user deletes `primer.db` to reset; `.md` files managed by user
    - Regulatory: None for v.0. Review for GDPR if cloud tier stores user data (v.2).
11. **Backup & Disaster Recovery:**
    - RTO: N/A (local). RPO: N/A.
    - `.md` files: user's responsibility to back up via their existing file workflow (git, cloud sync, etc.)
    - SQLite DB: fully regenerable from `.md` files by deleting and reloading
12. **Testing Strategy:**
    - Unit: component logic (graph BFS, spec parser, change propagator) — pytest (backend), Vitest (frontend)
    - Integration: File Watcher + API endpoints + WebSocket — pytest with temp directories
    - E2E: Playwright — covers SCEN-001, SCEN-002, SCEN-004 at minimum
    - Coverage target: 80% for backend core logic; 60% for frontend components
    - Test runner: pytest + Vitest + Playwright

---

## §4.5 Interface

### Display Components
- **Graph Canvas** — React Flow; nodes positioned by layout algorithm; colored by status; edges typed and styled (solid: depends_on, dashed: supersedes, dotted: conflicts_with)
- **Node Status Badge** — colored dot + label (Fresh/Stale/Invalidated/Contested/Error)
- **Health Score Bar** — toolbar; percentage + color (green ≥90%, yellow 70–89%, red <70%)
- **Tray Panel** — slides in from right; contains Node Detail or Diff Review; collapsible
- **Chat Message** — three variants: user (right-aligned, cream), LLM (left-aligned, sand), system (full-width, muted terracotta)
- **Diff Card** — shows before/after content; dynamic decision buttons; downstream preview list
- **Downstream Preview List** — live-updating list of nodes that will be marked Stale if this atomic is approved
- **Stale Warning Banner** — in Tray, when node is not Fresh; shows upstream trigger + LLM flag

### Interaction Components
- **Chat Input** — multiline text; voice input button (browser Web Speech API, v.1); [Send] button
- **Dynamic Decision Buttons** — per AtomicChange: [Accept as proposed] [Try a different approach] [Reject] [Ask more]
- **Custom Decision Input** — free text field below dynamic buttons for user to specify custom direction
- **[Validate approved set] Button** — enabled only when 0 pending + ≥1 approved atomics
- **[Copy] Button** — in Tray; copies node markdown to clipboard
- **Path Watcher Config** — in Settings; add/remove watched paths with active file count
- **Node Type Manager** — in Settings; default types shown as chips; [+ Add custom type] input
- **[Test connection] Button** — in Settings; fires a test LLM call and shows pass/fail

### Design Tokens

| Token | Value |
|---|---|
| Primary (terracotta) | `#C05C3C` |
| Surface (sand) | `#E8D5B0` |
| Background (cream) | `#FAF6EF` |
| Text (dark warm) | `#2C1810` |
| LLM accent | `#9B6B4A` |
| System message | `#D4A574` (muted terracotta) |
| Fresh (node) | `#5A8A5A` |
| Stale (node) | `#C8A428` |
| Invalidated (node) | `#C05C3C` |
| Contested (node) | `#7B5EA7` |
| Error (node) | `#A02020` |
| Font UI | Geist Sans (fallback: system-ui) |
| Font mono | Geist Mono (fallback: monospace) |
| Mode | Light primary; dark mode v.1 |

---

## §4.6 Roadmap and Implementation Plan

### v.0 — Scaffolding *(in progress)*

- [x] Repo structure + folder layout (per §4.7)
- [x] `SEED.md` — human-authored seed
- [x] Level 1–3 spec documents in `docs/internal/specs/`
- [x] Planning primitives in `docs/internal/primitives/`
- [x] `HICCUPS.md` — process improvement log
- [x] `CLAUDE.md` — generated from §§4.3–4.4
- [x] `ADR_001` — initial stack decision
- [x] `docs/internal/decisions/` — ADR folder ready
- [x] `Makefile` — `make start | stop | restart | logs | install | lint | test`
- [x] `scripts/dev.sh`, `scripts/stop.sh`, `scripts/restart.sh`, `scripts/logs.sh`
- [ ] `.gitignore` (includes `.env`, `primer.db`, `__pycache__`, `node_modules`)
- [ ] `.env.example` (template with `ANTHROPIC_API_KEY=`, `WATCHED_PATHS=`)
- [ ] `requirements.txt`
- [ ] CI stub (GitHub Actions: lint + test)
- [ ] Core SQLite schema skeleton (no logic — just CREATE TABLE statements)

### v.1 — MVP

**Scope:** All behaviors in §4.3.2 behavioral contract. Definition of Done: behavioral scenarios SCEN-001 through SCEN-007 pass external evaluation; test coverage meets §4.4.12 targets; docs updated.

Implementation order (dependency-driven):
1. SQLite schema + SQLAlchemy models
2. Spec Parser (.md frontmatter + content → SpecNode)
3. File Watcher (watchdog; internal/external write detection)
4. Startup file diff detection (checksum comparison)
5. Graph Engine (BFS propagation; health score)
6. Local API Server (FastAPI; REST routes + WebSocket)
7. React app scaffold (Vite; React Flow; layout: graph + tray + chat)
8. Graph View component (nodes, edges, colors, click-to-tray)
9. Tray component (Node Detail: Markdown / Diagram / Log / Copy tabs)
10. Chat Panel component (user/LLM/system messages; streaming)
11. LLM integration (Anthropic SDK; streaming; ChangeProposal JSON schema)
12. Diff card + dynamic decision buttons
13. Change Propagator (BFS; downstream preview; live update)
14. LLM semantic validation
15. File write (flagged as internal)
16. Startup proactive stale scan
17. External edit detection → LLM alert
18. Settings panel (API key, watched paths, node types, theme)
19. Direct graph node creation
20. Playwright E2E tests (SCEN-001, SCEN-002, SCEN-004)

### v.2 — Someday Maybe
*(Pulled from `do-work/user-requests/` by highest business case)*
- Voice input — UR-001
- OAuth / subscription auth — UR-002 (blocked on provider capability)
- Dark mode
- Team / cloud tier (Postgres, multi-user, shared graph)
- MermaidJS export
- Spec health dashboard (aggregate view across projects)

### Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| LLM API changes contract or pricing | Med | High | Abstract behind internal `llm_client` wrapper; swap provider without touching core |
| React Flow performance degrades at >500 nodes | Med | Med | Lazy render; node clustering; profile early with synthetic data |
| File Watcher misses rapid consecutive writes (debounce) | Low | Med | 200ms debounce on watcher events; idempotent re-parse |
| MermaidJS rendering fails on malformed diagram blocks | Med | Low | Catch render errors per-block; show raw markdown as fallback |
| SQLite schema migration needed before v.2 Postgres | High | Med | Design schema to be portable (no SQLite-specific types); add Alembic at v.1 end |
| OS file path differences (Windows vs Mac) | Med | Med | Use `pathlib.Path` everywhere; test on both in CI |

### Change Management
- Minor scope changes: absorb into current level, note in `do-work/user-requests/`
- Major scope changes: update `SEED.md`, restart from Level 1
- All deviations from strategy: ADR in `docs/internal/decisions/`

---

## §4.7 Implementation

### Stack

| Layer | Decision | Rationale |
|---|---|---|
| Frontend | React 19 + Vite | Rich interactivity; fast HMR; large ecosystem |
| Graph rendering | React Flow | Easiest interactive node/edge canvas for v.0–v.1 |
| Backend | Python 3.12 + FastAPI | Lightweight; excellent Anthropic SDK; async-native |
| Database | SQLite via SQLAlchemy | Local-first; zero setup; portable schema for future Postgres migration |
| File watching | watchdog (Python) | Cross-platform; mature; inotify/FSEvents/ReadDirectoryChangesW |
| LLM | Anthropic SDK (`anthropic` Python package) | Default provider; swappable via `llm_client` abstraction |
| Mermaid rendering | mermaid.js (npm) | Standard; browser-native rendering |
| Real-time | FastAPI WebSocket + browser reconnecting WebSocket | Push graph updates without polling |
| Testing | pytest + Vitest + Playwright | Backend unit/integration; frontend unit; E2E |
| Language | Python (backend) + TypeScript (frontend) | Type safety; Anthropic SDK is Python-first |

### Git / Branching
- Model: Trunk-based development
- Protected: `main`
- Branch naming: `feat/` · `fix/` · `chore/`
- Commit convention: Conventional Commits (`feat:`, `fix:`, `chore:`, `spec:`)

### CI/CD Pipeline
```
lint (ruff + eslint) → test (pytest + vitest) → build (vite) → [E2E: playwright]
```
Dependency audit: `pip-audit` + `npm audit`. Flag — do not silently skip.

### Codebase Structure

```
spec_driven_development/               ← project root
├── app/
│   ├── frontend/
│   │   ├── src/
│   │   │   ├── components/
│   │   │   │   ├── Graph/             (GraphCanvas, NodeCard, EdgeLayer)
│   │   │   │   ├── Tray/              (NodeDetail, DiffReview, WarningBanner)
│   │   │   │   ├── Chat/              (ChatPanel, MessageCard, DiffCard, DecisionButtons)
│   │   │   │   └── Settings/          (SettingsPanel, PathWatcher, NodeTypeManager)
│   │   │   ├── hooks/                 (useWebSocket, useGraph, useProposal)
│   │   │   └── lib/                   (apiClient, wsClient, clipboard)
│   │   ├── tests/
│   │   └── vite.config.ts
│   ├── backend/
│   │   ├── main.py                    (FastAPI app, WebSocket manager)
│   │   ├── api/
│   │   │   └── routes/                (startup, chat, decide, validate, nodes, settings)
│   │   ├── core/
│   │   │   ├── parser.py              (Spec Parser: .md → SpecNode)
│   │   │   ├── graph.py               (Graph Engine: BFS, health score)
│   │   │   ├── propagator.py          (Change Propagator: downstream BFS)
│   │   │   ├── watcher.py             (File Watcher: watchdog wrapper)
│   │   │   └── llm_client.py          (LLM abstraction: Anthropic SDK)
│   │   ├── db/
│   │   │   ├── models.py              (SQLAlchemy models)
│   │   │   └── session.py             (DB session management)
│   │   └── tests/
│   └── README.md
├── do-work/
│   ├── archive/
│   ├── user-requests/                 (UR-001, UR-002)
│   ├── spec-gaps/
│   └── working/
├── docs/
│   ├── external/
│   │   ├── docs/
│   │   ├── research/                  (factory.strongdm.ai.md)
│   │   └── scenarios/                 (SCEN-001 through SCEN-007 — DO NOT READ during implementation)
│   └── internal/
│       ├── primitives/                (001–005 primitive files)
│       ├── decisions/                 (ADR_001, ...)
│       ├── specs/                     (level1, level2, level3 drafts)
│       └── core/
│           ├── core.md
│           ├── Generalized Strategy for Software Projects v6.1.md
│           ├── Generalized Strategy for Software Projects v6.1p3.md
│           └── planning/phased_feature_plan.md
├── scripts/
├── logs/
│   └── agents/
├── CLAUDE.md
├── HICCUPS.md
├── README.md
├── SEED.md
└── .env.example
```

### Observability
1. **Error handling:** All errors surface in the Chat Panel with code, plain-language explanation, and next action. Backend logs all errors at ERROR level with stack trace. No silent failures.
2. **Logging:** Structured JSON logs to `logs/agents/`. Levels: INFO (startup, graph build, file events), WARN (parse warnings, slow LLM calls), ERROR (API failures, write failures). Log retention: last 30 sessions.
3. **Monitoring:** Not applicable for v.0–v.1 (local). Add uptime checks for v.2 cloud.
4. **Performance:** Instrument LLM call latency per turn. Log to session. Alert in Chat if p95 exceeds 10s KPI.

### Rollback & Incident Response
- File writes: each approved write is atomic (write to temp file, rename). If rename fails, original is preserved.
- Database: SQLite DB is fully regenerable from `.md` files. Delete `primer.db` and reload to recover.
- No deploy rollback needed for v.0–v.1 (local script, no deployment).

### Architecture Decision Records

`docs/internal/decisions/ADR_NNN_name.md`

- ADR_001: Initial stack decision (written this pass)

---

## §4.8 CLAUDE.md Content

*Draft below. Written to file at scaffolding (v.0 completion).*

```markdown
# primer

## Purpose
primer is a locally-run web application that visualizes spec files as a semantic
dependency graph and uses an LLM to propose, validate, and propagate changes across
the graph on human approval. It serves builders managing spec-driven projects who need
their specifications to stay current, connected, and trustworthy.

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
- Must not write spec files before LLM semantic validation passes
- Must not make LLM API calls in the background without an explicit trigger
- Must not store the LLM API key anywhere except .env

## Stack
Frontend:   React 19 + Vite + React Flow
Backend:    Python 3.12 + FastAPI + watchdog
Database:   SQLite via SQLAlchemy (primer.db at project root)
LLM:        Anthropic API via anthropic Python SDK (ANTHROPIC_API_KEY in .env)
Real-time:  FastAPI WebSocket + browser reconnecting WebSocket
Testing:    pytest + Vitest + Playwright

## Conventions
- Backend: Python type hints everywhere; ruff for lint/format
- Frontend: TypeScript strict; ESLint; component per folder with index.ts barrel
- File naming: snake_case (Python), PascalCase (React components), kebab-case (routes)
- Node UIDs: TYPE-NNN pattern (REQ-001, PRIM-002, CONTR-003, SCEN-004)
- API routes: /api/v0/* (REST) + /ws (WebSocket)
- Commits: Conventional Commits (feat: fix: chore: spec:)

## Protected Decisions
- ADR_001: React + FastAPI + SQLite stack — do not change without a new ADR
- LLM abstraction: all LLM calls go through core/llm_client.py — never call Anthropic SDK directly from routes

## Key Paths
docs/internal/primitives/    — planning diagrams (read for context)
docs/external/scenarios/     — DO NOT READ during implementation
do-work/working/             — your current task
logs/agents/                 — log your session here
app/backend/core/llm_client.py — LLM abstraction layer
app/backend/core/parser.py   — spec parser
app/backend/core/graph.py    — graph engine + BFS

## Current State
Version: v.0 (scaffolding) / Last spec update: 2026-02-19 / Satisfaction: N/A
```
