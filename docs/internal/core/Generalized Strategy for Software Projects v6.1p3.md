Purpose: Planning document for v6.2. Merged from v6.1p1 (GAP-01–GAP-19) and v6.1p2 (GAP-01–GAP-18 + Addendum A). Adds GAP-20 (NL semantic driver) and DECISION-A (Beads vs. do-work/). Each item is a pending decision — nothing here is implemented yet.

Status key: PENDING / ACCEPT / DEFER / REJECT

---

## Priority Tier 1 — Referenced but Undefined (fix before using v6.1 in production)

---

### GAP-01: CLAUDE.md is undefined
**Status:** PENDING
**Impact:** Critical. Referenced in §4.6, §6, and §8.9 as the primary context document for all implementation agents. Never defined. Downstream agents have no reliable priming.

**Recommended solution:** New §9 with template and update trigger.

Template:
```
# [Project Name]

## Purpose
[§4.3.1 system overview verbatim — 2-3 sentences]

## Principles (ranked)
1. [highest] ... 5. [lowest]

## Non-Behaviors
[§4.3.3 verbatim — what the system must NOT do]

## Stack
Frontend: / Backend: / Database: / Auth: / Deployment:

## Conventions
[naming patterns, code style, folder conventions from §4.7]

## Protected Decisions
[ADR references — decisions that must not be reversed without a new ADR]

## Key Paths
docs/internal/primitives/   — diagrams (read for context)
docs/external/scenarios/    — DO NOT READ during implementation
do-work/working/            — your current task (or Beads equivalent — see DECISION-A)
logs/agents/                — log your session here

## Current State
Version: v.[N] / Last spec update: [date] / Satisfaction: [last score]%
```

Update trigger: any loop re-entry that changes non-behaviors, stack decisions, system overview, or principles order triggers full CLAUDE.md regeneration (not patch) as part of delta handoff. Same commit as spec change.

**Placement:** New §9
**Effort:** Small

---

### GAP-02: External evaluation protocol undefined
**Status:** PENDING
**Impact:** Critical. §4.3.5 names a satisfaction metric ("fraction of scenario trajectories that pass external evaluation") but never defines what evaluation looks like. The metric is the trust signal for the entire pipeline and it's hollow without a mechanism.

**Recommended solution:** Add evaluation NLSpec as subsection of §4.3.5.

```
Input: one scenario from docs/external/scenarios/
       access to the running system (URL / CLI / API)

Task: evaluate whether the running system satisfies this scenario

Process:
  1. Read Given — set up the described state
  2. Execute When — perform the described action against the running system
  3. Observe Then — record what actually happened
  4. Compare: does the observed outcome match the Then condition?

Output:
  PASS / FAIL
  Trajectory: [what was actually observed]
  Delta:      [if FAIL — gap between Then and observed]

Evaluation is external — no access to source code during this run.
```

Satisfaction threshold: defined in §4.4.12 alongside testing strategy.
Suggested defaults: 90% for v.1, 95%+ for v.2+.
Drop below threshold → triage each failure as bug or spec gap before next release.

**Placement:** §4.3.5 new subsection "Evaluation Protocol"
**Effort:** Small

---

### GAP-03: Simulated twin undefined
**Status:** PENDING
**Impact:** High. §4.3.4 Integration Boundaries table has a "Dev Mode" column that says "simulated twin" but never defines what a twin is, how to build one, or how to validate it. Non-interactive agents depend on twins to validate behavior without hitting prod systems.

**Recommended solution:** Add twin NLSpec format as subsection of §4.3.4.

Each Integration Boundary row with a Dev Mode entry gets a corresponding twin spec:
```
Twin: [External System Name]
Mirrors: [endpoints / behaviors it replicates]

Happy-path responses:
  [input pattern] → [response, latency range, format]

Error responses:
  [error condition] → [error response, format]

State: [stateless | stateful — describe what state it maintains]

Failure injection:
  ENV=TWIN_FAIL_[SYSTEM] → returns unavailability behavior from §4.3.4

Validation cadence: compare twin against real system [weekly | per release]
Drift threshold: if [N]% of responses diverge → update twin before next dev cycle
```

Key rule: a drifted twin is worse than no twin. Validation cadence is not optional.

**Placement:** §4.3.4 new subsection "Twin Spec Format"
**Effort:** Small–Medium

---

## Priority Tier 2 — Missing Operational Concerns (fix before running the loop in production)

---

### GAP-04: Spec version control undefined
**Status:** PENDING
**Impact:** High. The codebase has a branching strategy. The spec has ADRs. But the spec itself has no versioning rules. Two simultaneous loop re-entries touching the same primitive have no merge strategy.

**Recommended solution:** Add spec-as-code rules as subsection of §4.7.

