"""
OpenAI Responses API adapter.
Uses the openai Python SDK's client.responses.create() method (v1/responses endpoint).
Falls back to chat.completions if responses API is unavailable.
"""
from __future__ import annotations

import asyncio
import json
import random
import uuid
from typing import Any, AsyncIterator

import openai as _openai

from attractor.llm.adapters.base import ProviderAdapter
from attractor.llm.types import (
    AuthenticationError,
    ContentKind,
    ContentPart,
    ContextLengthError,
    FinishReason,
    LLMError,
    Message,
    ProviderError,
    RateLimitError,
    Request,
    Response,
    Role,
    SDKError,
    StreamEvent,
    StreamEventType,
    ToolCall,
    ToolCallData,
    ToolDefinition,
    ToolResult,
    Usage,
)


# OpenAI finish reason mapping
_FINISH_REASON_MAP = {
    "stop": "stop",
    "length": "length",
    "tool_calls": "tool_calls",
    "content_filter": "content_filter",
    "function_call": "tool_calls",
    "max_output_tokens": "length",
    "end_turn": "stop",
}


class OpenAIAdapter(ProviderAdapter):
    """Adapter for OpenAI Responses API (/v1/responses).

    Uses client.responses.create() from openai SDK >= 1.60.0.
    Handles reasoning via reasoning.effort parameter.
    Implements exponential backoff retry for 429/500-503.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
        default_headers: dict[str, str] | None = None,
        timeout: float = 600.0,
        max_retries: int = 3,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._timeout = timeout
        self._max_retries = max_retries

        kwargs: dict[str, Any] = {
            "api_key": api_key,
            "timeout": timeout,
            "max_retries": 0,  # We handle retries ourselves
        }
        if base_url:
            kwargs["base_url"] = base_url
        if org_id:
            kwargs["organization"] = org_id
        if project_id:
            kwargs["project"] = project_id
        if default_headers:
            kwargs["default_headers"] = default_headers

        self._client = _openai.AsyncOpenAI(**kwargs)
        # Check if responses API is available
        self._has_responses_api = hasattr(self._client, "responses")

    @property
    def name(self) -> str:
        return "openai"

    def _build_input(self, request: Request) -> list[dict]:
        """Convert unified messages to OpenAI Responses API input format."""
        input_items: list[dict] = []

        for msg in request.messages:
            if msg.role == Role.SYSTEM:
                # System messages become developer role in Responses API
                text = msg.text
                if text:
                    input_items.append({"role": "developer", "content": text})
            elif msg.role == Role.DEVELOPER:
                text = msg.text
                if text:
                    input_items.append({"role": "developer", "content": text})
            elif msg.role == Role.USER:
                content = self._convert_user_content(msg)
                input_items.append({"role": "user", "content": content})
            elif msg.role == Role.ASSISTANT:
                content = self._convert_assistant_content(msg)
                input_items.append({"role": "assistant", "content": content})
            elif msg.role == Role.TOOL:
                # Tool results in Responses API format
                for part in msg.content:
                    if part.kind == ContentKind.TOOL_RESULT and part.tool_result is not None:
                        tr = part.tool_result
                        content_val = (
                            json.dumps(tr.content) if isinstance(tr.content, dict)
                            else str(tr.content)
                        )
                        input_items.append({
                            "type": "function_call_output",
                            "call_id": tr.tool_call_id,
                            "output": content_val,
                        })

        return input_items

    def _convert_user_content(self, msg: Message) -> str | list[dict]:
        """Convert user message parts to Responses API content."""
        parts: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TEXT and part.text is not None:
                parts.append({"type": "input_text", "text": part.text})
            elif part.kind == ContentKind.IMAGE and part.image is not None:
                img = part.image
                if img.url:
                    parts.append({
                        "type": "input_image",
                        "image_url": img.url,
                        "detail": img.detail or "auto",
                    })
                elif img.data:
                    import base64
                    media_type = img.media_type or "image/png"
                    b64 = base64.b64encode(img.data).decode()
                    parts.append({
                        "type": "input_image",
                        "image_url": f"data:{media_type};base64,{b64}",
                        "detail": img.detail or "auto",
                    })

        if len(parts) == 1 and parts[0]["type"] == "input_text":
            return parts[0]["text"]
        return parts if parts else ""

    def _convert_assistant_content(self, msg: Message) -> str | list[dict]:
        """Convert assistant message parts to Responses API format."""
        parts: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TEXT and part.text is not None and part.text:
                parts.append({"type": "output_text", "text": part.text})
            elif part.kind == ContentKind.TOOL_CALL and part.tool_call is not None:
                tc = part.tool_call
                args = tc.arguments if isinstance(tc.arguments, dict) else {}
                parts.append({
                    "type": "function_call",
                    "id": tc.id,
                    "call_id": tc.id,
                    "name": tc.name,
                    "arguments": json.dumps(args),
                })

        if len(parts) == 1 and parts[0].get("type") == "output_text":
            return parts[0]["text"]
        return parts if parts else ""

    def _build_tools(self, tools: list[ToolDefinition]) -> list[dict]:
        """Convert ToolDefinition list to Responses API tool format."""
        result = []
        for tool in tools:
            result.append({
                "type": "function",
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
                "strict": False,
            })
        return result

    def _build_request_kwargs(self, request: Request) -> dict[str, Any]:
        """Build kwargs for the Responses API call."""
        input_items = self._build_input(request)

        kwargs: dict[str, Any] = {
            "model": request.model,
            "input": input_items,
        }

        if request.max_tokens:
            kwargs["max_output_tokens"] = request.max_tokens

        if request.temperature is not None:
            kwargs["temperature"] = request.temperature

        if request.top_p is not None:
            kwargs["top_p"] = request.top_p

        if request.stop_sequences:
            kwargs["stop"] = request.stop_sequences

        if request.tools:
            kwargs["tools"] = self._build_tools(request.tools)
            if request.tool_choice:
                tc = request.tool_choice
                if tc == "auto":
                    kwargs["tool_choice"] = "auto"
                elif tc == "none":
                    kwargs["tool_choice"] = "none"
                elif tc == "required":
                    kwargs["tool_choice"] = "required"
                elif isinstance(tc, dict) and "name" in tc:
                    kwargs["tool_choice"] = {
                        "type": "function",
                        "name": tc["name"],
                    }

        # Reasoning effort
        effort = request.reasoning_effort
        if effort is None and request.provider_options:
            openai_opts = request.provider_options.get("openai", {})
            reasoning_cfg = openai_opts.get("reasoning", {})
            effort = reasoning_cfg.get("effort")
        if effort:
            kwargs["reasoning"] = {"effort": effort}

        # Response format
        if request.response_format:
            rf = request.response_format
            if rf.type == "json":
                kwargs["text"] = {"format": {"type": "json_object"}}
            elif rf.type == "json_schema" and rf.json_schema:
                kwargs["text"] = {
                    "format": {
                        "type": "json_schema",
                        "json_schema": rf.json_schema,
                        "strict": rf.strict,
                    }
                }

        return kwargs

    def _build_chat_request_kwargs(self, request: Request) -> dict[str, Any]:
        """Build kwargs for chat.completions fallback."""
        messages: list[dict] = []

        for msg in request.messages:
            if msg.role == Role.SYSTEM:
                messages.append({"role": "system", "content": msg.text})
            elif msg.role == Role.DEVELOPER:
                messages.append({"role": "developer", "content": msg.text})
            elif msg.role == Role.USER:
                text = msg.text
                messages.append({"role": "user", "content": text})
            elif msg.role == Role.ASSISTANT:
                content_parts: list[dict] = []
                tool_calls_list: list[dict] = []
                text_parts: list[str] = []
                for part in msg.content:
                    if part.kind == ContentKind.TEXT and part.text:
                        text_parts.append(part.text)
                    elif part.kind == ContentKind.TOOL_CALL and part.tool_call is not None:
                        tc = part.tool_call
                        args = tc.arguments if isinstance(tc.arguments, dict) else {}
                        tool_calls_list.append({
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.name,
                                "arguments": json.dumps(args),
                            },
                        })
                m: dict[str, Any] = {"role": "assistant"}
                if text_parts:
                    m["content"] = " ".join(text_parts)
                if tool_calls_list:
                    m["tool_calls"] = tool_calls_list
                messages.append(m)
            elif msg.role == Role.TOOL:
                for part in msg.content:
                    if part.kind == ContentKind.TOOL_RESULT and part.tool_result is not None:
                        tr = part.tool_result
                        content_val = (
                            json.dumps(tr.content) if isinstance(tr.content, dict)
                            else str(tr.content)
                        )
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tr.tool_call_id,
                            "content": content_val,
                        })

        kwargs: dict[str, Any] = {
            "model": request.model,
            "messages": messages,
        }
        if request.max_tokens:
            kwargs["max_tokens"] = request.max_tokens
        if request.temperature is not None:
            kwargs["temperature"] = request.temperature
        if request.tools:
            kwargs["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in request.tools
            ]
            if request.tool_choice:
                tc = request.tool_choice
                if isinstance(tc, str):
                    kwargs["tool_choice"] = tc
                elif isinstance(tc, dict) and "name" in tc:
                    kwargs["tool_choice"] = {
                        "type": "function",
                        "function": {"name": tc["name"]},
                    }
        return kwargs

    def _parse_response(self, raw: Any) -> Response:
        """Parse Responses API response into unified Response."""
        content_parts: list[ContentPart] = []

        # Responses API returns output as a list of output items
        output = getattr(raw, "output", []) or []
        for item in output:
            item_type = getattr(item, "type", "")
            if item_type == "message":
                # Message output item has content list
                item_content = getattr(item, "content", []) or []
                for block in item_content:
                    block_type = getattr(block, "type", "")
                    if block_type == "output_text":
                        text = getattr(block, "text", "")
                        if text:
                            content_parts.append(ContentPart.text_part(text))
                    elif block_type == "refusal":
                        refusal = getattr(block, "refusal", "")
                        if refusal:
                            content_parts.append(ContentPart.text_part(f"[Refusal: {refusal}]"))
            elif item_type == "function_call":
                call_id = getattr(item, "call_id", "") or getattr(item, "id", "")
                name = getattr(item, "name", "")
                arguments_str = getattr(item, "arguments", "{}")
                try:
                    args = json.loads(arguments_str) if arguments_str else {}
                except json.JSONDecodeError:
                    args = {"_raw": arguments_str}
                tc_data = ToolCallData(id=call_id, name=name, arguments=args)
                content_parts.append(ContentPart.tool_call_part(tc_data))
            elif item_type == "reasoning":
                # Reasoning summary (if present)
                summary = getattr(item, "summary", []) or []
                for s in summary:
                    s_type = getattr(s, "type", "")
                    if s_type == "summary_text":
                        text = getattr(s, "text", "")
                        if text:
                            from attractor.llm.types import ThinkingData
                            thinking = ThinkingData(text=text)
                            content_parts.append(ContentPart.thinking_part(thinking))

        message = Message(role=Role.ASSISTANT, content=content_parts)

        # Finish reason
        raw_status = getattr(raw, "status", "completed") or "completed"
        # Map status to finish reason
        if raw_status == "completed":
            has_tool_calls = any(
                p.kind == ContentKind.TOOL_CALL for p in content_parts
            )
            finish_str = "tool_calls" if has_tool_calls else "stop"
        elif raw_status == "incomplete":
            reason_details = getattr(raw, "incomplete_details", None)
            if reason_details:
                r = getattr(reason_details, "reason", "other")
                finish_str = "length" if r == "max_output_tokens" else "other"
            else:
                finish_str = "length"
        else:
            finish_str = "other"

        # Usage
        usage_data = getattr(raw, "usage", None)
        if usage_data:
            input_toks = getattr(usage_data, "input_tokens", 0) or 0
            output_toks = getattr(usage_data, "output_tokens", 0) or 0
            # Reasoning tokens
            output_details = getattr(usage_data, "output_tokens_details", None)
            reasoning_toks = None
            if output_details:
                reasoning_toks = getattr(output_details, "reasoning_tokens", None)
            # Cache tokens
            input_details = getattr(usage_data, "input_tokens_details", None)
            cache_read = None
            if input_details:
                cache_read = getattr(input_details, "cached_tokens", None)
            usage = Usage(
                input_tokens=input_toks,
                output_tokens=output_toks,
                reasoning_tokens=reasoning_toks,
                cache_read_tokens=cache_read,
            )
        else:
            usage = Usage()

        return Response(
            id=getattr(raw, "id", str(uuid.uuid4())),
            model=getattr(raw, "model", "unknown"),
            provider="openai",
            message=message,
            finish_reason=FinishReason(reason=finish_str, raw=raw_status),
            usage=usage,
            raw={"status": raw_status},
        )

    def _parse_chat_response(self, raw: Any) -> Response:
        """Parse chat.completions response into unified Response."""
        content_parts: list[ContentPart] = []
        choice = raw.choices[0] if raw.choices else None

        if choice:
            msg = choice.message
            text = getattr(msg, "content", "") or ""
            if text:
                content_parts.append(ContentPart.text_part(text))

            tool_calls = getattr(msg, "tool_calls", None) or []
            for tc in tool_calls:
                fn = tc.function
                try:
                    args = json.loads(fn.arguments) if fn.arguments else {}
                except json.JSONDecodeError:
                    args = {"_raw": fn.arguments}
                tc_data = ToolCallData(id=tc.id, name=fn.name, arguments=args)
                content_parts.append(ContentPart.tool_call_part(tc_data))

            raw_finish = getattr(choice, "finish_reason", "stop") or "stop"
            finish_str = _FINISH_REASON_MAP.get(raw_finish, "other")
        else:
            raw_finish = "stop"
            finish_str = "stop"

        message = Message(role=Role.ASSISTANT, content=content_parts)

        usage_data = getattr(raw, "usage", None)
        if usage_data:
            usage = Usage(
                input_tokens=getattr(usage_data, "prompt_tokens", 0) or 0,
                output_tokens=getattr(usage_data, "completion_tokens", 0) or 0,
            )
        else:
            usage = Usage()

        return Response(
            id=getattr(raw, "id", str(uuid.uuid4())),
            model=getattr(raw, "model", "unknown"),
            provider="openai",
            message=message,
            finish_reason=FinishReason(reason=finish_str, raw=raw_finish),
            usage=usage,
        )

    async def _call_with_retry(self, kwargs: dict[str, Any], use_responses: bool = True) -> Any:
        """Call OpenAI API with exponential backoff retry."""
        base_delay = 1.0
        max_delay = 60.0
        last_error: Exception | None = None

        for attempt in range(self._max_retries + 1):
            try:
                if use_responses and self._has_responses_api:
                    return await self._client.responses.create(**kwargs)
                else:
                    return await self._client.chat.completions.create(**kwargs)
            except _openai.AuthenticationError as e:
                raise AuthenticationError(str(e)) from e
            except _openai.BadRequestError as e:
                msg = str(e)
                if "context" in msg.lower() or "too long" in msg.lower() or "tokens" in msg.lower():
                    raise ContextLengthError(msg) from e
                raise ProviderError(msg, status_code=400) from e
            except _openai.RateLimitError as e:
                last_error = e
                if attempt < self._max_retries:
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    delay *= (0.5 + random.random())
                    await asyncio.sleep(delay)
                    continue
                raise RateLimitError(str(e)) from e
            except _openai.APIStatusError as e:
                if e.status_code in (500, 502, 503):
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
        """Send a blocking request to OpenAI."""
        if self._has_responses_api:
            kwargs = self._build_request_kwargs(request)
            raw = await self._call_with_retry(kwargs, use_responses=True)
            return self._parse_response(raw)
        else:
            # Fallback to chat.completions
            kwargs = self._build_chat_request_kwargs(request)
            raw = await self._call_with_retry(kwargs, use_responses=False)
            return self._parse_chat_response(raw)

    async def stream(self, request: Request) -> AsyncIterator[StreamEvent]:
        """Stream a request from OpenAI."""
        yield StreamEvent(type=StreamEventType.STREAM_START)

        text_buffer = ""
        tool_call_buffers: dict[str, dict] = {}
        final_usage: Usage | None = None
        final_finish: FinishReason | None = None
        response_id = ""
        response_model = request.model

        try:
            if self._has_responses_api:
                kwargs = self._build_request_kwargs(request)
                kwargs["stream"] = True
                async with self._client.responses.stream(**kwargs) as stream_ctx:
                    async for event in stream_ctx:
                        event_type = getattr(event, "type", "")

                        if event_type == "response.created":
                            resp = getattr(event, "response", None)
                            if resp:
                                response_id = getattr(resp, "id", "")
                                response_model = getattr(resp, "model", request.model)

                        elif event_type == "response.output_text.delta":
                            delta = getattr(event, "delta", "")
                            text_buffer += delta
                            yield StreamEvent(type=StreamEventType.TEXT_DELTA, delta=delta)

                        elif event_type == "response.output_item.added":
                            item = getattr(event, "item", None)
                            if item and getattr(item, "type", "") == "function_call":
                                call_id = getattr(item, "call_id", "") or getattr(item, "id", "")
                                name = getattr(item, "name", "")
                                tool_call_buffers[call_id] = {
                                    "id": call_id,
                                    "name": name,
                                    "arguments_str": "",
                                }
                                yield StreamEvent(
                                    type=StreamEventType.TOOL_CALL_START,
                                    tool_call=ToolCall(id=call_id, name=name, arguments={}),
                                )

                        elif event_type == "response.function_call_arguments.delta":
                            call_id = getattr(event, "call_id", "") or getattr(event, "item_id", "")
                            delta = getattr(event, "delta", "")
                            if call_id in tool_call_buffers:
                                tool_call_buffers[call_id]["arguments_str"] += delta
                            yield StreamEvent(type=StreamEventType.TOOL_CALL_DELTA, delta=delta)

                        elif event_type == "response.function_call_arguments.done":
                            call_id = getattr(event, "call_id", "") or getattr(event, "item_id", "")
                            if call_id in tool_call_buffers:
                                tc = tool_call_buffers[call_id]
                                try:
                                    args = json.loads(tc["arguments_str"]) if tc["arguments_str"] else {}
                                except json.JSONDecodeError:
                                    args = {}
                                yield StreamEvent(
                                    type=StreamEventType.TOOL_CALL_END,
                                    tool_call=ToolCall(id=tc["id"], name=tc["name"], arguments=args),
                                )

                        elif event_type == "response.completed":
                            resp = getattr(event, "response", None)
                            if resp:
                                usage_data = getattr(resp, "usage", None)
                                if usage_data:
                                    final_usage = Usage(
                                        input_tokens=getattr(usage_data, "input_tokens", 0) or 0,
                                        output_tokens=getattr(usage_data, "output_tokens", 0) or 0,
                                    )
                                raw_status = getattr(resp, "status", "completed")
                                has_tools = bool(tool_call_buffers)
                                finish_str = "tool_calls" if has_tools else "stop"
                                final_finish = FinishReason(reason=finish_str, raw=raw_status)
            else:
                # Chat completions streaming fallback
                kwargs = self._build_chat_request_kwargs(request)
                kwargs["stream"] = True
                async for chunk in await self._client.chat.completions.create(**kwargs):
                    choice = chunk.choices[0] if chunk.choices else None
                    if choice:
                        delta = getattr(choice.delta, "content", "") or ""
                        if delta:
                            text_buffer += delta
                            yield StreamEvent(type=StreamEventType.TEXT_DELTA, delta=delta)

                        tool_calls = getattr(choice.delta, "tool_calls", None) or []
                        for tc_delta in tool_calls:
                            idx = str(tc_delta.index)
                            if idx not in tool_call_buffers:
                                fn = tc_delta.function
                                call_id = tc_delta.id or str(uuid.uuid4())
                                name = getattr(fn, "name", "") or ""
                                tool_call_buffers[idx] = {
                                    "id": call_id,
                                    "name": name,
                                    "arguments_str": "",
                                }
                                yield StreamEvent(
                                    type=StreamEventType.TOOL_CALL_START,
                                    tool_call=ToolCall(id=call_id, name=name, arguments={}),
                                )
                            fn = tc_delta.function
                            args_delta = getattr(fn, "arguments", "") or ""
                            tool_call_buffers[idx]["arguments_str"] += args_delta

                        raw_finish = getattr(choice, "finish_reason", None)
                        if raw_finish:
                            finish_str = _FINISH_REASON_MAP.get(raw_finish, "other")
                            final_finish = FinishReason(reason=finish_str, raw=raw_finish)

                # Finalize tool call streams
                for idx, tc in tool_call_buffers.items():
                    try:
                        args = json.loads(tc["arguments_str"]) if tc["arguments_str"] else {}
                    except json.JSONDecodeError:
                        args = {}
                    yield StreamEvent(
                        type=StreamEventType.TOOL_CALL_END,
                        tool_call=ToolCall(id=tc["id"], name=tc["name"], arguments=args),
                    )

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
        for tc in tool_call_buffers.values():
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
            provider="openai",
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
