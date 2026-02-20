---
primitive: data_model
driven_by: []
last_synced: 2026-02-19
confidence: 0.8
---

# 004 — Data Model

*Level 2 primitive. Entities, attributes, relationships, cardinality.*

```mermaid
erDiagram
    SpecGraph {
        string id PK "UID"
        string root_path
        float health_score "fresh_nodes / total_nodes"
        datetime last_loaded
    }

    SpecNode {
        string id PK "UID e.g. REQ-001, PRIM-003"
        string graph_id FK
        string type "requirement|primitive|contract|scenario|seed"
        string level "seed|L1|L2|L3"
        string content "full markdown text"
        string status "fresh|stale|invalidated|contested|error"
        float confidence "0.0-1.0"
        datetime last_synced
        string[] driven_by "upstream REQ-* UIDs"
        string[] tags
        string file_path "source .md file"
        int file_line "line number in source"
    }

    DependencyEdge {
        string id PK "UID"
        string source_node_id FK
        string target_node_id FK
        string edge_type "depends_on|implements|tests|conflicts_with|supersedes"
        float confidence "0.0-1.0"
        float impact_weight "0.0-1.0"
        string evidence "quoted rationale"
    }

    Session {
        string id PK "UID"
        string graph_id FK
        datetime created_at
        string llm_model
        string api_key_hash "never store plaintext"
    }

    Message {
        string id PK "UID"
        string session_id FK
        string role "user|llm|system"
        string content "markdown"
        datetime created_at
        string[] referenced_node_ids "nodes cited in this message"
    }

    ChangeProposal {
        string id PK "UID"
        string session_id FK
        string proposed_by "user|llm"
        datetime created_at
        string status "pending|deciding|ready_to_validate|validating|applied|fully_rejected|invalidated"
        string trigger_message_id FK
    }

    AtomicChange {
        string id PK "UID"
        string proposal_id FK
        string target_node_id FK
        string before_content
        string after_content
        string approval_status "pending|approved|rejected"
        string validation_status "pending|pass|fail"
        datetime decided_at
    }

    FileDiff {
        string id PK "UID"
        string session_id FK
        string file_path
        string before_content
        string after_content
        datetime detected_at
        string source "internal|external"
        boolean injected_to_llm
    }

    SpecGraph ||--o{ SpecNode : "contains"
    SpecGraph ||--o{ Session : "has"
    SpecNode ||--o{ DependencyEdge : "is source of"
    SpecNode ||--o{ DependencyEdge : "is target of"
    Session ||--o{ Message : "contains"
    Session ||--o{ ChangeProposal : "contains"
    Session ||--o{ FileDiff : "captures"
    ChangeProposal ||--o{ AtomicChange : "contains"
    AtomicChange }o--|| SpecNode : "targets"
    ChangeProposal }o--|| Message : "triggered by"
```

## Storage notes

- **SQLite**: all entities above; single local file `primer.db` in project root
- **File system**: `.md` files remain source of truth; DB is derived/cache
- **Sync rule**: on any file write, re-parse affected nodes and update DB; DB never diverges from files for longer than one File Watcher cycle
- **api_key_hash**: store only; actual key lives in `.env` and is never persisted to DB
- **system messages**: persisted (role: "system"). Startup diff alerts and external edit events are part of the session history and should be visible across restarts so the user can see what changed and when.
