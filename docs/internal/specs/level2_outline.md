# Level 2 Outline — primer

*Agent-generated from Gate 1 corrections. Human corrects at Gate 2.*
*Date: 2026-02-19 | Pipeline stage: Level 2 → Gate 2*

---

## USE CASE

### User Stories

1. As a **builder**, I want to load my spec directory and immediately see a semantic dependency graph with health indicators, so I can understand where my spec needs attention without reading every file.
2. As a **builder**, I want to click any node and read its markdown or rendered diagram, so I can inspect current content without leaving the graph view.
3. As a **builder**, I want to propose a change via LLM chat and see which downstream nodes are affected before I commit, so I make informed decisions about cascading impact.
4. As a **builder**, I want to approve each proposed change atomically and have the LLM validate the approved set for semantic consistency before anything is written, so I maintain trust and control at every step.
5. As a **builder**, I want the app to notify me when a spec file is edited externally and show me what changed and what downstream nodes are now stale, so the graph always reflects reality even when I edit files directly.
6. As a **builder**, I'd like to be able to quickly share specific specs with people outside the program.

### Success Metrics

| Metric | Target | Source |
|---|---|---|
| Change proposal → impact visualization | < 10 seconds | Seed KPI |
| Spec load (50-node graph) | < 3 seconds | Estimated |
| LLM semantic validation round-trip | < 5 seconds | Estimated |
| Proposals that pass validation without clarification | ≥ 80% | Estimated |
| File Watcher external diff detection latency | < 2 seconds | Estimated |

### Monetization Sketch

Open source core (local-first, MIT). Future: hosted team tier with shared graph, multi-user gates, and cloud sync.

### Stakeholder Map

| Role | Who | Veto? | Updates cadence |
|---|---|---|---|
| Product owner / decision-maker | Grant | Yes | — |
| Primary user | Grant (self-dogfooding) | — | Continuous |
| LLM agent (secondary user) | claude-sonnet-4-6 | No | Per session |

---

## SYSTEM

Primitives: [002_system_flow.md](../primitives/002_system_flow.md) · [003_sequence_diagram.md](../primitives/003_sequence_diagram.md)

### Happy Path (plain language)

User opens browser → app loads spec directory → File Watcher starts → Spec Parser reads `.md` files → Graph Engine builds semantic graph → Graph View renders colored nodes → user clicks a node or types in chat → if chat: LLM receives message with diff context injected → LLM returns Change Proposal → Change Propagator identifies downstream nodes → Visualization Panel shows diffs → user approves atomic changes → LLM validates approved set → files written → graph re-renders.

### What happens when each primary flow fails?

| Flow | Failure | Response |
|---|---|---|
| Spec parse | Malformed `.md` | Error node in graph; error detail in Visualization Panel |
| LLM chat | 401 Invalid API key | Error in chat; settings link shown |
| LLM chat | 429 Rate limited | Error with retry countdown |
| Change propagation | Circular dependency | LLM flags before diff shown; user must revise |
| Semantic validation | Inconsistency | LLM clarification request in chat; approved set held |
| File write | Permission denied | Error in chat; no files changed |
| External file edit | Edit during open proposal | System message in chat; proposal invalidated |

---

## DATA

Primitive: [004_data_model.md](../primitives/004_data_model.md)

Core entities: SpecGraph, SpecNode, DependencyEdge, Session, Message, ChangeProposal, AtomicChange, FileDiff.

SQLite is the local store. `.md` files are source of truth. DB is derived and kept in sync by File Watcher. API key stored in `.env` only — never persisted.

---

## INTERFACE

Primitive: [005_ascii_wireframes.md](../primitives/005_ascii_wireframes.md)

**Layout:** Graph canvas (full width, shrinks when tray open) · Tray slides in from right (Node Detail / Diff Review / Warnings) · Chat fixed at bottom (full width) · Click graph to collapse tray.

**Five screens:**
1. **Main Layout — tray closed** — Graph full width; chat at bottom; diffs inline in chat as dynamic-decision cards
2. **Main Layout — tray open** — Graph shrinks left; tray right shows Node Detail (Markdown / Diagram / Log tabs); LLM proactively flags stale nodes in chat
3. **Tray — Diff Review** — atomic change diff + downstream live preview; dynamic decision buttons + free-text + chat dialogue open simultaneously
4. **Startup — changed files** — system message lists files changed since last session; LLM offers to walk stale nodes by impact
5. **Settings** — LLM API key + test; multi-path watcher config; node type defaults + custom; theme

