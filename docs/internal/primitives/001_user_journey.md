---
primitive: user_journey
driven_by: []
last_synced: 2026-02-19
confidence: 0.85
---


# 001 — User Journey







*Level 2 primitive. Traces every user path: happy, error, abandoned.*



*Updated at Gate 2: startup file detection, proactive LLM, dynamic approval, US6 copy.*







```mermaid



journey



    title primer — Builder Journey







    section Startup (files changed since last session)



        Open app in browser: 5: Builder



        System shows changed files + downstream impact: 4: Builder, LLM



        LLM offers to walk stale nodes by impact: 4: LLM



        Builder chooses to review or skip: 3: Builder







    section Startup (no changes)



        Open app in browser: 5: Builder



        Graph renders immediately: 5: Builder



        LLM scans for stale nodes silently: 3: LLM



        LLM flags any stale nodes in chat proactively: 4: LLM







    section Explore Graph



        Click a node (tray slides in): 5: Builder



        Read markdown content: 5: Builder



        View rendered diagram: 4: Builder



        Copy node content to clipboard: 4: Builder



        Close tray (click graph): 4: Builder







    section Propose Change (Happy Path)



        Type or speak change request in chat: 5: Builder



        LLM streams proposal with downstream impact shown: 4: LLM



        Review atomic change in tray: 4: Builder



        See live downstream preview update per decision: 5: Builder



        Choose dynamic option (accept / try variant / ask more): 4: Builder



        Dialogue if needed — LLM explains tradeoffs: 4: Builder, LLM



        Finalize decisions on all atomics: 4: Builder



        LLM validates approved set: 3: LLM



        Files updated on disk: 5: Builder, LLM







    section Propose Change (Conflict)



        Type change request: 5: Builder



        LLM flags precedent conflict before showing diff: 2: LLM



        LLM explains which node conflicts and why: 3: LLM



        Builder clarifies intent via dialogue: 3: Builder



        Revised proposal shown with updated impact: 4: LLM



        Builder accepts revised change: 4: Builder







    section Propose Change (Abandoned via Dialogue)



        Type change request: 5: Builder



        Review proposed change: 3: Builder



        Ask LLM about impact of rejecting: 4: Builder



        LLM explains what stays vs breaks: 4: LLM



        Reject all atomics: 3: Builder



        Graph unchanged: 4: Builder







    section External Edit Detected (app open)



        File saved in external editor: 3: Builder



        System message: file changed + downstream nodes: 4: Builder, LLM



        LLM proactively offers to propose reconciliation: 4: LLM



        Builder reviews or dismisses: 4: Builder







    section Share Spec (US6)



        Click node in graph: 5: Builder



        Copy node content from tray: 5: Builder



        Paste to external context: 5: Builder



```







## Failure Paths







- **Startup: DB missing / first run** — no "changed since last session" message; treat all files as new



- **Parse failure on load** — error node in graph; parse error in tray with file path + line; graph renders rest of nodes



- **LLM API not configured at startup** — proactive stale scan skipped; chat shows "Add API key in Settings" instead



- **LLM API failure during chat** — error shown in chat with code and retry option; no proposal generated; tray unchanged



- **Circular dependency proposed** — LLM flags before showing diff; explains the cycle; user must revise



- **External edit conflicts with pending proposal** — system message in chat; proposal invalidated; builder must re-request



- **Voice input not available** — browser permission denied or not supported; falls back to text silently





