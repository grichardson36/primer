/**
 * Unit tests for the DiffReview component.
 *
 * DiffReview is a pure React component with no external dependencies that
 * require mocking.  We test it with @testing-library/react.
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { AtomicChange, ChangeProposal } from '../../../types'
import { DiffReview } from '../index'

// ---------------------------------------------------------------------------
// Test data builders
// ---------------------------------------------------------------------------

function makeAtomicChange(overrides: Partial<AtomicChange> = {}): AtomicChange {
  return {
    id: 'ac-001',
    target_node_id: 'REQ-001',
    before_content: 'Before content text',
    after_content: 'After content text',
    approval_status: 'pending',
    validation_status: 'pending',
    ...overrides,
  }
}

function makeProposal(changes: AtomicChange[]): ChangeProposal {
  return {
    id: 'prop-001',
    status: 'deciding',
    atomic_changes: changes,
    proposed_by: 'llm',
    created_at: new Date().toISOString(),
  }
}

// ---------------------------------------------------------------------------
// Default callback stubs
// ---------------------------------------------------------------------------

const noop = vi.fn()
const noopAsync = vi.fn().mockResolvedValue(undefined)

function defaultProps(proposal: ChangeProposal) {
  return {
    proposal,
    sessionId: 'sess-001',
    nodes: [{ id: 'REQ-001' }],
    onDecision: noopAsync,
    onValidate: noopAsync,
    onAskMore: noop,
  }
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe('DiffReview', () => {
  // 1. Shows before/after content
  it('renders before and after content for the current atomic change', () => {
    const change = makeAtomicChange({
      before_content: 'Original content',
      after_content: 'Revised content',
    })
    const proposal = makeProposal([change])

    render(<DiffReview {...defaultProps(proposal)} />)

    // Before and after textareas display the content
    const textareas = screen.getAllByRole('textbox')
    const values = textareas.map((ta) => (ta as HTMLTextAreaElement).value)

    expect(values).toContain('Original content')
    expect(values).toContain('Revised content')
  })

  // 2. Decision buttons are present
  it('renders all four decision buttons', () => {
    const proposal = makeProposal([makeAtomicChange()])
    render(<DiffReview {...defaultProps(proposal)} />)

    // The exact labels as defined in the component source
    expect(screen.getByText('Accept as proposed')).toBeTruthy()
    expect(screen.getByText('Try a different approach')).toBeTruthy()
    expect(screen.getByText('Reject')).toBeTruthy()
    expect(screen.getByText('Ask more')).toBeTruthy()
  })

  // 3. ValidateButton disabled when pending atomic exists
  it('disables the Validate button when there are pending atomic changes', () => {
    const change = makeAtomicChange({ approval_status: 'pending' })
    const proposal = makeProposal([change])

    render(<DiffReview {...defaultProps(proposal)} />)

    // The validate button text contains 'Validate'
    const validateBtn = screen.getByRole('button', { name: /validate/i })
    expect((validateBtn as HTMLButtonElement).disabled).toBe(true)
  })

  // 4. ValidateButton enabled when 0 pending + >= 1 approved
  it('enables the Validate button when all changes are decided and >= 1 approved', () => {
    const change = makeAtomicChange({ approval_status: 'approved' })
    const proposal = makeProposal([change])

    render(<DiffReview {...defaultProps(proposal)} />)

    const validateBtn = screen.getByRole('button', { name: /validate/i })
    expect((validateBtn as HTMLButtonElement).disabled).toBe(false)
  })

  // 5. Clicking Reject calls onDecision with 'reject'
  it('calls onDecision with reject when Reject button is clicked', async () => {
    const onDecide = vi.fn().mockResolvedValue(undefined)
    const change = makeAtomicChange({ id: 'ac-999' })
    const proposal = makeProposal([change])

    const props = {
      ...defaultProps(proposal),
      onDecision: onDecide,
    }

    render(<DiffReview {...props} />)

    fireEvent.click(screen.getByText('Reject'))

    await waitFor(() => {
      expect(onDecide).toHaveBeenCalledWith('ac-999', 'reject')
    })
  })
})
