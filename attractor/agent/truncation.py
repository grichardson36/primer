"""
Tool output truncation: character-based first, then line-based.
Applied to all tool outputs before they are sent back to the LLM.
"""

# Default char limits per tool (total chars allowed in truncated output)
DEFAULT_CHAR_LIMITS: dict[str, int] = {
    "read_file": 50_000,
    "shell": 30_000,
    "grep": 20_000,
    "glob": 20_000,
    "edit_file": 10_000,
    "apply_patch": 10_000,
    "write_file": 1_000,
    "spawn_agent": 20_000,
}

# Default truncation modes per tool
DEFAULT_TRUNCATION_MODES: dict[str, str] = {
    "read_file": "head_tail",
    "shell": "head_tail",
    "grep": "tail",
    "glob": "tail",
    "edit_file": "tail",
    "apply_patch": "tail",
    "write_file": "tail",
    "spawn_agent": "head_tail",
}

# Default line limits per tool (applied after char truncation)
DEFAULT_LINE_LIMITS: dict[str, int] = {
    "shell": 256,
    "grep": 200,
    "glob": 500,
}


def truncate_chars(output: str, max_chars: int, mode: str = "head_tail") -> str:
    """Truncate output to at most max_chars characters.

    mode="head_tail": keeps first and last halves, omits middle.
    mode="tail": keeps last max_chars characters, omits beginning.
    """
    if len(output) <= max_chars:
        return output

    if mode == "head_tail":
        half = max_chars // 2
        removed = len(output) - max_chars
        return (
            output[:half]
            + f"\n\n[WARNING: Tool output was truncated. {removed} characters were removed "
            f"from the middle. The full output is available in the event stream. "
            f"If you need to see specific parts, re-run the tool with more targeted parameters.]\n\n"
            + output[-half:]
        )
    else:  # tail mode: keep end
        removed = len(output) - max_chars
        return (
            f"[WARNING: Tool output was truncated. First {removed} characters were removed. "
            f"The full output is available in the event stream.]\n\n"
            + output[-max_chars:]
        )


def truncate_lines(output: str, max_lines: int) -> str:
    """Truncate output to at most max_lines lines, keeping head and tail."""
    lines = output.splitlines(keepends=True)
    if len(lines) <= max_lines:
        return output

    head = max_lines // 2
    tail = max_lines - head
    omitted = len(lines) - head - tail
    return (
        "".join(lines[:head])
        + f"\n[... {omitted} lines omitted ...]\n"
        + "".join(lines[-tail:])
    )


def truncate_tool_output(output: str, tool_name: str, config: dict | None = None) -> str:
    """Apply character and line truncation to a tool's output.

    config can override limits:
        config["tool_output_limits"] = {"shell": 20_000, ...}
        config["tool_line_limits"] = {"shell": 100, ...}
    """
    cfg = config or {}

    char_limits = {**DEFAULT_CHAR_LIMITS, **cfg.get("tool_output_limits", {})}
    line_limits = {**DEFAULT_LINE_LIMITS, **cfg.get("tool_line_limits", {})}

    max_chars = char_limits.get(tool_name, 20_000)
    mode = DEFAULT_TRUNCATION_MODES.get(tool_name, "head_tail")

    # Step 1: character truncation (always applied first)
    result = truncate_chars(output, max_chars, mode)

    # Step 2: line truncation (secondary, tool-specific)
    if max_lines := line_limits.get(tool_name):
        result = truncate_lines(result, max_lines)

    return result
