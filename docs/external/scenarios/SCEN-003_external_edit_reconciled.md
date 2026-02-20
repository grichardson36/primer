Scenario:   External Edit Detected and Reconciled
Primitive:  001_user_journey, 002_system_flow
Given:      The app is running. The graph is loaded. No ChangeProposal is active.
            The LLM API key is valid and configured.
When:       The user opens one of the watched .md spec files in an external editor,
            changes 2 lines of content, and saves the file.
Then:       Within 2 seconds, the affected node changes color to Stale in the Graph View.
            The health score in the toolbar decreases accordingly.
            A system message appears in the Chat Panel listing the changed file and
            identifying which downstream nodes are now Stale.
            The LLM posts a follow-up message offering to propose updates to the
            affected nodes, ordered by downstream impact.
            No error appears. The app does not crash.
Notes:      PASS if: node color updates within 2s; system message lists correct file;
            downstream nodes correctly identified as Stale; LLM offers review.
            FAIL if: node color does not update; system message missing or incorrect;
            app throws an error; LLM does not offer review.
