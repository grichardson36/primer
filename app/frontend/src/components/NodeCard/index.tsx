import type { Node, NodeProps } from '@xyflow/react'
import { Handle, Position } from '@xyflow/react'
import type { SpecNode } from '../../types'
import styles from './NodeCard.module.css'

const STATUS_COLORS: Record<string, string> = {
  fresh: '#5A8A5A',
  stale: '#C8A428',
  invalidated: '#C05C3C',
  contested: '#7B5EA7',
  error: '#A02020',
}

export type SpecNodeRfType = Node<
  { node: SpecNode; isAmber: boolean },
  'specNode'
>

export function NodeCard({ data }: NodeProps<SpecNodeRfType>) {
  const { node, isAmber } = data
  const statusColor = STATUS_COLORS[node.status] ?? '#8A7060'

  const cardClass = [
    styles.card,
    styles[node.status],
    isAmber ? styles.amber : '',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <>
      <Handle type="target" position={Position.Top} />
      <div className={cardClass}>
        <div className={styles.header}>
          <div
            className={styles.statusDot}
            style={{ backgroundColor: statusColor }}
          />
          <span className={styles.nodeId}>{node.id}</span>
        </div>
        <span className={styles.nodeType}>{node.type}</span>
      </div>
      <Handle type="source" position={Position.Bottom} />
    </>
  )
}
