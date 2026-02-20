# Level 1 Sketch — primer

*Agent-generated from confirmed seed. Human corrects at Gate 1.*
*Date: 2026-02-19 | Pipeline stage: Level 1 → Gate 1*

---

USE CASE
  Problem:    Specs drift from reality and lack graph structure to surface downstream
              impact when any node changes.
  Solution:   In under 5 minutes, user sees a live semantic dependency graph, proposes
              a change via LLM chat, and approves a visual diff that propagates across
              all affected nodes. User can click into any of the nodes to see md text and/or visualizations. Warnings or errors change colors of nodes and are flagged in the document to show the user where to look and approve/clarify/change/etc.
  User:       Builder managing a spec-driven project (technical or non-technical); LLM assisting the builder
  KPI:        Time from change proposal to downstream impact visualization < 10 seconds

SYSTEM
  Components: Spec Parser, Graph Engine, LLM Chat, Change Propagator, Document/Diagram/Diff/Warning/Error Visualizer,
              File Watcher, Local API Server
  Flow:       User proposes change via chat → LLM generates diff on spec graph →
              propagator traverses downstream edges → user approves atomic changes → LLM confirms decisions as semantically correct or provides need for clarification → when all gates passed files updated

DATA
  Entities:   Spec Node, Dependency Edge, Change Proposal, Approval, Spec Graph, Session %%UIDs, tags, users (user & llm), comments%%

INTERFACE
  Screens:    Graph View, Chat Panel, Visualization Panel (Document/Diagram/Diff/Warning/Error) Review (clear distinction between new user input/LLM production/), Node Detail, Settings

CONSTRAINTS
  Locality:   Local-First
  Interface:  Browser (locally served)
  Auth:       None (local) / Token (LLM API key only)

SCENARIOS
  Names:      First Spec Load, Change Proposal Accepted, Precedent Conflict Surfaced

NOVEL
  NOVEL: Active change propagation — Obsidian links are passive; this system must
         traverse semantic dependency edges and compute downstream impact on every change
  NOVEL: LLM proposal engine — Obsidian has no LLM; the chat → diff → approval loop
         is entirely new interaction territory
  NOVEL: Semantic edge types — Obsidian's graph is file-level links; this needs typed
         edges (depends_on, implements, tests, conflicts_with) with metadata
  NOVEL: Approval / gate model — Obsidian changes are immediate; this system requires
         explicit human approval before any change propagates
  NOVEL: Unified render pipeline — MermaidJS diagrams, ASCII wireframes, and the
         semantic graph must all render in one canvas (Obsidian renders markdown only)
  NOVEL: Node confidence / staleness — no Obsidian equivalent; Fresh / Stale /
         Invalidated / Contested states require a tracking layer with no analogue
  NOVEL: Progressive resolution pipeline — the Level 1→2→3 expansion UX has no
         Obsidian equivalent; the interface must support structured phase progression
