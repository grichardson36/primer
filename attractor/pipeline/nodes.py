"""
Built-in node handlers for the Attractor pipeline engine.
Each handler is a function: (node, state, engine) -> dict | None
The returned dict is merged into the pipeline context.
"""
from __future__ import annotations

import re
import subprocess
from datetime import datetime
from typing import Any, Callable

from attractor.pipeline.state import NodeExecution, PipelineState
from attractor.pipeline.dot_parser import PipelineNode

# Type alias for node handlers
NodeHandler = Callable[["PipelineNode", PipelineState, Any], dict | None]


def interpolate(template: str, context: dict) -> str:
    """Replace {{key}} placeholders with context values.

    Example: interpolate("Hello {{name}}", {"name": "Alice"}) -> "Hello Alice"
    Unknown keys are left as-is.
    """
    def replace(m: re.Match) -> str:
        key = m.group(1).strip()
        val = context.get(key)
        if val is None:
            return m.group(0)  # Leave unchanged if key not in context
        return str(val)

    return re.sub(r'\{\{([^}]+)\}\}', replace, template)


def handle_start(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Start node: no-op, just marks the pipeline beginning."""
    return None


def handle_end(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """End node: no-op, marks pipeline completion."""
    return None


def handle_llm(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Execute an LLM call with the node's prompt template.

    The prompt is interpolated against the current context.
    Output is stored as {node_id}_output and last_output.
    """
    import asyncio
    from attractor.llm.client import Client
    from attractor.llm.types import Message, Request

    prompt = interpolate(node.prompt, state.context)
    if not prompt:
        return {"output": "", "error": "LLM node has no prompt"}

    model = node.model or engine.default_model
    provider = node.attrs.get("provider") or engine.default_provider

    max_tokens_str = node.attrs.get("max_tokens")
    max_tokens = int(max_tokens_str) if max_tokens_str else None

    client: Client = engine.llm_client

    request = Request(
        model=model,
        messages=[Message.user(prompt)],
        provider=provider,
        max_tokens=max_tokens,
    )

    # Run async in a new event loop (synchronous pipeline engine)
    loop = asyncio.new_event_loop()
    try:
        response = loop.run_until_complete(client.complete(request))
    finally:
        loop.close()

    output = response.text
    state.set(f"{node.id}_output", output)
    state.set("last_output", output)

    return {"output": output}


def handle_human(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Pause execution and prompt the human for input.

    The message attribute is interpolated against current context.
    Input is stored as {node_id}_input and last_input.
    """
    message = interpolate(
        node.attrs.get("message", f"Input required at node: {node.id}"),
        state.context,
    )
    print(f"\n[HUMAN INPUT REQUIRED]\n{message}\n")
    user_input = input("Your response: ").strip()
    state.set(f"{node.id}_input", user_input)
    state.set("last_input", user_input)
    return {"input": user_input}


def handle_branch(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Evaluate a condition expression to determine which path to take.

    The condition attribute is interpolated and stored so edge resolution can use it.
    """
    raw_condition = node.condition or node.attrs.get("condition", "true")
    condition = interpolate(raw_condition, state.context)
    state.set(f"{node.id}_condition", condition)
    return {"condition": condition}


def handle_shell(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Run a shell command and store its output.

    The command attribute is interpolated against current context.
    """
    raw_command = node.attrs.get("command", "echo 'no command configured'")
    command = interpolate(raw_command, state.context)
    timeout_str = node.attrs.get("timeout", "60")
    timeout = int(timeout_str) if timeout_str.isdigit() else 60

    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    output = result.stdout
    if result.stderr:
        output += f"\n[stderr]\n{result.stderr}"

    state.set(f"{node.id}_output", output)
    state.set("last_output", output)
    return {"output": output, "exit_code": result.returncode}


def handle_transform(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Apply a Python expression transform to the context.

    The expr attribute is evaluated with the current context as locals.
    Result is stored under output_key (default: {node_id}_result).
    """
    expr = node.attrs.get("expr", "")
    if not expr:
        return None

    interpolated_expr = interpolate(expr, state.context)
    try:
        # Restricted eval: no builtins access, context as locals
        result = eval(
            interpolated_expr,
            {"__builtins__": {}},
            dict(state.context),
        )
        key = node.attrs.get("output_key", f"{node.id}_result")
        state.set(key, result)
        return {key: result}
    except Exception as e:
        error_msg = f"Transform error: {e}"
        state.set(f"{node.id}_error", error_msg)
        return {"error": error_msg}


def handle_validate(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Validate a condition and store the boolean result.

    The condition is interpolated and evaluated as a Python expression.
    Result is stored as {node_id}_valid.
    """
    raw_condition = node.condition or node.attrs.get("condition", "True")
    condition = interpolate(raw_condition, state.context)
    try:
        result = bool(eval(
            condition,
            {"__builtins__": {}},
            dict(state.context),
        ))
    except Exception:
        result = False

    state.set(f"{node.id}_valid", result)
    return {"valid": result}


def handle_set(node: PipelineNode, state: PipelineState, engine: Any) -> dict | None:
    """Set a context variable from a node attribute.

    Attributes: key, value (both interpolated).
    """
    key = node.attrs.get("key", f"{node.id}_value")
    value = interpolate(node.attrs.get("value", ""), state.context)
    state.set(key, value)
    return {key: value}


# Registry of built-in handlers
BUILTIN_HANDLERS: dict[str, NodeHandler] = {
    "start": handle_start,
    "end": handle_end,
    "llm": handle_llm,
    "human": handle_human,
    "branch": handle_branch,
    "shell": handle_shell,
    "transform": handle_transform,
    "validate": handle_validate,
    "set": handle_set,
}
