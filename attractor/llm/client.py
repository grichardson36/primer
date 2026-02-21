"""
Unified LLM Client.
Routes requests to the appropriate provider adapter.
Supports middleware, module-level convenience functions, and auto-tool loop.
"""
from __future__ import annotations

import asyncio
import os
from typing import Any, AsyncIterator, Callable

from attractor.llm.types import (
    ContentKind,
    ContentPart,
    FinishReason,
    GenerateResult,
    LLMError,
    Message,
    Request,
    Response,
    Role,
    StepResult,
    StreamEvent,
    StreamEventType,
    ToolCall,
    ToolDefinition,
    ToolResult,
    ToolResultData,
    Usage,
)
from attractor.llm.adapters.base import ProviderAdapter

# Middleware type: a callable that receives (request, next_fn) and returns Response
MiddlewareFn = Callable[[Request, Callable], Any]


class Client:
    """Unified LLM client that routes to provider adapters.

    Usage:
        client = Client.from_env()
        response = await client.complete(Request(model="claude-opus-4-6", messages=[...]))
    """

    def __init__(
        self,
        providers: dict[str, ProviderAdapter] | None = None,
        default_provider: str | None = None,
        middleware: list[MiddlewareFn] | None = None,
    ) -> None:
        self._providers: dict[str, ProviderAdapter] = providers or {}
        self._default_provider = default_provider
        self._middleware: list[MiddlewareFn] = middleware or []

    @classmethod
    def from_env(cls) -> "Client":
        """Build client from environment variables.

        Reads: ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY (or GOOGLE_API_KEY).
        Only registers providers whose keys are present.
        First found becomes default_provider.
        """
        from attractor.llm.adapters.anthropic import AnthropicAdapter
        from attractor.llm.adapters.openai import OpenAIAdapter
        from attractor.llm.adapters.gemini import GeminiAdapter

        providers: dict[str, ProviderAdapter] = {}
        default: str | None = None

        if key := os.getenv("ANTHROPIC_API_KEY"):
            providers["anthropic"] = AnthropicAdapter(api_key=key)
            default = default or "anthropic"
        if key := os.getenv("OPENAI_API_KEY"):
            providers["openai"] = OpenAIAdapter(api_key=key)
            default = default or "openai"
        if key := (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
            providers["gemini"] = GeminiAdapter(api_key=key)
            default = default or "gemini"

        return cls(providers=providers, default_provider=default)

    def register(self, provider: ProviderAdapter) -> None:
        """Register a provider adapter."""
        self._providers[provider.name] = provider
        if self._default_provider is None:
            self._default_provider = provider.name

    def _resolve_adapter(self, request: Request) -> ProviderAdapter:
        """Determine which adapter to use for a request."""
        # Explicit provider on request takes priority
        provider_name = request.provider or self._default_provider

        if not provider_name:
            raise LLMError(
                "No provider specified and no default provider configured. "
                "Set provider on the Request or configure a default provider."
            )

        if provider_name not in self._providers:
            available = list(self._providers.keys())
            raise LLMError(
                f"Provider '{provider_name}' is not registered. "
                f"Available providers: {available}"
            )

        return self._providers[provider_name]

    async def _apply_middleware(
        self, adapter: ProviderAdapter, request: Request
    ) -> Response:
        """Apply middleware chain and call the adapter."""
        if not self._middleware:
            return await adapter.complete(request)

        # Build the chain: middleware wraps the core call
        async def core(req: Request) -> Response:
            return await adapter.complete(req)

        # Apply middleware in reverse order (last registered wraps outermost)
        chain = core
        for mw in reversed(self._middleware):
            prev_chain = chain

            async def make_next(mw=mw, prev=prev_chain):
                async def next_fn(req: Request) -> Response:
                    return await mw(req, prev)
                return next_fn

            chain = await make_next()

        return await chain(request)

    async def complete(self, request: Request) -> Response:
        """Route to the appropriate provider adapter and return a complete response."""
        adapter = self._resolve_adapter(request)
        return await self._apply_middleware(adapter, request)

    async def stream(self, request: Request) -> AsyncIterator[StreamEvent]:
        """Route to the appropriate provider adapter for streaming."""
        adapter = self._resolve_adapter(request)
        request_with_stream = Request(
            model=request.model,
            messages=request.messages,
            provider=request.provider,
            tools=request.tools,
            tool_choice=request.tool_choice,
            response_format=request.response_format,
            temperature=request.temperature,
            top_p=request.top_p,
            max_tokens=request.max_tokens,
            stop_sequences=request.stop_sequences,
            reasoning_effort=request.reasoning_effort,
            metadata=request.metadata,
            provider_options=request.provider_options,
            stream=True,
            system=request.system,
        )
        async for event in adapter.stream(request_with_stream):
            yield event

    async def close(self) -> None:
        """Release all provider connections."""
        for adapter in self._providers.values():
            await adapter.close()


# ---- Module-level default client support ----

_default_client: Client | None = None


def set_default_client(client: Client) -> None:
    """Set the module-level default client."""
    global _default_client
    _default_client = client


def _get_default_client() -> Client:
    """Get or lazily create the module-level default client from env."""
    global _default_client
    if _default_client is None:
        _default_client = Client.from_env()
    return _default_client


async def generate(
    model: str,
    messages: list[Message] | None = None,
    prompt: str | None = None,
    system: str | None = None,
    tools: list[ToolDefinition] | None = None,
    tool_executor: Callable | None = None,
    max_tool_rounds: int = 10,
    provider: str | None = None,
    client: Client | None = None,
    **kwargs: Any,
) -> GenerateResult:
    """High-level generate function with automatic tool loop.

    Args:
        model: Model identifier (e.g. "claude-opus-4-6", "gpt-5.2")
        messages: List of messages. If None and prompt is given, wraps prompt in user message.
        prompt: Convenience shortcut for a single user text message.
        system: System prompt text (prepended as system message).
        tools: Tool definitions to expose to the model.
        tool_executor: Callable that executes a ToolCall and returns a string result.
                       Signature: (tool_call: ToolCall) -> str
        max_tool_rounds: Maximum number of tool execution rounds before stopping.
        provider: Override the provider (e.g. "anthropic", "openai", "gemini").
        client: Override the default client.
        **kwargs: Additional fields passed to Request (temperature, max_tokens, etc.)

    Returns:
        GenerateResult with final text, tool calls, usage, and all steps.
    """
    llm_client = client or _get_default_client()

    # Build initial messages
    msg_list: list[Message] = []
    if system:
        msg_list.append(Message.system(system))
    if messages:
        msg_list.extend(messages)
    elif prompt:
        msg_list.append(Message.user(prompt))

    steps: list[StepResult] = []
    total_usage = Usage()
    current_messages = list(msg_list)
    tool_round = 0
    final_response: Response | None = None

    while True:
        request = Request(
            model=model,
            messages=current_messages,
            provider=provider,
            tools=tools,
            tool_choice="auto" if tools else None,
            **{k: v for k, v in kwargs.items() if v is not None},
        )

        response = await llm_client.complete(request)
        final_response = response
        total_usage = total_usage + response.usage

        step = StepResult(
            text=response.text,
            reasoning=response.reasoning,
            tool_calls=response.tool_calls,
            tool_results=[],
            finish_reason=response.finish_reason,
            usage=response.usage,
            response=response,
        )

        # No tool calls: we're done
        if not response.tool_calls or tool_executor is None:
            steps.append(step)
            break

        # Check tool round limit
        if tool_round >= max_tool_rounds:
            steps.append(step)
            break

        # Execute tool calls
        tool_results: list[ToolResult] = []
        for tc in response.tool_calls:
            try:
                result_str = tool_executor(tc)
            except Exception as e:
                result_str = f"Error executing tool {tc.name}: {e}"
            tool_results.append(ToolResult(
                tool_call_id=tc.id,
                content=result_str,
                is_error=False,
            ))

        step.tool_results.extend(tool_results)
        steps.append(step)

        # Append assistant response and tool results to message history
        # Build assistant message with tool calls
        assistant_parts: list[ContentPart] = []
        if response.text:
            assistant_parts.append(ContentPart.text_part(response.text))
        for tc in response.tool_calls:
            from attractor.llm.types import ToolCallData
            assistant_parts.append(ContentPart.tool_call_part(
                ToolCallData(id=tc.id, name=tc.name, arguments=tc.arguments)
            ))
        current_messages.append(Message(role=Role.ASSISTANT, content=assistant_parts))

        # Add tool results
        for tr in tool_results:
            current_messages.append(Message.tool_result(
                tool_call_id=tr.tool_call_id,
                content=tr.content,
                is_error=tr.is_error,
            ))

        tool_round += 1

    # Aggregate results
    last_step = steps[-1] if steps else None
    all_tool_calls = [tc for step in steps for tc in step.tool_calls]
    all_tool_results = [tr for step in steps for tr in step.tool_results]

    return GenerateResult(
        text=last_step.text if last_step else "",
        reasoning=last_step.reasoning if last_step else None,
        tool_calls=all_tool_calls,
        tool_results=all_tool_results,
        finish_reason=last_step.finish_reason if last_step else FinishReason(reason="stop"),
        usage=last_step.usage if last_step else Usage(),
        total_usage=total_usage,
        steps=steps,
        response=final_response or Response(
            id="",
            model=model,
            provider=provider or "",
            message=Message(role=Role.ASSISTANT, content=[]),
            finish_reason=FinishReason(reason="stop"),
            usage=Usage(),
        ),
    )


async def stream_generate(
    model: str,
    messages: list[Message] | None = None,
    prompt: str | None = None,
    provider: str | None = None,
    client: Client | None = None,
    **kwargs: Any,
) -> AsyncIterator[StreamEvent]:
    """High-level streaming function.

    Yields StreamEvent objects. The final FINISH event contains the complete Response.
    """
    llm_client = client or _get_default_client()

    msg_list: list[Message] = []
    if messages:
        msg_list.extend(messages)
    elif prompt:
        msg_list.append(Message.user(prompt))

    request = Request(
        model=model,
        messages=msg_list,
        provider=provider,
        stream=True,
        **{k: v for k, v in kwargs.items() if v is not None},
    )

    async for event in llm_client.stream(request):
        yield event
