Scenario:   First Run — No Previous Session
Primitive:  002_system_flow
Given:      No SQLite DB file (primer.db) exists at the project root.
            A directory exists with at least 2 valid .md spec files.
            The LLM API key is configured in .env.
When:       The user opens the app for the first time (localhost:5173).
Then:       The system creates a new primer.db file.
            The graph renders all nodes from the spec files without error.
            No "changed since last session" system message appears in Chat.
            The system performs a proactive stale scan and posts the LLM's assessment
            in the Chat Panel (or posts nothing if all nodes are Fresh).
            The app does not crash. No "first run" error or warning appears.
Notes:      PASS if: DB created; graph renders; no session-diff message; proactive scan runs;
            app stable.
            FAIL if: DB not created; app crashes; false session-diff message appears;
            proactive scan not triggered.