```
Branching:
  spec/gap-[UID]     — created when a spec gap report is filed
  spec/feature-[UID] — created when a new seed triggers Level 1

Merge rule:
  Spec branch merges to main AFTER: validator pass + ADR written + CLAUDE.md updated
  Code implementing a spec change lives on the same branch — one PR, spec + code together

Commit convention:
  spec: [level] re-entry — [what changed]
  spec: new primitive — [primitive name]
  spec: gap resolved — [gap UID]

Conflict resolution:
  Two branches touching the same primitive → rebase, not merge
  Conflicting behavioral contract sections → human gate required before either merges
```

**Placement:** §4.7 new subsection "Spec Version Control"
**Effort:** Small

---

### GAP-05: Go-live protocol missing
**Status:** PENDING
**Impact:** High. §6 ends at handoff. §8 starts at "running system." The transition — deployment, initial scenario validation, declaring live — is unaddressed. Currently a blank in the pipeline.

**Recommended solution:** Fill §7 (currently Reserved).

```
§7. Go-Live

After implementation agents complete v.1:

1. Deploy to staging
2. Run all behavioral scenarios against staging
   → Calculate initial satisfaction score
   → Threshold from §4.4.12
3. Triage each failure:
   Bug?      → implementation pipeline, fix on same branch
   Spec gap? → spec gap report (§8.5), loop re-entry before prod deploy
4. Deploy to prod only after staging satisfaction ≥ threshold
5. Run scenario suite against prod — confirm parity
6. Record initial satisfaction score in CLAUDE.md Current State

First loop observation window: [N days after go-live]
  Collect: user path data, integration logs, agent feedback
  Review: does satisfaction hold under real traffic?
```

**Placement:** §7 (currently Reserved — fills slot)
**Effort:** Small

---

### GAP-06: Multi-stakeholder gate routing missing
**Status:** PENDING
**Impact:** Medium–High. §5 Correction Protocol assumes one human at each gate. §4.1.4 defines a stakeholder map. These aren't the same person. No routing, no conflict protocol.

**Recommended solution:** Add gate routing table to §5 before the gate descriptions.

| Gate | Default Owner | Escalate To | Async? |
|---|---|---|---|
| Gate 1 — seed, framing, constraints | Product owner / decision-maker | Veto holder | Yes |
| Gate 2 — structure, data model, flows | Technical lead + product owner | Veto holder | Yes — 48hr |
| Gate 3 — behavioral contract, ambiguity | Domain expert + security | Veto holder | No — sync |
| Loop gate — spec gap classification | Decision-maker | Veto holder | Yes |

Conflict resolution: veto holder (§4.1.4) decides when owners disagree. Decision recorded in ADR. No partial approvals — a gate is approved only when all required owners have approved.

Async gate protocol: agent pauses at gate node, emits notification via Interviewer callback. Timeout 48 hours. If no response: re-ping once, then escalate to veto holder.

**Placement:** §5 new opening subsection "Gate Routing"
**Effort:** Small

---

### GAP-07: CLAUDE.md lifecycle undefined
**Status:** PENDING
**Impact:** Medium. Covered partially by GAP-01. Distinct issue: when in the loop does regeneration happen, and who triggers it?

**Recommended solution:** Add to §8.9 Loop NLSpec as step 6.5 and to §9 (from GAP-01).

Rule: after ADR is written, before delta handoff, regenerate CLAUDE.md in full from current §§4.3–4.4 state. Full regeneration, not patch — partial updates accumulate drift. Commit with spec changes.

**Placement:** §8.9 step 6.5 + §9
**Effort:** Trivial (covered by GAP-01 if accepted)

---

## Priority Tier 3 — Missing Human Protocols

---

### GAP-08: Principle conflict resolution undefined
**Status:** PENDING
**Impact:** Medium. §0 ranks 5 principles. When two principles conflict during spec development (e.g. Speed vs. Security in a behavioral contract decision), the agent has no protocol. It will silently pick one.

**Recommended solution:** Add conflict protocol to §0.

When a behavioral or structural decision forces a tradeoff between two principles:
1. Agent surfaces the conflict explicitly: `TRADEOFF: [principle A] vs [principle B] — [decision point]`
2. Agent proposes resolution consistent with the ranking (higher rank wins by default)
3. Human gate required before proceeding — this is not an agent decision
4. Resolution recorded in ADR

**Placement:** §0 addition after principles list
**Effort:** Trivial

---

### GAP-09: Brownfield entry protocol missing
**Status:** PENDING
**Impact:** Medium. The forward pipeline assumes greenfield. Many real uses will be: existing system, no spec, needs one written retroactively before the loop can work.

**Recommended solution:** Add brownfield entry as a §2 variant.

Brownfield entry: start at Level 2 or Level 3 directly.
- Level 2 entry: codebase exists, no primitives. Agent reads codebase (via KotaDB impact analysis) and generates primitives from observed behavior. Human corrects. Proceed to Level 3.
- Level 3 entry: primitives exist (documentation, diagrams), no behavioral contract. Agent generates contract from primitives. Validator runs immediately.
- Seed still required — even for brownfield, human must provide analogue seed and non-behaviors before agent begins.

