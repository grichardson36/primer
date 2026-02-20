Scenario:   LLM API Key Invalid
Primitive:  002_system_flow, 003_sequence_diagram
Given:      The app is running. The graph is loaded.
            An invalid API key is stored in .env (wrong format or revoked).
When:       The user types any message in the Chat Panel and submits.
Then:       The system posts an error message in the Chat Panel within 3 seconds.
            The error message includes the error code (401), a plain-language
            explanation ("API key is invalid or expired"), and a link or button
            to open Settings.
            No ChangeProposal is generated.
            The graph is unchanged.
            The app does not crash.
Notes:      PASS if: error message appears within 3s with code + explanation + settings link;
            no proposal generated; graph unchanged; app stable.
            FAIL if: error is silent; app crashes; graph changes; settings link missing.
