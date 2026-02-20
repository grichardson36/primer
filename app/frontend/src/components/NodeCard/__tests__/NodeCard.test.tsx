/**
 * Unit tests for the NodeCard component.
 *
 * React Flow internals (Handle, Position) are mocked so the component can be
 * rendered in a plain jsdom environment without a ReactFlowProvider.
 *
 * CSS Modules use classNameStrategy: 'non-scoped' (configured in vite.config.ts)
 * so class names like styles.stale resolve to the literal string "stale".
 */

import { render, screen } from '@testing-library/react'
import type { SpecNode } from '../../../types'

// ---------------------------------------------------------------------------
// Mock @xyflow/react so Handle renders as a plain div (no ReactFlow context
// required) and Position is a plain string enum.
// ---------------------------------------------------------------------------

vi.mock('@xyflow/react', () => ({
  Handle: ({ type, position }: { type: string; position: string }) => (
    <div data-testid={`handle-${type}`} data-position={position} />
  ),
  Position: { Top: 'top', Bottom: 'bottom' },
}))

// Import AFTER the mock is registered.
import { NodeCard } from '../index'

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeSpecNode(overrides: Partial<SpecNode> = {}): SpecNode {
  return {
    id: 'REQ-001',
    type: 'requirement',
    level: 'L2',
    status: 'fresh',
    content: '# Content',
    confidence: 1.0,
    file_path: '/tmp/REQ-001.md',
    file_line: 1,
    driven_by: [],
    tags: [],
    ...overrides,
  }
}

/**
 * NodeCard is a React Flow custom node — it is called with a `data` prop
 * that contains { node, isAmber }.  We supply the minimal NodeProps shape.
 */
function renderNodeCard(node: SpecNode, isAmber = false) {
  // Cast to satisfy NodeProps generic without reproducing the full type chain.
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const props: any = {
    id: 'n1',
    type: 'specNode',
    data: { node, isAmber },
    selected: false,
    zIndex: 0,
    isConnectable: true,
    xPos: 0,
    yPos: 0,
    dragging: false,
  }
  return render(<NodeCard {...props} />)
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe('NodeCard', () => {
  it('renders the node id in the label', () => {
    renderNodeCard(makeSpecNode({ id: 'REQ-001' }))
    expect(screen.getByText('REQ-001')).toBeInTheDocument()
  })

  it('applies the stale class when node.status is stale', () => {
    renderNodeCard(makeSpecNode({ id: 'REQ-002', status: 'stale' }))

    const nodeIdEl = screen.getByText('REQ-002')
    // Walk up to the card container div
    const cardEl = nodeIdEl.closest('div[class]')
    // With non-scoped CSS modules the class name is the literal key, e.g. "stale"
    expect(cardEl?.className).toMatch(/stale/)
  })

  it('applies the amber class when isAmber is true', () => {
    renderNodeCard(makeSpecNode({ id: 'REQ-003' }), true)

    const nodeIdEl = screen.getByText('REQ-003')
    const cardEl = nodeIdEl.closest('div[class]')
    expect(cardEl?.className).toMatch(/amber/)
  })

  it('does not apply the amber class when isAmber is false', () => {
    renderNodeCard(makeSpecNode({ id: 'REQ-004' }), false)

    const nodeIdEl = screen.getByText('REQ-004')
    const cardEl = nodeIdEl.closest('div[class]')
    // Split by whitespace to match whole class tokens only
    const classes = (cardEl?.className ?? '').split(/\s+/)
    const hasAmber = classes.some((c) => c === 'amber' || c.includes('amber'))
    expect(hasAmber).toBe(false)
  })
})
