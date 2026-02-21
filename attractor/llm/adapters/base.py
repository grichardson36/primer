"""
Provider adapter base interface.
All provider adapters must implement ProviderAdapter.
"""
from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import AsyncIterator

from attractor.llm.types import Request, Response, StreamEvent


class ProviderAdapter(ABC):
    """Abstract base class for provider adapters."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier, e.g. 'openai', 'anthropic', 'gemini'."""
        ...

    @abstractmethod
    async def complete(self, request: Request) -> Response:
        """
        Send a request, await until the model finishes, return the full response.
        Does NOT retry automatically — caller handles retries.
        """
        ...

    @abstractmethod
    async def stream(self, request: Request) -> AsyncIterator[StreamEvent]:
        """
        Send a request, return an async iterator of stream events.
        The stream terminates with a FINISH event.
        """
        ...

    async def close(self) -> None:
        """Release resources (HTTP connections, etc.)."""
        pass

    async def initialize(self) -> None:
        """Validate configuration on startup."""
        pass

    def supports_tool_choice(self, mode: str) -> bool:
        """Query whether a particular tool choice mode is supported."""
        return mode in ("auto", "none", "required")
