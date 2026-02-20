"""Unit tests for app.backend.core.watcher.SpecWatcher.

These tests write real files and rely on watchdog file-system events.
Each test uses a threading.Event with a short timeout to avoid hanging
indefinitely in CI.
"""

import pathlib
import threading
import time

import pytest

from app.backend.core.watcher import FileDiffEvent, SpecWatcher

# How long (seconds) to wait for a file-system event before giving up.
_TIMEOUT = 4.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_watcher(
    watch_dir: pathlib.Path,
    received: list[FileDiffEvent],
    event: threading.Event,
) -> SpecWatcher:
    """Create and start a SpecWatcher that appends events to *received* and
    sets *event* when the first event arrives."""

    def callback(fe: FileDiffEvent) -> None:
        received.append(fe)
        event.set()

    watcher = SpecWatcher(paths=[watch_dir], callback=callback)
    watcher.start()
    return watcher


# ---------------------------------------------------------------------------
# 1. Internal write flag
# ---------------------------------------------------------------------------


def test_internal_write_flag(tmp_path: pathlib.Path) -> None:
    """After mark_internal_write(path), the next event for that path has
    source == 'internal'."""
    received: list[FileDiffEvent] = []
    got_event = threading.Event()

    md_file = tmp_path / "internal.md"

    watcher = _make_watcher(tmp_path, received, got_event)
    try:
        # Mark before writing so the handler sees the flag
        watcher.mark_internal_write(md_file)
        md_file.write_text("# Internal write\n", encoding="utf-8")

        triggered = got_event.wait(timeout=_TIMEOUT)
    finally:
        watcher.stop()

    assert triggered, "Watcher callback was not triggered within timeout"
    assert len(received) >= 1
    assert received[0].source == "internal"


# ---------------------------------------------------------------------------
# 2. External write detection
# ---------------------------------------------------------------------------


def test_external_write_detection(tmp_path: pathlib.Path) -> None:
    """A write without mark_internal_write results in source == 'external'."""
    received: list[FileDiffEvent] = []
    got_event = threading.Event()

    md_file = tmp_path / "external.md"

    watcher = _make_watcher(tmp_path, received, got_event)
    try:
        # No mark — this is an external write
        md_file.write_text("# External write\n", encoding="utf-8")

        triggered = got_event.wait(timeout=_TIMEOUT)
    finally:
        watcher.stop()

    assert triggered, "Watcher callback was not triggered within timeout"
    assert len(received) >= 1
    assert received[0].source == "external"


# ---------------------------------------------------------------------------
# 3. Non-.md file events are ignored
# ---------------------------------------------------------------------------


def test_non_md_file_ignored(tmp_path: pathlib.Path) -> None:
    """Writing a .txt file must not trigger the callback."""
    received: list[FileDiffEvent] = []
    got_event = threading.Event()

    watcher = _make_watcher(tmp_path, received, got_event)
    try:
        txt_file = tmp_path / "ignore-me.txt"
        txt_file.write_text("not markdown\n", encoding="utf-8")

        # Wait briefly to give watchdog time to fire (it shouldn't)
        got_event.wait(timeout=1.5)
    finally:
        watcher.stop()

    assert len(received) == 0, (
        f"Expected no events for .txt file, but got: {received}"
    )
