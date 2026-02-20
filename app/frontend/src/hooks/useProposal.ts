import { useState, useCallback } from 'react'
import type { ChangeProposal } from '../types'

interface UseProposalReturn {
  proposal: ChangeProposal | null
  setProposal: (p: ChangeProposal | null) => void
  clearProposal: () => void
  makeDecision: (atomicId: string, decision: string, sessionId: string) => Promise<void>
}

export function useProposal(): UseProposalReturn {
  const [proposal, setProposalState] = useState<ChangeProposal | null>(null)

  const setProposal = useCallback((p: ChangeProposal | null) => {
    setProposalState(p)
  }, [])

  const clearProposal = useCallback(() => {
    setProposalState(null)
  }, [])

  const makeDecision = useCallback(
    async (atomicId: string, decision: string, sessionId: string) => {
      const response = await fetch('/api/v0/decide', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          atomic_change_id: atomicId,
          decision,
          session_id: sessionId,
        }),
      })
      if (!response.ok) {
        throw new Error(`Decision failed: ${response.status}`)
      }
      const result = (await response.json()) as { status: string; proposal_status: string }
      const approvalStatus =
        decision === 'accept' ? 'approved' : decision === 'reject' ? 'rejected' : 'pending'
      setProposalState((prev) => {
        if (!prev) return prev
        return {
          ...prev,
          status: result.proposal_status ?? prev.status,
          atomic_changes: prev.atomic_changes.map((ac) =>
            ac.id === atomicId ? { ...ac, approval_status: approvalStatus } : ac
          ),
        }
      })
    },
    []
  )

  return { proposal, setProposal, clearProposal, makeDecision }
}
