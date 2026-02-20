---
primitive: state_machine
driven_by: [002_system_flow, 003_sequence_diagram, 004_data_model]
last_synced: 2026-02-19
confidence: 0.85
---

# 007 — State Machine

*Level 3 primitive. Three state machines: SpecNode lifecycle, ChangeProposal lifecycle, AtomicChange lifecycle.*
*Every state is observable. Every transition has an explicit trigger.*

---

## Machine 1: SpecNode Status Lifecycle

Tracks the health / trustworthiness of a single specification node.

```mermaid
stateDiagram-v2
    [*] --> Fresh : Node created or file parsed clean

    Fresh --> Stale : Upstream dependency changed\n(BFS propagation marks downstream)
    Fresh --> Invalidated : External file edit detected\nOR node content fails re-parse
    Fresh --> Contested : LLM flags conflict with another node\nOR conflicting edge detected
    Fresh --> Error : File parse fails (malformed frontmatter)

    Stale --> Fresh : Approved + validated AtomicChange\nwrites updated content; checksums match
    Stale --> Invalidated : External edit detected while Stale
    Stale --> Error : Re-parse fails after external edit

    Invalidated --> Stale : File re-parsed successfully after edit;\nuser has not yet resolved downstream impact
    Stale --> Fresh : Approved + validated write; checksums match

    Contested --> Fresh : Human resolves conflict via approved AtomicChange;\nvalidation passes
    Contested --> Stale : Conflict resolution deferred; upstream flagged Stale

    Error --> Stale : File corrected and re-parsed successfully

    note right of Fresh
        Color: green (#5A8A5A)
        Health score: counted as fresh
    end note

    note right of Stale
        Color: yellow (#C8A428)
        Health score: not counted as fresh
        Warning banner shown in Tray
    end note

    note right of Invalidated
        Color: orange (#C05C3C)
        Health score: not counted as fresh
        Warning banner shown; LLM alerted
    end note

    note right of Contested
        Color: purple (#7B5EA7)
        Health score: not counted as fresh
        LLM proactively flags in Chat
    end note

    note right of Error
        Color: red (#A02020)
        Health score: not counted as fresh
        Parse error shown in Tray
    end note
```

### SpecNode State Transition Table

| From | To | Trigger | System action |
|---|---|---|---|
| — | Fresh | Node first created (parser success) | Add to graph; calculate health score |
| Fresh | Stale | BFS propagation from changed upstream node | Update DB; push graph_update; health recalc |
| Fresh | Invalidated | External file edit detected by File Watcher | Re-parse; update DB; post system message in Chat |
| Fresh | Contested | LLM detects semantic conflict with another node | Update DB; LLM posts conflict in Chat; node highlighted |
| Fresh | Error | Parser returns error (malformed frontmatter) | Flag as Error node; show parse error in Tray |
| Stale | Fresh | Approved + validated AtomicChange written to file | Write file; update checksums; push graph_update |
| Stale | Invalidated | External edit while Stale | Re-parse; update DB; push graph_update |
| Stale | Error | Re-parse of externally edited file fails | Flag as Error; show parse error in Tray |
| Invalidated | Stale | File re-parsed successfully (content valid) | Update DB; health recalc; push graph_update |
| Contested | Fresh | Conflict resolved via approved + validated change | Write file; update DB; push graph_update |
| Contested | Stale | Conflict resolution deferred | Update DB; health recalc |
| Error | Stale | File corrected; re-parse succeeds | Clear error; update DB; push graph_update |

---

## Machine 2: ChangeProposal Lifecycle

Tracks a single LLM-generated proposal from creation to final outcome.

```mermaid
stateDiagram-v2
    [*] --> pending : LLM returns ChangeProposal JSON;\nAtomicChanges parsed and displayed in Tray

    pending --> deciding : User makes first atomic decision\n(any decision on any AtomicChange)

    deciding --> ready_to_validate : All AtomicChanges decided;\nat least 1 approved

    deciding --> fully_rejected : All AtomicChanges rejected

    deciding --> invalidated : External file edit detected\nduring active proposal

    ready_to_validate --> validating : User clicks [Validate approved set]

    validating --> applied : LLM returns VALIDATION_PASS;\nfiles written to disk

    validating --> deciding : LLM returns VALIDATION_FAIL;\napproved set held; user continues dialogue

    fully_rejected --> [*] : Proposal logged; graph reset;\nno files written

    invalidated --> [*] : System message posted;\nuser must re-request proposal

    applied --> [*] : Graph updated; session log written;\nnew node states pushed via WebSocket
```