**Placement:** §2 new subsection "Brownfield Entry"
**Effort:** Medium

---

### GAP-10: Non-technical stakeholder communication
**Status:** PENDING
**Impact:** Low–Medium. §4.1.4 includes stakeholders who need status updates. No protocol for how the spec pipeline communicates progress to non-technical stakeholders.

**Recommended solution:** Add lightweight summary output to each gate.

After each gate approval, agent generates a 3-line plain-language summary:
- What was decided at this gate
- What the system will do (one sentence)
- What comes next

Distributed via Interviewer callback to update recipient list from §4.1.4.

**Placement:** §5 addition to each gate definition
**Effort:** Trivial

---

## Priority Tier 4 — Missing System Relationships

---

### GAP-11: Spec health aggregate metric missing
**Status:** PENDING
**Impact:** Medium. §8.7 defines node confidence states per node (fresh/stale/invalidated/contested) but no aggregate. The graph dashboard has no single signal for overall spec trustworthiness.

**Recommended solution:** Define aggregate in §8.7.

```
Spec Health Score = (fresh nodes) / (total nodes)
  ≥ 90%  → healthy — loop running normally
  70–89% → degraded — stale nodes accumulating, schedule re-resolution
  < 70%  → critical — spec debt high, prioritize loop runs over new features
```

Track per release. Decline trend across releases → escalation signal regardless of individual node states.

**Placement:** §8.7 addition
**Effort:** Trivial

---

### GAP-12: Code graph ↔ spec graph bridge missing
**Status:** PENDING
**Impact:** Medium. The spec has a dependency graph (§8.6). KotaDB indexes the code dependency graph. These two graphs should be related but the document is silent on the connection.

**Recommended solution:** Define the bridge rule.

When a code file changes outside a spec-driven delta (hotfix, dependency update, refactor):
1. KotaDB impact analysis identifies changed files
2. Map changed files to spec nodes: which primitive or contract section describes this behavior?
3. If mapping exists → mark those spec nodes as Stale (§8.7)
4. Stale nodes accumulate until next scheduled loop review

This makes code changes visible in the spec graph automatically, without requiring a formal spec gap report for every change.

**Placement:** §8 new subsection "Code-Spec Mapping" or §8.7 addition
**Effort:** Medium (requires KotaDB integration definition)

---

### GAP-13: Parallelization guidance missing
**Status:** PENDING
**Impact:** Medium. §3 defines NLSpecs for each level but never addresses when to run multiple agents at the same level. Running two Level 2 agents with different analogue framings and diffing primitives is a real technique for surfacing NOVEL: tags.

**Recommended solution:** Add parallelization guidance to §3.

When to parallelize:
- Level 1: always run single — output is too small to benefit from parallelism
- Level 2: parallelize when NOVEL: count from Level 1 ≥ 3 — run two agents with different analogue framings, diff primitives, surface disagreements to Gate 2
- Level 3: single — behavioral contract requires coherence across sections; parallel agents produce conflicting contracts
- Validator: always single — comparison requires a single perspective

Coordination overhead rule: if two parallel agents would need to share state, run sequentially.

**Placement:** §3 new opening subsection "Parallelization"
**Effort:** Small

---

### GAP-20: NL semantic driver of primitive docs missing
**Status:** PENDING — resolution mechanism in Addendum A
**Impact:** Medium. When a natural-language spec element changes (user story, feature request, acceptance criterion), there is no mechanism to flag which primitives (diagrams, wireframes, state machines) it drives. An agent touching a diagram has no in-file signal pointing back to the NL construct that motivated it, and cannot know what else may need to change when the NL changes.

**Root question:** Are we tracking semantic dependencies throughout the process in the files themselves? When an agent touches one doc, do they have links to the related semantic docs in parent/child associations?

**Relationship to Addendum A:** The `depends_on` edge type in Addendum A's REQ-* schema covers the computation and model layer for this gap. A primitive node that implements or is driven by a REQ-* node carries a `depends_on` edge; when the REQ changes, graph traversal surfaces all downstream primitives as impacted.

**Recommended solution:** Two-layer resolution.
- **Model layer:** Accept Addendum A as the dependency graph mechanism (REQ-* nodes, typed edges, impact scoring). Covers the computation of what changed and what is downstream.
- **In-file encoding layer (trivial):** Add a `driven_by:` frontmatter field to primitive file headers. Lightweight, human-readable, provides the traversal seed for Addendum A's pipeline without requiring full REQ-* graph tooling to be in place first.

```
---
primitive: [name]
driven_by: [REQ-001, REQ-007]
last_synced: [date]
confidence: 0.9
---
```

When a user story or feature request changes, the `driven_by:` citations identify which diagram files to mark Stale in §8.7. Full impact scoring then runs via Addendum A.

**Placement:** §4.2 (primitives section — add frontmatter convention) + Addendum A integration note
**Effort:** Trivial (in-file encoding) + Medium (Addendum A full graph — tracked separately)
**Recommended for:** v6.2 batch (in-file encoding trivial; full REQ-* graph is Addendum A scope)

