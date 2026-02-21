"""
apply_patch tool — OpenAI codex-rs v4a patch format.
Supports creating, deleting, and modifying files via a structured patch format.
"""
from __future__ import annotations

import os
import pathlib

from attractor.llm.types import ToolDefinition
from attractor.agent.environment import ExecutionEnvironment


class ApplyPatchTool:
    """Apply code changes using the v4a patch format."""

    definition = ToolDefinition(
        name="apply_patch",
        description="""Apply code changes using the v4a patch format. Supports creating, deleting, and modifying files.

Format:
*** Begin Patch
*** Add File: path/to/new/file.py
+line1
+line2
*** Update File: path/to/existing.py
@@ context hint
 unchanged context line (space prefix)
-removed line (minus prefix)
+added line (plus prefix)
*** Delete File: path/to/delete.py
*** End Patch

Rules:
- Lines prefixed with ' ' (space) are context (unchanged)
- Lines prefixed with '-' are removed
- Lines prefixed with '+' are added
- @@ lines provide context hints for locating the hunk
- Multiple files and multiple hunks per file are supported""",
        parameters={
            "type": "object",
            "properties": {
                "patch": {
                    "type": "string",
                    "description": "The patch content in v4a format",
                },
            },
            "required": ["patch"],
        },
    )

    def execute(self, args: dict, env: ExecutionEnvironment) -> str:
        patch = args["patch"]
        try:
            affected = self._apply(patch, env)
            return "Patch applied successfully. Affected files:\n" + "\n".join(affected)
        except ValueError as e:
            return f"Error applying patch: {e}"
        except Exception as e:
            return f"Error applying patch: {e}"

    def _apply(self, patch: str, env: ExecutionEnvironment) -> list[str]:
        """Parse and apply a v4a patch. Returns list of affected file descriptions."""
        lines = patch.splitlines()
        affected: list[str] = []

        # Find Begin/End Patch markers
        start_idx = None
        end_idx = None
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped == "*** Begin Patch":
                start_idx = i
            elif stripped == "*** End Patch":
                end_idx = i

        if start_idx is None or end_idx is None:
            raise ValueError(
                "Patch must contain '*** Begin Patch' and '*** End Patch' markers"
            )

        content_lines = lines[start_idx + 1:end_idx]
        i = 0

        while i < len(content_lines):
            line = content_lines[i]

            if line.startswith("*** Add File: "):
                path = line[len("*** Add File: "):].strip()
                i += 1
                new_lines: list[str] = []
                while i < len(content_lines) and not content_lines[i].startswith("***"):
                    l = content_lines[i]
                    if l.startswith("+"):
                        new_lines.append(l[1:])
                    i += 1
                env.write_file(path, "\n".join(new_lines) + ("\n" if new_lines else ""))
                affected.append(f"ADD {path}")

            elif line.startswith("*** Delete File: "):
                path = line[len("*** Delete File: "):].strip()
                i += 1
                p = pathlib.Path(path)
                if not p.is_absolute():
                    p = pathlib.Path(env.working_directory()) / path
                try:
                    os.remove(str(p))
                except FileNotFoundError:
                    pass
                affected.append(f"DELETE {path}")

            elif line.startswith("*** Update File: "):
                path = line[len("*** Update File: "):].strip()
                move_to: str | None = None
                i += 1

                # Optional move-to directive
                if i < len(content_lines) and content_lines[i].startswith("*** Move to: "):
                    move_to = content_lines[i][len("*** Move to: "):].strip()
                    i += 1

                # Read current file
                p = pathlib.Path(path)
                if not p.is_absolute():
                    p = pathlib.Path(env.working_directory()) / path
                try:
                    file_content = p.read_text(encoding="utf-8", errors="replace")
                    file_lines = file_content.splitlines(keepends=True)
                except FileNotFoundError:
                    raise ValueError(f"File not found for update: {path}")

                # Collect hunk start position
                hunk_start = i

                # Apply all hunks for this file
                file_lines = self._apply_hunks(file_lines, content_lines, hunk_start)

                # Advance i past all hunks for this file
                while i < len(content_lines) and not content_lines[i].startswith("*** "):
                    i += 1

                new_content = "".join(file_lines)
                dest = move_to or path
                env.write_file(dest, new_content)

                if move_to:
                    try:
                        os.remove(str(p))
                    except FileNotFoundError:
                        pass
                    affected.append(f"MOVE+UPDATE {path} -> {move_to}")
                else:
                    affected.append(f"UPDATE {path}")

            else:
                i += 1

        return affected

    def _apply_hunks(
        self,
        file_lines: list[str],
        patch_lines: list[str],
        start: int,
    ) -> list[str]:
        """Apply all @@ hunks from patch_lines starting at index start to file_lines."""
        result = list(file_lines)
        i = start
        offset = 0  # Track line offset as hunks are applied

        while i < len(patch_lines) and not patch_lines[i].startswith("*** "):
            if patch_lines[i].startswith("@@"):
                i += 1
                hunk_changes: list[tuple[str, str]] = []

                while i < len(patch_lines) and not patch_lines[i].startswith(("@@", "*** ")):
                    l = patch_lines[i]
                    if l.startswith(" "):
                        hunk_changes.append((" ", l[1:]))
                    elif l.startswith("-"):
                        hunk_changes.append(("-", l[1:]))
                    elif l.startswith("+"):
                        hunk_changes.append(("+", l[1:]))
                    i += 1

                if hunk_changes:
                    result, applied_offset = self._apply_single_hunk(
                        result, hunk_changes, offset
                    )
                    offset += applied_offset
            else:
                i += 1

        return result

    def _apply_single_hunk(
        self,
        file_lines: list[str],
        hunk: list[tuple[str, str]],
        search_offset: int = 0,
    ) -> tuple[list[str], int]:
        """Locate and apply a single hunk to file_lines.

        Returns (new_file_lines, line_count_delta).
        """
        # Build the search sequence: context + delete lines
        search_lines = [line for op, line in hunk if op in (" ", "-")]

        if not search_lines:
            # Pure insertion — append at end
            insertions = [line for op, line in hunk if op == "+"]
            new_lines = list(file_lines)
            for ins in insertions:
                new_lines.append(ins if ins.endswith("\n") else ins + "\n")
            return new_lines, len(insertions)

        # Normalize file lines for search (strip trailing newline for comparison)
        file_normalized = [
            l.rstrip("\n") if l.endswith("\n") else l
            for l in file_lines
        ]
        search_normalized = [
            l.rstrip("\n") if l.endswith("\n") else l
            for l in search_lines
        ]

        # Find matching position in file
        match_pos = -1
        for idx in range(len(file_normalized)):
            end = idx + len(search_normalized)
            if file_normalized[idx:end] == search_normalized:
                match_pos = idx
                break

        if match_pos == -1:
            # Try with stripped lines
            search_stripped = [l.strip() for l in search_normalized]
            for idx in range(len(file_normalized)):
                end = idx + len(search_normalized)
                if [l.strip() for l in file_normalized[idx:end]] == search_stripped:
                    match_pos = idx
                    break

        if match_pos == -1:
            context_preview = "\n".join(search_lines[:3])
            raise ValueError(
                f"Could not locate hunk context in file. First 3 context lines:\n{context_preview}"
            )

        # Build the replacement
        new_lines: list[str] = list(file_lines[:match_pos])
        file_idx = match_pos

        for op, line in hunk:
            if op == " ":
                # Keep context line from file (preserves original line endings)
                if file_idx < len(file_lines):
                    new_lines.append(file_lines[file_idx])
                    file_idx += 1
                else:
                    new_lines.append(line if line.endswith("\n") else line + "\n")
            elif op == "-":
                file_idx += 1  # Skip deleted line
            elif op == "+":
                new_lines.append(line if line.endswith("\n") else line + "\n")

        # Append remaining file content
        new_lines.extend(file_lines[file_idx:])

        # Calculate line delta: additions - deletions
        additions = sum(1 for op, _ in hunk if op == "+")
        deletions = sum(1 for op, _ in hunk if op == "-")
        delta = additions - deletions

        return new_lines, delta
