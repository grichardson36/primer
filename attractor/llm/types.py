"""
Unified LLM Client types.
All data types used by the library: Message, Request, Response, etc.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
    DEVELOPER = "developer"


class ContentKind(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    DOCUMENT = "document"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    THINKING = "thinking"
    REDACTED_THINKING = "redacted_thinking"


class FinishReasonCode(str, Enum):
    STOP = "stop"
    LENGTH = "length"
    TOOL_CALLS = "tool_calls"
    CONTENT_FILTER = "content_filter"
    ERROR = "error"
    OTHER = "other"


class StreamEventType(str, Enum):
    STREAM_START = "stream_start"
    TEXT_START = "text_start"
    TEXT_DELTA = "text_delta"
    TEXT_END = "text_end"
    REASONING_START = "reasoning_start"
    REASONING_DELTA = "reasoning_delta"
    REASONING_END = "reasoning_end"
    TOOL_CALL_START = "tool_call_start"
    TOOL_CALL_DELTA = "tool_call_delta"
    TOOL_CALL_END = "tool_call_end"
    FINISH = "finish"
    ERROR = "error"
    PROVIDER_EVENT = "provider_event"


# ---------------------------------------------------------------------------
# Content data structures
# ---------------------------------------------------------------------------


@dataclass
class ImageData:
    url: str | None = None
    data: bytes | None = None
    media_type: str | None = None
    detail: str | None = None  # "auto", "low", "high"


@dataclass
class AudioData:
    url: str | None = None
    data: bytes | None = None
    media_type: str | None = None


@dataclass
class DocumentData:
    url: str | None = None
    data: bytes | None = None
    media_type: str | None = None
    file_name: str | None = None


@dataclass
class ToolCallData:
    id: str
    name: str
    arguments: dict | str  # parsed JSON dict or raw string
    type: str = "function"


@dataclass
class ToolResultData:
    tool_call_id: str
    content: str | dict
    is_error: bool = False
    image_data: bytes | None = None
    image_media_type: str | None = None


@dataclass
class ThinkingData:
    text: str
    signature: str | None = None
    redacted: bool = False


# ---------------------------------------------------------------------------
# ContentPart (tagged union)
# ---------------------------------------------------------------------------


@dataclass
class ContentPart:
    kind: ContentKind | str
    text: str | None = None
    image: ImageData | None = None
    audio: AudioData | None = None
    document: DocumentData | None = None
    tool_call: ToolCallData | None = None
    tool_result: ToolResultData | None = None
    thinking: ThinkingData | None = None

    @classmethod
    def text_part(cls, text: str) -> "ContentPart":
        return cls(kind=ContentKind.TEXT, text=text)

    @classmethod
    def image_part(cls, image: ImageData) -> "ContentPart":
        return cls(kind=ContentKind.IMAGE, image=image)

    @classmethod
    def tool_call_part(cls, tool_call: ToolCallData) -> "ContentPart":
        return cls(kind=ContentKind.TOOL_CALL, tool_call=tool_call)

    @classmethod
    def tool_result_part(cls, tool_result: ToolResultData) -> "ContentPart":
        return cls(kind=ContentKind.TOOL_RESULT, tool_result=tool_result)

    @classmethod
    def thinking_part(cls, thinking: ThinkingData) -> "ContentPart":
        kind = ContentKind.REDACTED_THINKING if thinking.redacted else ContentKind.THINKING
        return cls(kind=kind, thinking=thinking)


# ---------------------------------------------------------------------------
# Message
# ---------------------------------------------------------------------------


@dataclass
class Message:
    role: Role
    content: list[ContentPart]
    name: str | None = None
    tool_call_id: str | None = None

    @property
    def text(self) -> str:
        """Concatenation of all text content parts."""
        return "".join(
            p.text for p in self.content
            if p.kind == ContentKind.TEXT and p.text is not None
        )

    @classmethod
    def system(cls, text: str) -> "Message":
        return cls(role=Role.SYSTEM, content=[ContentPart.text_part(text)])

    @classmethod
    def user(cls, text: str) -> "Message":
        return cls(role=Role.USER, content=[ContentPart.text_part(text)])

    @classmethod
    def assistant(cls, text: str) -> "Message":
        return cls(role=Role.ASSISTANT, content=[ContentPart.text_part(text)])

    @classmethod
    def tool_result(
        cls,
        tool_call_id: str,
        content: str,
        is_error: bool = False,
    ) -> "Message":
        result_data = ToolResultData(
            tool_call_id=tool_call_id,
            content=content,
            is_error=is_error,
        )
        return cls(
            role=Role.TOOL,
            content=[ContentPart.tool_result_part(result_data)],
            tool_call_id=tool_call_id,
        )


# ---------------------------------------------------------------------------
# Tool definitions and calls
# ---------------------------------------------------------------------------


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: dict  # JSON Schema


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict  # parsed JSON

    @classmethod
    def from_data(cls, data: ToolCallData) -> "ToolCall":
        args = data.arguments if isinstance(data.arguments, dict) else {}
        return cls(id=data.id, name=data.name, arguments=args)


@dataclass
class ToolResult:
    tool_call_id: str
    content: str
    is_error: bool = False


# ---------------------------------------------------------------------------
# Usage
# ---------------------------------------------------------------------------


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    raw: dict | None = None

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def __add__(self, other: "Usage") -> "Usage":
        def _add_optional(a: int | None, b: int | None) -> int | None:
            if a is None and b is None:
                return None
            return (a or 0) + (b or 0)

        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            reasoning_tokens=_add_optional(self.reasoning_tokens, other.reasoning_tokens),
            cache_read_tokens=_add_optional(self.cache_read_tokens, other.cache_read_tokens),
            cache_write_tokens=_add_optional(self.cache_write_tokens, other.cache_write_tokens),
        )


# ---------------------------------------------------------------------------
# FinishReason
# ---------------------------------------------------------------------------


@dataclass
class FinishReason:
    reason: str  # unified: stop, length, tool_calls, content_filter, error, other
    raw: str | None = None


# ---------------------------------------------------------------------------
# Warning and RateLimitInfo
# ---------------------------------------------------------------------------


@dataclass
class Warning:
    message: str
    code: str | None = None


@dataclass
class RateLimitInfo:
    requests_remaining: int | None = None
    requests_limit: int | None = None
    tokens_remaining: int | None = None
    tokens_limit: int | None = None
    reset_at: Any | None = None


# ---------------------------------------------------------------------------
# ResponseFormat
# ---------------------------------------------------------------------------


@dataclass
class ResponseFormat:
    type: str  # "text", "json", "json_schema"
    json_schema: dict | None = None
    strict: bool = False


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------


@dataclass
class Response:
    id: str
    model: str
    provider: str
    message: Message
    finish_reason: FinishReason
    usage: Usage
    raw: dict | None = None
    warnings: list[Warning] = field(default_factory=list)
    rate_limit: RateLimitInfo | None = None

    @property
    def text(self) -> str:
        return self.message.text

    @property
    def tool_calls(self) -> list[ToolCall]:
        calls = []
        for part in self.message.content:
            if part.kind == ContentKind.TOOL_CALL and part.tool_call is not None:
                calls.append(ToolCall.from_data(part.tool_call))
        return calls

    @property
    def reasoning(self) -> str | None:
        parts = [
            p.thinking.text
            for p in self.message.content
            if p.kind in (ContentKind.THINKING, ContentKind.REDACTED_THINKING)
            and p.thinking is not None
            and not p.thinking.redacted
        ]
        return "".join(parts) if parts else None


# ---------------------------------------------------------------------------
# StreamEvent
# ---------------------------------------------------------------------------


@dataclass
class SDKError:
    message: str
    code: str | None = None
    status_code: int | None = None
    retryable: bool = False


@dataclass
class StreamEvent:
    type: StreamEventType | str
    delta: str | None = None
    text_id: str | None = None
    reasoning_delta: str | None = None
    tool_call: ToolCall | None = None
    finish_reason: FinishReason | None = None
    usage: Usage | None = None
    response: Response | None = None
    error: SDKError | None = None
    raw: dict | None = None


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------


@dataclass
class Request:
    model: str
    messages: list[Message]
    provider: str | None = None
    tools: list[ToolDefinition] | None = None
    tool_choice: str | dict | None = None  # "auto", "none", "required", or dict
    response_format: ResponseFormat | None = None
    temperature: float | None = None
    top_p: float | None = None
    max_tokens: int | None = None
    stop_sequences: list[str] | None = None
    reasoning_effort: str | None = None  # "low", "medium", "high"
    metadata: dict[str, str] | None = None
    provider_options: dict | None = None
    stream: bool = False
    system: str | None = None  # convenience: prepended as system message internally


# ---------------------------------------------------------------------------
# Model catalog types
# ---------------------------------------------------------------------------


@dataclass
class ModelInfo:
    id: str
    provider: str
    display_name: str
    context_window: int
    max_output: int | None = None
    supports_tools: bool = True
    supports_vision: bool = False
    supports_reasoning: bool = False
    input_cost_per_million: float | None = None
    output_cost_per_million: float | None = None
    aliases: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# High-level API types
# ---------------------------------------------------------------------------


@dataclass
class StepResult:
    text: str
    reasoning: str | None
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]
    finish_reason: FinishReason
    usage: Usage
    response: Response


@dataclass
class GenerateResult:
    text: str
    reasoning: str | None
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]
    finish_reason: FinishReason
    usage: Usage
    total_usage: Usage
    steps: list[StepResult]
    response: Response
    output: Any | None = None


# ---------------------------------------------------------------------------
# SDK Exceptions
# ---------------------------------------------------------------------------


class LLMError(Exception):
    """Base class for all SDK errors."""

    def __init__(self, message: str, retryable: bool = False, status_code: int | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code


class AuthenticationError(LLMError):
    """Invalid or missing API key."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, retryable=False, status_code=401)


class RateLimitError(LLMError):
    """Rate limit exceeded."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, retryable=True, status_code=429)


class ContextLengthError(LLMError):
    """Input too long for the model."""

    def __init__(self, message: str = "Context length exceeded"):
        super().__init__(message, retryable=False, status_code=400)


class ProviderError(LLMError):
    """Generic provider error."""

    def __init__(self, message: str, status_code: int | None = None, retryable: bool = False):
        super().__init__(message, retryable=retryable, status_code=status_code)


class ConfigurationError(LLMError):
    """SDK misconfiguration."""

    def __init__(self, message: str):
        super().__init__(message, retryable=False)
