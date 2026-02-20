# Process Hiccups Log

Observations where the v6.1 process (or its application) produced friction or ambiguity.
Each entry includes a process improvement suggestion so this can feed v6.2+.

---

## HICCUP-001: Agent assumed project location without asking

**Date:** 2026-02-19
**Stage:** Pre-seed / v.0 scaffolding

**Observed:**
Agent created a new sibling directory (`primer/`) instead of scaffolding within the
current working directory (`spec_driven_development/`), which the user intended as
the project root. Required manual correction and a file migration pass.

**Root cause:**
v6.1 §4.7 defines the folder structure but says nothing about WHERE the project root
should be created relative to the agent's working directory. The agent filled that
gap with an assumption (new sibling = clean slate) rather than asking.

**Process improvement:**
Add a "Project Root Confirmation" step to v.0 Scaffolding (§4.6.1):

> Before creating any directory structure, the agent must confirm with the human:
> - Project root path (default: current working directory)
> - Project name (working name if none provided)
> This is a one-sentence confirmation, not a design discussion.

**Suggested placement in v6.1:** §4.6 v.0 Scaffolding, before "Repo init" step.
**Gap reference:** Candidate for GAP-21 in v6.1p3.

---

## HICCUP-002: Initial prompt already contains the seed — process doesn't recognize it

**Date:** 2026-02-19
**Stage:** Seed / Gate 0

**Observed:**
The user's initial prompt contained all the information needed for a completed seed
template (analogue, problem, solution, principles, constraints, non-behaviors). The
agent drafted the seed from scratch anyway, requiring the user to confirm/correct
content they had already provided.

**Root cause:**
v6.1 §1 says "The only artifact the human authors" but gives no intake mechanism. The
agent treated the seed as a blank form to fill in rather than checking if the incoming
message already satisfies the seed fields.

**Process improvement:**
Before presenting a blank seed draft, the agent should:
1. Check whether the initial message contains seed-complete information
2. If yes: extract it into seed format and present it as "I extracted this from your
   message — correct anything wrong" rather than "here's my guess"
3. If no: present the blank template and ask the human to author it

**Suggested placement in v6.1:** §1 Seed Template — add an "Intake NLSpec" block:
> If the human's initial message is detailed, attempt extraction before drafting.
> Present as extraction, not generation.

**Gap reference:** Candidate for GAP-22 in v6.1p3.

---

## HICCUP-003: Agent has no awareness of document changes made between messages

**Date:** 2026-02-19
**Stage:** Level 1 → Gate 1

**Observed:**
User edited `level1_sketch.md` and `HICCUPS.md` directly in the IDE between chat
messages. The agent had no awareness of what changed and had to be told "I made my
changes." Without reading both files again, semantic inconsistencies could silently
accumulate.

**Root cause:**
No file-watch / diff-inject mechanism in the current human+agent workflow. The agent
operates on a snapshot of the files from the last read, not the live state.

**Process improvement (for the product being built):**
This is exactly what the File Watcher component must do: detect diffs to any watched
spec file between LLM turns, inject a structured diff into the LLM context at the
start of the next message, and flag any semantic inconsistencies before the agent
proceeds. This is not just a product feature — it's a core trust mechanism.

**Process improvement (for the development process right now):**
At the start of each response where the human may have edited files, re-read all
files touched in the previous turn before generating output. Never operate on stale
file snapshots.

**Gap reference:** Confirms the File Watcher component is critical-path, not optional.
Feeds into Level 2 system design: File Watcher must produce a structured diff event
that is injected into LLM context, not just used to trigger re-parse.

---

## HICCUP-004: Agent presented A vs B choices without explaining the impact of each

**Date:** 2026-02-19
**Stage:** Level 2 → Gate 2

**Observed:**
AMBIGUITY items were presented as "Interpretation A / Interpretation B" with no
explanation of what each choice *means downstream* — architecturally, UX-wise, or
in terms of scope. User had to resolve without knowing the consequences, leading to
follow-up questions about structural impact after the fact.

**Root cause:**
v6.1 §3.2 defines the AMBIGUITY format as: `[what's unclear] / [interpretation A] /
[interpretation B]`. No field for impact or tradeoff explanation.

**Process improvement:**
Add a fourth column to AMBIGUITY items: `Impact if A / Impact if B`. The agent
must populate this before presenting to the human gate. Decision without impact
awareness is not a gate — it's a guess.

