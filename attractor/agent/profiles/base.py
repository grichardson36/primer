"""
Base classes for provider profiles and tool registries.
Each profile defines the tools, system prompt, and behavior for a specific LLM provider.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from attractor.llm.types import ToolDefinition


@dataclass
class RegisteredTool:
    """A tool registered in the registry, with its definition and executor."""

    definition: ToolDefinition
    executor: object  # Any object with execute(args: dict, env) -> str


class ToolRegistry:
    """Registry of tools available in a session."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool_obj: object) -> None:
        """Register a tool object that has a .definition attribute and .execute() method."""
        defn = getattr(tool_obj, "definition", None)
        if defn is None:
            raise ValueError(
                f"Tool object {tool_obj!r} must have a .definition attribute"
            )
        self._tools[defn.name] = RegisteredTool(definition=defn, executor=tool_obj)

    def register_raw(self, tool: RegisteredTool) -> None:
        """Register a pre-built RegisteredTool directly."""
        self._tools[tool.definition.name] = tool

    def unregister(self, name: str) -> None:
        """Remove a tool from the registry by name."""
        self._tools.pop(name, None)

    def get(self, name: str) -> RegisteredTool | None:
        """Look up a tool by name. Returns None if not found."""
        return self._tools.get(name)

    def definitions(self) -> list[ToolDefinition]:
        """Return all tool definitions in registration order."""
        return [t.definition for t in self._tools.values()]

    def names(self) -> list[str]:
        """Return all registered tool names."""
        return list(self._tools.keys())

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools


class ProviderProfile:
    """Base class for provider-aligned agent profiles.

    Each profile configures:
    - Tools available to the agent
    - System prompt construction
    - Provider-specific options (reasoning, beta headers, etc.)
    """

    id: str = "base"
    model: str = ""
    supports_reasoning: bool = False
    supports_streaming: bool = True
    supports_parallel_tool_calls: bool = False
    context_window_size: int = 200_000

    def __init__(self, model: str) -> None:
        self.model = model
        self.tool_registry = ToolRegistry()
        self._setup_tools()

    def _setup_tools(self) -> None:
        """Register default tools for this profile. Override in subclasses."""
        pass

    def build_system_prompt(
        self,
        environment=None,
        project_docs: str = "",
    ) -> str:
        """Build the system prompt for this profile.

        Args:
            environment: The ExecutionEnvironment (for env block).
            project_docs: Contents of AGENTS.md / CLAUDE.md / etc.

        Returns:
            Complete system prompt string.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement build_system_prompt()"
        )

    def tools(self) -> list[ToolDefinition]:
        """Return the list of tool definitions for this profile."""
        return self.tool_registry.definitions()

    def provider_options(self) -> dict | None:
        """Return provider-specific options dict for Request.provider_options."""
        return None
