"""
Coding Agent Session — implements the full agentic loop from coding-agent-loop-spec.md.

The Session drives the conversation between a human user and an LLM, managing:
- Message history (UserTurn, AssistantTurn, ToolResultsTurn, SteeringTurn, SystemTurn)
- Tool execution with truncation
- Steering injection between tool rounds
- Loop detection
- Turn limits
- Follow-up queuing
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import pathlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, AsyncIterator

from attractor.llm.client import Client
from attractor.llm.types import (
    ContentKind,
    ContentPart,
    FinishReason,
    Message,
    Request,
    Response,
    Role,
    ToolCall,
    ToolCallData,
    ToolResult,
    ToolResultData,
    Usage,
)
from attractor.agent.events import EventKind, SessionEvent
from attractor.agent.profiles.base import ProviderProfile
from attractor.agent.environment import ExecutionEnvironment
from attractor.agent.truncation import truncate_tool_output


class SessionState(str, Enum):
    IDLE = "idle"
    PROCESSING = "processing"
    AWAITING_INPUT = "awaiting_input"
    CLOSED = "closed"


@dataclass
class SessionConfig:
    """Configuration for a coding agent session."""

    max_turns: int = 0
    """Maximum total LLM turns (0 = unlimited)."""

    max_tool_rounds_per_input: int = 0
    """Maximum tool execution rounds per user input (0 = unlimited)."""

    default_command_timeout_ms: int = 10_000
    """Default shell command timeout in milliseconds."""

    max_command_timeout_ms: int = 600_000
    """Maximum allowed shell command timeout in milliseconds."""

    reasoning_effort: str | None = None
    """Reasoning effort level: 'low', 'medium', 'high', or None."""

    tool_output_limits: dict[str, int] = field(default_factory=dict)
    """Override character limits per tool name."""

    tool_line_limits: dict[str, int] = field(default_factory=dict)
    """Override line limits per tool name."""

    enable_loop_detection: bool = True
    """Enable automatic loop detection and warning injection."""

    loop_detection_window: int = 10
    """Number of recent tool calls to check for repeating patterns."""

    max_subagent_depth: int = 1
    """Maximum depth of nested subagent spawning."""


# ---------------------------------------------------------------------------
# Turn types stored in session history
# ---------------------------------------------------------------------------


@dataclass
class UserTurn:
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AssistantTurn:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    reasoning: str | None = None
    usage: Usage = field(default_factory=Usage)
    response_id: str | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ToolResultsTurn:
    results: list[ToolResult] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class SteeringTurn:
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class SystemTurn:
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


Turn = UserTurn | AssistantTurn | ToolResultsTurn | SteeringTurn | SystemTurn


class Session:
    """Full agentic loop implementation.

    Usage:
        session = Session(profile, env)
        async for event in session.submit("Fix the login bug"):
            if event.kind == EventKind.ASSISTANT_TEXT_END:
                print(event.data["text"])
            elif event.kind == EventKind.TOOL_CALL_END:
                print(f"Tool {event.data['call_id']} returned")
    """

    def __init__(
        self,
        provider_profile: ProviderProfile,
        execution_env: ExecutionEnvironment,
        llm_client: Client | None = None,
        config: SessionConfig | None = None,
    ) -> None:
        self.id = str(uuid.uuid4())
        self.provider_profile = provider_profile
        self.execution_env = execution_env
        self.llm_client = llm_client or Client.from_env()
        self.config = config or SessionConfig()
        self.history: list[Turn] = []
        self.state = SessionState.IDLE
        self._steering_queue: list[str] = []
        self._followup_queue: list[str] = []
        self._abort = False
        self._events: list[SessionEvent] = []
        self._total_turns = 0

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    async def submit(self, user_input: str) -> AsyncIterator[SessionEvent]:
        """Process user input through the full agentic loop.

        Yields SessionEvent objects as the loop progresses.
        """
        async for event in self._process_input(user_input):
            yield event

    def steer(self, message: str) -> None:
        """Inject a steering message between the next tool round and LLM call."""
        self._steering_queue.append(message)

    def follow_up(self, message: str) -> None:
        """Queue a message to be processed after the current input completes."""
        self._followup_queue.append(message)

    def abort(self) -> None:
        """Signal the agent to stop after the current tool operation completes."""
        self._abort = True

    def reset_abort(self) -> None:
        """Clear the abort flag."""
        self._abort = False

    def close(self) -> None:
        """Mark the session as closed."""
        self.state = SessionState.CLOSED

    def get_history(self) -> list[Turn]:
        """Return a copy of the current conversation history."""
        return list(self.history)

    # -------------------------------------------------------------------------
    # Core agentic loop
    # -------------------------------------------------------------------------

    async def _process_input(self, user_input: str) -> AsyncIterator[SessionEvent]:
        """Internal: drive the agentic loop for a single user input."""
        self.state = SessionState.PROCESSING
        self.history.append(UserTurn(content=user_input))
        yield self._emit(EventKind.USER_INPUT, content=user_input)

        self._drain_steering()
        round_count = 0

        while True:
            # Check per-input tool round limit
            if (
                self.config.max_tool_rounds_per_input > 0
                and round_count >= self.config.max_tool_rounds_per_input
            ):
                yield self._emit(
                    EventKind.TURN_LIMIT,
                    round=round_count,
                    reason="max_tool_rounds_per_input",
                )
                break

            # Check global turn limit
            if self.config.max_turns > 0 and self._total_turns >= self.config.max_turns:
                yield self._emit(
                    EventKind.TURN_LIMIT,
                    total_turns=self._total_turns,
                    reason="max_turns",
                )
                break

            if self._abort:
                break

            # Build request from current history
            request = self._build_request()

            # Call the LLM
            try:
                response = await self.llm_client.complete(request)
            except Exception as e:
                yield self._emit(EventKind.ERROR, error=str(e), error_type=type(e).__name__)
                self.state = SessionState.CLOSED
                return

            self._total_turns += 1

            # Record the assistant's turn
            assistant_turn = AssistantTurn(
                content=response.text,
                tool_calls=response.tool_calls,
                reasoning=response.reasoning,
                usage=response.usage,
                response_id=response.id,
            )
            self.history.append(assistant_turn)

            yield self._emit(
                EventKind.ASSISTANT_TEXT_END,
                text=response.text,
                reasoning=response.reasoning,
                response_id=response.id,
            )

            # Natural completion: no tool calls requested
            if not response.tool_calls:
                break

            # Execute tool calls
            round_count += 1
            tool_results: list[ToolResult] = []

            for tc in response.tool_calls:
                yield self._emit(
                    EventKind.TOOL_CALL_START,
                    tool_name=tc.name,
                    call_id=tc.id,
                    arguments=tc.arguments,
                )

                raw_output, truncated = self._execute_tool(tc)

                yield self._emit(
                    EventKind.TOOL_CALL_END,
                    call_id=tc.id,
                    tool_name=tc.name,
                    output=raw_output,
                    output_truncated=truncated != raw_output,
                )

                tool_results.append(ToolResult(
                    tool_call_id=tc.id,
                    content=truncated,
                    is_error=False,
                ))

            self.history.append(ToolResultsTurn(results=tool_results))
            self._drain_steering()

            # Loop detection
            if self.config.enable_loop_detection and self._detect_loop():
                warning = (
                    f"Loop detected: the last {self.config.loop_detection_window} "
                    "tool calls follow a repeating pattern. Try a different approach "
                    "to make progress."
                )
                self.history.append(SteeringTurn(content=warning))
                yield self._emit(EventKind.LOOP_DETECTION, message=warning)

        # Process any queued follow-ups
        if self._followup_queue:
            next_input = self._followup_queue.pop(0)
            async for event in self._process_input(next_input):
                yield event
            return

        self.state = SessionState.IDLE
        yield self._emit(EventKind.SESSION_END)

    # -------------------------------------------------------------------------
    # Request building
    # -------------------------------------------------------------------------

    def _build_request(self) -> Request:
        """Convert session history into an LLM Request."""
        project_docs = self._discover_project_docs()
        system_prompt = self.provider_profile.build_system_prompt(
            environment=self.execution_env,
            project_docs=project_docs,
        )

        messages: list[Message] = [Message.system(system_prompt)]

        for turn in self.history:
            if isinstance(turn, UserTurn):
                messages.append(Message.user(turn.content))

            elif isinstance(turn, AssistantTurn):
                content_parts: list[ContentPart] = []
                if turn.content:
                    content_parts.append(ContentPart.text_part(turn.content))
                for tc in turn.tool_calls:
                    content_parts.append(ContentPart.tool_call_part(ToolCallData(
                        id=tc.id,
                        name=tc.name,
                        arguments=tc.arguments,
                    )))
                messages.append(Message(role=Role.ASSISTANT, content=content_parts))

            elif isinstance(turn, ToolResultsTurn):
                # Each tool result becomes a separate user message (Anthropic format)
                # The Anthropic adapter merges adjacent tool results into one user message
                for result in turn.results:
                    messages.append(Message.tool_result(
                        tool_call_id=result.tool_call_id,
                        content=result.content,
                        is_error=result.is_error,
                    ))

            elif isinstance(turn, SteeringTurn):
                messages.append(Message.user(turn.content))

            elif isinstance(turn, SystemTurn):
                messages.append(Message.user(f"[system] {turn.content}"))

        return Request(
            model=self.provider_profile.model,
            messages=messages,
            tools=self.provider_profile.tools() or None,
            tool_choice="auto" if self.provider_profile.tools() else None,
            reasoning_effort=self.config.reasoning_effort,
            provider=self.provider_profile.id,
            provider_options=self.provider_profile.provider_options(),
        )

    # -------------------------------------------------------------------------
    # Tool execution
    # -------------------------------------------------------------------------

    def _execute_tool(self, tool_call: ToolCall) -> tuple[str, str]:
        """Execute a tool call. Returns (full_raw_output, truncated_output)."""
        registered = self.provider_profile.tool_registry.get(tool_call.name)
        if registered is None:
            error = (
                f"Unknown tool: {tool_call.name}. "
                f"Available tools: {self.provider_profile.tool_registry.names()}"
            )
            return error, error

        try:
            raw = registered.executor.execute(tool_call.arguments, self.execution_env)
        except Exception as e:
            error = f"Tool execution error ({tool_call.name}): {type(e).__name__}: {e}"
            return error, error

        if not isinstance(raw, str):
            raw = str(raw)

        truncated = truncate_tool_output(raw, tool_call.name, {
            "tool_output_limits": self.config.tool_output_limits,
            "tool_line_limits": self.config.tool_line_limits,
        })
        return raw, truncated

    # -------------------------------------------------------------------------
    # Steering
    # -------------------------------------------------------------------------

    def _drain_steering(self) -> None:
        """Move all pending steering messages into the history."""
        while self._steering_queue:
            msg = self._steering_queue.pop(0)
            self.history.append(SteeringTurn(content=msg))
            self._emit(EventKind.STEERING_INJECTED, message=msg)

    # -------------------------------------------------------------------------
    # Loop detection
    # -------------------------------------------------------------------------

    def _detect_loop(self) -> bool:
        """Check whether recent tool calls follow a repeating pattern.

        Examines the last `loop_detection_window` tool calls from history.
        Returns True if a repeating pattern of length 1, 2, or 3 is found.
        """
        window = self.config.loop_detection_window
        sigs: list[str] = []

        for turn in reversed(self.history):
            if isinstance(turn, AssistantTurn):
                for tc in turn.tool_calls:
                    payload = f"{tc.name}:{json.dumps(tc.arguments, sort_keys=True)}"
                    h = hashlib.md5(payload.encode()).hexdigest()[:8]
                    sigs.append(h)
            if len(sigs) >= window:
                break

        sigs.reverse()
        if len(sigs) < window:
            return False

        # Check for repeating patterns of length 1, 2, or 3
        for pat_len in [1, 2, 3]:
            if window % pat_len != 0:
                continue
            pattern = sigs[:pat_len]
            if all(sigs[i:i + pat_len] == pattern for i in range(0, window, pat_len)):
                return True

        return False

    # -------------------------------------------------------------------------
    # Project docs discovery
    # -------------------------------------------------------------------------

    def _discover_project_docs(self) -> str:
        """Load AGENTS.md, CLAUDE.md, GEMINI.md from the working directory.

        Respects a 32KB total limit. Returns concatenated content.
        """
        wd = pathlib.Path(self.execution_env.working_directory())
        filenames = ["AGENTS.md", "CLAUDE.md", "GEMINI.md"]
        docs: list[str] = []
        total = 0
        limit = 32 * 1024  # 32KB

        for fname in filenames:
            p = wd / fname
            if not p.exists():
                continue
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                if total + len(content) > limit:
                    remaining = limit - total
                    content = content[:remaining]
                    content += "\n[Project instructions truncated at 32KB]"
                    docs.append(f"## {fname}\n{content}")
                    break
                docs.append(f"## {fname}\n{content}")
                total += len(content)
            except Exception:
                pass

        return "\n\n".join(docs)

    # -------------------------------------------------------------------------
    # Event emission
    # -------------------------------------------------------------------------

    def _emit(self, kind: EventKind, **data: Any) -> SessionEvent:
        """Create a SessionEvent and record it in the internal event log."""
        event = SessionEvent(kind=kind, session_id=self.id, data=data)
        self._events.append(event)
        return event