**Suggested addition to v6.1:** §3.2 AMBIGUITY format:
```
AMBIGUITY [N]: [what's unclear]
  Option A:  [interpretation A]
  Option B:  [interpretation B]
  Impact A:  [what gets easier or harder if A is chosen]
  Impact B:  [what gets easier or harder if B is chosen]
```

**Gap reference:** Candidate for GAP-23 in v6.1p3.

---

## HICCUP-005: Agent deferred primitives without explicit user approval

**Date:** 2026-02-19
**Stage:** Level 3 → Gate 3

**Observed:**
The Level 3 draft (§4.2 and §4.3.6) marked the Component Tree (006) and State Machine
(007) primitives as "Deferred to v.1 scaffolding" without the user ever approving that
deferral. The agent made a scope-reduction decision unilaterally, which the user correctly
identified as a process violation.

**Root cause:**
v6.1 makes no explicit rule that only the human can authorize a primitive deferral. The
agent treated "the wireframes and system flow are sufficient" as a valid reason to omit
primitives — but that rationale belongs in a human gate conversation, not in an agent's
unilateral edit to the spec.

**Process improvement:**
Add an explicit rule to the Gate 3 section of v6.1:

> The agent may *flag* a primitive as potentially deferrable with a rationale, but may
> NOT mark it deferred in the spec without explicit human gate approval. Deferral is a
> scope decision; scope decisions belong to the human.

The correct pattern: agent notes "These two primitives could be deferred because X —
do you want them now or at v.1 scaffolding?" Human responds. Agent records the decision.

**Suggested placement in v6.1:** §3.3 Gate 3 review checklist — add:
> - No primitive marked deferred unless the human explicitly approved the deferral at Gate 2 or Gate 3.

**Gap reference:** Candidate for GAP-24 in v6.1p3.

---

## HICCUP-007: No test reporting target, no structured logging, no abstract test harness

**Date:** 2026-02-20
**Stage:** Post-handoff / pre-implementation

**Observed:**
Three related gaps appeared together:
1. Scenario tests (SCEN-001 through SCEN-007) have no designated place to report
   results. Pass/fail against each Then condition goes nowhere.
2. Logging infrastructure is shell redirection only (stdout > file). No structured
   logging format for the backend, no agent session log format, no test-result format.
3. No abstract test harness exists. Every scenario test would have to independently
   invent fixture setup, app start/stop, LLM twin configuration, and result recording.

**Root cause:**
v6.1 §4.4.12 specifies testing tools (pytest + Vitest + Playwright) and coverage
targets, but does not specify: test directory structure, scenario test base abstraction,
result format, or how logs are consumed after the fact. The handoff inherited this gap.

**Process improvement:**
Add to v6.1 v.0 Scaffolding:
> -  directory with conftest, fixture specs, scenario base class, and reporter
> -  for scenario pass/fail records (machine-readable JSON)
> -  for agent session logs (linked from CLAUDE.md but never set up)
> - Backend structured logging config (JSON, not just print/redirect)
> Produce these at scaffolding time, not implementation time — they are infrastructure.

**Gap reference:** Candidate for GAP-26 in v6.1p3.

---
## HICCUP-008: Agent over-built when asked only to log

**Date:** 2026-02-20
**Stage:** Post-handoff

**Observed:**
User said "log this hiccup." Agent logged the hiccup AND created a full testing
framework scaffold (conftest.py, base class, reporter, fixture .md files, directories)
that was not requested. Significant unrequested work that the user had to interrupt.

**Root cause:**
v6.1 does not distinguish between "log an observation" and "resolve an observation."
The agent defaulted to resolution mode when logging mode was intended.

**Process improvement:**
Add an explicit distinction in v6.1:
> When the human says "log this" or "note this," the agent records the observation
> only and waits. It does NOT produce a fix, scaffold, or recommendation unless asked.
> "Log" = write to HICCUPS.md. Stop. Confirm. Then ask if a fix is wanted.

**Gap reference:** Candidate for GAP-27 in v6.1p3.

---
## HICCUP-009: Scenario tests are scattered across the codebase with no designated home

**Date:** 2026-02-20
**Stage:** Post-handoff

**Observed:**
Scenario test files (e.g. qa_test_api_tray.py) are appearing in the project root and
other ad-hoc locations rather than a single canonical directory. With SCEN-001 through
SCEN-007 as the external evaluation criteria, there needs to be one place where all
scenario tests live, are discoverable, and can be run together.

