---
primitive: sequence_diagram
driven_by: []
last_synced: 2026-02-19
confidence: 0.8
---

# 003 — Sequence Diagram

*Level 2 primitive. System-to-system interactions: startup, LLM API, WebSocket, dynamic approval, failure branches.*
*Updated at Gate 2: startup file check, dynamic approval decisions, proactive stale scan.*

```mermaid
sequenceDiagram
    participant B as Builder (Browser)
    participant WS as WebSocket
    participant API as Local API Server
    participant FW as File Watcher
    participant DB as SQLite DB
    participant FS as File System
    participant LLM as LLM API

    Note over B,LLM: App startup — file change detection
    B->>API: GET /startup
    API->>DB: Read last_known_checksums
    DB-->>API: {file_path: checksum, ...}
    API->>FS: Read current file checksums
    FS-->>API: {file_path: checksum, ...}
    API->>API: Diff checksums → changed_files[]
    API->>FS: Parse all .md files (all watched paths)
    FS-->>API: File contents
    API->>API: Build semantic graph
    API->>DB: Update checksums + node states
    API-->>B: graph_state {nodes, edges, health, changed_files[]}
    API->>FW: Watch all configured paths
    FW-->>API: Watching (N files)

    alt Files changed since last session
        API->>LLM: POST /messages {system: spec context,\nuser: summarize changes + downstream impact}
        LLM-->>API: summary + stale node list (ranked by impact)
        API-->>WS: startup_diff_alert {summary, stale_nodes}
        WS-->>B: startup_diff_alert
        B->>B: Show system message in Chat + offer to review
    else No changes
        API->>LLM: POST /messages {system: spec context,\nuser: scan for stale or contested nodes}
        LLM-->>API: stale_scan_result
        alt Stale nodes found
            API-->>WS: stale_alert {nodes, message}
            WS-->>B: stale_alert
            B->>B: Show LLM message in Chat proactively
        end
    end

    Note over B,LLM: Change proposal — dynamic approval
    B->>API: POST /chat {message, session_id, input_type: text|voice}
    API->>FW: Any diffs since last turn?
    FW-->>API: diff_context[] or empty
    API->>FS: Read current node states
    FS-->>API: Node content
    API->>LLM: POST /messages {system: spec+diff context, user: message}

    alt Proposal returned
        LLM-->>API: stream: ChangeProposal {atomic_changes[], downstream_map}
        API-->>WS: stream: proposal_chunk
        WS-->>B: stream: proposal_chunk
        B->>B: Render atomic changes in tray
        B->>B: Show downstream impact preview (live)

        loop Per atomic change (dynamic decisions)
            B->>API: POST /decide {atomic_change_id, decision: accept|try_variant|reject|ask_more}

            alt accept
                API-->>B: {status: approved}
                API->>API: Run BFS → update downstream preview

            else try_variant
                API->>LLM: POST /messages {context: this atomic change, user: try variant}
                LLM-->>API: stream: variant_proposal
                API-->>WS: variant_proposal
                WS-->>B: variant_proposal
                B->>B: Show variant in tray; loop back to decision

            else ask_more
                Note over B,LLM: Dialogue within atomic — user asks questions before deciding
                B->>API: POST /chat {message: question about this change, atomic_id}
                API->>LLM: POST /messages {context: atomic + graph, user: question}
                LLM-->>API: stream: explanation
                API-->>WS: stream: chat_message
                WS-->>B: chat_message (shown in Chat Panel)
                Note over B,LLM: User continues dialogue until ready to decide; loop back

            else reject
                API-->>B: {status: rejected}
            end
        end

        B->>API: POST /validate {session_id}
        API->>LLM: POST /messages {system: validation prompt, approved_changes, graph}

        alt Semantically consistent
            LLM-->>API: VALIDATION_PASS
            API->>FS: Write updated spec files
            FS-->>FW: file events (flagged as internal)
            FW->>API: internal_write — skip external alert
            API->>DB: Update checksums + node states
            API-->>WS: graph_update {nodes, edges, health}
            WS-->>B: graph_update
            B->>B: Re-render graph; close tray if proposal complete

        else Needs clarification
            LLM-->>API: VALIDATION_FAIL {reason, question}
            API-->>WS: clarification_request {message}
            WS-->>B: clarification_request
            B->>B: Show in Chat Panel; approved set held, not written
        end

    else Conflict flagged
        LLM-->>API: CONFLICT {node_id, precedent, explanation}
        API-->>WS: conflict_flag
        WS-->>B: conflict_flag
        B->>B: Show conflict explanation in Chat + tray highlights

    else API key invalid
        LLM-->>API: 401 Unauthorized
        API-->>WS: error {code: 401}
        WS-->>B: error
        B->>B: Show in Chat with Settings link

    else Rate limited
        LLM-->>API: 429 {retry_after}
        API-->>WS: error {code: 429, retry_after}
        WS-->>B: error
        B->>B: Show retry countdown in Chat
    end

    Note over B,LLM: External file edit (app open)
    FW->>FW: Detects external write
    FW->>API: external_diff {file, before, after}
    API->>API: Re-parse affected nodes → Stale
    API->>DB: Update node states + checksums
    API->>LLM: POST /messages {context: diff, user: summarize impact}
    LLM-->>API: impact_summary
    API-->>WS: graph_update + external_diff_alert {summary, stale_nodes}
    WS-->>B: graph_update + alert
    B->>B: Nodes update color; system message in Chat

    Note over B,LLM: PV-004 (deferred to v.1) — Node creation by drag not sequenced here.\n    Add sequence when implementation reaches v.1 item 19 (direct graph node creation).

    Note over B,LLM: US6 — Copy node content (no LLM call)
    B->>API: GET /node/{id}/content
    API->>FS: Read node file at file_path:file_line
    FS-->>API: markdown content
    API-->>B: {content: markdown}
    B->>B: Write to clipboard
```
