# SCEN-006 — First Run, No DB
**Date:** 2026-02-20
**Agent:** direct (no agent — manual test with DB rename)
**Result:** 5 PASS / 0 FAIL

## Setup
- Stopped managed runtime (scripts/stop.sh)
- Renamed primer.db → primer.db.bak (deleted for simulation)
- Started fresh via scripts/dev.sh

## Checks
- Backend starts without DB present ✅ (SQLAlchemy create_tables() in lifespan)
- DB recreated automatically (331,776 bytes) ✅
- GET /api/v0/startup → 22 nodes loaded from ./docs ✅
- changed_files=22 (all new — first load correctly flags all as changed) ✅
- All 22 nodes status=fresh ✅
- Health=1.0 ✅
- No crash / exception ✅

## Notes
- Windows locks SQLite files while the backend process is alive — DB can only be
  deleted/renamed after stopping the backend
- primer.db.bak restored after test; runtime brought back online cleanly
- SCEN-006 confirms the "no DB" path works correctly end-to-end
