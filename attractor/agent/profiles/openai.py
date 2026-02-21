"""
OpenAI provider profile — codex-rs-aligned toolset and system prompt.
Uses apply_patch as the primary file editing tool.
"""
from __future__ import annotations

from attractor.agent.profiles.base import ProviderProfile
from attractor.agent.tools.core import (
    GlobTool,
    GrepTool,
    ReadFileTool,
    ShellTool,
    WriteFileTool,
)
from attractor.agent.tools.openai_tools import ApplyPatchTool
from attractor.agent.tools.subagent_tools import (
    CloseAgentTool,
    SendInputTool,
    SpawnAgentTool,
    WaitTool,
)

OPENAI_SYSTEM_BASE = """You are a skilled software engineer. You have access to tools to read, edit, and execute code.

## Tool Usage
- Use apply_patch for modifying existing files (supports creating, updating, and deleting files)
- Use write_file for creating new files when apply_patch overhead isn't needed
- Use read_file to understand code before making changes
- Use shell to run tests, lint, build, and other development commands

## apply_patch Format
The apply_patch tool uses v4a format:
```
*** Begin Patch
*** Update File: path/to/file.py
@@ context hint
 unchanged context line (space prefix)
-removed line (minus prefix)
+added line (plus prefix)
*** End Patch
```

## Best Practices
- Read files to understand context before editing
- Run tests after making changes to verify correctness
- Make minimal changes to accomplish the task
- Prefer apply_patch for surgical edits to existing files
"""


class OpenAIProfile(ProviderProfile):
    """codex-rs-aligned profile for OpenAI models."""

    id = "openai"
    supports_reasoning = True
    supports_streaming = True
    supports_parallel_tool_calls = True
    context_window_size = 1_047_576

    def __init__(self, model: str = "gpt-5.2-codex") -> None:
        super().__init__(model)

    def _setup_tools(self) -> None:
        self.tool_registry.register(ReadFileTool())
        self.tool_registry.register(ApplyPatchTool())
        self.tool_registry.register(WriteFileTool())
        self.tool_registry.register(ShellTool(default_timeout_ms=10_000))
        self.tool_registry.register(GrepTool())
        self.tool_registry.register(GlobTool())
        self.tool_registry.register(SpawnAgentTool())
        self.tool_registry.register(SendInputTool())
        self.tool_registry.register(WaitTool())
        self.tool_registry.register(CloseAgentTool())

    def build_system_prompt(self, environment=None, project_docs: str = "") -> str:
        parts = [OPENAI_SYSTEM_BASE]
        if project_docs:
            parts.append(project_docs)
        return "\n".join(parts).strip()

    def provider_options(self) -> dict | None:
        return {"openai": {"reasoning": {}}}
