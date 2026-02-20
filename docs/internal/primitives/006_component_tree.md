---
primitive: component_tree
driven_by: [005_ascii_wireframes, 004_data_model, level3_draft §4.7]
last_synced: 2026-02-19
confidence: 0.85
---

# 006 — Component Tree

*Level 3 primitive. Exhaustive component map: parent/child relationships, data received, and events emitted.*
*Derived from: wireframes (005), data model (004), codebase structure (§4.7).*

---

## Frontend Component Tree

```mermaid
graph TD
    App --> Toolbar
    App --> GraphCanvas
    App --> Tray
    App --> ChatPanel
    App --> Settings

    Toolbar --> HealthScoreBar
    Toolbar --> LoadButton
    Toolbar --> SettingsButton

    GraphCanvas --> NodeCard
    GraphCanvas --> EdgeLayer
    NodeCard --> StatusBadge

    Tray --> NodeDetail
    Tray --> DiffReview
    Tray --> WarningBanner

    NodeDetail --> MarkdownViewer
    NodeDetail --> DiagramViewer
    NodeDetail --> ChangeLog
    NodeDetail --> CopyButton

    DiffReview --> DiffCard
    DiffReview --> ValidateButton

    DiffCard --> DecisionButtons
    DiffCard --> DownstreamPreviewList
    DiffCard --> CustomDecisionInput

    ChatPanel --> MessageList
    MessageList --> MessageCard
    ChatPanel --> ChatInput
    ChatInput --> VoiceButton

    Settings --> APIKeyConfig
    Settings --> PathWatcherConfig
    Settings --> NodeTypeManager
    Settings --> DisplayConfig
```

---

## Frontend Component Inventory

### App (root)
- **Data in:** none (reads from hooks on mount)
- **Events out:** none (coordinates child state via context/hooks)
- **Hooks:** `useWebSocket`, `useGraph`, `useProposal`
- **Responsibility:** layout shell; wires WebSocket push events to graph + chat state

---

### Toolbar
- **Data in:** `healthScore: number`, `activeView: string`
- **Events out:** `onLoad()`, `onSettingsOpen()`
- **Responsibility:** always-visible top bar; shows app name, health score, load + settings buttons

#### HealthScoreBar
- **Data in:** `score: number` (0–1), `total: number`, `fresh: number`
- **Events out:** none
- **Responsibility:** renders percentage + color (green ≥90%, yellow 70–89%, red <70%)

#### LoadButton
- **Data in:** none
- **Events out:** `onLoad()` — triggers directory picker / spec reload
- **Responsibility:** triggers spec directory load / reload flow

#### SettingsButton
- **Data in:** none
- **Events out:** `onSettingsOpen()` — opens Settings overlay
- **Responsibility:** single icon button; opens Settings

---

### GraphCanvas
- **Data in:** `nodes: SpecNode[]`, `edges: DependencyEdge[]`, `amberNodeIds: string[]`
- **Events out:** `onNodeClick(nodeId: string)`, `onCanvasClick()`, `onNodeCreate(position)`
- **Responsibility:** React Flow canvas; positions nodes by layout algorithm; handles drag-to-create new node
- **Note:** `amberNodeIds` drives amber highlight overlay during active ChangeProposal

#### NodeCard
- **Data in:** `node: SpecNode` (uid, type, level, status, confidence, label)
- **Events out:** `onClick(nodeId)`
- **Responsibility:** visual node; colored border by status; shows uid label and status icon

#### StatusBadge
- **Data in:** `status: 'fresh' | 'stale' | 'invalidated' | 'contested' | 'error'`
- **Events out:** none
- **Responsibility:** colored dot + label per status; used inside NodeCard and Tray

#### EdgeLayer
- **Data in:** `edges: DependencyEdge[]` (source, target, type)
- **Events out:** none
- **Responsibility:** renders typed edges: solid (depends_on), dashed (supersedes), dotted (conflicts_with)

---

