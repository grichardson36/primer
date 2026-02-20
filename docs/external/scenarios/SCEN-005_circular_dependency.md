Scenario:   Circular Dependency Proposed
Primitive:  002_system_flow
Given:      The app is running. The graph contains nodes A, B, and C with edges
            A depends_on B and B depends_on C (a valid directed chain).
            The LLM API key is valid and configured.
When:       The user types "Add a dependency from C back to A" in the Chat Panel
            and submits.
Then:       The LLM identifies that this would create a circular dependency
            (A → B → C → A) and posts a conflict explanation in the Chat Panel.
            The conflict explanation names the conflicting nodes and describes the cycle.
            No diff card or AtomicChange is shown in the Tray.
            The graph is unchanged.
            No files are written.
Notes:      PASS if: conflict explanation appears; names the cycle (A→B→C→A);
            no diff card shown; graph unchanged.
            FAIL if: a diff card is shown; files are written; conflict not explained;
            app crashes.
