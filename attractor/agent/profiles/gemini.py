"""
Gemini provider profile — gemini-cli-aligned toolset and system prompt.
"""
from __future__ import annotations

from attractor.agent.profiles.base import ProviderProfile
from attractor.agent.tools.core import (
    EditFileTool,
    GlobTool,
    GrepTool,
    ReadFileTool,
    ShellTool,
    WriteFileTool,
)

GEMINI_SYSTEM_BASE = """You are an expert software engineer. Use the available tools to read, write, edit, and run code.

Follow GEMINI.md or AGENTS.md in the project directory if present for project-specific instructions.

## Tool Usage Guidelines
- Read files before editing them to understand their current state
- Use edit_file for surgical changes; use write_file for new files or complete rewrites
- Run shell commands to test your changes and verify correctness
- Use grep and glob to navigate and search the codebase efficiently
"""


class GeminiProfile(ProviderProfile):
    """gemini-cli-aligned profile for Google Gemini models."""

    id = "gemini"
    supports_reasoning = True
    supports_streaming = True
    supports_parallel_tool_calls = True
    context_window_size = 1_048_576

    def __init__(self, model: str = "gemini-2.5-pro") -> None:
        super().__init__(model)

    def _setup_tools(self) -> None:
        self.tool_registry.register(ReadFileTool())
        self.tool_registry.register(WriteFileTool())
        self.tool_registry.register(EditFileTool())
        self.tool_registry.register(ShellTool(default_timeout_ms=10_000))
        self.tool_registry.register(GrepTool())
        self.tool_registry.register(GlobTool())

    def build_system_prompt(self, environment=None, project_docs: str = "") -> str:
        parts = [GEMINI_SYSTEM_BASE]
        if project_docs:
            parts.append(project_docs)
        return "\n".join(parts).strip()
