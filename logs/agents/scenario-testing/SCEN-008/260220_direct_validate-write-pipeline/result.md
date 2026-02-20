# SCEN-008 — Validate & Write Pipeline
**Date:** 2026-02-20
**Agent:** direct (API + Python unit test)
**Result:** 4 PASS / 0 FAIL

## Setup
- Backend restarted with all P1 fixes active
- Test node: `001_user_journey` (docs/internal/primitives/001_user_journey.md)
- File confirmed to have YAML frontmatter (`---\nprimitive: user_journey\n...`)

## Checks
- `compose_file_content()` unit test: frontmatter block extracted + new body appended correctly ✅
- `POST /api/v0/validate` returns `{"status": "pass", "message": "..."}` (not `result` key) ✅
- Written file retains YAML frontmatter after validate ✅
- Proposal status set to `applied` after successful validate ✅

## Bugs Found and Fixed This Session (P1)
1. `proposal_chunk` WS event — no `content` field; Tray never populated → added `proposal_ready` event in chat.py; App.tsx handler updated
2. `makeDecision` overwrote proposal state with decide response → local atomic state update instead
3. `validate.py` wrote body-only (`ac.after_content`) → frontmatter stripped → added `compose_file_content()` in parser.py; used in validate.py
4. `validate.py` returned `{"result": "pass"}` → App.tsx checked `result.status` → Tray never cleared → changed return to `{"status": "pass"}`

## Notes
- The old backend code (pre-restart) was still in memory during the first validate call
  because `watchfiles` did not detect the `validate.py` change (WatchFiles tracks
  modification time; the file was edited before this session started). A manual restart
  was needed to load the fixed code.
- After restart: `{"status": "pass"}` confirmed, frontmatter preserved end-to-end.
- File restored to clean state after testing (test comment removed).