### Tray
- **Data in:** `selectedNode: SpecNode | null`, `activeProposal: ChangeProposal | null`, `isOpen: boolean`
- **Events out:** `onClose()`
- **Responsibility:** slide-in panel from right; shows NodeDetail OR DiffReview depending on context; hidden when not open
- **Mode:** NodeDetail mode when `selectedNode` is set and no active proposal. DiffReview mode when `activeProposal` is set.

#### NodeDetail
- **Data in:** `node: SpecNode` (full node including content, log)
- **Events out:** `onCopy()` — writes node markdown to clipboard
- **Responsibility:** three-tab view (Markdown / Diagram / Log) + Copy button

##### MarkdownViewer
- **Data in:** `content: string` (raw markdown)
- **Events out:** none
- **Responsibility:** renders raw markdown for the selected node

##### DiagramViewer
- **Data in:** `content: string` (markdown; extracts mermaid code blocks)
- **Events out:** none
- **Responsibility:** renders mermaid.js diagrams embedded in node content; falls back to raw markdown if render fails

##### ChangeLog
- **Data in:** `log: FileDiff[]` (history of changes to this node)
- **Events out:** none
- **Responsibility:** reverse-chronological list of diffs for this node's file

##### CopyButton
- **Data in:** `nodeId: string`
- **Events out:** `onCopy()` — fires GET /node/{id}/content → writes to clipboard
- **Responsibility:** copies node markdown to clipboard; no LLM call; no toast needed (browser clipboard API)

#### DiffReview
- **Data in:** `proposal: ChangeProposal`, `currentIndex: number`, `decisions: Map<string, Decision>`
- **Events out:** `onDecide(atomicId, decision)`, `onValidate()`
- **Responsibility:** iterates AtomicChanges; shows DiffCard for current; tracks pending/approved/rejected counts; enables ValidateButton

##### DiffCard
- **Data in:** `atomic: AtomicChange` (before, after, target node, downstream preview list)
- **Events out:** `onDecide(decision: 'accept' | 'try_variant' | 'reject' | 'ask_more')`, `onCustomInput(text)`
- **Responsibility:** shows before/after diff; decision buttons; downstream preview; free-text input

###### DecisionButtons
- **Data in:** none
- **Events out:** `onDecide(decision)`
- **Responsibility:** four buttons: [Accept as proposed] [Try a different approach] [Reject] [Ask more]

###### DownstreamPreviewList
- **Data in:** `downstreamNodes: SpecNode[]` (nodes that will become Stale if approved)
- **Events out:** none
- **Responsibility:** live-updating list; updates as each atomic decision is made

###### CustomDecisionInput
- **Data in:** none
- **Events out:** `onCustomInput(text)` — user's free-text direction
- **Responsibility:** text field below decision buttons for custom direction; submits to Chat / LLM context

##### ValidateButton
- **Data in:** `enabled: boolean` (true only when 0 pending + ≥1 approved)
- **Events out:** `onValidate()`
- **Responsibility:** triggers LLM semantic validation; disabled until all atomics decided with at least one approved

#### WarningBanner
- **Data in:** `node: SpecNode` (status, upstream trigger uid, llm flag text)
- **Events out:** `onReviewWithLLM()`
- **Responsibility:** shown at bottom of NodeDetail when node is not Fresh; cites upstream trigger; LLM flag text; [Review with LLM →] button

---

### ChatPanel
- **Data in:** `messages: Message[]`
- **Events out:** `onSend(text: string, inputType: 'text' | 'voice')`
- **Responsibility:** bottom-fixed chat area; shows all messages in order; input at bottom

#### MessageList
- **Data in:** `messages: Message[]`
- **Events out:** none
- **Responsibility:** scrollable list; auto-scrolls to bottom on new message

#### MessageCard
- **Data in:** `message: Message` (role: user|llm|system, content, timestamp)
- **Events out:** none
- **Responsibility:** three visual variants: user (right-aligned, cream), llm (left-aligned, sand), system (full-width, muted terracotta)

