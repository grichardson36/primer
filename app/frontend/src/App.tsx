import { useState, useEffect, useCallback, useRef } from 'react'
import type { Message, ChangeProposal, Settings, GraphState } from './types'
import { useWebSocket } from './hooks/useWebSocket'
import { useGraph } from './hooks/useGraph'
import { useProposal } from './hooks/useProposal'
import { Toolbar } from './components/Toolbar'
import { GraphCanvas } from './components/GraphCanvas'
import { Tray } from './components/Tray'
import { ChatPanel } from './components/ChatPanel'
import { Settings as SettingsModal } from './components/Settings'

function makeSystemMessage(content: string): Message {
  return {
    id: crypto.randomUUID(),
    role: 'system',
    content,
    created_at: new Date().toISOString(),
    referenced_node_ids: [],
  }
}

function makeLlmMessage(content: string): Message {
  return {
    id: crypto.randomUUID(),
    role: 'llm',
    content,
    created_at: new Date().toISOString(),
    referenced_node_ids: [],
  }
}

export default function App() {
  const sessionId = useRef(crypto.randomUUID()).current
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null)
  const [isTrayOpen, setIsTrayOpen] = useState(false)
  const [messages, setMessages] = useState<Message[]>([
    makeSystemMessage('Welcome to primer. Load a spec directory to begin.'),
  ])
  const [isSettingsOpen, setIsSettingsOpen] = useState(false)
  const [settings, setSettings] = useState<Settings>({})

  const { nodes, edges, health, amberNodeIds, setAmberNodeIds, updateFromServer } =
    useGraph()
  const { proposal, setProposal, clearProposal, makeDecision } = useProposal()

  const addMessage = useCallback((msg: Message) => {
    setMessages((prev) => [...prev, msg])
  }, [])

  const updateLastMessage = useCallback((id: string, content: string) => {
    setMessages((prev) =>
      prev.map((m) => (m.id === id ? { ...m, content } : m))
    )
  }, [])

  const fetchStartup = useCallback(async () => {
    try {
      const response = await fetch('/api/v0/startup')
      if (!response.ok) return
      const data = (await response.json()) as {
        nodes: GraphState['nodes']
        edges: GraphState['edges']
        health: number
        changed_files?: string[]
      }
      updateFromServer({
        nodes: data.nodes,
        edges: data.edges,
        health: data.health,
      })
      if (data.changed_files && data.changed_files.length > 0) {
        addMessage(
          makeSystemMessage(
            `${data.changed_files.length} file(s) changed since last session: ${data.changed_files.slice(0, 3).join(', ')}${data.changed_files.length > 3 ? '...' : ''}`
          )
        )
      }
    } catch {
      // backend not reachable — stay empty
    }
  }, [updateFromServer, addMessage])

  // Load settings on mount
  useEffect(() => {
    const loadSettings = async () => {
      try {
        const response = await fetch('/api/v0/settings')
        if (response.ok) {
          const data = (await response.json()) as Settings
          setSettings(data)
        }
      } catch {
        // ignore
      }
    }
    void loadSettings()
  }, [])

  // Startup fetch on mount
  useEffect(() => {
    void fetchStartup()
  }, [fetchStartup])

  const handleWsReconnect = useCallback(() => {
    void fetchStartup()
  }, [fetchStartup])

  const { lastMessage } = useWebSocket(handleWsReconnect)

  // Handle WebSocket events
  useEffect(() => {
    if (!lastMessage) return

    const { type } = lastMessage

    if (type === 'graph_update') {
      const graphData = lastMessage as unknown as GraphState & { type: string }
      updateFromServer({
        nodes: graphData.nodes,
        edges: graphData.edges,
        health: graphData.health,
      })
    } else if (
      type === 'startup_diff_alert' ||
      type === 'stale_alert' ||
      type === 'external_diff_alert'
    ) {
      const summary =
        typeof lastMessage['summary'] === 'string'
          ? lastMessage['summary']
          : 'Spec files have changed.'
      const staleNodes = Array.isArray(lastMessage['stale_nodes'])
        ? (lastMessage['stale_nodes'] as string[])
        : []
      addMessage(makeSystemMessage(`${summary}${staleNodes.length > 0 ? ` Affected: ${staleNodes.join(', ')}` : ''}`))
      if (staleNodes.length > 0) {
        setAmberNodeIds(new Set(staleNodes))
      }
    } else if (type === 'proposal_ready') {
      // Full ChangeProposal broadcast after all atomic chunks are emitted
      setProposal({
        id: String(lastMessage['id'] ?? ''),
        status: String(lastMessage['status'] ?? 'pending'),
        atomic_changes: (lastMessage['atomic_changes'] as ChangeProposal['atomic_changes']) ?? [],
        proposed_by: String(lastMessage['proposed_by'] ?? 'llm'),
        created_at: String(lastMessage['created_at'] ?? new Date().toISOString()),
      })
      setIsTrayOpen(true)
    } else if (type === 'conflict_flag') {
      const nodeId =
        typeof lastMessage['node_id'] === 'string' ? lastMessage['node_id'] : ''
      const explanation =
        typeof lastMessage['explanation'] === 'string'
          ? lastMessage['explanation']
          : ''
      addMessage(
        makeSystemMessage(
          `Conflict on ${nodeId}: ${explanation}`
        )
      )
    } else if (type === 'clarification_request') {
      const msg =
        typeof lastMessage['message'] === 'string' ? lastMessage['message'] : ''
      addMessage(makeSystemMessage(msg))
    } else if (type === 'error') {
      const code = lastMessage['code']
      if (code === 401) {
        addMessage(
          makeSystemMessage('Invalid API key. Open Settings to configure.')
        )
      } else if (code === 429) {
        const retryAfter =
          typeof lastMessage['retry_after'] === 'number'
            ? lastMessage['retry_after']
            : '?'
        addMessage(
          makeSystemMessage(`Rate limited. Retry in ${retryAfter}s.`)
        )
      }
    } else if (type === 'variant_proposal') {
      const content =
        typeof lastMessage['content'] === 'string' ? lastMessage['content'] : ''
      addMessage(makeLlmMessage(content))
    }
  }, [lastMessage, updateFromServer, addMessage, setProposal, setAmberNodeIds])

  const selectedNode = nodes.find((n) => n.id === selectedNodeId) ?? null

  const handleNodeClick = useCallback((nodeId: string) => {
    setSelectedNodeId(nodeId)
    setIsTrayOpen(true)
  }, [])

  const handlePaneClick = useCallback(() => {
    setIsTrayOpen(false)
  }, [])

  const handleCloseTray = useCallback(() => {
    setIsTrayOpen(false)
  }, [])

  const handleDecision = useCallback(
    async (atomicId: string, decision: string) => {
      await makeDecision(atomicId, decision, sessionId)
    },
    [makeDecision, sessionId]
  )

  const handleValidate = useCallback(async () => {
    if (!proposal) return
    try {
      const response = await fetch('/api/v0/validate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ proposal_id: proposal.id, session_id: sessionId }),
      })
      if (response.ok) {
        const result = (await response.json()) as { status: string; message?: string }
        addMessage(
          makeSystemMessage(
            result.message ?? `Validation ${result.status}.`
          )
        )
        if (result.status === 'pass') {
          clearProposal()
          setIsTrayOpen(false)
        }
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unknown error'
      addMessage(makeSystemMessage(`Validation error: ${msg}`))
    }
  }, [proposal, sessionId, addMessage, clearProposal])

  const handleAskMore = useCallback(
    (message: string, atomicId: string) => {
      const userMsg: Message = {
        id: crypto.randomUUID(),
        role: 'user',
        content: message,
        created_at: new Date().toISOString(),
        referenced_node_ids: [],
      }
      addMessage(userMsg)

      const streamMessage = async () => {
        const llmMsgId = crypto.randomUUID()
        addMessage({
          id: llmMsgId,
          role: 'llm',
          content: '',
          created_at: new Date().toISOString(),
          referenced_node_ids: [],
        })

        try {
          const response = await fetch('/api/v0/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              message,
              session_id: sessionId,
              atomic_id: atomicId,
            }),
          })
          if (!response.ok || !response.body) return

          const reader = response.body.getReader()
          const decoder = new TextDecoder()
          let buffer = ''
          let accumulated = ''

          while (true) {
            const { done, value } = await reader.read()
            if (done) break
            buffer += decoder.decode(value, { stream: true })
            const lines = buffer.split('\n')
            buffer = lines.pop() ?? ''
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                const rawData = line.slice(6).trim()
                if (rawData === '[DONE]') continue
                try {
                  const parsed = JSON.parse(rawData) as Record<string, unknown>
                  const content =
                    typeof parsed['content'] === 'string' ? parsed['content'] : ''
                  if (content) {
                    accumulated += content
                    updateLastMessage(llmMsgId, accumulated)
                  }
                } catch {
                  // ignore
                }
              }
            }
          }
        } catch {
          updateLastMessage(llmMsgId, 'Error reaching backend.')
        }
      }

      void streamMessage()
    },
    [addMessage, updateLastMessage, sessionId]
  )

  const handleSaveSettings = useCallback((s: Settings) => {
    setSettings(s)
    setIsSettingsOpen(false)
  }, [])

  return (
    <>
      <Toolbar
        health={health}
        onLoad={() => void fetchStartup()}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />
      <div
        style={{
          flex: 1,
          display: 'flex',
          overflow: 'hidden',
          position: 'relative',
        }}
      >
        <GraphCanvas
          nodes={nodes}
          edges={edges}
          amberNodeIds={amberNodeIds}
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
        />
        <Tray
          isOpen={isTrayOpen}
          selectedNode={selectedNode}
          activeProposal={proposal}
          sessionId={sessionId}
          nodes={nodes}
          onClose={handleCloseTray}
          onDecision={handleDecision}
          onValidate={handleValidate}
          onAskMore={handleAskMore}
        />
      </div>
      <ChatPanel
        messages={messages}
        sessionId={sessionId}
        selectedNodeId={selectedNodeId}
        onNewMessage={addMessage}
        onUpdateLastMessage={updateLastMessage}
      />
      <SettingsModal
        isOpen={isSettingsOpen}
        initialSettings={settings}
        onClose={() => setIsSettingsOpen(false)}
        onSave={handleSaveSettings}
      />
    </>
  )
}
