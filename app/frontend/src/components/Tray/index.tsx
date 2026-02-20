import type { SpecNode, ChangeProposal } from '../../types'
import { NodeDetail } from '../NodeDetail'
import { DiffReview } from '../DiffReview'
import styles from './Tray.module.css'

interface TrayProps {
  isOpen: boolean
  selectedNode: SpecNode | null
  activeProposal: ChangeProposal | null
  sessionId: string
  nodes: SpecNode[]
  onClose: () => void
  onDecision: (atomicId: string, decision: string) => Promise<void>
  onValidate: () => Promise<void>
  onAskMore: (message: string, atomicId: string) => void
}

export function Tray({
  isOpen,
  selectedNode,
  activeProposal,
  sessionId,
  nodes,
  onClose,
  onDecision,
  onValidate,
  onAskMore,
}: TrayProps) {
  return (
    <div className={`${styles.tray} ${isOpen ? styles.trayOpen : ''}`}>
      <button className={styles.closeButton} onClick={onClose} aria-label="Close tray">
        ×
      </button>
      <div className={styles.inner}>
        {activeProposal ? (
          <DiffReview
            proposal={activeProposal}
            sessionId={sessionId}
            nodes={nodes}
            onDecision={onDecision}
            onValidate={onValidate}
            onAskMore={onAskMore}
          />
        ) : selectedNode ? (
          <NodeDetail node={selectedNode} />
        ) : null}
      </div>
    </div>
  )
}
