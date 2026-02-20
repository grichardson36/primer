# SCEN-003 — External Edit Detected and Reconciled
**Date:** 2026-02-20
**Agent:** acc56a1 (rate-limited — direct API test run instead)
**Result:** 3 PASS / 0 FAIL (API-level)

## Checks
- File watcher detects external edit within ~3s ✅
  - `001_user_journey.md` edited → status: `fresh` → `invalidated`
- Health score drops on external edit ✅
  - `1.0` → `0.773` (17/22 fresh)
- Startup rescan resets all nodes to fresh ✅
  - POST /api/v0/startup → 22/22 fresh, health=1.0

## Notes
- Agent hit Claude Code rate limit before completing browser test
- Watcher correctly marks externally edited node as `invalidated`
- Startup rescan re-reads frontmatter `status: fresh` → resets node
- LLM diff summary not verified (requires WebSocket client to receive broadcast)
- Browser UI (amber node color, chat alert) not browser-tested this session
