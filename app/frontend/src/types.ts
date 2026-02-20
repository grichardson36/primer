export interface SpecNode {
  id: string
  type: string
  level: string
  status: 'fresh' | 'stale' | 'invalidated' | 'contested' | 'error'
  content: string
  confidence: number
  file_path: string
  file_line: number
  driven_by: string[]
  tags: string[]
  checksum?: string
  graph_id?: string
}

export interface DependencyEdge {
  id: string
  source_node_id: string
  target_node_id: string
  edge_type: string
  confidence: number
  impact_weight: number
  evidence?: string
}

export interface Message {
  id: string
  role: 'user' | 'llm' | 'system'
  content: string
  created_at: string
  referenced_node_ids: string[]
}

export interface AtomicChange {
  id: string
  target_node_id: string
  before_content: string
  after_content: string
  approval_status: 'pending' | 'approved' | 'rejected'
  validation_status: 'pending' | 'pass' | 'fail'
  decided_at?: string
  rationale?: string
}

export interface ChangeProposal {
  id: string
  status: string
  atomic_changes: AtomicChange[]
  proposed_by: string
  created_at: string
}

export interface GraphState {
  nodes: SpecNode[]
  edges: DependencyEdge[]
  health: number
}

export interface WsMessage {
  type: string
  [key: string]: unknown
}

export interface Settings {
  api_key?: string
  model?: string
  watched_paths?: string[]
  custom_node_types?: string[]
  theme?: string
}