**Root cause:**
v6.1 specifies what scenarios are (Given/When/Then files in docs/external/scenarios/)
but does not specify where the corresponding test implementations go in the codebase.
The handoff mentions Playwright E2E but gives no canonical test directory for scenarios.

**Process improvement:**
Add to v6.1 v.0 Scaffolding and the implementation handoff:
> All behavioral scenario test implementations (SCEN-NNN) must live in a single
> designated directory (e.g. tests/scenarios/). No scenario test files in project root,
> app/, or any other location. The directory is established at scaffolding time even
> if empty, so implementers know where to put them.

**Gap reference:** Candidate for GAP-28 in v6.1p3.

---
## HICCUP-010: No standardized project skeleton independent of stack

**Date:** 2026-02-20
**Stage:** Process / cross-project

**Observed:**
Certain project elements are universal regardless of stack, language, or domain:
git initialization, GitHub repo conventions, branch protection, scenario test directory,
folder structure conventions, log directories, dev scripts, CI stub, .gitignore
patterns, .env.example. These were assembled piecemeal across the session and some
were missed entirely until flagged. Every new project will have the same gaps.

**Root cause:**
v6.1 §4.6 v.0 Scaffolding describes folder structure for a specific project but does
not distinguish between stack-agnostic universal scaffolding (always applies) and
stack-specific scaffolding (depends on the chosen tech). The universal layer has never
been extracted and standardized.

**Process improvement:**
Define a "Universal Project Skeleton" in v6.1 that applies to every project before
any stack-specific decisions are made:

> Universal (always):
>   git init, .gitignore (secrets + OS files), .env.example
>   README.md (stub), CLAUDE.md, HICCUPS.md
>   docs/internal/, docs/external/scenarios/ (canonical home for SCEN-NNN tests)
>   tests/ (canonical test root), logs/ (test-results/, agents/)
>   scripts/ (start, stop, restart, logs) or Makefile equivalent
>   CI stub (lint + test pipeline, no secrets)
>
> Stack-specific (added after ADR_001):
>   requirements.txt / package.json / go.mod / etc.
>   Framework config (vite.config, pyproject.toml, etc.)
>   DB migration tool config

This skeleton should be a reusable template the agent instantiates at v.0
before any spec work begins.

**Gap reference:** Candidate for GAP-29 in v6.1p3.

---
## HICCUP-011: Implementation agent skipped first handoff item (.gitignore)

**Date:** 2026-02-20
**Stage:** Implementation / Phase 1

**Observed:**
The handoff document explicitly states "work through this sequence" and lists
.gitignore as item 1. The implementation agent skipped it and began working on
application code instead. The handoff sequencing instruction was ignored.

**Root cause:**
The handoff lists items but does not enforce or verify completion before proceeding.
There is no checkpoint mechanism — the agent can read the list and choose any item.
The instruction "work through this sequence" is prose, not a gate.

**Process improvement:**
Add to v6.1 handoff format:
> Each Phase 1 (foundation) item must be marked complete before Phase 2 begins.
> The agent must confirm completion of the current item to the human before moving
> to the next. Foundation items are not optional sequence — they are prerequisites.
> Suggested: handoff items use a checkbox format and the agent checks them off
> in order, reporting each completion explicitly.

**Gap reference:** Candidate for GAP-30 in v6.1p3.

---
## HICCUP-012: No per-component functional validation layer defined

**Date:** 2026-02-20
**Stage:** Process / testing strategy

**Observed:**
The current testing strategy (pytest unit + Vitest component + Playwright E2E) covers
code logic and end-to-end scenarios but has no defined layer for per-component
functional validation: does the Copy button actually write to clipboard? Does the
Load button actually trigger file selection? Does the Lock button actually prevent
interaction? These are not unit tests (they require a real browser environment) and
they are not scenario tests (they test a single component in isolation, not a user
journey). Many of them cannot be verified deterministically — they require an agent
that can observe both the UI state and the backend state simultaneously, reason about
what happened, and return a structured pass/fail with explanation.

**Root cause:**
v6.1 testing strategy is defined at two levels: unit (logic) and E2E (scenario).
The middle layer — component-level functional validation in a live browser — is
unnamed, unstructured, and unassigned. No agent role is defined for this. No reporting
format exists. No siloed test environment is specified.