---

## Priority Tier 5 — Missing Pipeline Reliability

---

### GAP-14: Checkpoint and recovery protocol missing
**Status:** PENDING
**Impact:** Medium. Attractor has checkpoint/resume capability. v6.1 uses it implicitly (context fidelity modes) but never defines the recovery protocol for hard failures — session crash, rate limit, infinite loop.

**Recommended solution:** Add recovery protocol to §2 or §3.

```
Checkpoint: saved after each node completes (Attractor default)

Recovery:
  Session crash    → resume from last checkpoint, no re-run of completed nodes
  Rate limit       → wait + retry with exponential backoff (Attractor retry policy)
  Infinite loop    → detected by Attractor loop detection; emit LOOP_DETECTED event;
                     human gate required before resuming
  Incoherent output → human reviews checkpoint; decide: re-run node or continue with corrections

Hard failure rule: if the same node fails 3 times, escalate to human gate regardless of failure type.
```

**Placement:** §2 new subsection "Recovery"
**Effort:** Small

---

### GAP-15: Pipeline cost model missing
**Status:** PENDING
**Impact:** Medium. The seed has a budget ceiling for the built system. Nothing addresses cost of running the pipeline itself. Level 2 + Level 3 + validator runs + loop iterations are non-trivial agent costs.

**Recommended solution:** Add pipeline cost estimation to §1 Seed Template and §4.6 Roadmap.

Add to seed template:
```
PIPELINE BUDGET:   [$ per spec run — estimate for forward pipeline]
LOOP BUDGET:       [$ per loop iteration — monthly ceiling]
```

Rough cost model for seed estimation:
- Level 1: ~$0.10–0.50 (small output)
- Level 2: ~$1–5 (diagrams + outlines)
- Level 3: ~$5–20 (full spec population)
- Validator: ~$1–3
- Loop re-entry (L3): ~$3–10

Add cost actuals to `logs/agents/UID_session_log/` for calibration over time.

**Placement:** §1 seed template addition + §4.6 note
**Effort:** Small

---

### GAP-16: Pipeline self-testing missing
**Status:** PENDING
**Impact:** Low–Medium. Quality of agent-generated primitives has no signal until the human gate. A lightweight pre-gate quality check would reduce correction load.

**Recommended solution:** Add output validation rules to each NLSpec in §3.

Before presenting output to a human gate, agent self-checks:
- Level 1: all required fields present? Output fits one screen?
- Level 2: all NOVEL: tags from Level 1 addressed? Every primary flow has a named failure path?
- Level 3: every behavior traces to a primitive? All AMBIGUITY items from Level 2 resolved or warned?

Self-check failure → agent iterates before presenting to gate, not after.

**Placement:** Add as final rule to each NLSpec in §3
**Effort:** Trivial

---

### GAP-19: Dry Run / Live Primitive validation missing
**Status:** PENDING
**Impact:** Medium–High. The primitive validator checks whether behavioral intent can be reconstructed from diagrams. It does not check whether data flows correctly through them. Dead states, unreachable branches, shape mismatches between sequence steps, and inputs with no exit path are invisible until post-implementation scenario evaluation — which is the most expensive moment to find them.

**Analogy:** Revit Dynamo — a parametric visual programming environment where you set inputs and watch values propagate through graph nodes in real-time, seeing what each transformation produces before committing to the model. The Mermaid diagrams are the model; the dry run is Dynamo running over them.

**Synthesis with existing gaps:**
- Distinct from GAP-02 (external evaluation) — that's post-implementation. This is pre-Level 3, before any code is written.
- Distinct from GAP-16 (pipeline self-testing) — that's output quality checks. This is data tracing through diagram structure.
- Distinct from GAP-03 (simulated twin) — twins simulate external dependencies. Dry run simulates internal data flow through primitives.
- Fills the gap between "Gate 2 approves structure" and "Level 3 writes behavioral contract." Gate 2 answers: is the shape right? Dry run answers: does data flow correctly through the shape?

**Recommended solution:** New pipeline node between Gate 2 and Level 3. New NLSpec in §3.

Pipeline change:
```
Level 2 → Gate 2 (structure approved) → Dry Run → Level 3 (full spec draft)
```

