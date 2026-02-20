import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

_DEBOUNCE_SECONDS = 0.2


@dataclass
class FileDiffEvent:
    path: Path
    source: str  # "internal" | "external"
    event_type: str  # "created" | "modified" | "deleted"


class _Handler(FileSystemEventHandler):
    def __init__(
        self,
        callback: Callable[[FileDiffEvent], None],
        internal_paths: set[Path],
        lock: threading.Lock,
    ) -> None:
        super().__init__()
        self._callback = callback
        self._internal_paths = internal_paths
        self._lock = lock
        self._timers: dict[Path, threading.Timer] = {}

    def _is_md(self, src_path: str) -> bool:
        return src_path.endswith(".md")

    def _dispatch_event(self, path: Path, event_type: str) -> None:
        with self._lock:
            if path in self._internal_paths:
                self._internal_paths.discard(path)
                source = "internal"
            else:
                source = "external"

        self._callback(FileDiffEvent(path=path, source=source, event_type=event_type))

    def _schedule(self, path: Path, event_type: str) -> None:
        # Cancel any pending timer for this path
        existing = self._timers.get(path)
        if existing is not None:
            existing.cancel()

        timer = threading.Timer(
            _DEBOUNCE_SECONDS,
            self._dispatch_event,
            args=(path, event_type),
        )
        self._timers[path] = timer
        timer.start()

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory and self._is_md(event.src_path):
            self._schedule(Path(event.src_path), "created")

    def on_modified(self, event: FileSystemEvent) -> None:
        if not event.is_directory and self._is_md(event.src_path):
            self._schedule(Path(event.src_path), "modified")

    def on_deleted(self, event: FileSystemEvent) -> None:
        if not event.is_directory and self._is_md(event.src_path):
            self._schedule(Path(event.src_path), "deleted")


class SpecWatcher:
    def __init__(
        self,
        paths: list[Path],
        callback: Callable[[FileDiffEvent], None],
    ) -> None:
        self._paths = paths
        self._callback = callback
        self._lock: threading.Lock = threading.Lock()
        self._internal_paths: set[Path] = set()
        self._observer: Observer | None = None

    def start(self) -> None:
        self._observer = Observer()
        handler = _Handler(self._callback, self._internal_paths, self._lock)
        for path in self._paths:
            self._observer.schedule(handler, str(path), recursive=True)
        self._observer.start()

    def stop(self) -> None:
        if self._observer is not None:
            self._observer.stop()
            self._observer.join()
            self._observer = None

    def mark_internal_write(self, path: Path) -> None:
        with self._lock:
            self._internal_paths.add(path)

    def set_paths(self, paths: list[Path]) -> None:
        self.stop()
        self._paths = paths
        self.start()
