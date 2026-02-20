# Seed Template — primer

*The only artifact the human authors. Everything downstream is agent-generated and human-corrected.*
*Correct anything wrong here before Level 1 runs.*

---

```
ANALOGUE SEED:     Obsidian for living specifications

PROBLEM:           Specs exist across disconnected contexts, drift from reality,
                   and have no graph structure to show how a change in one node
                   ripples downstream — so teams either maintain rigid systems
                   (hard to keep current) or nothing at all.

SOLUTION:          User opens the app, loads or creates a spec, sees a live
                   semantic dependency node graph and visualizations, chats with an LLM to propose
                   changes, approves visual diffs that propagate across affected
                   nodes — all in under 5 minutes from any starting state.

PRINCIPLES ORDER:  1. Speed      — low friction from thought to change
                   2. Trust      — human gates on every structural change
                   3. Accessibility — non-technical users can navigate and correct
                   4. Scalability   — handles large spec graphs without degrading
                   5. Security      — local-first, no data leaves without consent

SUCCESS METRIC:    Time from "user proposes a change" to "all downstream
                   impacts visualized and ready for approval" < 10 seconds

BUDGET CEILING:    $20/month (local-first; user supplies own LLM API key;
                   no persistent cloud infra required)

NON-BEHAVIORS:     must not require a cloud account to use core features
                     because the trust model is local-first and user-owned
                   must not auto-apply any spec change without explicit user
                     approval because Trust is the second principle and gates
                     are structural, not optional
                   must not replace the human's judgment — LLM proposes,
                     human decides if missing a precedent or precedent is in conflict with new information
```

---

*Source files that inform this seed:*
- `../spec_driven_development/Generalized Strategy for Software Projects v6.1.md`
- `../spec_driven_development/Generalized Strategy for Software Projects v6.1p3.md`
- `../spec_driven_development/factory.strongdm.ai.md`