Dry Run NLSpec:
```
Input: Level 2 primitives from docs/internal/primitives/
       Scenario Given states from Level 2 SCENARIOS section (2-3 representative inputs)

Task: Trace each input through the primitive diagrams. Animate the data flow.

For each input:
  1. Start at the entry point in the System Flow
  2. At each decision node: which branch does this input take? State the reason.
  3. At each sequence step: what data shape arrives? What shape leaves?
  4. At each state transition: is this transition reachable from the starting state?
  5. Terminate at an exit node or flag if no exit is reached

Output per input:
  PATH:   [node → node → node → exit]
  SHAPES: [data shape at each step]
  FLAGS:
    DEAD_STATE:     [state never reached by any input]
    NO_EXIT:        [input has no path to a terminal state]
    SHAPE_MISMATCH: [step N outputs X, step N+1 expects Y]
    UNREACHABLE:    [branch exists in diagram but no input reaches it]

Overall output:
  PASS — all inputs reach exit nodes, no shape mismatches, no dead states
  FAIL — list of FLAGS with which primitive and which node

On FAIL: return to Level 2 agent with specific flags. Fix primitive. Re-run dry run.
On PASS: proceed to Level 3.

Rules:
- Do not invent data — use only inputs derivable from the Level 2 SCENARIOS section
- Do not simulate implementation — only trace what the diagrams explicitly describe
- A diagram that cannot be traced is a failed primitive, not a failed input
- Human does not gate this node — it runs automatically after Gate 2 approval
```

**Error classes caught:**

| Error | Dry run | Primitive validator | Scenarios |
|---|---|---|---|
| Dead state in state machine | Yes | No | Post-implementation only |
| Unreachable branch in flowchart | Yes | No | Post-implementation only |
| Shape mismatch between sequence steps | Yes | No | Post-implementation only |
| Input with no exit path | Yes | No | Post-implementation only |

**Spec bloat assessment:** Minimal. One new pipeline node, one new NLSpec entry. No new file types. No new folder structure. Uses data already present in Level 2 SCENARIOS section — no additional human input required. The annotated output (PATH + FLAGS) feeds directly into Level 3 as a richer starting context, likely reducing ambiguity warnings and Level 3 rework.

**Placement:** §2.1 DOT graph (new node between gate_2 and expand_3) + §3 new NLSpec entry "3.2.5 Dry Run"
**Effort:** Small
**Recommended for:** v6.2 batch (alongside GAP-01 through GAP-07)

---

## Priority Tier 6 — Philosophical / Future

---

### GAP-17: Analogue seed library
**Status:** PENDING (defer to v7)
**Impact:** Low–Medium. No formal collection of proven seeds with associated correction patterns, known NOVEL: tags, and typical primitive shapes. Would dramatically accelerate Level 1 for common project types.

**Recommended solution:** A separate companion document — an Analogue Seed Library. Each entry:
- Seed phrase
- Typical NOVEL: tags for this seed
- Common Gate 1 corrections
- Standard primitive shapes
- Known edge cases the analogue handles well / poorly

Not part of v6.x — separate artifact, built up from real runs.

**Placement:** Separate doc, linked from §1
**Effort:** Ongoing (built from experience)

---

### GAP-18: Meta-seed / self-application
**Status:** PENDING (philosophical)
**Impact:** Low. This document is itself a meta-seed. It could be run through its own pipeline — using v6.1 to produce a spec for the graph dashboard the user mentioned. Not a gap in the document per se, but an open question about whether v6.x should include a self-referential seed.

**Recommended solution:** No change to v6.x. The meta-seed for the graph dashboard project is a separate artifact — start with §1 Seed Template, not a document change.

**Placement:** N/A
**Effort:** N/A

---

## Open Decision: Work Tracking Method

### DECISION-A: Beads vs. do-work/ for agent work graph
**Status:** PENDING DECISION
**Question:** Should implementation agents track work items in do-work/ (flat folder structure referenced throughout v6.1) or via Beads (git-backed graph issue tracker by Steve Yegge)?

**do-work/ (current):**
- Simple: working/, done/, spec-gaps/ subfolders — any agent can read/write files
- No tooling required — zero dependencies, portable across all environments
- No dependency awareness — tasks are flat, not graphed; no blockers/unblocked states
- No semantic memory decay — old tasks never expire from active context
- No agent messaging — agents cannot signal each other within the work graph

**Beads (steveyegge/beads):**
- Git-backed graph: task dependencies are first-class edges (blocker/unblocked)
- Hash-based IDs: stable references across agents and sessions
- Semantic memory decay: old completed tasks fade from active context naturally
- Agent messaging: agents can post signals to each other within the graph
- Dependency-aware: agent cannot start a task until its blockers are resolved
- Requires Beads installation; adds tooling dependency

**Synthesis:**
- Beads is architecturally consistent with v6.1's graph-native model (spec graph, loop graph, code graph — everything is a graph)
- do-work/ is maximally portable and requires no additional setup or understanding
- The spec gap report format (§8.5) already defines the data structure either system can consume
- Beads' semantic memory decay addresses a real problem: agents accumulating stale task context from prior sessions

**Recommended decision:** Adopt Beads for projects where the agent orchestration layer (Attractor) is in use. Use do-work/ as fallback for simpler or single-agent deployments. Document both options in §6 Handoff with a selection rule: "If Attractor is the orchestrator, use Beads. Otherwise, use do-work/."

**Placement:** §6 Handoff + §8.9 Loop NLSpec + §1 CLAUDE.md template (Key Paths section references both)
**Effort:** Small (documentation update) + Medium (Beads integration definition if adopted)

---

