"""
Anthropic Messages API adapter.
Uses the anthropic Python SDK to call /v1/messages.
Handles: system extraction, tool definitions, thinking blocks, cache_control,
         extended thinking, beta headers, and retry with exponential backoff.
"""
from __future__ import annotations

import asyncio
import json
import random
import time
import uuid
from typing import Any, AsyncIterator

import anthropic as _anthropic

from attractor.llm.adapters.base import ProviderAdapter
from attractor.llm.types import (
    AuthenticationError,
    ContentKind,
    ContentPart,
    ContextLengthError,
    FinishReason,
    LLMError,
    Message,
    ModelInfo,
    ProviderError,
    RateLimitError,
    Request,
    Response,
    Role,
    SDKError,
    StreamEvent,
    StreamEventType,
    ThinkingData,
    ToolCall,
    ToolCallData,
    ToolDefinition,
    ToolResult,
    Usage,
    Warning,
)


# Anthropic finish reason mapping
_FINISH_REASON_MAP = {
    "end_turn": "stop",
    "stop_sequence": "stop",
    "max_tokens": "length",
    "tool_use": "tool_calls",
}


class AnthropicAdapter(ProviderAdapter):
    """Adapter for Anthropic Messages API (/v1/messages)."""

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        default_headers: dict[str, str] | None = None,
        timeout: float = 600.0,
        max_retries: int = 3,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._default_headers = default_headers or {}
        self._timeout = timeout
        self._max_retries = max_retries

        kwargs: dict[str, Any] = {
            "api_key": api_key,
            "timeout": timeout,
            "max_retries": 0,  # We handle retries ourselves
        }
        if base_url:
            kwargs["base_url"] = base_url
        if default_headers:
            kwargs["default_headers"] = default_headers

        self._client = _anthropic.AsyncAnthropic(**kwargs)

    @property
    def name(self) -> str:
        return "anthropic"

    def _extract_system_messages(self, messages: list[Message]) -> tuple[list[dict], list[Message]]:
        """Extract system messages and return (system_blocks, remaining_messages)."""
        system_parts: list[dict] = []
        remaining: list[Message] = []

        for msg in messages:
            if msg.role in (Role.SYSTEM, Role.DEVELOPER):
                for part in msg.content:
                    if part.kind == ContentKind.TEXT and part.text:
                        system_parts.append({"type": "text", "text": part.text})
            else:
                remaining.append(msg)

        return system_parts, remaining

    def _convert_tool_definitions(self, tools: list[ToolDefinition]) -> list[dict]:
        """Convert ToolDefinition list to Anthropic tool format."""
        result = []
        for tool in tools:
            result.append({
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.parameters,
            })
        return result

    def _convert_messages(self, messages: list[Message]) -> list[dict]:
        """Convert unified messages to Anthropic API format."""
        anthropic_messages: list[dict] = []

        for msg in messages:
            if msg.role == Role.USER:
                content = self._convert_user_content(msg)
                anthropic_messages.append({"role": "user", "content": content})
            elif msg.role == Role.ASSISTANT:
                content = self._convert_assistant_content(msg)
                anthropic_messages.append({"role": "assistant", "content": content})
            elif msg.role == Role.TOOL:
                # Tool results go as user messages with tool_result blocks
                content = self._convert_tool_result_content(msg)
                # Merge with previous user message if possible
                if anthropic_messages and anthropic_messages[-1]["role"] == "user":
                    prev = anthropic_messages[-1]["content"]
                    if isinstance(prev, list):
                        prev.extend(content)
                    else:
                        anthropic_messages[-1]["content"] = [
                            {"type": "text", "text": prev}
                        ] + content
                else:
                    anthropic_messages.append({"role": "user", "content": content})

        # Inject cache_control on system prompt (handled separately) and last user message
        if anthropic_messages and anthropic_messages[-1]["role"] == "user":
            last_content = anthropic_messages[-1]["content"]
            if isinstance(last_content, list) and last_content:
                last_content[-1]["cache_control"] = {"type": "ephemeral"}

        return anthropic_messages

    def _convert_user_content(self, msg: Message) -> list[dict]:
        """Convert user message content parts."""
        blocks: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TEXT and part.text is not None:
                blocks.append({"type": "text", "text": part.text})
            elif part.kind == ContentKind.IMAGE and part.image is not None:
                img = part.image
                if img.url:
                    blocks.append({
                        "type": "image",
                        "source": {"type": "url", "url": img.url},
                    })
                elif img.data:
                    import base64
                    media_type = img.media_type or "image/png"
                    blocks.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": base64.b64encode(img.data).decode(),
                        },
                    })
            elif part.kind == ContentKind.TOOL_RESULT and part.tool_result is not None:
                tr = part.tool_result
                content_val: str | list
                if isinstance(tr.content, dict):
                    content_val = json.dumps(tr.content)
                else:
                    content_val = str(tr.content)
                blocks.append({
                    "type": "tool_result",
                    "tool_use_id": tr.tool_call_id,
                    "content": content_val,
                    "is_error": tr.is_error,
                })
        return blocks

    def _convert_assistant_content(self, msg: Message) -> list[dict]:
        """Convert assistant message content parts."""
        blocks: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TEXT and part.text is not None:
                if part.text:  # Skip empty text blocks
                    blocks.append({"type": "text", "text": part.text})
            elif part.kind == ContentKind.THINKING and part.thinking is not None:
                th = part.thinking
                block: dict[str, Any] = {"type": "thinking", "thinking": th.text}
                if th.signature:
                    block["signature"] = th.signature
                blocks.append(block)
            elif part.kind == ContentKind.REDACTED_THINKING and part.thinking is not None:
                th = part.thinking
                blocks.append({
                    "type": "redacted_thinking",
                    "data": th.signature or "",
                })
            elif part.kind == ContentKind.TOOL_CALL and part.tool_call is not None:
                tc = part.tool_call
                args = tc.arguments if isinstance(tc.arguments, dict) else {}
                blocks.append({
                    "type": "tool_use",
                    "id": tc.id,
                    "name": tc.name,
                    "input": args,
                })
        return blocks

    def _convert_tool_result_content(self, msg: Message) -> list[dict]:
        """Convert tool result messages to Anthropic tool_result blocks."""
        blocks: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TOOL_RESULT and part.tool_result is not None:
                tr = part.tool_result
                content_val: str
                if isinstance(tr.content, dict):
                    content_val = json.dumps(tr.content)
                else:
                    content_val = str(tr.content)
                blocks.append({
                    "type": "tool_result",
                    "tool_use_id": tr.tool_call_id,
                    "content": content_val,
                    "is_error": tr.is_error,
                })
        return blocks

    def _build_request_kwargs(self, request: Request) -> dict[str, Any]:
        """Build kwargs dict for the Anthropic API call."""
        system_parts, remaining = self._extract_system_messages(request.messages)

        # Handle convenience system field
        if request.system:
            system_parts.insert(0, {"type": "text", "text": request.system})

        # Add cache_control to the last system block for agentic workloads
        if system_parts:
            system_parts[-1]["cache_control"] = {"type": "ephemeral"}

        anthropic_messages = self._convert_messages(remaining)

        kwargs: dict[str, Any] = {
            "model": request.model,
            "messages": anthropic_messages,
            "max_tokens": request.max_tokens or 8096,
        }

        if system_parts:
            kwargs["system"] = system_parts

        if request.tools:
            kwargs["tools"] = self._convert_tool_definitions(request.tools)
            if request.tool_choice:
                tc = request.tool_choice
                if tc == "auto":
                    kwargs["tool_choice"] = {"type": "auto"}
                elif tc == "none":
                    kwargs["tool_choice"] = {"type": "none"}
                elif tc == "required":
                    kwargs["tool_choice"] = {"type": "any"}
                elif isinstance(tc, dict) and "name" in tc:
                    kwargs["tool_choice"] = {"type": "tool", "name": tc["name"]}

        if request.temperature is not None:
            kwargs["temperature"] = request.temperature

        if request.stop_sequences:
            kwargs["stop_sequences"] = request.stop_sequences

        # Provider-specific options
        provider_opts = {}
        if request.provider_options:
            provider_opts = request.provider_options.get("anthropic", {})

        # Extended thinking
        thinking_opts = provider_opts.get("thinking")
        if thinking_opts:
            kwargs["thinking"] = thinking_opts

        # Beta headers
        beta_headers: list[str] = provider_opts.get("beta_headers", [])
        if beta_headers:
            kwargs["betas"] = beta_headers

        # Metadata
        if request.metadata:
            kwargs["metadata"] = {"user_id": request.metadata.get("user_id", "")}

        return kwargs

    def _parse_response(self, raw: Any, provider: str = "anthropic") -> Response:
        """Parse Anthropic API response into unified Response."""
        content_parts: list[ContentPart] = []
        tool_calls_data: list[ToolCallData] = []

        for block in raw.content:
            if block.type == "text":
                content_parts.append(ContentPart.text_part(block.text))
            elif block.type == "thinking":
                signature = getattr(block, "signature", None)
                thinking = ThinkingData(text=block.thinking, signature=signature)
                content_parts.append(ContentPart.thinking_part(thinking))
            elif block.type == "redacted_thinking":
                thinking = ThinkingData(text="", signature=getattr(block, "data", ""), redacted=True)
                content_parts.append(ContentPart(kind=ContentKind.REDACTED_THINKING, thinking=thinking))
            elif block.type == "tool_use":
                tc_data = ToolCallData(
                    id=block.id,
                    name=block.name,
                    arguments=block.input if isinstance(block.input, dict) else {},
                )
                content_parts.append(ContentPart.tool_call_part(tc_data))
                tool_calls_data.append(tc_data)

        message = Message(role=Role.ASSISTANT, content=content_parts)

        raw_finish = raw.stop_reason or "end_turn"
        finish_reason_str = _FINISH_REASON_MAP.get(raw_finish, "other")
        if tool_calls_data and finish_reason_str == "stop":
            finish_reason_str = "tool_calls"

        usage_data = raw.usage
        usage = Usage(
            input_tokens=getattr(usage_data, "input_tokens", 0),
            output_tokens=getattr(usage_data, "output_tokens", 0),
            cache_read_tokens=getattr(usage_data, "cache_read_input_tokens", None),
            cache_write_tokens=getattr(usage_data, "cache_creation_input_tokens", None),
        )

        return Response(
            id=raw.id,
            model=raw.model,
            provider=provider,
            message=message,
            finish_reason=FinishReason(reason=finish_reason_str, raw=raw_finish),
            usage=usage,
            raw={"stop_reason": raw_finish},
        )

    async def _call_with_retry(self, kwargs: dict[str, Any]) -> Any:
        """Call Anthropic API with exponential backoff retry."""
        base_delay = 1.0
        max_delay = 60.0
        last_error: Exception | None = None

        for attempt in range(self._max_retries + 1):
            try:
                return await self._client.messages.create(**kwargs)
            except _anthropic.AuthenticationError as e:
                raise AuthenticationError(str(e)) from e
            except _anthropic.BadRequestError as e:
                msg = str(e)
                if "context" in msg.lower() or "too long" in msg.lower() or "tokens" in msg.lower():
                    raise ContextLengthError(msg) from e
                raise ProviderError(msg, status_code=400) from e
            except _anthropic.RateLimitError as e:
                last_error = e
                if attempt < self._max_retries:
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    delay *= (0.5 + random.random())
                    await asyncio.sleep(delay)
                    continue
                raise RateLimitError(str(e)) from e
            except _anthropic.APIStatusError as e:
                if e.status_code in (500, 502, 503, 529):
                    last_error = e
                    if attempt < self._max_retries:
                        delay = min(base_delay * (2 ** attempt), max_delay)
                        delay *= (0.5 + random.random())
                        await asyncio.sleep(delay)
                        continue
                raise ProviderError(str(e), status_code=getattr(e, "status_code", None)) from e
            except Exception as e:
                raise ProviderError(str(e)) from e

        if last_error is not None:
            raise ProviderError(str(last_error), retryable=True)
        raise ProviderError("Unknown error")

    async def complete(self, request: Request) -> Response:
        """Send a blocking request to Anthropic Messages API."""
        kwargs = self._build_request_kwargs(request)
        kwargs["stream"] = False
        raw = await self._call_with_retry(kwargs)
        return self._parse_response(raw)

    async def stream(self, request: Request) -> AsyncIterator[StreamEvent]:
        """Stream a request from Anthropic Messages API."""
        kwargs = self._build_request_kwargs(request)

        # Yield STREAM_START
        yield StreamEvent(type=StreamEventType.STREAM_START)

        text_buffer = ""
        reasoning_buffer = ""
        partial_tool_calls: dict[str, dict] = {}
        final_usage: Usage | None = None
        final_finish: FinishReason | None = None
        response_id = ""
        response_model = request.model

        try:
            async with self._client.messages.stream(**kwargs) as stream_ctx:
                async for event in stream_ctx:
                    raw_type = getattr(event, "type", "")

                    if raw_type == "message_start":
                        msg = getattr(event, "message", None)
                        if msg:
                            response_id = getattr(msg, "id", "")
                            response_model = getattr(msg, "model", request.model)
                            u = getattr(msg, "usage", None)
                            if u:
                                final_usage = Usage(
                                    input_tokens=getattr(u, "input_tokens", 0),
                                    output_tokens=getattr(u, "output_tokens", 0),
                                    cache_read_tokens=getattr(u, "cache_read_input_tokens", None),
                                    cache_write_tokens=getattr(u, "cache_creation_input_tokens", None),
                                )

                    elif raw_type == "content_block_start":
                        block = getattr(event, "content_block", None)
                        if block and getattr(block, "type", "") == "tool_use":
                            partial_tool_calls[str(event.index)] = {
                                "id": block.id,
                                "name": block.name,
                                "arguments_str": "",
                            }
                            yield StreamEvent(
                                type=StreamEventType.TOOL_CALL_START,
                                tool_call=ToolCall(id=block.id, name=block.name, arguments={}),
                            )

                    elif raw_type == "content_block_delta":
                        delta = getattr(event, "delta", None)
                        if delta:
                            delta_type = getattr(delta, "type", "")
                            if delta_type == "text_delta":
                                text = getattr(delta, "text", "")
                                text_buffer += text
                                yield StreamEvent(type=StreamEventType.TEXT_DELTA, delta=text)
                            elif delta_type == "thinking_delta":
                                th_text = getattr(delta, "thinking", "")
                                reasoning_buffer += th_text
                                yield StreamEvent(type=StreamEventType.REASONING_DELTA, reasoning_delta=th_text)
                            elif delta_type == "input_json_delta":
                                idx = str(event.index)
                                if idx in partial_tool_calls:
                                    partial_tool_calls[idx]["arguments_str"] += getattr(delta, "partial_json", "")
                                    yield StreamEvent(
                                        type=StreamEventType.TOOL_CALL_DELTA,
                                        delta=getattr(delta, "partial_json", ""),
                                    )

                    elif raw_type == "content_block_stop":
                        idx = str(event.index)
                        if idx in partial_tool_calls:
                            tc = partial_tool_calls[idx]
                            try:
                                args = json.loads(tc["arguments_str"]) if tc["arguments_str"] else {}
                            except json.JSONDecodeError:
                                args = {}
                            yield StreamEvent(
                                type=StreamEventType.TOOL_CALL_END,
                                tool_call=ToolCall(id=tc["id"], name=tc["name"], arguments=args),
                            )

                    elif raw_type == "message_delta":
                        delta = getattr(event, "delta", None)
                        if delta:
                            raw_finish = getattr(delta, "stop_reason", "end_turn") or "end_turn"
                            finish_str = _FINISH_REASON_MAP.get(raw_finish, "other")
                            if partial_tool_calls and finish_str == "stop":
                                finish_str = "tool_calls"
                            final_finish = FinishReason(reason=finish_str, raw=raw_finish)
                        usage = getattr(event, "usage", None)
                        if usage and final_usage:
                            final_usage.output_tokens = getattr(usage, "output_tokens", 0)

                    elif raw_type == "message_stop":
                        pass

        except Exception as e:
            yield StreamEvent(
                type=StreamEventType.ERROR,
                error=SDKError(message=str(e)),
            )
            return

        # Build final response
        content_parts: list[ContentPart] = []
        if text_buffer:
            content_parts.append(ContentPart.text_part(text_buffer))
        if reasoning_buffer:
            thinking = ThinkingData(text=reasoning_buffer)
            content_parts.append(ContentPart.thinking_part(thinking))
        for tc in partial_tool_calls.values():
            try:
                args = json.loads(tc["arguments_str"]) if tc["arguments_str"] else {}
            except json.JSONDecodeError:
                args = {}
            tc_data = ToolCallData(id=tc["id"], name=tc["name"], arguments=args)
            content_parts.append(ContentPart.tool_call_part(tc_data))

        msg = Message(role=Role.ASSISTANT, content=content_parts)
        final_resp = Response(
            id=response_id,
            model=response_model,
            provider="anthropic",
            message=msg,
            finish_reason=final_finish or FinishReason(reason="stop"),
            usage=final_usage or Usage(),
        )

        yield StreamEvent(
            type=StreamEventType.FINISH,
            finish_reason=final_finish,
            usage=final_usage,
            response=final_resp,
        )

    async def close(self) -> None:
        await self._client.close()