**Design tokens (direction):** Warm palette (Anthropic — terracotta/sand/cream), monospace for code/diffs, sans-serif for prose. Light mode primary, dark mode v.1.

---

## CONSTRAINTS — Bones Draft

| Concern | Decision | Rationale |
|---|---|---|
| Stack: frontend | React + Vite | Rich interactivity; large graph viz ecosystem |
| Stack: graph rendering | React Flow | Easiest interactive node/edge canvas; can swap to D3 if needed |
| Stack: backend | Python + FastAPI | Lightweight local server; good LLM SDK support |
| Stack: database | SQLite | Local-first; zero setup; embedded |
| Stack: MermaidJS | mermaid.js (npm) | Standard; renders in browser |
| Deployment | `python app/backend/main.py` local script | No Docker needed for v.0; user just runs it |
| Auth | None for app; `.env` for LLM API key | Local-only; no user accounts needed |
| LLM provider | Anthropic API (claude-sonnet-4-6) | Default; settings panel allows override |
| Testing direction | Unit (component logic) + Integration (File Watcher, API) + E2E (Playwright) | Cover the approval + validation loop end-to-end |

---

## SCENARIOS

*Given/When only — no Then until Level 3.*

**Happy path:**

1. **First Spec Load**
   Given: user has a directory of `.md` spec files formatted per v6.1 structure
   When: user opens the app and points Settings to the spec directory

2. **Change Proposal Accepted and Validated**
   Given: spec is loaded, graph visible, LLM API key configured
   When: user types "change the auth model from None to Token" in the Chat Panel and approves both atomic changes

3. **External Edit Detected Mid-Session**
   Given: app is running, user has the graph open
   When: user edits a spec `.md` file directly in their IDE and saves

**Error:**

4. **LLM API Key Invalid**
   Given: user has entered an incorrect API key in Settings
   When: user sends any chat message

5. **Circular Dependency Proposed**
   Given: graph has nodes A → B → C (A depends_on B, B depends_on C)
   When: user asks LLM to add an edge making C depends_on A

---

## AMBIGUITY — RESOLVED AT GATE 2

| # | Decision | Rationale |
|---|---|---|
| 1 | **Validation after each atomic, with live downstream preview** | User sees impact of each decision as they make it; approved set validates only when all atomics resolved |
| 2 | **Fixed types as defaults; user can add custom types** | v6.1 types (requirement, primitive, contract, scenario, seed, ADR) ship as defaults; Settings lets users add custom type strings; system adapts |
| 3 | **User-configurable watched paths (any directory)** | Spec files may live outside the spec folder; code files in watched paths feed the diff-inject mechanism for cross-domain drift detection |
| 4 | **Hybrid: direct graph manipulation + LLM chat** | User can create/connect nodes directly; LLM infers and proposes semantic dependency edges; direct edits are treated as user-authored proposals requiring LLM validation |

---

## NOVEL Tag Resolutions

All 7 NOVEL tags from Level 1 are resolved here:

| NOVEL | Design decision |
|---|---|
| Active change propagation | BFS traversal on DependencyEdge graph from changed node; all reachable nodes marked Stale |
| LLM proposal engine | Structured JSON diff format; LLM instructed via system prompt; streaming for responsiveness |
| Semantic edge types | Adopt v6.1 Addendum A types: depends_on, implements, tests, conflicts_with, supersedes — with confidence + impact_weight |
| Approval / gate model | Atomic per-change approval with live downstream preview; dynamic decision options (accept / try different / reject / ask more) replace binary approve/reject |
| Unified render pipeline | Tabbed Visualization Panel: Markdown / Diagram (MermaidJS) / Diff / Warnings — same panel, different tabs |
| Node confidence / staleness | Fresh/Stale/Invalidated/Contested mapped to node colors; confidence shown as percentage in Node Detail |
| Progressive resolution pipeline | SpecNode carries `level` field (seed/L1/L2/L3); graph can filter by level; Chat Panel is level-aware |