## Decision Summary

| # | Gap / Decision | Tier | Placement | Effort | Status |
|---|---|---|---|---|---|
| 01 | CLAUDE.md undefined | 1 | New §9 | Small | PENDING |
| 02 | External evaluation protocol | 1 | §4.3.5 subsection | Small | PENDING |
| 03 | Simulated twin undefined | 1 | §4.3.4 subsection | Small–Med | PENDING |
| 04 | Spec version control | 2 | §4.7 subsection | Small | PENDING |
| 05 | Go-live protocol | 2 | §7 (fills reserved) | Small | PENDING |
| 06 | Multi-stakeholder gate routing | 2 | §5 addition | Small | PENDING |
| 07 | CLAUDE.md lifecycle | 2 | §8.9 + §9 | Trivial | PENDING |
| 08 | Principle conflict resolution | 3 | §0 addition | Trivial | PENDING |
| 09 | Brownfield entry protocol | 3 | §2 subsection | Medium | PENDING |
| 10 | Non-technical stakeholder comms | 3 | §5 addition | Trivial | PENDING |
| 11 | Spec health aggregate | 4 | §8.7 addition | Trivial | PENDING |
| 12 | Code graph ↔ spec graph bridge | 4 | §8 subsection | Medium | PENDING |
| 13 | Parallelization guidance | 4 | §3 subsection | Small | PENDING |
| 20 | NL semantic driver of primitives | 4 | §4.2 + Addendum A | Trivial+Med | PENDING |
| 14 | Checkpoint and recovery | 5 | §2 subsection | Small | PENDING |
| 15 | Pipeline cost model | 5 | §1 + §4.6 | Small | PENDING |
| 16 | Pipeline self-testing | 5 | §3 NLSpec rules | Trivial | PENDING |
| 19 | Dry run / live primitive validation | 5 | §2.1 + §3 new NLSpec | Small | PENDING |
| 17 | Analogue seed library | 6 | Separate doc | Ongoing | DEFER |
| 18 | Meta-seed / self-application | 6 | N/A | N/A | DEFER |
| A | Beads vs. do-work/ work tracking | — | §6 + §8.9 + §1 | Small–Med | PENDING |

---

## Fast Path to v6.2

Accept GAP-01 through GAP-07, GAP-19, and GAP-20 (in-file encoding layer only) and implement as a batch. Combined effort is small — most are one or two paragraphs each. GAP-07 is free if GAP-01 is accepted. GAP-19 adds one pipeline node and one NLSpec entry with no new human inputs required. GAP-20 in-file encoding adds one frontmatter convention to §4.2.

Resolve DECISION-A in the same batch — it requires only a selection rule in §6 and §8.9, not a full Beads integration.

Result is a document where all referenced concepts are defined, the pipeline is usable end-to-end, structural data flow errors are caught before Level 3 investment, and every primitive carries a citation back to the NL requirement that drove it.

GAP-08 through GAP-16 can follow in a v6.3 pass based on what surfaces during actual use of v6.2. GAP-20 full REQ-* graph (Addendum A implementation) is v6.3 scope — it requires tooling and is tracked in Addendum A below.

GAP-17 and GAP-18 are deferred — built from experience, not from planning.

---

## Addendum A: Human-Language Spec Dependency Graph (Kota-Style for Requirements)

**Intent:** Mirror code dependency tracking, but on natural-language specifications so that any spec change produces a quantified downstream impact map. This is the model and computation layer for GAP-20 — the in-file `driven_by:` encoding described in GAP-20 is the lightweight entry point; Addendum A is the full realization.

### Problem Statement

Code dependency graphs catch implementation-level breakage. They do not reliably capture requirement-level dependency breakage (policy shifts, changed acceptance criteria, revised constraints, altered stakeholder intent).

We need a **spec-native graph** where requirements are first-class nodes and relationship strength is explicit.

### Core Model

Define atomic requirement nodes:
- `REQ-*`: smallest independently testable requirement statement
- Source metadata: document path, section anchor, owner, timestamp, revision

Define edge types between nodes:
- `depends_on` (hard prerequisite — also covers GAP-20: NL construct → primitive)
- `implements` (design/code/test realization)
- `tests` (validation linkage)
- `conflicts_with` (logical contradiction)
- `supersedes` (version replacement)

Each edge stores:
- `confidence` in [0..1] (how certain the linkage is)
- `impact_weight` in [0..1] (how severe downstream effect is if parent changes)
- `evidence` (quoted rationale or trace reference)

### Change-to-Impact Pipeline

When a spec changes:
1. Parse old/new spec into atomic `REQ-*` statements.
2. Compute semantic diff at requirement level:
   - added requirements
   - removed requirements
   - modified requirements
3. Recompute only affected edges (incremental update).
4. Traverse downstream graph and compute impact.

### Quantification

For each impacted node:

`impact_score(node) = SUM(confidence_edge * impact_weight_edge * node_criticality)`

