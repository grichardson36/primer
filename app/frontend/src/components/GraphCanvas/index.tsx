import { useMemo, useCallback } from 'react'
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
  type NodeMouseHandler,
  type NodeTypes,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import dagre from '@dagrejs/dagre'
import type { SpecNode, DependencyEdge } from '../../types'
import { NodeCard, type SpecNodeRfType } from '../NodeCard'
import styles from './GraphCanvas.module.css'

const NODE_WIDTH = 140
const NODE_HEIGHT = 54

const nodeTypes: NodeTypes = { specNode: NodeCard }

function applyDagreLayout(
  rfNodes: Node[],
  rfEdges: Edge[]
): Node[] {
  const g = new dagre.graphlib.Graph()
  g.setDefaultEdgeLabel(() => ({}))
  g.setGraph({ rankdir: 'TB', nodesep: 40, ranksep: 60 })

  rfNodes.forEach((n) => {
    g.setNode(n.id, { width: NODE_WIDTH, height: NODE_HEIGHT })
  })

  rfEdges.forEach((e) => {
    g.setEdge(e.source, e.target)
  })

  dagre.layout(g)

  return rfNodes.map((n) => {
    const pos = g.node(n.id)
    return {
      ...n,
      position: {
        x: pos.x - NODE_WIDTH / 2,
        y: pos.y - NODE_HEIGHT / 2,
      },
    }
  })
}

function edgeStyle(edgeType: string): Partial<Edge> {
  switch (edgeType) {
    case 'depends_on':
      return { style: { stroke: '#2C1810', strokeWidth: 1.5 } }
    case 'supersedes':
      return {
        style: { stroke: '#8A7060', strokeWidth: 1.5, strokeDasharray: '6,4' },
      }
    case 'conflicts_with':
      return {
        style: { stroke: '#A02020', strokeWidth: 1.5, strokeDasharray: '2,3' },
      }
    default:
      return { style: { stroke: '#8A7060', strokeWidth: 1 } }
  }
}

interface GraphCanvasProps {
  nodes: SpecNode[]
  edges: DependencyEdge[]
  amberNodeIds: Set<string>
  onNodeClick: (nodeId: string) => void
  onPaneClick: () => void
}

export function GraphCanvas({
  nodes,
  edges,
  amberNodeIds,
  onNodeClick,
  onPaneClick,
}: GraphCanvasProps) {
  const rfEdges: Edge[] = useMemo(
    () =>
      edges.map((e) => ({
        id: e.id,
        source: e.source_node_id,
        target: e.target_node_id,
        ...edgeStyle(e.edge_type),
        data: { edgeType: e.edge_type },
      })),
    [edges]
  )

  const rfNodes: SpecNodeRfType[] = useMemo(() => {
    const raw: SpecNodeRfType[] = nodes.map((n) => ({
      id: n.id,
      type: 'specNode' as const,
      position: { x: 0, y: 0 },
      data: { node: n, isAmber: amberNodeIds.has(n.id) },
    }))
    return applyDagreLayout(raw, rfEdges) as SpecNodeRfType[]
  }, [nodes, rfEdges, amberNodeIds])

  const handleNodeClick: NodeMouseHandler<SpecNodeRfType> = useCallback(
    (_event, node) => {
      onNodeClick(node.id)
    },
    [onNodeClick]
  )

  return (
    <div className={styles.wrapper}>
      {rfNodes.length === 0 && (
        <div className={styles.emptyState}>
          <h3>No spec nodes loaded</h3>
          <p>Click Load or point primer at a spec directory.</p>
        </div>
      )}
      <ReactFlow
        nodes={rfNodes}
        edges={rfEdges}
        nodeTypes={nodeTypes}
        onNodeClick={handleNodeClick}
        onPaneClick={onPaneClick}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        minZoom={0.2}
        maxZoom={2}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#E8D8C8" gap={20} />
        <Controls />
        <MiniMap nodeStrokeWidth={2} />
      </ReactFlow>
    </div>
  )
}
