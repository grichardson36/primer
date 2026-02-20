Scenario:   All Atomics Rejected
Primitive:  002_system_flow, 003_sequence_diagram
Given:      The app is running. The graph is loaded with at least 3 nodes.
            A ChangeProposal with exactly 2 AtomicChanges has been generated and
            is displayed in the Tray.
            The LLM API key is valid.
When:       The user clicks "Reject" on AtomicChange 1, then "Reject" on AtomicChange 2.
Then:       The proposal is marked fully_rejected.
            No files are written to disk.
            The graph returns to its pre-proposal state (no amber highlighting).
            The "Validate approved set" button is not shown or is disabled.
            The Tray closes or returns to the Graph View default state.
            A log entry for the rejected proposal exists in the Session.
            The Chat Panel shows no error. The user can submit a new message immediately.
Notes:      PASS if: no files written; graph resets; validate button absent/disabled;
            user can immediately continue; session log contains rejection.
            FAIL if: any file is written; graph stays in amber state; app crashes;
            user cannot submit new message after rejection.