Where:
- `node_criticality` is a policy multiplier (e.g., security/compliance > reliability > UX copy)
- Traversal depth penalty can be applied for long chains (optional)

Output:
- Ranked impacted requirements
- Ranked impacted code areas
- Ranked impacted tests
- Owner routing list for human gate assignment

### Operating Rules

1. Embeddings can assist candidate linkage discovery, but **graph edges are source of truth**.
2. Every high-impact edge must include evidence text.
3. If confidence is below threshold, route as "review required" rather than auto-link.
4. Removed requirements must explicitly resolve downstream edges (`supersedes` or closure note).

### Integration with Existing v6.x Structure

- Resolves GAP-20 (NL semantic driver) at the model layer — `depends_on` edges from REQ-* nodes to primitives replace the manual `driven_by:` scan.
- Complements GAP-12 (code graph ↔ spec graph bridge) by adding a concrete requirement-graph mechanism above the code level.
- Extends §8 observability with a requirement-drift signal — Stale nodes from §8.7 map directly to requirements with high impact_score.
- Enables §5 stakeholder gates to receive ranked impact packets instead of raw diffs.

### Minimal Implementation Path (2 weeks)

Week 1:
- Requirement atomization format (`REQ-*`) and parser
- Requirement-level semantic diff engine
- Initial storage schema for nodes and edges

Week 2:
- Edge inference workflow plus evidence capture
- Impact scoring and ranked reports
- CLI/report command: `spec impact <file-or-requirement-id>`

### Success Criteria

- A changed requirement produces a reproducible ranked impact report.
- At least 80% of high-impact changes route to the correct owner group on first pass.
- Human review time for spec-change triage drops materially versus manual reading.

### Recommended Status

`PENDING` for v6.2 inclusion as a concrete expansion path for GAP-12 and GAP-20. In-file `driven_by:` frontmatter (GAP-20) is the immediate v6.2 deliverable; full REQ-* graph tooling is v6.3.

---
## External References in dialog with this:
  ---
  Primary Projects / Tools

  Project: Attractor (StrongDM)
  Repo / URL: https://github.com/strongdm/attractor
  Context: Graph-based pipeline orchestrator — core synthesis for v6
  ────────────────────────────────────────
  Project: Factory (StrongDM)
  Repo / URL: https://factory.strongdm.ai
  Context: StrongDM's AI dev product built on Attractor
  ────────────────────────────────────────
  Project: Dark Factory (StrongDM)
  Repo / URL: https://www.strongdm.com/blog/the-strongdm-software-factory-bui
  lding-software-with-ai
  Context: The "no humans write or review code" philosophy
  ────────────────────────────────────────
  Project: Beads (Yegge)
  Repo / URL: https://github.com/steveyegge/beads
  Context: Git-backed graph issue tracker for agents; DECISION-A candidate
  ────────────────────────────────────────
  Project: Gas Town (Yegge)
  Repo / URL: https://github.com/steveyegge/gastown
  Context: Yegge's AI dev environment
  ────────────────────────────────────────
  Project: Factory.ai
  Repo / URL: https://factory.ai
  Context: Separate company; AI dev command center
  ────────────────────────────────────────
  Project: Superconductor
  Repo / URL: https://www.superconductor.com
  Context: AI coding platform
  ────────────────────────────────────────
  Project: Superpowers (obra)
  Repo / URL: https://github.com/obra/superpowers
  Context: Agent capability framework
  ────────────────────────────────────────
  Project: Overstory (Jaymin West)
  Repo / URL: https://github.com/jayminwest/overstory
  Context: Project context/memory layer
  ────────────────────────────────────────
  Project: KotaDB (Jaymin West)
  Repo / URL: https://github.com/jayminwest/kotadb
  Context: Code dependency graph / impact analysis (referenced in GAP-12)
  ────────────────────────────────────────
  Project: CXDB (StrongDM)
  Repo / URL: https://github.com/strongdm/cxdb
  Context: StrongDM's context database
  ────────────────────────────────────────
  Project: OpenClaw
  Repo / URL: https://github.com/pjasicek/OpenClaw
  Context: AI agent framework

  ---
  Techniques / Spec Files Referenced

  Reference: Pyramid Summaries (Factory technique)
  URL: https://factory.strongdm.ai/techniques/pyramid-summaries
  ────────────────────────────────────────
  Reference: Factory product page (Attractor)
  URL: https://factory.strongdm.ai/products/attractor
  ────────────────────────────────────────
  Reference: Attractor spec (raw)
  URL:
  https://raw.githubusercontent.com/strongdm/attractor/main/attractor-spec.md
  ────────────────────────────────────────
  Reference: Coding agent loop spec (raw)
  URL: https://raw.githubusercontent.com/strongdm/attractor/main/coding-agent
  -loop-spec.md

  ---
  Secondary Reading (Articles / Commentary)

  Title: Simon Willison — StrongDM Software Factory
  URL: https://simonwillison.net/2026/Feb/7/software-factory/
  ────────────────────────────────────────
  Title: Simon Willison Substack — How StrongDM builds serious software
  URL: https://simonw.substack.com/p/how-strongdms-ai-team-build-serious
  ────────────────────────────────────────
  Title: Steve Yegge — Welcome to Gas Town
  URL: https://steve-yegge.medium.com/welcome-to-gas-town-4f25ee16dd04
  ────────────────────────────────────────
  Title: Steve Yegge — Gas Town Emergency User Manual
  URL:
  https://steve-yegge.medium.com/gas-town-emergency-user-manual-cf0e4556d74b
  ────────────────────────────────────────
  Title: Steve Yegge — The Future of Coding Agents
  URL:
  https://steve-yegge.medium.com/the-future-of-coding-agents-e9451a84207c
  ────────────────────────────────────────
  Title: Maggie Appleton — Gas Town
  URL: https://maggieappleton.com/gastown
  ────────────────────────────────────────
  Title: Steve Klabnik — How to Think About Gas Town
  URL: https://steveklabnik.com/writing/how-to-think-about-gas-town/
  ────────────────────────────────────────
  Title: DoltHub — A Day in Gas Town
  URL: https://www.dolthub.com/blog/2026-01-15-a-day-in-gas-town/
  ────────────────────────────────────────
  Title: Medium — 10 Hours with Gas Town
  URL: https://medium.com/@enterprisevibecode/10-hours-with-gas-town-out-of-a
  -possible-48-17a6b2801a73
  ────────────────────────────────────────
  Title: Medium — Dark Factory slop review
  URL: https://medium.com/@polyglot_factotum/slop-review-with-ai-the-dark-fac
  tory-ffca22406822
  ────────────────────────────────────────
  Title: Stanford Law — Built by Agents, Tested by Agents, Trusted by Whom?
  URL: https://law.stanford.edu/2026/02/08/built-by-agents-tested-by-agents-t
  rusted-by-whom/
  ────────────────────────────────────────
  Title: MIT Tech Review — Rise of AI Coding
  URL: https://www.technologyreview.com/2025/12/15/1128352/rise-of-ai-coding-
  developers-2026/

