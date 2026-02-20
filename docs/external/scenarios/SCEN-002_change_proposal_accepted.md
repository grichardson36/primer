Scenario:   Change Proposal Accepted and Validated
Primitive:  002_system_flow, 003_sequence_diagram
Given:      The app is running. The graph is loaded with at least 5 nodes.
            At least one node has 2 downstream dependents.
            The LLM API key is valid and configured.
            No ChangeProposal is currently active.
When:       The user types "Change the auth model from None to Token" in the Chat Panel
            and submits.
Then:       Within 10 seconds, a ChangeProposal appears in the Tray with at least 1
            AtomicChange. The AtomicChange shows a before/after diff.
            Downstream nodes are highlighted amber in the Graph View.
            The downstream preview list in the Tray shows which nodes will be affected.
            The user clicks "Accept as proposed" on all AtomicChanges.
            "Validate approved set" becomes available.
            The user clicks "Validate approved set."
            Within 5 seconds, the LLM returns VALIDATION_PASS.
            The target .md file is updated on disk with the new content.
            The graph re-renders with updated node statuses.
            No external-edit alert appears (internal write correctly flagged).
Notes:      PASS if: proposal appears within 10s; downstream preview correct;
            file written after validation; graph re-renders; no false external alert.
            FAIL if: proposal takes >10s; downstream preview empty when dependents exist;
            file not written after VALIDATION_PASS; external-edit alert fires on own write.
