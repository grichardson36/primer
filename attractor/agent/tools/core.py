"""
Core tools for the coding agent.
Each tool is a callable class with a .definition (ToolDefinition) and .execute(args, env).
"""
from __future__ import annotations

import pathlib

from attractor.llm.types import ToolDefinition
from attractor.agent.environment import ExecutionEnvironment


class ReadFileTool:
    """Read a file and return line-numbered content."""

    definition = ToolDefinition(
        name="read_file",
        description=(
            "Read a file from the filesystem. Returns line-numbered content in "
            "'NNN | content' format. Use offset and limit to read specific sections "
            "of large files."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Absolute or relative path to the file",
                },
                "offset": {
                    "type": "integer",
                    "description": "1-based line number to start reading from",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of lines to read (default: 2000)",
                },
            },
            "required": ["file_path"],
        },
    )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        path = args["file_path"]
        offset = args.get("offset")
        limit = args.get("limit", 2000)
        try:
            return env.read_file(path, offset=offset, limit=limit)
        except FileNotFoundError:
            return f"Error: File not found: {path}"
        except PermissionError:
            return f"Error: Permission denied: {path}"
        except IsADirectoryError:
            return f"Error: Path is a directory, not a file: {path}"
        except Exception as e:
            return f"Error reading file: {e}"


class WriteFileTool:
    """Write content to a file, creating parent directories if needed."""

    definition = ToolDefinition(
        name="write_file",
        description=(
            "Write content to a file. Creates the file and any missing parent "
            "directories. Overwrites the file if it already exists. Prefer edit_file "
            "for partial modifications."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Absolute or relative path to the file",
                },
                "content": {
                    "type": "string",
                    "description": "The complete file content to write",
                },
            },
            "required": ["file_path", "content"],
        },
    )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        path = args["file_path"]
        content = args["content"]
        try:
            env.write_file(path, content)
            byte_count = len(content.encode("utf-8"))
            return f"Successfully wrote {byte_count} bytes to {path}"
        except PermissionError:
            return f"Error: Permission denied: {path}"
        except Exception as e:
            return f"Error writing file: {e}"


class EditFileTool:
    """Replace an exact string in a file."""

    definition = ToolDefinition(
        name="edit_file",
        description=(
            "Replace an exact string occurrence in a file. old_string must appear "
            "exactly once in the file unless replace_all=true. Include enough "
            "surrounding context to ensure uniqueness. Read the file first to see "
            "the exact content including whitespace and indentation."
        ),
        parameters={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Absolute or relative path to the file",
                },
                "old_string": {
                    "type": "string",
                    "description": "Exact text to find (must match exactly, including whitespace)",
                },
                "new_string": {
                    "type": "string",
                    "description": "Replacement text",
                },
                "replace_all": {
                    "type": "boolean",
                    "description": "Replace all occurrences instead of just the first (default: false)",
                },
            },
            "required": ["file_path", "old_string", "new_string"],
        },
    )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        path = args["file_path"]
        old_str = args["old_string"]
        new_str = args["new_string"]
        replace_all = args.get("replace_all", False)

        # Read the raw file content (not line-numbered)
        p = pathlib.Path(path)
        if not p.is_absolute():
            p = pathlib.Path(env.working_directory()) / path

        try:
            raw = p.read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            return f"Error: File not found: {path}"
        except PermissionError:
            return f"Error: Permission denied: {path}"
        except Exception as e:
            return f"Error reading file: {e}"

        count = raw.count(old_str)
        if count == 0:
            return (
                f"Error: old_string not found in {path}. "
                f"Verify the exact text including whitespace, indentation, and line endings."
            )
        if count > 1 and not replace_all:
            return (
                f"Error: old_string found {count} times in {path}. "
                f"Provide more surrounding context to make it unique, "
                f"or set replace_all=true to replace all occurrences."
            )

        if replace_all:
            new_content = raw.replace(old_str, new_str)
        else:
            new_content = raw.replace(old_str, new_str, 1)

        try:
            env.write_file(path, new_content)
        except PermissionError:
            return f"Error: Permission denied writing to: {path}"
        except Exception as e:
            return f"Error writing file: {e}"

        replaced = count if replace_all else 1
        return f"Successfully replaced {replaced} occurrence(s) in {path}"


class ShellTool:
    """Execute a shell command."""

    DEFAULT_TIMEOUT_MS = 10_000

    def __init__(self, default_timeout_ms: int = 10_000) -> None:
        self.DEFAULT_TIMEOUT_MS = default_timeout_ms

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="shell",
            description=(
                "Execute a shell command. Returns stdout, stderr, and exit code. "
                "Use for running tests, building, linting, git operations, and "
                "other development tasks."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute",
                    },
                    "timeout_ms": {
                        "type": "integer",
                        "description": (
                            f"Timeout in milliseconds "
                            f"(default: {self.DEFAULT_TIMEOUT_MS}). "
                            f"Increase for long-running operations like builds or tests."
                        ),
                    },
                    "description": {
                        "type": "string",
                        "description": "Human-readable description of what this command does",
                    },
                },
                "required": ["command"],
            },
        )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        command = args["command"]
        timeout_ms = args.get("timeout_ms", self.DEFAULT_TIMEOUT_MS)

        result = env.exec_command(command, timeout_ms=timeout_ms)

        output_parts: list[str] = []
        if result.stdout:
            output_parts.append(result.stdout)
        if result.stderr:
            output_parts.append(f"[stderr]\n{result.stderr}")
        output_parts.append(
            f"[exit_code: {result.exit_code}] [duration: {result.duration_ms}ms]"
        )

        return "\n".join(output_parts)


class GrepTool:
    """Search file contents using regex patterns."""

    definition = ToolDefinition(
        name="grep",
        description=(
            "Search file contents using a regex pattern. Uses ripgrep if available, "
            "falls back to grep. Returns matching lines with file names and line numbers."
        ),
        parameters={
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Regex pattern to search for",
                },
                "path": {
                    "type": "string",
                    "description": "Directory or file to search (default: working directory)",
                },
                "glob_filter": {
                    "type": "string",
                    "description": "File pattern filter, e.g. '*.py' or '**/*.ts'",
                },
                "case_insensitive": {
                    "type": "boolean",
                    "description": "Perform case-insensitive search (default: false)",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 100)",
                },
            },
            "required": ["pattern"],
        },
    )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        pattern = args["pattern"]
        path = args.get("path", env.working_directory())
        options = {
            "glob_filter": args.get("glob_filter"),
            "case_insensitive": args.get("case_insensitive", False),
            "max_results": args.get("max_results", 100),
        }
        try:
            result = env.grep(pattern, path, options)
            if not result:
                return "No matches found."
            return result
        except Exception as e:
            return f"Error: {e}"


class GlobTool:
    """Find files matching a glob pattern."""

    definition = ToolDefinition(
        name="glob",
        description=(
            "Find files matching a glob pattern. Results are sorted by modification "
            "time (newest first). Supports recursive patterns like '**/*.py'."
        ),
        parameters={
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Glob pattern, e.g. '**/*.ts', 'src/**/*.py'",
                },
                "path": {
                    "type": "string",
                    "description": "Base directory to search from (default: working directory)",
                },
            },
            "required": ["pattern"],
        },
    )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        pattern = args["pattern"]
        path = args.get("path")
        try:
            matches = env.glob(pattern, path)
            if not matches:
                return "No files found matching pattern."
            return "\n".join(matches)
        except Exception as e:
            return f"Error: {e}"