### ChangeProposal State Transition Table

| From | To | Trigger | System action |
|---|---|---|---|
| — | pending | LLM returns ChangeProposal JSON | Parse atomics; BFS downstream; highlight amber; show in Tray |
| pending | deciding | User makes first atomic decision | Update AtomicChange state; track pending count |
| deciding | ready_to_validate | Last pending AtomicChange decided; ≥1 approved | Enable [Validate approved set] button |
| deciding | fully_rejected | Last AtomicChange decided; all are rejected | Mark proposal fully_rejected; log in Session; reset graph |
| deciding | invalidated | External file edit detected (File Watcher) | Post system message; proposal invalidated; amber cleared |
| ready_to_validate | validating | User clicks [Validate approved set] | Send approved set + graph context to LLM |
| validating | applied | LLM returns VALIDATION_PASS | Write files (flagged internal); update checksums; push graph_update |
| validating | deciding | LLM returns VALIDATION_FAIL | Post clarification in Chat; approved set retained; user continues |

---

## Machine 3: AtomicChange Lifecycle

Tracks a single proposed change within a ChangeProposal.

```mermaid
stateDiagram-v2
    [*] --> pending : AtomicChange parsed from ChangeProposal;\ndisplayed as DiffCard in Tray

    pending --> approved : User clicks [Accept as proposed]
    pending --> rejected : User clicks [Reject]
    pending --> proposing_variant : User clicks [Try a different approach]
    pending --> in_dialogue : User clicks [Ask more]

    proposing_variant --> pending : LLM streams variant;\nnew DiffCard shown for same AtomicChange

    in_dialogue --> pending : User makes final decision after dialogue;\nback to standard decision buttons

    approved --> [*] : Downstream preview updated;\nawaits validation
    rejected --> [*] : Logged in Session;\ndownstream preview reset for this change
```

### AtomicChange State Transition Table

| From | To | Trigger | System action |
|---|---|---|---|
| — | pending | ChangeProposal parsed; AtomicChange created | Show DiffCard; run BFS; show downstream preview |
| pending | approved | User selects [Accept as proposed] | Mark approved; re-run BFS; update downstream preview live |
| pending | rejected | User selects [Reject] | Mark rejected; log in Session; reset downstream preview for this change |
| pending | proposing_variant | User selects [Try a different approach] | Send atomic context + implied intent to LLM; stream variant |
| pending | in_dialogue | User selects [Ask more] | Enter dialogue mode; Chat messages scoped to this AtomicChange |
| proposing_variant | pending | LLM returns variant | Display updated DiffCard; user makes new decision |
| in_dialogue | pending | User signals decision ready (or types in decision area) | Exit dialogue mode; restore decision buttons |

---

## Combined Lifecycle Overview

```
AtomicChange  ─────────────────────────────────────────────────────────────
  pending → [approved | rejected | proposing_variant | in_dialogue]
                                         ↕ (loops until user decides)
                   approved ─┐
                   rejected  ─┴─→ ChangeProposal: deciding → ready_to_validate
                                                               ↓
                                  validating ← [Validate approved set]
                                  ↓ PASS                  ↓ FAIL
                              applied              ← deciding (loop)
                                  ↓
                              SpecNode: Stale/Invalidated → Fresh
```

---

## Notes

1. **Amber highlighting** on the Graph Canvas is not a SpecNode state — it is a transient UI overlay applied while a ChangeProposal is active. It clears when the proposal reaches `applied`, `fully_rejected`, or `invalidated`.

2. **Dialogue mode** in AtomicChange (`in_dialogue`) is a Chat focus mode, not a separate SpecNode or ChangeProposal state. The Chat Panel stays live for questions; the AtomicChange stays `pending` until the user returns to the decision buttons.

3. **File Watcher internal flag** prevents the File Watcher from transitioning a SpecNode to `Invalidated` when the write was initiated by primer itself (`source: internal`). Only `source: external` writes trigger the external edit detection path.
