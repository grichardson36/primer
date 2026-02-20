---
uid: NODE-A
type: requirement
level: L1
status: fresh
confidence: 0.9
driven_by: []
tags: [test, fixture, circular-dep-test]
---

# NODE-A — Chain start

NODE-A depends on nothing. It is the root of the A→B→C chain used
in SCEN-005 (circular dependency test). A proposed C→A edge would
create a cycle: A→B→C→A.
