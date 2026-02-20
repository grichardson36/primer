---
primitive: ascii_wireframes
driven_by: []
last_synced: 2026-02-19
confidence: 0.8
---

# 005 — ASCII Wireframes

*Level 2 primitive. Spatial layout per screen. One frame per distinct UI state.*
*Warm tones (Anthropic palette). Local-first web app.*

## Layout principle

- **Graph**: main canvas, takes full width when tray closed
- **Tray**: slides in from right when node selected or diff/warning active; click anywhere on graph to collapse
- **Chat**: fixed panel at bottom, full width
- **Toolbar**: top bar, always visible

---

## Screen 1a: Main Layout — Tray closed (default)

```
┌─────────────────────────────────────────────────────────────────────┐
│  primer                                   Health: 87%   [⚙] [Load] │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  GRAPH                                                               │
│                                                                      │
│       ●─────────────────●                                           │
│      REQ-001          PRIM-002                                       │
│         │                 │                                          │
│         ●◆            ●⚠                                          │
│      PRIM-003         CONTR-004                                      │
│                           │                                          │
│                        ●                                          │
│                       SCEN-005                                       │
│                                                                      │
│  ● Fresh  ◆ Stale  ⚠ Error  ✕ Invalid  ? Contested                │
│                                                                      │
├─────────────────────────────────────────────────────────────────────┤
│  CHAT                                                                │
│ ─────────────────────────────────────────────────────────────────── │
│  [you]  Propose changing the auth model from None to Token          │
│                                                                      │
│  [llm]  Here's what would change. Review each change below:         │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Change 1 of 2 — BONES §4.3 Auth Model                       │   │
│  │ - Auth: None (local only)                                    │   │
│  │ + Auth: Token (.env API key)                                 │   │
│  │                                                               │   │
│  │ Impacts if accepted: CONTR-004, SCEN-005 marked Stale        │   │
│  │                                                               │   │
│  │ [Accept as proposed]  [Modify this]  [Reject]  [Ask more]   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  > _                                               [🎤]  [Send →]   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Screen 1b: Main Layout — Tray open (node selected)

```
┌─────────────────────────────────────────────────────────────────────┐
│  primer                                   Health: 87%   [⚙] [Load] │
├──────────────────────────────────┬──────────────────────────────────┤
│  GRAPH                           │  TRAY — PRIM-003                 │
│                                  │ ────────────────────────────── │
│   ●──────●                      │  Type: primitive  Level: L2      │
│  REQ-001  PRIM-002               │  Status: ◆ Stale  Conf: 0.72    │
│     │         │                  │  Driven by: REQ-001, REQ-007    │
│   ●◆ ←selected ●⚠             │                                  │
│  PRIM-003    CONTR-004           │  [Markdown ●]  [Diagram]  [Log]  [Copy] │
│                  │               │ ─────────────────────────────── │
│              ●               │  ## System Flow                   │
│            SCEN-005              │  When a node changes, the       │
│                                  │  propagator traverses...        │
│  (click graph to close tray)     │                                  │
│                                  │ ─────────────────────────────── │
│                                  │  ⚠ Stale — REQ-001 changed      │
├──────────────────────────────────┤  LLM flagged: 3 downstream      │
│  CHAT                            │  nodes may need review.         │
│ ──────────────────────────────── │  [Review with LLM →]            │
│  [llm] ⚠ I noticed PRIM-003 is  └──────────────────────────────────┤
│  stale — REQ-001 changed 2026-   │                                  │
│  02-18. Want me to propose an    │                                  │
│  update?  [Yes] [Not now]        │                                  │
│                                  │                                  │
│  > _                             │                    [🎤] [Send →] │
└──────────────────────────────────┴──────────────────────────────────┘
```

**Key behavior:** LLM proactively flags stale nodes in chat. User does not have to ask.

---

## Screen 2: Tray — Diff Review (atomic change active, dialogue mode)

```
┌──────────────────────────────────┬──────────────────────────────────┐
│  GRAPH (dimmed, nodes highlighted)│  TRAY — Change Proposal CP-0042  │
│                                   │ ────────────────────────────── │
│   ●──────●                       │  Change 1 of 2 — BONES §4.3     │
│  REQ-001  PRIM-002                │ ─────────────────────────────── │
│     │         │                   │  - Auth: None                   │
│   ●       ●⚠ ←amber            │  + Auth: Token (.env)            │
│  PRIM-003   CONTR-004  ←amber    │                                  │
│               │                   │  Downstream if accepted:        │
│            ●←amber             │  • CONTR-004 → Stale            │
│           SCEN-005                │  • SCEN-005 → Stale             │
│                                   │                                  │
│                                   │  [Accept as proposed]           │
│                                   │  [Try a different approach]     │
│                                   │  [Reject this change]           │
│                                   │  > or describe what you want_   │
├───────────────────────────────────┤                                  │
│  CHAT (dialogue mode)             │ ─────────────────────────────── │
│  [you] What if we keep local auth │  1 pending  0 approved           │
│  for now and revisit?             │  [Validate approved set →]      │
│                                   │  (disabled until ≥1 approved)   │
│  [llm] That's fine — then Change  └──────────────────────────────────┤
│  1 can be rejected. Change 2 (the │                                  │
│  behavioral contract update) would│                                  │
│  also be unnecessary. Reject both?│                                  │
│  [Yes, reject both]  [Let me see] │                                  │
│                                   │                                  │
│  > _                  [🎤][Send →]│                                  │
└───────────────────────────────────┴──────────────────────────────────┘
```

**Key behaviors:**
- Dynamic decision buttons replace binary approve/reject
- Chat stays active during tray review — user can dialogue with LLM about a specific change
- Downstream impacts shown inline with the change (live, updates as each atomic is decided)
- Free text input in tray for custom direction

---

## Screen 3: Startup — Files Changed Since Last Session

```
┌─────────────────────────────────────────────────────────────────────┐
│  primer                                   Health: 79%   [⚙] [Load] │
├─────────────────────────────────────────────────────────────────────┤
│  GRAPH (loading...)                                                  │
│                                                                      │
├─────────────────────────────────────────────────────────────────────┤
│  CHAT                                                                │
│ ─────────────────────────────────────────────────────────────────── │
│  [system]  Welcome back. 3 files changed since your last session    │
│            (2026-02-18 16:22):                                       │
│                                                                      │
│            • 002_system_flow.md — PRIM-003 content updated          │
│            • 004_data_model.md — new entity: FileDiff               │
│            • BONES.md — Auth model changed                          │
│                                                                      │
│            Downstream impact: 4 nodes marked Stale (CONTR-004,      │
│            CONTR-006, SCEN-005, SCEN-008)                           │
│                                                                      │
│  [llm]     Want me to walk you through the stale nodes and propose  │
│            updates? I can start with the highest-impact ones.        │
│                                                                      │
│            [Yes, start review]  [Show me the graph first]           │
│            [Dismiss for now]                                         │
│                                                                      │
│  > _                                               [🎤]  [Send →]   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Screen 4: Settings

```
┌─────────────────────────────────────────────────────────────────────┐
│  SETTINGS                                                     [✕]   │
│ ─────────────────────────────────────────────────────────────────── │
│                                                                      │
│  LLM                                                                │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Model    [claude-sonnet-4-6                       ▼]        │   │
│  │ API Key  [••••••••••••••••••••••]  [Test ●Connected]        │   │
│  │          Get a key: anthropic.com/api  |  openai.com/api    │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  Watched Paths                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  /spec/docs/internal          ● 12 files  [Remove]          │   │
│  │  /project/src                 ● 47 files  [Remove]          │   │
│  │  [+ Add path]                                               │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  Node Types (defaults + custom)                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  requirement  primitive  contract  scenario  seed  ADR      │   │
│  │  [+ Add custom type]                                        │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│  Display                                                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Theme  [Warm (Anthropic)                  ▼]               │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
│                                        [Cancel]  [Save settings]    │
└─────────────────────────────────────────────────────────────────────┘
```
