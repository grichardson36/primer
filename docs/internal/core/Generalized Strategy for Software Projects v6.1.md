Purpose: A collaborative resolution protocol for building software — human and agent co-authoring the spec at increasing resolution until implementation is deterministic.

Model: The bottleneck is specification quality. Agents generate; humans correct. Start with the most compressed form (seed) and unfold toward full definition through iterative passes. Stop when agent guesses at the next level require no correction.

Philosophy: AI agents don't ask clarifying questions — they make assumptions. This protocol makes assumptions visible and correctable at the cheapest possible moment, before they compound into implementation. Each resolution level is a complete representation of the whole system at lower fidelity — not a partial completion of one concern.

Execution: This document is an Attractor-compatible spec. §2 defines the forward pipeline DOT graph. §3 defines the NLSpec for each node. §4 defines what full resolution looks like (the agent's target state). §8 defines the living spec loop — how the running system feeds observations back into the spec at the right resolution level, maintaining determinism over time. Feed §3 node specs directly to a coding agent at each stage.

Seed prompt: "I want to build a app both around and using the seed files in this codebase. I't s a program that allows people to manage and drive *semantic* development with semantic graph dependency, progressive resolution of the problem/solution landscape, and eventually create and maintain ironclad specs that can be produced to autonomously drive business operations, code creation, and any other information-based ongoing effort. Bringing software engineering and codebase principles to specs/semantics. Funny thing is this is a meta-project, so we will be using this process as both a trial-run guide and the philosophy to build the product. The actual product looks like a locally-running web app that talks with the user using LLMs to make the changes, displays .md, semantic graph relations, rendered mermaidjs and ASCII (see ASCII skill). Like Obsidian but with warm tones (kind of like Anthropic) for managing specs. the idea is that the specs will drive changes in the code or the business organization - they always have but have been spread across different contexts. Others have tried to fix this with creating rigid systems, but these are hard to maintain and keep them current. I want it to be as effortless as talking to an LLM who understands the landscape and will propose visual changes in real time, track the depency changes across the spec, and make those changes on user approval. Use the "Generalized Strategy...." docs as both your guide on our process and philosophy but also run this step by step with me to produce this very product."

---

## 0. Principles %%ranked at seed time — referenced when tradeoffs arise%%

1. Speed
2. Trust
3. Security
4. Scalability
5. Accessibility

**Exit criteria:** Ranked in seed before pipeline starts.

---

## 1. Seed Template

The only artifact the human authors. Everything downstream is agent-generated and human-corrected.

```
ANALOGUE SEED:     [e.g. "Zillow for airport hangars", "Gmail for X", "Stripe but local"]
PROBLEM:           [what does the problem look like — 1 sentence]
SOLUTION:          [observable result in X minutes — 1 sentence]
PRINCIPLES ORDER:  [rank 1–5: Speed / Trust / Security / Scalability / Accessibility]
SUCCESS METRIC:    [1 measurable number — DAU / conversion rate / error rate / task time]
BUDGET CEILING:    [monthly $ — compute, storage, API, licensing]
NON-BEHAVIORS:     [what this must NOT do — at least 1, format: "must not X because Y"]
```

The analogue seed does real work: it imports a proven pattern — inheriting UX conventions, data model shape, and edge cases already solved. What remains after the analogue is where novel design happens, and that remainder is smaller and better-scoped. NOVEL: tags in §3.1 mark where the analogue doesn't fit.

---

## 2. Pipeline

### 2.1 DOT Graph

```dot
digraph spec_pipeline {
  rankdir=TB;

  seed      [shape=box,          label="Seed\n(human input)"];
  expand_1  [shape=ellipse,      label="Level 1 Agent\nSketch — all concerns at 1-sentence resolution"];
  gate_1    [shape=hexagon,      label="Human Gate 1\nCorrect wrong pixels"];
  expand_2  [shape=ellipse,      label="Level 2 Agent\nOutline — all concerns at paragraph/diagram resolution"];
  gate_2    [shape=hexagon,      label="Human Gate 2\nResolve structural gaps + ambiguities"];
  expand_3  [shape=ellipse,      label="Level 3 Agent\nDraft — full spec population"];
  gate_3    [shape=hexagon,      label="Human Gate 3\nResolve ambiguity warnings",
             goal_gate="true"];
  validate  [shape=ellipse,      label="Primitive Validator\nReconstruct behavioral contract from primitives alone"];
  ready     [shape=doublecircle, label="Implementation-Ready\nHandoff to execution pipeline"];

  // Forward edges
  seed      -> expand_1;
  expand_1  -> gate_1;
  gate_1    -> expand_2  [label="approved"];
  expand_2  -> gate_2;
  gate_2    -> expand_3  [label="approved"];
  expand_3  -> gate_3;
  gate_3    -> validate  [label="ambiguity_warnings=0"];
  validate  -> ready     [label="reconstruction_pass=true"];

  // Retry edges
  gate_1    -> expand_1  [label="major misread — re-expand",           style=dashed];
  gate_2    -> expand_2  [label="structural gaps remain",              style=dashed];
  gate_3    -> expand_3  [label="new ambiguities surfaced",            style=dashed];
  validate  -> expand_3  [label="reconstruction_fail → which concern", style=dashed];
}
```

### 2.2 Context Fidelity

| Transition | Mode | Reason |
|---|---|---|
| seed → expand_1 | `full` | Agent needs complete seed |
| gate_N → expand_N+1 | `full` | Agent needs all prior corrections in context |
| gate_3 → validate | `none` | Validator reads only primitives — blind to behavioral contract by design |
| validate → ready | `truncate` | Compress spec session; implementation agents get clean context |

### 2.3 Goal Gate

`gate_3` is the goal gate. The pipeline cannot exit until all three conditions are met:

1. `ambiguity_warnings = 0` — all warnings resolved or explicitly accepted with rationale
2. Scenario traceability — every scenario in `docs/external/scenarios/` cites a source primitive
3. `reconstruction_pass = true` — primitive validator reconstructs behavioral contract without gaps

---

## 3. NLSpecs

One per expansion node. Feed directly to a coding agent at each stage.

---

### 3.1 Level 1 — Sketch

```
Input: Completed seed template (§1)

Task: Generate a Level 1 sketch — the entire system at 1-sentence resolution across all concerns.

Output format (exactly this structure):

USE CASE
  Problem:    [1 sentence]
  Solution:   [observable result in X minutes — 1 sentence]
  User:       [primary user — 1 phrase]
  KPI:        [1 candidate metric]

SYSTEM
  Components: [comma-separated names only]
  Flow:       [primary data flow — 1 sentence]

DATA
  Entities:   [comma-separated names only]

INTERFACE
  Screens:    [comma-separated screen/view names only]

CONSTRAINTS
  Locality:   [Local | Local-First | Cloud-First | Cloud]
  Interface:  [CLI | Browser | Native | Messaging]
  Auth:       [None | Token | OAuth | RBAC | SSO]

SCENARIOS
  Names:      [2–3 scenario names only — no detail]

NOVEL
  [List anything where the analogue seed doesn't map cleanly]
  [Format: NOVEL: [concern] — [why the analogue doesn't fit here]]

Rules:
- Import the analogue seed's patterns aggressively — UX conventions, data model shape, solved edge cases
- Do not ask clarifying questions — guess and surface uncertainty via NOVEL: tags only
- If the seed is ambiguous, pick the most conservative reasonable interpretation
- Output must fit in one screen — if it doesn't, you are at the wrong resolution level
- Every NOVEL: tag is a signal to the human that design work is required at this concern
```

---

### 3.2 Level 2 — Outline

```
Input: Level 1 sketch + human corrections from Gate 1

Task: Generate a Level 2 outline — all concerns at paragraph and diagram resolution.

Output:

USE CASE
  - 3–5 user stories (As [user], I want [action] so that [outcome])
  - Success metrics with numbers (use seed value; estimate if human hasn't specified)
  - Monetization model sketch (1 sentence)
  - Stakeholder map: who has veto / who needs updates / who decides

SYSTEM
  - Mermaid flowchart: happy path for primary flow only
  - Mermaid sequenceDiagram: primary auth or API flow, including one failure branch
  - For each primary flow, explicitly state: "What happens when this fails?"
    If no clear answer exists, surface as AMBIGUITY

DATA
  - Mermaid erDiagram: entities + key attributes + relationships + cardinality

INTERFACE
  - ASCII wireframes: 3–5 primary screens
  - One wireframe per distinct screen type — not every state yet

CONSTRAINTS (Bones draft)
  - Stack direction: frontend / backend / database choices
  - Deployment target
  - Auth model decision with rationale
  - Testing strategy direction

SCENARIOS
  - 3 happy-path + 2 error scenarios
  - Format per scenario: Name / Given / When (no Then yet — deferred to Level 3)

AMBIGUITY
  - Every decision point where two reasonable interpretations exist
  - Format: AMBIGUITY [N]: [what's unclear] / [interpretation A] / [interpretation B]

Rules:
- Every element must trace to Level 1 sketch — flag any new concept with NOTE: NEW CONCEPT
- NOVEL: tags from Level 1 require an explicit design decision here — do not carry forward unresolved
- Happy-path bias check: for every primary flow, name at least one failure path
- Diagrams live in docs/internal/primitives/ using UID_primitive_name.md naming
- A primitive is done when a developer who wasn't in the room can reconstruct all decisions from it
  If you can't draw it, you don't understand it yet — surface as AMBIGUITY instead of guessing
```

---

### 3.3 Level 3 — Draft

```
Input: Level 2 outline + human corrections from Gate 2

Task: Generate a Level 3 draft — complete population of all spec sections (§4 of this document).
Produce each section fully. No stubs. No "TBD."

BEHAVIORAL CONTRACT (§4.3.2)
  - Format: "When [condition], the system [behavior]."
  - Cover: primary flows + all error flows + boundary conditions
  - No implementation details — observable external behavior only
  - Every behavior must trace to a Level 2 primitive
  - If a behavior has no primitive ancestor, do not include it — flag as AMBIGUITY WARNING

NON-BEHAVIORS (§4.3.3)
  - Minimum 3, derived from: seed non-behaviors + analogue seed boundaries + AMBIGUITY resolutions
  - Format: "The system must not [behavior] because [reason]."

INTEGRATION BOUNDARIES (§4.3.4)
  - Every external system gets a Dev Mode entry defining simulated twin behavior during development
  - Default: build against twin, swap at integration test stage

BEHAVIORAL SCENARIOS (§4.3.5)
  - Minimum: 3 happy-path + 2 error + 2 edge-case
  - Complete Given/When/Then for all
  - Each scenario MUST cite its source primitive:
      Primitive: [UID_primitive_name]
  - File to docs/external/scenarios/ — NOT inline in this document
  - These are never placed in implementation agent context during development

AMBIGUITY WARNINGS (§4.3.6)
  - Every unresolved AMBIGUITY from Level 2 appears here
  - Format: # / What's ambiguous / Assumption agent would make / Question to resolve
  - An ambiguity explicitly accepted (not resolved) must include rationale for acceptance
  - Pipeline cannot proceed to Gate 3 until all warnings are resolved or accepted

ALL REMAINING SECTIONS
  - Populate §§4.1–4.7 completely
  - Bones (§4.4): assign numbers to all NFR targets — no blank cells
  - Roadmap (§4.6): v.0 scaffolding tasks enumerated; v.1 scope defined
  - CLAUDE.md content: draft inline, to be written to file at scaffolding

Rules:
- Scenarios are filed externally — never inline
- If a behavior has no primitive ancestor, flag it rather than include it
- Accepted ambiguity warnings must include rationale — "accepted" is not the same as "ignored"
```

---

### 3.4 Primitive Validator

```
Input: Level 3 primitives ONLY

Permitted reads:
  docs/internal/primitives/ — User Journey, System Flow, Sequence Diagram,
  ER Diagram, State Machine, ASCII Wireframes, Component Tree

Prohibited reads (enforced via PreToolUse hook):
  docs/internal/specs/ — Behavioral Contract, Non-Behaviors
  docs/external/scenarios/ — Behavioral Scenarios

Task: Attempt to reconstruct the behavioral contract from primitives alone.

Process:
  1. Read all primitives in docs/internal/primitives/
  2. Generate: what behavioral contract would you write from these primitives alone?
     Do this before reading the actual behavioral contract.
  3. Read the actual behavioral contract
  4. Compare: identify behaviors in the actual contract that are absent, ambiguous,
     or contradicted by your reconstruction

Output:

RECONSTRUCTION RESULT: [PASS | FAIL]

If PASS:
  - Verify scenario traceability: every scenario in docs/external/scenarios/
    cites a primitive UID. Flag any orphaned scenarios (no primitive citation).
  - Output: VALIDATOR PASS — ready for implementation handoff

If FAIL:
  - For each gap:
      FAIL [concern]: [which primitive was insufficient]
      Missing:        [what behavior the primitive failed to encode]
      Recommendation: [which primitive needs more resolution]
  - Do not proceed — return to Level 3 agent with this specific failure report
  - The Level 3 agent must update the identified primitive, not just the behavioral contract

Rules:
- A primitive fails if a developer reading it alone would make different design decisions
- The validator is blind to intent — only what is explicitly encoded in the diagram counts
- Partial fails are valid: one concern can fail while others pass
- Orphaned scenarios (no primitive citation) are a fail condition for traceability
```

---

## 4. Full Resolution Reference

The target state. Level 3 agent populates these sections completely.

---

### 4.1 Use Case

1. **Analogue Seed** — phrase that imports the proven pattern
2. **Problem → Solution** — what problem looks like / observable result in X minutes
3. **Users** — stories: As [user], I want [action] so that [outcome]
4. **Stakeholder Map**
   - Who has veto power?
   - Who needs status updates, and at what cadence?
   - Who is the product owner / decision-maker?
5. **Success Metrics / KPIs** — measurable business outcomes, not "tests pass"
6. **Monetization Strategy**
7. **Budget / Cost Model** — compute, storage, API costs, licensing — monthly ceiling

**Exit criteria:** Use case in one sentence. Non-technical stakeholder can explain it back. Success metrics are measurable numbers.

---

### 4.2 Planning Primitives

Produced by Level 2 agent, refined by Level 3 agent. Stored in `docs/internal/primitives/`.

```
Analogue Seed        →  inherit proven pattern, constrain solution space
User Journey         →  enumerate full user landscape + failure paths
System Flow          →  enumerate all system paths, decisions, integrations
Sequence Diagram     →  system-to-system interaction: auth, APIs, async, failure branches
Data Model           →  enumerate all data shapes and relationships
State Machine        →  enumerate all entity/UI transitions and lifecycle edge cases
ASCII Wireframes     →  enumerate all UI states and spatial layouts
Component Tree       →  enumerate data flow between UI components
```

| Primitive | Format | What to cover |
|---|---|---|
| User Journey | Mermaid `journey` | Every user path: happy, error, abandoned. Name each step. Satisfaction score. |
| System Flow | Mermaid `flowchart` | Decision branches, conditionals, process steps. Every implicit "if" made explicit. |
| Sequence Diagram | Mermaid `sequenceDiagram` | Auth flows, API calls, async operations, failure branches. |
| Data Model | Mermaid `erDiagram` | Entities, attributes, relationships, cardinality. |
| State Machine | Mermaid `stateDiagram-v2` | Entity and UI lifecycle. Catches edge cases the journey map misses. |
| ASCII Wireframe | ASCII | Spatial layout per screen. One frame per distinct UI state. |
| Component Tree | ASCII or Mermaid `graph` | Component relationships, data received, events emitted. |

**A primitive is complete when:** the primitive validator can reconstruct the behavioral contract from it without gaps.

**If you can't draw it, you don't understand it yet.** Do not proceed — surface as AMBIGUITY.

---

### 4.3 Specification %%written for the agent — every statement observable and verifiable from outside%%

#### 4.3.1 System Overview
2–3 sentences: what this is, who it serves, why it exists. An agent with zero prior context can orient itself.

#### 4.3.2 Behavioral Contract
Observable behaviors from the outside. No implementation details.

Format: `When [condition], the system [behavior].`

- **Primary flows** — happy path, step by step
- **Error flows** — what error, to whom, in what format
- **Boundary conditions** — limits, edge cases, unusual inputs

%%Every behavior traces to a primitive. Behaviors without primitive ancestors do not belong here.%%

#### 4.3.3 Explicit Non-Behaviors
Format: `The system must not [behavior] because [reason].`
Prevents agents from "helpfully" implementing unrequested behavior.

#### 4.3.4 Integration Boundaries

| External System | Data In | Data Out | Expected Contract | Unavailability | Dev Mode |
|---|---|---|---|---|---|
| e.g. Stripe | payment intent | confirmation | REST/JSON | queue + retry | simulated twin |
| e.g. Auth0 | JWT token | user claims | OAuth 2.0 | reject, redirect | mock token |

Default: build against simulated twin during development, swap at integration test stage.

#### 4.3.5 Behavioral Scenarios
%%Filed in `docs/external/scenarios/` — implementation agents must NOT read these during development.%%
%%PreToolUse hook blocks reads of this path during implementation.%%

Each scenario cites its source primitive. Scenarios without a primitive citation are invalid.

```
Scenario:   [Name]
Primitive:  [UID_primitive_name]
Given:      [system state / user state / external state]
When:       [action — by user, system, or external trigger]
Then:       [observable outcome a human evaluator can assess]
Notes:      [pass/fail criteria]
```

Minimum: 3 happy-path + 2 error + 2 edge-case.

**Satisfaction metric:** fraction of all observed scenario trajectories that pass external evaluation.
This is the trust signal for the implementation pipeline — not test coverage.

#### 4.3.6 Ambiguity Warnings

| # | What's Ambiguous | Assumption Agent Would Make | Question to Resolve | Resolution |
|---|---|---|---|---|

%%Do not proceed to gate_3 until all warnings are resolved or explicitly accepted with rationale.%%

---

### 4.4 Bones %%operationalize the principles — assign numbers%%

1. **Locality** — Local | Local-First | Cloud-First | Cloud
2. **Interface** — Existing messaging app | CLI | CLI + TUI | Browser/HTML | Native
3. **Auth Model** — None | Token | OAuth | RBAC | SSO
4. **Deployment & Environments**
   - Dev | Staging | Prod
   - Docker | Bare metal | Cloud provider (specify)
   - Infrastructure as Code: Terraform | Pulumi | CDK | manual
   - CI/CD: yes/no, which
5. **Secrets Management**
   - Dev: `.env` file
   - Staging/Prod: Vault | AWS Secrets Manager | CI injection | other
   - Rule: no secrets in version control, ever
6. **API Design & Versioning**
   - REST | GraphQL | RPC | none
   - Versioning: URL | header | none
   - Spec format: OpenAPI | none
7. **Data Model** — object-oriented | atomic | modular
8. **Data System**
   - Capture → update → cache → store → archive
   - Migration strategy: Alembic | Flyway | raw SQL | none
9. **Non-Functional Requirements** %%numbers required — no blank cells%%
   - Latency: p95 ≤ ___ms
   - Availability: ___%
   - Max concurrent users: ___
   - Data volume: ___ records / ___ GB
10. **Data Privacy & Retention**
    - What's stored, for how long, how deleted on request
    - Regulatory: GDPR | HIPAA | SOC2 | none
11. **Backup & Disaster Recovery**
    - RTO: ___ / RPO: ___
12. **Testing Strategy**
    - Unit | Integration | E2E | Manual
    - Coverage target: ___%
    - Test runner / framework: ___

---

### 4.5 Interface
%%Structure and layout already mapped in primitives. This section covers component inventory and design tokens only.%%

1. **Display Components** — Filters, Sorts, Toggles, Cards, Tables, Charts
2. **Interaction Components** — Inputs (bool, int, $, short text, long text, select), Buttons, Chips
3. **Design Tokens** — Colors, Fonts, Light/Dark mode

---

### 4.6 Roadmap and Implementation Plan

1. **v.0 — Scaffolding** %%every project, every time%%
   - Repo init, `.gitignore`, README stubs
   - Environment setup (`.env`, package manager, lockfile)
   - `CLAUDE.md` — generated from §§4.3–4.4: purpose, constraints, conventions, non-behaviors
   - CI stub (lint, test, dependency audit)
   - Core data model skeleton (no logic)
   - Folder structure per §4.7
   - ADR_001: initial stack decision
2. **v.1 — MVP**
   - Scope: core functionality only
   - Definition of Done:
     - Behavioral scenarios for this feature pass (evaluated externally)
     - Test coverage meets §4.4.12 target
     - Docs updated
3. **v.n — Named releases** — scope pulled from Someday Maybe by highest business case
4. **v.z — Someday Maybe** → `docs/internal/core/planning/phased_feature_plan.md`
5. **Risk Register**

   | Risk | Likelihood | Impact | Mitigation |
   |---|---|---|---|
   | Third-party API changes | Med | High | Abstract behind internal wrapper |

6. **Change Management**
   - Minor scope changes: absorb into current level, note in do-work/user-requests/
   - Major scope changes: update seed template, restart from Level 1
   - All deviations from strategy: ADR, not a Slack message

---

### 4.7 Implementation

#### Stack

| Layer | Options | Decision Driver |
|---|---|---|
| Frontend | HTML/CSS, React, Vite, Astro, TUI | Interactivity & distribution |
| Backend | Python (UV), Node, none | Data complexity & team skill |
| Database | SQLite, Postgres, flat files, none | Locality & data volume |
| Deployment | Local script, Docker, cloud provider | See Bones: Locality |
| Language | Python, TypeScript, other | Team + ecosystem fit |
| IaC | Terraform, Pulumi, CDK, none | See Bones: cloud? |

#### Git / Branching
- Model: Trunk-based | GitFlow | Feature branches
- Protected branches: `main` | `main` + `staging`
- Branch naming: `feat/` | `fix/` | `chore/`
- Commit convention: Conventional Commits | other | none

#### CI/CD Pipeline
```
lint → test → build → security scan → deploy (staging) → smoke test → deploy (prod) → smoke test
```
Dependency audit runs in `security scan`. Flag — do not silently skip.

#### Codebase Structure
```
main/ (project name)
├── app/
│   ├── frontend/
│   │   └── tests/
│   ├── backend/
│   │   └── tests/
│   └── README.md
├── do-work/
│   ├── archive/
│   ├── user-requests/          %%scope requests — feature additions%%
│   ├── spec-gaps/              %%living spec — observations that contradict the spec%%
│   └── working/
├── docs/
│   ├── external/
│   │   ├── docs/               %%cached dependency docs%%
│   │   ├── research/
│   │   └── scenarios/          %%behavioral scenarios — NEVER in agent context%%
│   └── internal/
│       ├── primitives/         %%mermaid diagrams + ASCII wireframes%%
│       ├── decisions/          %%ADRs%%
│       ├── specs/              %%tactical planning%%
│       └── core/
│           ├── core.md
│           └── planning/phased_feature_plan.md
├── scripts/
├── logs/
│   └── agents/
│       └── UID_session_log/
├── CLAUDE.md
└── README.md
```

#### Observability
1. **Error handling** — how errors surface to users and logs (format, severity levels)
2. **Logging** — what, log levels, location (`logs/`), retention
3. **Monitoring** — alerting thresholds, uptime checks
4. **Performance** — instrument against NFR targets in §4.4.9

#### Rollback & Incident Response
- Deploy: Blue/green | feature flags | `git revert` + redeploy
- Database: rollback script required per migration
- Trigger: automatic on smoke test failure | manual
- Post-mortem required for all P0/P1

#### Architecture Decision Records
`docs/internal/decisions/ADR_NNN_name.md`

```
# ADR NNN: [title]
Date: YYYY-MM-DD
Status: Proposed | Accepted | Superseded by ADR_NNN

## Context
What forced this decision?

## Decision
What was decided?

## Consequences
What gets easier or harder?

## Trigger (living spec — omit for initial ADRs)
Signal source:   [scenario failure / user path / agent feedback / ADR expiry]
Re-entry level:  [Level 1 | Level 2 | Level 3]
Affected nodes:  [which primitives / contract sections / scenarios were invalidated]
```

First ADR: initial stack decision. Write one for any decision that would surprise a new developer. For spec changes after initial build, include the Trigger block — the spec's history must be recoverable from its ADRs.

#### Onboarding Order
`README.md` → `CLAUDE.md` → `docs/internal/core/core.md`

---

## 5. Correction Protocol

What human inputs are valid at each gate. The human corrects — the human does not author.

**Gate 1 — after Level 1 Sketch**

The cheapest moment to correct. Wrong analogue seeds caught here cost nothing. Wrong analogue seeds caught at Level 3 cost everything.

- Redirect the analogue seed: *"this is more like X than Y"*
- Correct the problem framing: *"the user is actually..."*
- Flip a constraint: *"this must be local-first"*
- Rename entities or screens
- Engage with NOVEL: tags — design decisions required here, not later

Valid: any correction that fits in one sentence per item
Not valid: requesting more detail (that happens at Level 2)

**Gate 2 — after Level 2 Outline**

- Correct structural wrong turns: *"the data model is missing X relationship"*
- Fill explicit gaps: *"the auth flow is missing the refresh token step"*
- Resolve AMBIGUITY items: choose interpretation A or B, or provide C
- Reject a diagram and re-specify: *"this flow is wrong — sequence is A → B → C"*

Valid: structural corrections, ambiguity resolutions, gap fills
Not valid: introducing new features (record in do-work/user-requests/ as Someday Maybe)

**Gate 3 — after Level 3 Draft**

- Resolve Ambiguity Warnings: decide, or explicitly accept with rationale
- Correct behavioral contract errors: *"when X, the system should Y not Z"*
- Verify scenario completeness — add missing edge cases if needed

Valid: ambiguity resolutions, behavioral corrections, scenario additions
Not valid: scope changes (update seed template and restart Level 1)

**On scope changes at any gate:**

Flag as SCOPE CHANGE. Record in `do-work/user-requests/`.
- Minor: absorb into current level, re-expand
- Major: update seed template, restart from Level 1 — no partial restarts

---

## 6. Handoff

When the primitive validator passes and the goal gate is satisfied, the spec session compresses and the implementation pipeline begins.

**What implementation agents receive:**
- Fresh context — fidelity: `truncate` (spec session history not included)
- `CLAUDE.md` — generated from §§4.3–4.4: purpose, constraints, conventions, non-behaviors
- All primitives in `docs/internal/primitives/`
- Bones decisions (§4.4)
- Roadmap (§4.6)
- `ADR_001`

**What implementation agents do NOT receive:**
- Behavioral scenarios — in `docs/external/scenarios/`, evaluated externally
- Spec session history — gates, corrections, NOVEL: tags, AMBIGUITY resolutions
- Implementation details — the behavioral contract is observable behavior only

**Validation during implementation:**
- Behavioral scenarios are evaluated against the running system from outside
- Implementation agents never read scenarios during development (PreToolUse hook)
- Satisfaction metric: fraction of all scenario trajectories that pass external evaluation

**On subsequent projects with similar analogue seeds:**
The Interviewer pattern supports pre-filled correction queues. Gate correction decisions from prior runs with the same analogue seed can be replayed to bootstrap the current run, reducing Gate 1 and Gate 2 correction load. Record correction decisions in `logs/agents/` for reuse.

---

## 7. %%Reserved%%

---

## 8. Living Spec Loop

The forward pipeline (§2) runs once. The living spec loop runs continuously. It is the same pipeline — same graph, same NLSpecs, same validator — entered at the right node when the running system generates a signal that the spec no longer describes reality.

When the spec and the system are in sync, implementation is transcription. When they drift, implementation becomes discovery. The loop exists to continuously collapse that gap.

---

### 8.1 Loop Graph

```dot
digraph living_spec_loop {
  rankdir=LR;

  running   [shape=doublecircle, label="Running System"];
  observe   [shape=box,          label="Observation\n(scenario failure / user path /\nagent feedback / ADR expiry)"];
  classify  [shape=diamond,      label="Bug or Spec Gap?\nWhich level?"];

  bug       [shape=ellipse,      label="Bug\n→ implementation pipeline\n(no spec change)"];

  l1_entry  [shape=ellipse,      label="Level 1 Re-entry\nUpdate seed, restart pipeline"];
  l2_entry  [shape=ellipse,      label="Level 2 Re-entry\nRe-expand affected primitives"];
  l3_entry  [shape=ellipse,      label="Level 3 Re-entry\nUpdate behavioral contract / scenarios"];

  validate  [shape=ellipse,      label="Primitive Validator\n(affected subgraph only)"];
  adr       [shape=ellipse,      label="Write ADR\n(Trigger block required)"];
  delta     [shape=ellipse,      label="Delta Handoff\nChanged sections only"];

  running   -> observe   [label="continuous"];
  observe   -> classify;
  classify  -> bug       [label="impl doesn't\nmatch spec"];
  classify  -> l3_entry  [label="spec gap\nbehavioral"];
  classify  -> l2_entry  [label="spec gap\nstructural"];
  classify  -> l1_entry  [label="spec gap\ndirectional"];

  l1_entry  -> l2_entry  [label="re-expand from seed"];
  l2_entry  -> l3_entry  [label="propagate to contract"];
  l3_entry  -> validate  [label="affected primitives only"];
  validate  -> adr       [label="pass"];
  adr       -> delta;
  delta     -> running   [label="implementation agents"];

  bug       -> running   [label="fix, no spec change",          style=dashed];
  validate  -> l3_entry  [label="reconstruction_fail\n→ which primitive", style=dashed];
}
```

**Context fidelity for loop runs:** `truncate` at loop entry — load only the affected spec sections and their upstream primitives, not the full spec session history.

---

### 8.2 Re-entry Taxonomy

The first question for any observation is not *what changed* but *at which level does this change live*. The re-entry level determines how much of the pipeline reruns and how much of the system changes.

| Signal | Re-entry Level | Scope of re-resolution |
|---|---|---|
| Business direction shift | Level 1 | Full pipeline from seed |
| New analogue seed required | Level 1 | Full pipeline from seed |
| New structural component or service | Level 2 | Affected primitives + downstream contract |
| New major flow or integration | Level 2 | Affected primitives + downstream contract |
| Behavioral contract gap | Level 3 | Affected contract sections + scenarios |
| Scenario failure in production | Level 3 | Affected scenarios + contract verification |
| Non-behavior violated | Level 3 | Contract + non-behaviors + affected scenarios |
| Accepted ambiguity reactivated | Level 3 | Ambiguity resolution + downstream sections |
| Spec/implementation drift | Level 3 | Affected contract sections only |
| Primitive staleness | Level 2 or 3 | Stale primitive + downstream validator pass |

**The critical failure mode:** treating a Level 1 change as a Level 3 patch. Fixing the behavioral contract when the analogue seed is wrong produces a codebase that keeps generating the same class of problem. If the same class of spec gap recurs across multiple loop iterations, escalate the re-entry level.

---

### 8.3 Drift Signals

What generates the observation that triggers the loop:

```
SCENARIO FAILURE       — a behavioral scenario fails external evaluation
USER PATH DIVERGENCE   — users are taking paths the journey map didn't anticipate
INTEGRATION DRIFT      — an external API changed its contract
AGENT FEEDBACK         — an implementation agent flagged a spec gap (not a bug)
ADR EXPIRY             — a decision was made on context that no longer holds
AMBIGUITY REACTIVATION — an accepted ambiguity surfaced as a real problem
SATISFACTION DECLINE   — overall scenario satisfaction metric drops across a release
```

Signals are filed in `do-work/spec-gaps/` as Spec Gap Reports (§8.4). They are not bugs. They are not feature requests. They are observations that the spec does not describe the system correctly.

---

### 8.4 Bug vs. Spec Gap

The most important classification in the loop. They look identical from the outside. Conflating them produces a codebase full of implementation patches on top of a wrong spec.

| | Bug | Spec Gap |
|---|---|---|
| **Definition** | Implementation doesn't match spec | Spec doesn't describe reality correctly |
| **Fix** | Change implementation | Change spec, then change implementation |
| **ADR required** | No | Yes |
| **Routes to** | Implementation pipeline | Living spec loop at appropriate level |
| **Test** | Does the spec say this should occur? | Does this behavior belong in the spec? |

**Classification heuristic:** If fixing the implementation without touching the spec would feel like a hack — it's a spec gap.

---

### 8.5 Spec Gap Report

Filed in `do-work/spec-gaps/UID_gap_name.md`. This is the compressed signal that re-enters the pipeline.

```
Spec Gap Report
UID:             [auto-generated]
Date:            YYYY-MM-DD
Signal source:   [scenario failure | user path | agent feedback | ADR expiry |
                  ambiguity reactivation | satisfaction decline]

Observed:        [what the system did or what was observed — 1-3 sentences]
Expected:        [what the spec says should happen, or what was assumed]
Delta:           [the gap between observed and expected]

Classification:  [Bug | Spec Gap]
Re-entry level:  [Level 1 | Level 2 | Level 3]
Affected nodes:  [list primitives / contract sections / scenarios impacted]

Recurrence:      [first occurrence | recurring — N times | pattern — describe]
Escalate:        [yes — recurring suggests higher re-entry level | no]
```

Recurring spec gaps of the same class are an escalation signal. If the same behavioral gap appears across multiple loop iterations despite Level 3 patches, the root cause is likely Level 1 or Level 2.

---

### 8.6 Partial Re-resolution Protocol

The loop does not rebuild the full spec. It reruns only the affected subgraph.

**Step 1 — Identify the subgraph**

Use the spec dependency order to determine which nodes are downstream of the change:

```
Analogue Seed
  └── Use Case
        └── User Journey
              └── System Flow
                    ├── Sequence Diagram
                    └── Data Model
                          ├── State Machine
                          └── Component Tree
                                └── Behavioral Contract
                                      └── Scenarios
```

A change to a node invalidates all nodes below it. A data model change invalidates state machine, component tree, behavioral contract, and scenarios — but not user journey or system flow. Re-run the validator only on the invalidated subgraph.

**Step 2 — Load only the affected context**

Fidelity: `truncate`. Load the affected primitives and the behavioral contract sections that depend on them. Do not load the full spec session history.

**Step 3 — Re-expand from the re-entry node**

Use the corresponding NLSpec from §3. For Level 3 re-entries, use §3.3 scoped to the affected sections only — not the full draft.

**Step 4 — Run the validator on affected primitives only**

Unchanged primitives do not need re-validation.

**Step 5 — Write the ADR with Trigger block**

Every spec change that survives the validator becomes an ADR. The spec's full history must be recoverable from its ADRs. An undocumented spec change is invisible technical debt.

**Step 6 — Delta handoff**

Implementation agents receive only the changed sections — updated primitives, updated behavioral contract sections, updated or new scenarios. Not a full re-handoff.

---

### 8.7 Node Confidence

Each spec node has a freshness state. This is the observable surface of spec debt — and what the graph dashboard visualizes.

| State | Meaning | Action |
|---|---|---|
| **Fresh** | No observations contradict this node. Last validator pass is recent. | None |
| **Stale** | Observations have accumulated that this node hasn't processed. | Queue for re-resolution |
| **Invalidated** | An upstream node changed. This node hasn't been re-validated. | Re-run validator |
| **Contested** | Multiple conflicting observations. No clear re-entry level. | Human classification required |

**Confidence decay:** A node that has never been contradicted by a running system has theoretical confidence only. A node that has survived multiple loop iterations has empirical confidence. Track loop iteration count per node in the ADR history — nodes with more iterations are more trustworthy than nodes never stress-tested by a real system.

---

### 8.8 Escalation Rule

If a Level 3 re-entry fixes a spec gap and the same class of gap reappears within the next release cycle, escalate to Level 2.

If a Level 2 re-entry addresses a structural gap and the same class recurs, escalate to Level 1.

Recurring spec gaps that survive patches are almost always the result of an analogue seed that no longer fits. The system keeps generating gaps in the same area because the underlying model is wrong. No amount of behavioral contract correction fixes a wrong analogue.

The escalation rule surfaces this systematically rather than waiting for a rewrite.

---

### 8.9 Loop NLSpec

```
Input: Spec Gap Report from do-work/spec-gaps/
       Affected spec sections at the identified re-entry level
       Upstream primitives (read-only — for context only)

Task: Perform a partial re-resolution of the affected spec subgraph.

Process:
  1. Read the Spec Gap Report — understand the observed delta
  2. Identify all spec nodes downstream of the re-entry point (§8.6 dependency order)
  3. For each affected node:
     a. Read current content
     b. Apply the minimum change that closes the gap
     c. Check: does this change invalidate any further downstream nodes?
        If yes, update those too — do not leave the subgraph partially updated
  4. Run the primitive validator on all modified primitives
  5. Update or add behavioral scenarios in docs/external/scenarios/ as needed
     (each new or modified scenario must cite a primitive — traceability requirement holds)
  6. Draft ADR with Trigger block
  7. Produce delta: list of changed files only

Rules:
- Minimum viable change — do not refactor beyond the scope of the gap
- Do not introduce new behaviors not implied by the gap report
- A change that requires touching more than 3 downstream nodes is a signal
  the re-entry level may be wrong — flag for human review before proceeding
- If the gap report says "recurring", add a note to the ADR recommending escalation
- Do not mark the gap resolved until the primitive validator passes on affected nodes
```