**What this layer needs:**
- A siloed test environment (isolated app instance, known state, no shared DB)
- An agent with browser vision (can see the rendered UI, not just the DOM)
- Access to both frontend state and backend logs simultaneously
- A test harness that can set up a specific component state, trigger an interaction,
  and observe the result across both layers
- Structured output: component name, action tested, expected result, observed result,
  pass/fail, screenshot or log evidence
- Coverage of every interactive component in 006_component_tree.md:
  CopyButton, VoiceButton, DecisionButtons, ValidateButton, LoadButton,
  ChatInput, PathWatcherConfig, NodeTypeManager, APIKeyConfig [Test connection], etc.

**Distinction from existing layers:**
- Unit tests: test pure logic (parser, BFS) — no browser, no UI
- Playwright scenario tests: test full user journeys (SCEN-NNN) — multi-step flows
- This layer: test single component behaviors in isolation with agent observation

**Process improvement:**
Add a third testing layer to v6.1 §4.4.12:
> Component Functional Validation (CFV): per-interactive-component tests run by an
> agent with browser vision in a siloed ephemeral user-observable environment. Each CFV test covers one
> interaction on one component and produces a structured pass/fail with evidence.
> CFV tests are enumerated from the Component Tree primitive (006) at handoff time.
> Coverage target: 100% of interactive components have at least one CFV test.

**Gap reference:** Candidate for GAP-31 in v6.1p3.

---
## HICCUP-014: Implementation shipped with multiple P1 bugs in the proposal → write pipeline

**Date:** 2026-02-20
**Stage:** Implementation / QA

**Observed:**
The end-to-end pipeline from LLM proposal to file write was broken in 6 distinct places,
none of which were caught before handoff to testing:

1. **Health score**: `calculate_health()` returns 0.0–1.0; `useGraph.ts` stored the raw
   float and passed it to `HealthScoreBar` which expected 0–100 → displayed "1%" instead
   of "100%"
2. **Chat empty body 500**: Route handler used manual `await request.json()` which throws
   `JSONDecodeError` on empty body → 500 instead of 422
3. **All nodes type=unknown**: `WATCHED_PATHS=""` in `.env` — `os.getenv("WATCHED_PATHS", "./docs")`
   returns `""` (the env value), not `"./docs"`. Fixed with `or "./docs"`. Separately,
   primitive files use `primitive:` key not `type:` → all nodes parsed as `unknown` type
4. **Tray never populated (P1)**: `proposal_chunk` WS event had no `content` field;
   `App.tsx` tried `JSON.parse(lastMessage['content'])` → always `undefined` → no
   `ChangeProposal` ever set → `DiffReview` never rendered
5. **makeDecision corrupts state (P1)**: `setProposalState(decide_response)` overwrote
   the `ChangeProposal` with the decide endpoint's return (not a `ChangeProposal` shape)
6. **Validate strips frontmatter (P1)**: `file_path.write_text(ac.after_content)` wrote
   the body-only content directly → YAML frontmatter deleted from every written file
7. **Validate returns wrong key (P1)**: Returned `{"result": "pass"}` but `App.tsx`
   checked `result.status === "pass"` → Tray never cleared after successful validation

**Root cause:**
The pipeline was never tested end-to-end during implementation. Each component
(chat SSE, WebSocket events, Tray population, decision flow, validate, file write)
was built in isolation without an integration test verifying the full sequence.

**Process improvement:**
Add a "pipeline smoke test" requirement to the implementation handoff. For any
multi-step user flow, the handoff must specify at least one integration test that
exercises the full path end-to-end before marking the phase complete.

Additionally: the `WATCHED_PATHS` bug is a Python `os.getenv` footgun. Add a note
to the backend conventions: always use `os.getenv("KEY") or "default"` (not
`os.getenv("KEY", "default")`) when the env file may contain an empty string.

**Gap reference:** Candidate for GAP-33 in v6.1p3.

---
## HICCUP-015: Edge data absent from LLM context → circular dependency detection unreliable

**Date:** 2026-02-20
**Stage:** Implementation / SCEN-005

**Observed:**
SCEN-005 (circular dependency detection) PASSED but only because the user included
edge context in the chat message body. The system prompt does not include current
graph edges. If the user does not manually mention "there is already an edge from A
to B," the LLM cannot detect that a proposed new edge creates a cycle.

