Scenario:   First Spec Load
Primitive:  001_user_journey, 002_system_flow
Given:      A directory exists containing at least 3 .md spec files with valid frontmatter.
            The SQLite DB exists with checksums matching the current file state (not first run).
            The app is not running. The LLM API key is configured in .env.
When:       The user opens the app in a browser (localhost:5173).
Then:       Within 3 seconds, the Graph View renders with all nodes colored by status.
            The health score is displayed in the toolbar.
            The Chat Panel shows either a proactive stale-node message from the LLM
            (if stale nodes exist) or no message (if all nodes are Fresh).
            No error nodes appear in the graph.
Notes:      PASS if: graph renders within 3s; nodes colored correctly; no parse errors shown.
            FAIL if: graph takes >3s; any node is missing; error nodes appear for valid files;
            Chat Panel is empty when stale nodes exist.
