---
primitive: system_flow
driven_by: []
last_synced: 2026-02-19
confidence: 0.85
---

# 002 — System Flow

*Level 2 primitive. All system paths, decisions, integrations — every implicit "if" made explicit.*

```mermaid
flowchart TD
    A([User opens app]) --> B[Compare current file checksums\nto last-known DB state]
    B --> C{Files changed\nsince last session?}
    C -- Yes --> D[System message in Chat:\nlist changed files + downstream impact\nLLM offers to walk through stale nodes]
    C -- No --> E
    D --> E[File Watcher starts\nwatching all configured paths]
    E --> F[Spec Parser reads .md files\nfrom all watched paths]
    F --> G{Parse success?}
    G -- No --> H[Visualization Panel:\nParse error with file + line\nError node flagged in graph]
    G -- Yes --> I[Graph Engine builds\nsemantic graph\nfrom nodes + edges]
    I --> J[Graph View renders\nnodes colored by status\nhealth score calculated]

    J --> K[LLM scans graph for\nstale or contested nodes]
    K --> L{Stale nodes\nfound?}
    L -- Yes --> M[LLM proactively posts\nin Chat: stale node summary\n+ offers to propose updates]
    L -- No --> N
    M --> N{User action}

    N -- Click node --> O[Tray slides in from right:\nNode Detail markdown + diagram]
    O --> N

    N -- Type or speak in Chat --> P[Inject file-watcher diff\ninto LLM context if any]
    P --> Q[Send to LLM:\nsystem prompt + spec context + message]
    Q --> R{LLM API response}

    R -- Error 401 --> S[Chat: Invalid API key\n+ link to Settings]
    R -- Error 429 --> T[Chat: Rate limit\n+ retry countdown]
    S --> N
    T --> N

    R -- Change Proposal --> U[Parse proposal JSON:\nlist of AtomicChanges]
    U --> V[Change Propagator:\nBFS downstream from target nodes]
    V --> W[Tray: Diff Review\nper AtomicChange\ndownstream nodes highlighted amber]

    W --> X{User decision\nper atomic change}
    X -- Accept as proposed --> Y[Mark approved\nShow live downstream preview]
    X -- Try different approach --> Z[Dialogue in Chat:\nLLM proposes variant]
    X -- Reject --> AA[Mark rejected\nLog in Session]
    X -- Ask more --> AB[Dialogue in Chat:\nUser asks questions about this change]
    Z --> W
    AB --> W
    Y --> AC{More atomics\npending?}
    AA --> AC
    AC -- Yes --> X
    AC -- No, ≥1 approved --> AD[Enable: Validate approved set]

    AD --> AE[LLM Semantic Validation:\napproved set + full graph context]
    AE --> AF{Semantically\nconsistent?}
    AF -- No --> AG[Chat: Clarification request\nApproved set held, not written]
    AG --> N
    AF -- Yes --> AH[Write updated files to disk]
    AH --> AI[File Watcher:\ndetects own write\nmarks as internal — skip alert]
    AI --> F

    R -- Conflict Flag --> AJ[Chat: conflict explanation\nprecedent cited\nTray: affected nodes highlighted]
    AJ --> N

    subgraph External Edit Detection
        AK[File Watcher:\nexternal write detected] --> AL[Re-parse affected file]
        AL --> AM[Update node status → Stale\nRecalculate health score]
        AM --> AN[WebSocket push:\ngraph_update + diff_alert]
        AN --> AO[Chat: system message\naffected nodes listed\nLLM offers to review]
        AO --> N
    end
```

## What happens when each primary flow fails?

| Flow | Failure | Response |
|---|---|---|
| Startup file check | DB missing / first run | Treat all files as new; no "changed since" message |
| Spec parse | Malformed `.md` | Error node in graph; parse error in tray |
| LLM proactive scan | API not yet configured | Skip proactive scan; show "Configure API key" in chat |
| LLM chat | 401 Invalid API key | Error in chat; settings link shown |
| LLM chat | 429 Rate limited | Error with retry countdown |
| Change propagation | Circular dependency | LLM flags before diff shown; user must revise |
| Semantic validation | Inconsistency | LLM clarification in chat; approved set held |
| File write | Permission denied | Error in chat; no files changed |
| External file edit | Edit during open proposal | System message in chat; proposal invalidated; re-diff shown |
| File Watcher | Own write misidentified as external | Internal write flag prevents spurious alert; idempotent re-parse |
