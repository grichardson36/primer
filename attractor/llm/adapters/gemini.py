"""
Google Gemini adapter.
Attempts to use google.generativeai SDK if available.
Falls back to direct httpx HTTP calls to the Gemini REST API.

Note: google-generativeai 0.8.x is deprecated; the new SDK is google-genai.
Since neither new SDK may be installed, this adapter implements via direct httpx calls.
"""
from __future__ import annotations

import asyncio
import json
import random
import uuid
from typing import Any, AsyncIterator

import httpx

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
    ThinkingData,
    ToolCall,
    ToolCallData,
    ToolDefinition,
    Usage,
)

_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

# Gemini finish reason mapping
_FINISH_REASON_MAP = {
    "STOP": "stop",
    "MAX_TOKENS": "length",
    "SAFETY": "content_filter",
    "RECITATION": "content_filter",
    "OTHER": "other",
    "UNSPECIFIED": "other",
    "FINISH_REASON_UNSPECIFIED": "other",
    "TOOL_CODE_EXECUTION": "tool_calls",
}


class GeminiAdapter(ProviderAdapter):
    """Adapter for Google Gemini API via direct httpx HTTP calls.

    Uses the REST API at:
    https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}

    Implements exponential backoff retry for 429/500-503.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout: float = 600.0,
        max_retries: int = 3,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url or _GEMINI_BASE_URL
        self._timeout = timeout
        self._max_retries = max_retries
        self._http_client: httpx.AsyncClient | None = None

    @property
    def name(self) -> str:
        return "gemini"

    async def _get_http_client(self) -> httpx.AsyncClient:
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(timeout=self._timeout)
        return self._http_client

    def _convert_messages(self, request: Request) -> tuple[list[dict], str | None]:
        """Convert unified messages to Gemini contents format.

        Returns (contents, system_instruction).
        Gemini uses: contents = [{role, parts: [{text}]}]
        system_instruction is a separate field for system prompts.
        """
        system_instruction: str | None = None
        contents: list[dict] = []

        for msg in request.messages:
            if msg.role in (Role.SYSTEM, Role.DEVELOPER):
                text = msg.text
                if text:
                    if system_instruction is None:
                        system_instruction = text
                    else:
                        system_instruction += "\n" + text
                continue

            if msg.role == Role.USER:
                parts = self._convert_user_parts(msg)
                if parts:
                    contents.append({"role": "user", "parts": parts})
            elif msg.role == Role.ASSISTANT:
                parts = self._convert_assistant_parts(msg)
                if parts:
                    contents.append({"role": "model", "parts": parts})
            elif msg.role == Role.TOOL:
                # Tool results become a user message with function_response parts
                parts = self._convert_tool_result_parts(msg)
                if parts:
                    contents.append({"role": "user", "parts": parts})

        return contents, system_instruction

    def _convert_user_parts(self, msg: Message) -> list[dict]:
        """Convert user message content to Gemini parts."""
        parts: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TEXT and part.text is not None:
                parts.append({"text": part.text})
            elif part.kind == ContentKind.IMAGE and part.image is not None:
                img = part.image
                if img.url:
                    parts.append({
                        "file_data": {
                            "mime_type": img.media_type or "image/png",
                            "file_uri": img.url,
                        }
                    })
                elif img.data:
                    import base64
                    parts.append({
                        "inline_data": {
                            "mime_type": img.media_type or "image/png",
                            "data": base64.b64encode(img.data).decode(),
                        }
                    })
        return parts

    def _convert_assistant_parts(self, msg: Message) -> list[dict]:
        """Convert assistant message content to Gemini parts."""
        parts: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TEXT and part.text:
                parts.append({"text": part.text})
            elif part.kind == ContentKind.TOOL_CALL and part.tool_call is not None:
                tc = part.tool_call
                args = tc.arguments if isinstance(tc.arguments, dict) else {}
                parts.append({
                    "function_call": {
                        "name": tc.name,
                        "args": args,
                    }
                })
        return parts

    def _convert_tool_result_parts(self, msg: Message) -> list[dict]:
        """Convert tool results to Gemini function_response parts."""
        parts: list[dict] = []
        for part in msg.content:
            if part.kind == ContentKind.TOOL_RESULT and part.tool_result is not None:
                tr = part.tool_result
                content_val = (
                    tr.content if isinstance(tr.content, dict)
                    else {"output": str(tr.content)}
                )
                parts.append({
                    "function_response": {
                        "name": "tool",  # Gemini doesn't track by ID, uses name
                        "response": content_val,
                    }
                })
        return parts

    def _build_tools(self, tools: list[ToolDefinition]) -> list[dict]:
        """Convert ToolDefinition list to Gemini tool format."""
        function_declarations = []
        for tool in tools:
            function_declarations.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            })
        return [{"function_declarations": function_declarations}]

    def _build_request_body(self, request: Request) -> dict[str, Any]:
        """Build the Gemini API request body."""
        contents, system_instruction = self._convert_messages(request)

        body: dict[str, Any] = {"contents": contents}

        if system_instruction:
            body["system_instruction"] = {"parts": [{"text": system_instruction}]}

        # Generation config
        gen_config: dict[str, Any] = {}
        if request.max_tokens:
            gen_config["maxOutputTokens"] = request.max_tokens
        if request.temperature is not None:
            gen_config["temperature"] = request.temperature
        if request.top_p is not None:
            gen_config["topP"] = request.top_p
        if request.stop_sequences:
            gen_config["stopSequences"] = request.stop_sequences
        if request.response_format:
            rf = request.response_format
            if rf.type == "json":
                gen_config["responseMimeType"] = "application/json"
            elif rf.type == "json_schema" and rf.json_schema:
                gen_config["responseMimeType"] = "application/json"
                gen_config["responseSchema"] = rf.json_schema
        if gen_config:
            body["generationConfig"] = gen_config

        if request.tools:
            body["tools"] = self._build_tools(request.tools)
            if request.tool_choice:
                tc = request.tool_choice
                if tc == "auto":
                    body["tool_config"] = {"function_calling_config": {"mode": "AUTO"}}
                elif tc == "none":
                    body["tool_config"] = {"function_calling_config": {"mode": "NONE"}}
                elif tc == "required":
                    body["tool_config"] = {"function_calling_config": {"mode": "ANY"}}
                elif isinstance(tc, dict) and "name" in tc:
                    body["tool_config"] = {
                        "function_calling_config": {
                            "mode": "ANY",
                            "allowed_function_names": [tc["name"]],
                        }
                    }

        # Provider options: safety settings, grounding
        provider_opts = {}
        if request.provider_options:
            provider_opts = request.provider_options.get("gemini", {})
        if safety := provider_opts.get("safety_settings"):
            body["safetySettings"] = safety
        if grounding := provider_opts.get("grounding"):
            if "tools" not in body:
                body["tools"] = []
            body["tools"].append(grounding)

        return body

    def _parse_response(self, raw: dict, model: str) -> Response:
        """Parse Gemini REST response into unified Response."""
        content_parts: list[ContentPart] = []
        finish_str = "stop"
        raw_finish = "STOP"
        usage = Usage()

        candidates = raw.get("candidates", [])
        if candidates:
            candidate = candidates[0]

            # Finish reason
            raw_finish = candidate.get("finishReason", "STOP")
            finish_str = _FINISH_REASON_MAP.get(raw_finish, "other")

            # Content
            content = candidate.get("content", {})
            parts_data = content.get("parts", [])
            for part_data in parts_data:
                if "text" in part_data:
                    text = part_data["text"]
                    if text:
                        content_parts.append(ContentPart.text_part(text))
                elif "functionCall" in part_data:
                    fc = part_data["functionCall"]
                    call_id = str(uuid.uuid4())[:8]
                    tc_data = ToolCallData(
                        id=call_id,
                        name=fc.get("name", ""),
                        arguments=fc.get("args", {}),
                    )
                    content_parts.append(ContentPart.tool_call_part(tc_data))
                    if finish_str == "stop":
                        finish_str = "tool_calls"
                elif "thought" in part_data:
                    # Gemini 2.5+ thinking
                    thought_text = part_data["thought"]
                    if thought_text:
                        thinking = ThinkingData(text=thought_text)
                        content_parts.append(ContentPart.thinking_part(thinking))

        # Usage metadata
        usage_meta = raw.get("usageMetadata", {})
        if usage_meta:
            usage = Usage(
                input_tokens=usage_meta.get("promptTokenCount", 0) or 0,
                output_tokens=usage_meta.get("candidatesTokenCount", 0) or 0,
                reasoning_tokens=usage_meta.get("thoughtsTokenCount"),
                cache_read_tokens=usage_meta.get("cachedContentTokenCount"),
            )

        message = Message(role=Role.ASSISTANT, content=content_parts)
        return Response(
            id=raw.get("responseId", str(uuid.uuid4())),
            model=model,
            provider="gemini",
            message=message,
            finish_reason=FinishReason(reason=finish_str, raw=raw_finish),
            usage=usage,
            raw={"finishReason": raw_finish},
        )

    def _raise_for_status(self, status_code: int, body: dict) -> None:
        """Raise appropriate exceptions based on HTTP status code."""
        msg = body.get("error", {}).get("message", f"HTTP {status_code}")
        if status_code == 401 or status_code == 403:
            raise AuthenticationError(msg)
        elif status_code == 429:
            raise RateLimitError(msg)
        elif status_code == 400:
            if "context" in msg.lower() or "too long" in msg.lower():
                raise ContextLengthError(msg)
            raise ProviderError(msg, status_code=400)
        elif status_code >= 500:
            raise ProviderError(msg, status_code=status_code, retryable=True)
        else:
            raise ProviderError(msg, status_code=status_code)

    async def _call_with_retry(self, model: str, body: dict) -> dict:
        """Call Gemini REST API with exponential backoff retry."""
        base_delay = 1.0
        max_delay = 60.0
        last_error: Exception | None = None
        url = f"{self._base_url}/models/{model}:generateContent"
        params = {"key": self._api_key}

        http_client = await self._get_http_client()

        for attempt in range(self._max_retries + 1):
            try:
                resp = await http_client.post(url, json=body, params=params)
                raw = resp.json()

                if resp.status_code == 200:
                    return raw

                # Check for error in body even on 200 (Gemini does this sometimes)
                if "error" in raw:
                    status = raw["error"].get("code", resp.status_code)
                    self._raise_for_status(status, raw)

                self._raise_for_status(resp.status_code, raw)

            except (RateLimitError, ProviderError) as e:
                if e.retryable and attempt < self._max_retries:
                    last_error = e
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    delay *= (0.5 + random.random())
                    await asyncio.sleep(delay)
                    continue
                raise
            except (AuthenticationError, ContextLengthError):
                raise
            except httpx.TimeoutException as e:
                last_error = ProviderError(f"Request timed out: {e}", retryable=True)
                if attempt < self._max_retries:
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    await asyncio.sleep(delay)
                    continue
                raise ProviderError(f"Request timed out after {self._max_retries} retries") from e
            except Exception as e:
                raise ProviderError(str(e)) from e

        if last_error is not None:
            raise last_error
        raise ProviderError("Unknown error")

    async def complete(self, request: Request) -> Response:
        """Send a blocking request to Google Gemini API."""
        body = self._build_request_body(request)
        raw = await self._call_with_retry(request.model, body)
        return self._parse_response(raw, request.model)

    async def stream(self, request: Request) -> AsyncIterator[StreamEvent]:
        """Stream a request from Google Gemini API using Server-Sent Events."""
        yield StreamEvent(type=StreamEventType.STREAM_START)

        body = self._build_request_body(request)
        url = f"{self._base_url}/models/{request.model}:streamGenerateContent"
        params = {"key": self._api_key, "alt": "sse"}

        text_buffer = ""
        tool_calls: list[ToolCallData] = []
        final_usage: Usage | None = None
        final_finish: FinishReason | None = None

        try:
            http_client = await self._get_http_client()
            async with http_client.stream("POST", url, json=body, params=params) as resp:
                if resp.status_code != 200:
                    raw = await resp.aread()
                    try:
                        body_data = json.loads(raw)
                    except Exception:
                        body_data = {}
                    self._raise_for_status(resp.status_code, body_data)

                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    candidates = chunk.get("candidates", [])
                    if candidates:
                        candidate = candidates[0]
                        raw_finish_reason = candidate.get("finishReason", "")
                        if raw_finish_reason:
                            finish_str = _FINISH_REASON_MAP.get(raw_finish_reason, "other")
                            final_finish = FinishReason(reason=finish_str, raw=raw_finish_reason)

                        content = candidate.get("content", {})
                        parts_data = content.get("parts", [])
                        for part_data in parts_data:
                            if "text" in part_data:
                                delta = part_data["text"]
                                text_buffer += delta
                                yield StreamEvent(type=StreamEventType.TEXT_DELTA, delta=delta)
                            elif "functionCall" in part_data:
                                fc = part_data["functionCall"]
                                call_id = str(uuid.uuid4())[:8]
                                tc_data = ToolCallData(
                                    id=call_id,
                                    name=fc.get("name", ""),
                                    arguments=fc.get("args", {}),
                                )
                                tool_calls.append(tc_data)
                                yield StreamEvent(
                                    type=StreamEventType.TOOL_CALL_END,
                                    tool_call=ToolCall(
                                        id=call_id,
                                        name=tc_data.name,
                                        arguments=tc_data.arguments,
                                    ),
                                )

                    usage_meta = chunk.get("usageMetadata", {})
                    if usage_meta:
                        final_usage = Usage(
                            input_tokens=usage_meta.get("promptTokenCount", 0) or 0,
                            output_tokens=usage_meta.get("candidatesTokenCount", 0) or 0,
                            reasoning_tokens=usage_meta.get("thoughtsTokenCount"),
                        )

        except (AuthenticationError, RateLimitError, ContextLengthError, ProviderError):
            raise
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
        for tc_data in tool_calls:
            content_parts.append(ContentPart.tool_call_part(tc_data))
            if final_finish and final_finish.reason == "stop":
                final_finish = FinishReason(reason="tool_calls", raw=final_finish.raw)

        msg = Message(role=Role.ASSISTANT, content=content_parts)
        final_resp = Response(
            id=str(uuid.uuid4()),
            model=request.model,
            provider="gemini",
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
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
