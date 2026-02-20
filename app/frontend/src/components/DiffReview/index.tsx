import { useState, useCallback } from 'react'
import type { ChangeProposal, AtomicChange } from '../../types'
import styles from './DiffReview.module.css'

interface DiffReviewProps {
  proposal: ChangeProposal
  sessionId: string
  nodes: Array<{ id: string }>
  onDecision: (atomicId: string, decision: string) => Promise<void>
  onValidate: () => Promise<void>
  onAskMore: (message: string, atomicId: string) => void
}

function countStatuses(changes: AtomicChange[]) {
  return changes.reduce(
    (acc, c) => {
      acc[c.approval_status] = (acc[c.approval_status] ?? 0) + 1
      return acc
    },
    {} as Record<string, number>
  )
}

export function DiffReview({
  proposal,
  onDecision,
  onValidate,
  onAskMore,
}: DiffReviewProps) {
  const [currentIndex, setCurrentIndex] = useState(0)
  const [customText, setCustomText] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const changes = proposal.atomic_changes
  const total = changes.length
  const currentChange: AtomicChange | undefined = changes[currentIndex]

  const counts = countStatuses(changes)
  const pendingCount = counts['pending'] ?? 0
  const approvedCount = counts['approved'] ?? 0
  const rejectedCount = counts['rejected'] ?? 0

  const canValidate = pendingCount === 0 && approvedCount >= 1

  const handleDecision = useCallback(
    async (decision: string) => {
      if (!currentChange || isLoading) return
      setIsLoading(true)
      try {
        await onDecision(currentChange.id, decision)
        if (currentIndex < total - 1) {
          setCurrentIndex((i) => i + 1)
        }
      } finally {
        setIsLoading(false)
      }
    },
    [currentChange, isLoading, onDecision, currentIndex, total]
  )

  const handleAskMore = useCallback(() => {
    if (!currentChange) return
    onAskMore(customText, currentChange.id)
    setCustomText('')
  }, [currentChange, customText, onAskMore])

  const handleCustomSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault()
      if (!customText.trim() || !currentChange) return
      handleAskMore()
    },
    [customText, currentChange, handleAskMore]
  )

  if (total === 0) {
    return (
      <div className={styles.container}>
        <p className={styles.emptyProposal}>No atomic changes in this proposal.</p>
      </div>
    )
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <span className={styles.title}>Review Changes</span>
        <span className={styles.counter}>
          {currentIndex + 1} of {total}
        </span>
      </div>

      <div className={styles.statusRow}>
        <div className={styles.statusItem}>
          <div className={`${styles.dot} ${styles.dotPending}`} />
          <span>{pendingCount} pending</span>
        </div>
        <div className={styles.statusItem}>
          <div className={`${styles.dot} ${styles.dotApproved}`} />
          <span>{approvedCount} approved</span>
        </div>
        <div className={styles.statusItem}>
          <div className={`${styles.dot} ${styles.dotRejected}`} />
          <span>{rejectedCount} rejected</span>
        </div>
      </div>

      {currentChange && (
        <>
          <div className={styles.targetNode}>
            Node: <strong>{currentChange.target_node_id}</strong>
            {' — '}
            <span
              style={{
                color:
                  currentChange.approval_status === 'approved'
                    ? '#5A8A5A'
                    : currentChange.approval_status === 'rejected'
                      ? '#A02020'
                      : '#C8A428',
                fontWeight: 600,
              }}
            >
              {currentChange.approval_status}
            </span>
          </div>

          <div className={styles.diffCard}>
            <div className={styles.diffPanel}>
              <div className={`${styles.diffLabel} ${styles.diffLabelBefore}`}>
                Before
              </div>
              <textarea
                className={`${styles.diffTextarea} ${styles.diffBefore}`}
                readOnly
                value={currentChange.before_content}
              />
            </div>
            <div className={styles.diffPanel}>
              <div className={`${styles.diffLabel} ${styles.diffLabelAfter}`}>
                After
              </div>
              <textarea
                className={`${styles.diffTextarea} ${styles.diffAfter}`}
                readOnly
                value={currentChange.after_content}
              />
            </div>
          </div>

          <div className={styles.buttons}>
            <button
              className={`${styles.btn} ${styles.btnAccept}`}
              onClick={() => void handleDecision('accept')}
              disabled={isLoading}
            >
              Accept as proposed
            </button>
            <button
              className={`${styles.btn} ${styles.btnVariant}`}
              onClick={() => void handleDecision('try_variant')}
              disabled={isLoading}
            >
              Try a different approach
            </button>
            <button
              className={`${styles.btn} ${styles.btnReject}`}
              onClick={() => void handleDecision('reject')}
              disabled={isLoading}
            >
              Reject
            </button>
            <button
              className={`${styles.btn} ${styles.btnAsk}`}
              onClick={() => void handleDecision('ask_more')}
              disabled={isLoading}
            >
              Ask more
            </button>
          </div>

          <form className={styles.customInput} onSubmit={handleCustomSubmit}>
            <textarea
              className={styles.customTextarea}
              placeholder="Custom instruction..."
              value={customText}
              onChange={(e) => setCustomText(e.target.value)}
            />
            <button
              type="submit"
              className={styles.customSendBtn}
              disabled={!customText.trim()}
            >
              Send
            </button>
          </form>
        </>
      )}

      <div className={styles.validateRow}>
        <button
          className={styles.validateBtn}
          disabled={!canValidate}
          onClick={() => void onValidate()}
        >
          Validate &amp; Write ({approvedCount} approved)
        </button>
      </div>

      {total > 1 && (
        <div style={{ display: 'flex', gap: 6, flexShrink: 0 }}>
          {changes.map((c, i) => (
            <button
              key={c.id}
              onClick={() => setCurrentIndex(i)}
              style={{
                flex: 1,
                padding: '4px',
                fontSize: '10px',
                borderRadius: '4px',
                border: `1px solid ${i === currentIndex ? '#C8A428' : '#E8D8C8'}`,
                background:
                  c.approval_status === 'approved'
                    ? '#EDF7ED'
                    : c.approval_status === 'rejected'
                      ? '#FDEAEA'
                      : i === currentIndex
                        ? '#FFF3CD'
                        : '#FAF7F2',
                cursor: 'pointer',
                color: '#2C1810',
              }}
            >
              {i + 1}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
