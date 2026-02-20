# SCEN-005 — Circular Dependency Proposed
**Date:** 2026-02-20
**Agent:** direct (no agent — API test)
**Result:** 5 PASS / 0 FAIL

## Setup
Existing edges: 004_data_model → 006_component_tree (and others).
Prompt: "Add a dependency from 006_component_tree back to 004_data_model."

## Checks
- LLM responds with CONFLICT signal ✅
- CONFLICT names the cycle (004_data_model → 006_component_tree → 004_data_model) ✅
- LLM explains the circular dependency clearly ✅
- No proposal/AtomicChange generated ✅
- Graph unchanged (5 edges before and after) ✅
- Health unchanged ✅

## LLM Response (excerpt)
```
CONFLICT {"node_id": "006_component_tree", "explanation": "Adding the edge
006_component_tree → 004_data_model would create a circular dependency.
The existing graph already has 004_data_model → 006_component_tree...
This is exactly the class of issue covered by SCEN-005_circular_dependency.",
"precedent": "SCEN-005_circular_dependency"}
```

## Notes
- LLM correctly identified the cycle from edge context provided in the message
- The system prompt does not include edge data — edge context must be provided by user
  or the system prompt should be updated to include current edges for better detection