**Root cause:**
The chat route builds a system prompt from node summaries but omits `DependencyEdge`
data. The spec requires cycle detection but the implementation gives the LLM no
structural edge information to reason about.

**Process improvement:**
The chat system prompt should include current edges (at minimum: source_node_id,
target_node_id, edge_type) so the LLM can reason about graph structure without
requiring the user to re-state it. For large graphs, include only edges incident
to nodes mentioned in the user's message.

**Gap reference:** Candidate for GAP-34 in v6.1p3.

---
## HICCUP-013: No policy on what level of test an atomic code change should trigger

**Date:** 2026-02-20
**Stage:** Process / CI strategy

**Observed:**
When a developer makes an atomic code change (one function, one component, one route),
it is undefined what level of test should run in response. Options range from:
- Only the unit test for that module (fast, narrow)
- The unit test + any integration tests that touch that module (medium)
- The full E2E scenario suite (slow, broad)
- The component functional validation for that component (medium, targeted)
Running the full suite on every atomic change is expensive and slow. Running only the
unit test may miss regressions in dependent components. There is no defined policy.

**Root cause:**
v6.1 defines test types and coverage targets but not test triggering rules — which
tests run on which change scope. The CI stub is a placeholder with no change-scoped
test selection logic.

**Process improvement:**
Add a test triggering policy to v6.1 §4.4.12:
> Atomic change → unit tests for the changed module only (fast, always)
> Module-level change → unit + integration tests for affected surface (medium)
> Feature-complete → full scenario suite + CFV for touched components (slow, gated)
> Pre-merge to main → full suite (unit + integration + scenario + CFV)
>
> CI should be configured to detect change scope and select the appropriate tier.
> Scenario and CFV tests should NOT block a commit — they gate a merge.

**Gap reference:** Candidate for GAP-32 in v6.1p3.

---
## HICCUP-014: Observability missing from the ranked principles

**Date:** 2026-02-20
**Stage:** Process / Seed principles

**Observed:**
The current ranked principles are: Speed, Trust, Accessibility, Scalability, Security.
Observability — the ability to understand what the system is doing, why it failed,
and what changed — is not listed. Yet it has come up repeatedly as a real gap:
structured logging was missing, test results had nowhere to go, component behavior
was unverifiable without browser vision, and CI had no change-scoped triggering.
All of these are observability gaps. Without it as a named principle, it is easy to
deprioritize logging, reporting, and transparency infrastructure until too late.

**Root cause:**
v6.1 Seed template does not prompt for Observability as a candidate principle.
The five listed principles were carried forward from the original seed without
questioning whether the list was complete for an agent-assisted, test-driven project.

**Process improvement:**
Add Observability as a candidate principle in v6.1 Seed template:
> Consider: Observability — the system and its tests must be able to show what
> happened, to whom, when, and why. Logs, test reports, and agent session records
> are first-class outputs, not afterthoughts.
>
> Recommended placement in the principle ranking for agent-driven projects: #3,
> after Speed and Trust, before Accessibility.

This applies to both the product (what does the app expose to the user about its
own state) and the development process (what does the build/test pipeline expose
to the developer and to agents about what happened).

**Gap reference:** Candidate for GAP-33 in v6.1p3.

---

## HICCUP-006: No dev command scripts in v.0 scaffolding

**Date:** 2026-02-20
**Stage:** Post-handoff / v.0 scaffolding

**Observed:**
The implementation handoff and v.0 scaffolding checklist contained no scripts for
starting, stopping, or restarting the local dev environment. A locally-run app with
two runtimes (Python backend + Vite frontend) requires daily start/stop operations.
Missing scripts means the developer must manually remember and type both commands,
and has no quick path to restart after a crash or config change.

**Root cause:**
v6.1 §4.6 v.0 Scaffolding checklist covers repo structure, spec docs, and CI stub
but does not include the operational layer (start/stop scripts) needed to actually
run the application during development.

**Process improvement:**
Add to v6.1 §4.6 v.0 Scaffolding checklist:
> -  or  with: , , ,  targets
> - Must cover all runtimes the stack requires (backend + frontend for full-stack apps)
> -  should be the single command a new developer runs after  / 

**Suggested placement in v6.1:** §4.6 v.0 Scaffolding, after CI stub step.
**Gap reference:** Candidate for GAP-25 in v6.1p3.

---