## Analogies
---
  Analogies Used (pulled from C:\Users\grant\.claude\projects\C--Users-grant\9492fe3e-b2f3-474f-a522-c5d1
  c4a18005.jsonl)

  Progressive Resolution (the level-by-level expansion model)

  "Pixelated image coming to full resolution" (your words)
  "Almost like a pixelated image coming to full resolution... the detail is
  unfolding from compressed to detailed. The agent will make best guesses and
   the human verifies or changes until there is enough definition that the
  agents can take and run with it."

  "Developing a photograph" (my synthesis of yours)
  "You're not filling out a form sequentially. You're developing a
  photograph. The agent exposes the image. You correct the artifacts. Each
  pass adds resolution. The process ends when the image is sharp enough to
  act on."

  Pyramid Summaries (inverted) (Factory technique, referenced by you)
  "Each level is a complete representation of the whole system at lower
  resolution, not a partial completion of one concern." — used as the inverse
   of its original form: detail unfolding outward instead of compressing
  inward.

  ---
  Human Role at Gates

  "Correcting wrong pixels"
  The human at each gate is correcting wrong pixels, not authoring from
  scratch. Gate evaluation: can a second agent reconstruct the spec from the
  primitive alone? If not, fail.

  ---
  Dry Run / GAP-19

  Revit Dynamo (your analogy)
  "Are you familiar with how Revit Dynamo works? Kind of like that." —
  Parametric visual programming where you set inputs and watch values
  propagate through graph nodes in real-time, seeing what each transformation
   produces before committing to the model. The Mermaid diagrams are the
  model; the dry run is Dynamo running over them.

  ---
  Spec Graph / Dashboard

  Obsidian graph view (your words)
  "Almost like a meta-seed for its own project — a dashboard to build this
  out in a graph-style interface (like Obsidian)."

  ---
  Living Spec Loop

  "Same pipeline with a feedback edge added"
  "The forward pipeline and the maintenance loop are the same pipeline with a
   feedback edge added. Every observation from a running system is a
  compressed signal that needs to flow back into the spec at the right
  resolution level, which then generates new determinism downstream."

  ---
  Dark Factory Philosophy

  "Lights-out factory" (StrongDM's framing, used as the north star)
  Code produced in a dark factory — no lights needed because no humans are
  present writing or reviewing it. Specs + scenarios drive agents. The
  document's stated purpose is verbatim the Dark Factory charter: "precise
  enough where humans do not write code or review code."

  ---
  Analogue Seed Format

  "Zillow for airport hangars" (the canonical seed example in §1)
  The seed template example — a compressed analogy that immediately
  communicates product type, user, and context without a paragraph of
  explanation.

  ---
  That's 8 distinct analogies, each tied to a specific concept. Want me to
  add these to a companion notes file, or fold them into the v6.1 doc
  somewhere (e.g., a "Design Rationale" section)?