"""
Execution environment abstractions for the coding agent.
Provides LocalExecutionEnvironment for running commands and file ops locally.
"""
import asyncio
import glob as _glob_module
import os
import pathlib
import platform
import re
import signal
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ExecResult:
    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool
    duration_ms: int


@dataclass
class DirEntry:
    name: str
    is_dir: bool
    size: int | None = None


class ExecutionEnvironment(ABC):
    """Abstract interface for execution environments."""

    @abstractmethod
    def read_file(self, path: str, offset: int | None = None, limit: int | None = None) -> str:
        """Read a file, returning line-numbered content in 'NNN | content' format."""
        ...

    @abstractmethod
    def write_file(self, path: str, content: str) -> None:
        """Write content to a file, creating parent directories as needed."""
        ...

    @abstractmethod
    def file_exists(self, path: str) -> bool:
        """Check if a file or directory exists."""
        ...

    @abstractmethod
    def list_directory(self, path: str, depth: int = 1) -> list[DirEntry]:
        """List entries in a directory."""
        ...

    @abstractmethod
    def exec_command(
        self,
        command: str,
        timeout_ms: int = 10000,
        working_dir: str | None = None,
        env_vars: dict[str, str] | None = None,
    ) -> ExecResult:
        """Execute a shell command and return its result."""
        ...

    @abstractmethod
    def grep(self, pattern: str, path: str, options: dict | None = None) -> str:
        """Search file contents using a regex pattern."""
        ...

    @abstractmethod
    def glob(self, pattern: str, path: str | None = None) -> list[str]:
        """Find files matching a glob pattern."""
        ...

    @abstractmethod
    def working_directory(self) -> str:
        """Return the current working directory."""
        ...

    @abstractmethod
    def platform(self) -> str:
        """Return the platform identifier: 'darwin', 'linux', or 'windows'."""
        ...


