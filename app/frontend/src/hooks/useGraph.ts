import { useState, useCallback } from 'react'
import type { SpecNode, DependencyEdge, GraphState } from '../types'

interface UseGraphReturn {
  nodes: SpecNode[]
  edges: DependencyEdge[]
  health: number
  amberNodeIds: Set<string>
  setAmberNodeIds: (ids: Set<string>) => void
  updateFromServer: (graphState: GraphState) => void
}

export function useGraph(): UseGraphReturn {
  const [nodes, setNodes] = useState<SpecNode[]>([])
  const [edges, setEdges] = useState<DependencyEdge[]>([])
  const [health, setHealth] = useState<number>(100)
  const [amberNodeIds, setAmberNodeIds] = useState<Set<string>>(new Set())

  const updateFromServer = useCallback((graphState: GraphState) => {
    setNodes(graphState.nodes)
    setEdges(graphState.edges)
    // Backend returns health as 0.0–1.0 float; UI expects 0–100 integer
    setHealth(Math.round(graphState.health * 100))
  }, [])

  return {
    nodes,
    edges,
    health,
    amberNodeIds,
    setAmberNodeIds,
    updateFromServer,
  }
}