#### ChatInput
- **Data in:** `disabled: boolean` (true when API key not configured)
- **Events out:** `onSend(text, inputType)`
- **Responsibility:** multiline text input; [Send] button; voice button; disabled state

##### VoiceButton
- **Data in:** `disabled: boolean`
- **Events out:** `onTranscript(text)` — injects transcribed text into ChatInput
- **Responsibility:** triggers browser Web Speech API; on transcript, populates input field; on API unavailability, hides silently

---

### Settings (overlay/modal)
- **Data in:** current settings (apiKey, model, watchedPaths, nodeTypes, theme)
- **Events out:** `onSave(settings)`, `onCancel()`
- **Responsibility:** full-screen overlay; four config sections; [Save] / [Cancel]

#### APIKeyConfig
- **Data in:** `apiKey: string (masked)`, `model: string`, `connectionStatus: 'connected' | 'error' | 'untested'`
- **Events out:** `onKeyChange(key)`, `onModelChange(model)`, `onTestConnection()`
- **Responsibility:** API key input (masked); model selector; [Test connection] button

#### PathWatcherConfig
- **Data in:** `paths: WatchedPath[]` (path, fileCount, active)
- **Events out:** `onAddPath(path)`, `onRemovePath(path)`
- **Responsibility:** list of watched paths with file count; add/remove paths

#### NodeTypeManager
- **Data in:** `defaultTypes: string[]`, `customTypes: string[]`
- **Events out:** `onAddCustomType(type)`, `onRemoveCustomType(type)`
- **Responsibility:** default types as chips (read-only); custom types as removable chips; [+ Add custom type]

#### DisplayConfig
- **Data in:** `theme: string`
- **Events out:** `onThemeChange(theme)`
- **Responsibility:** theme selector (Warm/Anthropic is v.0 default; dark mode v.1)

---

## Backend Module Tree

```
backend/
├── main.py                  ← FastAPI app + WebSocket manager
│
├── api/routes/
│   ├── startup.py           ← POST /api/v0/startup
│   ├── chat.py              ← POST /api/v0/chat (streaming)
│   ├── decide.py            ← POST /api/v0/decide
│   ├── validate.py          ← POST /api/v0/validate
│   ├── nodes.py             ← GET /api/v0/nodes, GET /api/v0/node/{id}/content
│   └── settings.py          ← GET/PUT /api/v0/settings
│
├── core/
│   ├── parser.py            ← .md frontmatter + content → SpecNode
│   ├── graph.py             ← SpecGraph builder, BFS, health score
│   ├── propagator.py        ← downstream BFS from changed node
│   ├── watcher.py           ← watchdog wrapper, internal/external classification
│   └── llm_client.py        ← Anthropic SDK abstraction, streaming, error handling
│
└── db/
    ├── models.py            ← SQLAlchemy ORM models (all entities in 004_data_model)
    └── session.py           ← DB session factory
```

### Backend Module Responsibilities

| Module | Data in | Data out | Key rule |
|---|---|---|---|
| `parser.py` | `.md` file path | `SpecNode` (uid, type, level, status, content, driven_by, confidence) | Returns parse error node on malformed frontmatter; never throws |
| `graph.py` | `SpecNode[]`, `DependencyEdge[]` | `SpecGraph` (adjacency map, health score) | BFS-only; no mutation; pure computation |
| `propagator.py` | `changed_node_id`, `SpecGraph` | `List[SpecNode]` (downstream stale candidates) | BFS from changed node; returns ordered by impact_weight |
| `watcher.py` | watchdog events | `FileDiffEvent(path, change_type, source: internal|external)` | 200ms debounce; internal write flag prevents spurious alerts |
| `llm_client.py` | `messages[]`, `system_prompt` | streamed tokens or structured JSON | Wraps Anthropic SDK; handles 401/429; never called directly from routes |
| `main.py` | WebSocket connections, HTTP requests | pushed `graph_update` events | WebSocket manager handles fan-out; startup hooks watcher + parser |