class LocalExecutionEnvironment(ExecutionEnvironment):
    """Executes operations on the local filesystem and shell."""

    # Env vars to always include (never filtered)
    _ALWAYS_INCLUDE = {
        "PATH", "HOME", "USER", "SHELL", "LANG", "TERM", "TMPDIR",
        "GOPATH", "CARGO_HOME", "NVM_DIR", "PYENV_ROOT", "JAVA_HOME",
        "USERPROFILE", "APPDATA", "LOCALAPPDATA", "SYSTEMROOT", "WINDIR",
        "COMSPEC", "TEMP", "TMP",
    }

    # Patterns to exclude (sensitive credentials)
    _EXCLUDE_PATTERNS = re.compile(
        r'(_API_KEY|_SECRET|_TOKEN|_PASSWORD|_CREDENTIAL|_PRIVATE_KEY)$',
        re.IGNORECASE,
    )

    def __init__(self, working_dir: str | None = None) -> None:
        self._working_dir = working_dir or os.getcwd()

    def _resolve_path(self, path: str) -> pathlib.Path:
        """Resolve a possibly-relative path against the working directory."""
        p = pathlib.Path(path)
        if not p.is_absolute():
            p = pathlib.Path(self._working_dir) / path
        return p

    def _filter_env(self) -> dict[str, str]:
        """Return environment variables with sensitive keys removed."""
        result: dict[str, str] = {}
        for k, v in os.environ.items():
            if k in self._ALWAYS_INCLUDE:
                result[k] = v
            elif not self._EXCLUDE_PATTERNS.search(k):
                result[k] = v
        return result

    def read_file(self, path: str, offset: int | None = None, limit: int | None = None) -> str:
        """Read a file and return line-numbered content.

        offset is 1-based. limit defaults to 2000 lines.
        Output format: '  NNN | content\\n'
        """
        p = self._resolve_path(path)
        text = p.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines(keepends=True)

        start = (offset - 1) if offset else 0  # offset is 1-based
        max_lines = limit if limit is not None else 2000
        end = start + max_lines
        selected = lines[start:end]

        result: list[str] = []
        for i, line in enumerate(selected, start=start + 1):
            result.append(f"{i:>4} | {line}")
        return "".join(result)

    def write_file(self, path: str, content: str) -> None:
        """Write content to a file, creating parent directories as needed."""
        p = self._resolve_path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    def file_exists(self, path: str) -> bool:
        """Check if a path exists."""
        return self._resolve_path(path).exists()

    def list_directory(self, path: str, depth: int = 1) -> list[DirEntry]:
        """List directory entries sorted by name."""
        p = self._resolve_path(path)
        entries: list[DirEntry] = []
        for item in sorted(p.iterdir()):
            try:
                stat = item.stat() if item.exists() else None
                entries.append(DirEntry(
                    name=item.name,
                    is_dir=item.is_dir(),
                    size=stat.st_size if stat and not item.is_dir() else None,
                ))
            except (PermissionError, OSError):
                entries.append(DirEntry(name=item.name, is_dir=False, size=None))
        return entries

    def exec_command(
        self,
        command: str,
        timeout_ms: int = 10000,
        working_dir: str | None = None,
        env_vars: dict[str, str] | None = None,
    ) -> ExecResult:
        """Execute a shell command with optional timeout."""
        env = self._filter_env()
        if env_vars:
            env.update(env_vars)

        cwd = working_dir or self._working_dir
        timeout_s = timeout_ms / 1000.0
        start = time.monotonic()

        if sys.platform == "win32":
            proc = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                cwd=cwd,
                text=True,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        else:
            proc = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                cwd=cwd,
                text=True,
                preexec_fn=os.setsid,
            )

        timed_out = False
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            if sys.platform != "win32":
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                except (ProcessLookupError, OSError):
                    pass
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except (ProcessLookupError, OSError):
                        pass
            else:
                proc.kill()
            stdout, stderr = proc.communicate()

        duration_ms = int((time.monotonic() - start) * 1000)

        output = stdout or ""
        if timed_out:
            output += (
                f"\n[ERROR: Command timed out after {timeout_ms}ms. "
                f"Partial output shown above. You can retry with a longer timeout "
                f"by setting timeout_ms parameter.]"
            )

        return ExecResult(
            stdout=output,
            stderr=stderr or "",
            exit_code=proc.returncode if proc.returncode is not None else -1,
            timed_out=timed_out,
            duration_ms=duration_ms,
        )

    def grep(self, pattern: str, path: str = ".", options: dict | None = None) -> str:
        """Search file contents using ripgrep (with grep fallback)."""
        opts = options or {}
        p = self._resolve_path(path)

        # Try ripgrep first
        try:
            args = ["rg", "--line-number", "--with-filename"]
            if opts.get("case_insensitive"):
                args.append("-i")
            if g := opts.get("glob_filter"):
                args.extend(["-g", g])
            if max_r := opts.get("max_results"):
                args.extend(["-m", str(max_r)])
            args.extend([pattern, str(p)])
            result = subprocess.run(args, capture_output=True, text=True, timeout=30)
            return result.stdout
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        # Fall back to grep
        try:
            args = ["grep", "-rn"]
            if opts.get("case_insensitive"):
                args.append("-i")
            args.extend([pattern, str(p)])
            result = subprocess.run(args, capture_output=True, text=True, timeout=30)
            return result.stdout
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return ""

    def glob(self, pattern: str, path: str | None = None) -> list[str]:
        """Find files matching a glob pattern, sorted newest-first by mtime."""
        base = self._resolve_path(path) if path else pathlib.Path(self._working_dir)
        matches = _glob_module.glob(str(base / pattern), recursive=True)
        # Sort by mtime newest first
        matches.sort(
            key=lambda x: (
                pathlib.Path(x).stat().st_mtime
                if pathlib.Path(x).exists()
                else 0
            ),
            reverse=True,
        )
        return matches

    def working_directory(self) -> str:
        """Return the current working directory."""
        return self._working_dir

    def platform(self) -> str:
        """Return platform identifier."""
        if sys.platform == "darwin":
            return "darwin"
        elif sys.platform.startswith("linux"):
            return "linux"
        elif sys.platform == "win32":
            return "windows"
        return sys.platform

    def os_version(self) -> str:
        """Return OS version string."""
        return platform.version()

    def initialize(self) -> None:
        """Validate the working directory on startup."""
        wd = pathlib.Path(self._working_dir)
        if not wd.exists():
            raise ValueError(f"Working directory does not exist: {self._working_dir}")

    def cleanup(self) -> None:
        """Release any held resources."""
        pass
