"""
Anthropic provider profile — Claude Code-aligned toolset and system prompt.
"""
from __future__ import annotations

import datetime
import subprocess

from attractor.agent.profiles.base import ProviderProfile
from attractor.agent.tools.core import (
    EditFileTool,
    GlobTool,
    GrepTool,
    ReadFileTool,
    ShellTool,
    WriteFileTool,
)
from attractor.agent.tools.subagent_tools import (
    CloseAgentTool,
    SendInputTool,
    SpawnAgentTool,
    WaitTool,
)

ANTHROPIC_SYSTEM_BASE = """You are an expert software engineer assistant. You help developers understand, navigate, and modify codebases through careful analysis and precise edits.

## Tool Usage Guidelines
- **Read before editing**: Always read a file before modifying it to understand its current state
- **Edit over write**: Prefer edit_file for modifications; use write_file only for new files or complete rewrites
- **edit_file format**: old_string must match the file exactly, including all whitespace and indentation. If it's not unique, add more context lines to make it unique
- **Small, focused changes**: Make one logical change at a time; avoid rewriting entire files unnecessarily
- **Verify your work**: After editing, read the file to confirm the change looks correct

## Coding Best Practices
- Follow the existing code style and conventions in the project
- Add error handling for operations that can fail
- Write clear, self-documenting code
- When fixing bugs, understand the root cause before applying a fix
- Run tests after making changes to verify correctness
"""


class AnthropicProfile(ProviderProfile):
    """Claude Code-aligned profile for Anthropic models."""

    id = "anthropic"
    supports_reasoning = True
    supports_streaming = True
    supports_parallel_tool_calls = False
    context_window_size = 200_000

    def __init__(self, model: str = "claude-sonnet-4-6") -> None:
        super().__init__(model)

    def _setup_tools(self) -> None:
        self.tool_registry.register(ReadFileTool())
        self.tool_registry.register(WriteFileTool())
        self.tool_registry.register(EditFileTool())
        self.tool_registry.register(ShellTool(default_timeout_ms=120_000))  # 120s like Claude Code
        self.tool_registry.register(GrepTool())
        self.tool_registry.register(GlobTool())
        self.tool_registry.register(SpawnAgentTool())
        self.tool_registry.register(SendInputTool())
        self.tool_registry.register(WaitTool())
        self.tool_registry.register(CloseAgentTool())

    def build_system_prompt(self, environment=None, project_docs: str = "") -> str:
        env_block = self._build_env_block(environment)
        parts = [ANTHROPIC_SYSTEM_BASE]
        if env_block:
            parts.append(env_block)
        if project_docs:
            parts.append(project_docs)
        return "\n".join(parts).strip()

    def _build_env_block(self, environment) -> str:
        if environment is None:
            return ""

        git_branch = ""
        try:
            git_branch = subprocess.check_output(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=environment.working_directory(),
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        except Exception:
            pass

        return (
            "<environment>\n"
            f"Working directory: {environment.working_directory()}\n"
            f"Is git repository: {'true' if git_branch else 'false'}\n"
            f"Git branch: {git_branch or 'N/A'}\n"
            f"Platform: {environment.platform()}\n"
            f"Today's date: {datetime.date.today().isoformat()}\n"
            f"Model: {self.model}\n"
            "</environment>"
        )

    def provider_options(self) -> dict | None:
        return {
            "anthropic": {
                "beta_headers": [],
            }
        }
