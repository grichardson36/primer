"""
Model catalog with known models across all providers.
Provides lookup functions for model metadata.
"""
from __future__ import annotations

from attractor.llm.types import ModelInfo

MODELS: list[ModelInfo] = [
    # Anthropic
    ModelInfo(
        id="claude-opus-4-6",
        provider="anthropic",
        display_name="Claude Opus 4.6",
        context_window=200000,
        max_output=32768,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
        aliases=["opus", "claude-opus"],
    ),
    ModelInfo(
        id="claude-sonnet-4-5",
        provider="anthropic",
        display_name="Claude Sonnet 4.5",
        context_window=200000,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
        aliases=["sonnet"],
    ),
    ModelInfo(
        id="claude-sonnet-4-6",
        provider="anthropic",
        display_name="Claude Sonnet 4.6",
        context_window=200000,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
        aliases=["sonnet-4-6"],
    ),
    ModelInfo(
        id="claude-haiku-4-5-20251001",
        provider="anthropic",
        display_name="Claude Haiku 4.5",
        context_window=200000,
        supports_tools=True,
        supports_vision=True,
        aliases=["haiku"],
    ),
    # OpenAI
    ModelInfo(
        id="gpt-5.2",
        provider="openai",
        display_name="GPT-5.2",
        context_window=1047576,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
    ),
    ModelInfo(
        id="gpt-5.2-codex",
        provider="openai",
        display_name="GPT-5.2 Codex",
        context_window=1047576,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
        aliases=["codex"],
    ),
    ModelInfo(
        id="gpt-5.2-mini",
        provider="openai",
        display_name="GPT-5.2 Mini",
        context_window=1047576,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
    ),
    ModelInfo(
        id="gpt-4o",
        provider="openai",
        display_name="GPT-4o",
        context_window=128000,
        supports_tools=True,
        supports_vision=True,
        aliases=["gpt4o"],
    ),
    ModelInfo(
        id="o3",
        provider="openai",
        display_name="o3",
        context_window=200000,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
    ),
    ModelInfo(
        id="o4-mini",
        provider="openai",
        display_name="o4-mini",
        context_window=200000,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
    ),
    # Gemini
    ModelInfo(
        id="gemini-3-pro-preview",
        provider="gemini",
        display_name="Gemini 3 Pro",
        context_window=1048576,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
    ),
    ModelInfo(
        id="gemini-3-flash-preview",
        provider="gemini",
        display_name="Gemini 3 Flash",
        context_window=1048576,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
    ),
    ModelInfo(
        id="gemini-2.5-pro",
        provider="gemini",
        display_name="Gemini 2.5 Pro",
        context_window=1048576,
        supports_tools=True,
        supports_vision=True,
        supports_reasoning=True,
        aliases=["gemini-pro"],
    ),
    ModelInfo(
        id="gemini-2.5-flash",
        provider="gemini",
        display_name="Gemini 2.5 Flash",
        context_window=1048576,
        supports_tools=True,
        supports_vision=True,
        aliases=["gemini-flash"],
    ),
    ModelInfo(
        id="gemini-2.0-flash",
        provider="gemini",
        display_name="Gemini 2.0 Flash",
        context_window=1048576,
        supports_tools=True,
        supports_vision=True,
    ),
]

# Build alias -> model_id index
_ALIAS_INDEX: dict[str, str] = {}
_ID_INDEX: dict[str, ModelInfo] = {}

for _m in MODELS:
    _ID_INDEX[_m.id] = _m
    for _alias in _m.aliases:
        _ALIAS_INDEX[_alias] = _m.id


def get_model_info(model_id: str) -> ModelInfo | None:
    """Look up a model by ID or alias. Returns None if not found."""
    if model_id in _ID_INDEX:
        return _ID_INDEX[model_id]
    # Try alias
    resolved = _ALIAS_INDEX.get(model_id)
    if resolved:
        return _ID_INDEX.get(resolved)
    return None


def list_models(provider: str | None = None) -> list[ModelInfo]:
    """List all known models, optionally filtered by provider."""
    if provider is None:
        return list(MODELS)
    return [m for m in MODELS if m.provider == provider]


def get_latest_model(provider: str, capability: str | None = None) -> ModelInfo | None:
    """Get the latest (first listed) model for a provider, optionally filtered by capability.

    capability can be: "tools", "vision", "reasoning"
    """
    candidates = list_models(provider=provider)
    if not candidates:
        return None

    if capability:
        attr_map = {
            "tools": "supports_tools",
            "vision": "supports_vision",
            "reasoning": "supports_reasoning",
        }
        attr = attr_map.get(capability)
        if attr:
            candidates = [m for m in candidates if getattr(m, attr, False)]

    return candidates[0] if candidates else None
