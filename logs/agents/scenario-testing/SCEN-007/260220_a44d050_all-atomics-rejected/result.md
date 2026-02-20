# SCEN-007 — All Atomics Rejected
**Date:** 2026-02-20
**Agent:** a44d050 (rate-limited — direct API test run instead)
**Result:** 4 PASS / 0 FAIL (API-level)

## Checks
- Chat → ChangeProposal generated (1 AtomicChange) ✅
- POST /api/v0/decide {decision: "reject"} → HTTP 200 ✅
- Proposal status → `fully_rejected` after all atomics rejected ✅
- 22/22 nodes remain `fresh` (no files written) ✅
- Health stays `1.0` ✅

## Bugs Found and Fixed
- `POST /api/v0/decide` returned 422 (test used wrong field name `atomic_id` vs `atomic_change_id`) — API contract correct
- `proposal_ready` WS event missing → Tray never populated (P1 bug fixed)
- `makeDecision` overwrote proposal state with non-ChangeProposal response (P1 bug fixed)

## Notes
- Agent hit Claude Code rate limit before completing browser test
- Tray DiffReview browser interaction not tested this session
- `proposal_ready` WS event added to backend; frontend handler updated
