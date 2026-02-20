import { useState, useEffect, useRef, useCallback } from 'react'
import mermaid from 'mermaid'
import type { SpecNode } from '../../types'
import styles from './NodeDetail.module.css'

type Tab = 'markdown' | 'diagram' | 'log'

interface NodeDetailProps {
  node: SpecNode
}

function extractMermaidBlocks(content: string): string[] {
  const regex = /```mermaid\n([\s\S]*?)```/g
  const blocks: string[] = []
  let match: RegExpExecArray | null
  while ((match = regex.exec(content)) !== null) {
    if (match[1]) blocks.push(match[1])
  }
  return blocks
}

let mermaidInitialized = false

function DiagramViewer({ content }: { content: string }) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [error, setError] = useState<string | null>(null)
  const blocks = extractMermaidBlocks(content)

  useEffect(() => {
    if (!mermaidInitialized) {
      mermaid.initialize({ startOnLoad: false, theme: 'neutral' })
      mermaidInitialized = true
    }
  }, [])

  useEffect(() => {
    if (blocks.length === 0 || !containerRef.current) return
    setError(null)

    const el = containerRef.current
    el.innerHTML = ''

    const renderAll = async () => {
      for (let i = 0; i < blocks.length; i++) {
        const block = blocks[i]
        if (!block) continue
        try {
          const id = `mermaid-${Date.now()}-${i}`
          const { svg } = await mermaid.render(id, block)
          const div = document.createElement('div')
          div.innerHTML = svg
          el.appendChild(div)
        } catch (err) {
          setError('Failed to render diagram. Showing raw text.')
          const pre = document.createElement('pre')
          pre.textContent = block
          pre.style.fontSize = '12px'
          pre.style.whiteSpace = 'pre-wrap'
          el.appendChild(pre)
        }
      }
    }

    void renderAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [content])

  if (blocks.length === 0) {
    return (
      <p style={{ fontSize: '13px', color: '#8A7060', fontStyle: 'italic' }}>
        No mermaid diagrams found in this node.
      </p>
    )
  }

  return (
    <div className={styles.diagramContainer}>
      {error && <p className={styles.diagramError}>{error}</p>}
      <div ref={containerRef} />
    </div>
  )
}

function WarningBanner({ status }: { status: string }) {
  const statusMessages: Record<string, string> = {
    stale: 'This node is stale — it may not reflect the current state of its dependencies.',
    invalidated: 'This node has been invalidated and requires review.',
    contested: 'This node is contested — there is a conflict that needs resolution.',
    error: 'This node has an error and could not be processed.',
  }
  const message = statusMessages[status] ?? `Status: ${status}`

  const bannerClass = [
    styles.warningBanner,
    status === 'invalidated' ? styles.warningBannerInvalidated : '',
    status === 'contested' ? styles.warningBannerContested : '',
    status === 'error' ? styles.warningBannerError : '',
  ]
    .filter(Boolean)
    .join(' ')

  return <div className={bannerClass}>{message}</div>
}

export function NodeDetail({ node }: NodeDetailProps) {
  const [activeTab, setActiveTab] = useState<Tab>('markdown')

  const handleCopy = useCallback(async () => {
    try {
      const response = await fetch(`/api/v0/node/${node.id}/content`)
      if (response.ok) {
        const text = await response.text()
        await navigator.clipboard.writeText(text)
      }
    } catch {
      // silently fail
    }
  }, [node.id])

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <div className={styles.titleRow}>
          <span className={styles.nodeId}>{node.id}</span>
          <button className={styles.copyButton} onClick={handleCopy}>
            Copy
          </button>
        </div>
        <div className={styles.tabs}>
          {(['markdown', 'diagram', 'log'] as Tab[]).map((tab) => (
            <button
              key={tab}
              className={`${styles.tab} ${activeTab === tab ? styles.tabActive : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className={styles.content}>
        {activeTab === 'markdown' && (
          <pre className={styles.markdownPre}>{node.content}</pre>
        )}
        {activeTab === 'diagram' && (
          <DiagramViewer content={node.content} />
        )}
        {activeTab === 'log' && (
          <div>
            <p className={styles.logEmpty}>No file diff events recorded yet.</p>
          </div>
        )}
      </div>

      {node.status !== 'fresh' && <WarningBanner status={node.status} />}
    </div>
  )
}
