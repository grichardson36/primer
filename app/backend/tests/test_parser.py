"""Unit tests for app.backend.core.parser.parse_spec_file."""

import pathlib

import pytest

from app.backend.core.parser import parse_spec_file


# ---------------------------------------------------------------------------
# 1. Happy path — full frontmatter
# ---------------------------------------------------------------------------


def test_full_frontmatter(tmp_path: pathlib.Path) -> None:
    """A file with a complete YAML frontmatter block is parsed correctly."""
    md = tmp_path / "REQ-001.md"
    md.write_text(
        "---\n"
        "id: REQ-001\n"
        "type: requirement\n"
        "level: L2\n"
        "status: fresh\n"
        "confidence: 0.9\n"
        "driven_by: []\n"
        "tags: [core]\n"
        "---\n"
        "# Body content here\n",
        encoding="utf-8",
    )
    result = parse_spec_file(md)

    assert result["id"] == "REQ-001"
    assert result["type"] == "requirement"
    assert result["level"] == "L2"
    assert result["status"] == "fresh"
    assert result["confidence"] == pytest.approx(0.9)
    assert result["driven_by"] == []
    assert result["tags"] == ["core"]
    assert "# Body content here" in result["content"]
    # checksum must be a 64-character hex string (sha256)
    assert isinstance(result["checksum"], str)
    assert len(result["checksum"]) == 64
    assert all(c in "0123456789abcdef" for c in result["checksum"])


# ---------------------------------------------------------------------------
# 2. Happy path — no frontmatter delimiters
# ---------------------------------------------------------------------------


def test_no_frontmatter(tmp_path: pathlib.Path) -> None:
    """A file with no --- delimiters uses the filename stem as id and
    includes the full file text as content."""
    md = tmp_path / "plain-spec.md"
    body = "Just plain markdown content.\nNo frontmatter here.\n"
    md.write_text(body, encoding="utf-8")

    result = parse_spec_file(md)

    assert result["id"] == "plain-spec"
    assert result["status"] == "fresh"
    assert result["content"] == body


# ---------------------------------------------------------------------------
# 3. Malformed YAML frontmatter
# ---------------------------------------------------------------------------


def test_malformed_yaml_frontmatter(tmp_path: pathlib.Path) -> None:
    """A file whose frontmatter contains invalid YAML returns status='error'
    and does not raise an exception."""
    md = tmp_path / "bad-yaml.md"
    md.write_text(
        "---\n"
        "{invalid: yaml: here\n"
        "---\n"
        "body text\n",
        encoding="utf-8",
    )

    result = parse_spec_file(md)

    assert result["status"] == "error"


# ---------------------------------------------------------------------------
# 4. Empty file
# ---------------------------------------------------------------------------


def test_empty_file(tmp_path: pathlib.Path) -> None:
    """A zero-byte file returns a dict without raising."""
    md = tmp_path / "empty.md"
    md.write_bytes(b"")

    result = parse_spec_file(md)

    assert isinstance(result, dict)
    # id falls back to the filename stem
    assert result["id"] == "empty"


# ---------------------------------------------------------------------------
# 5. Checksum stability
# ---------------------------------------------------------------------------


def test_checksum_stability(tmp_path: pathlib.Path) -> None:
    """Parsing the same file twice produces identical checksums."""
    md = tmp_path / "stable.md"
    md.write_text("---\nid: STABLE-001\n---\nbody\n", encoding="utf-8")

    result_a = parse_spec_file(md)
    result_b = parse_spec_file(md)

    assert result_a["checksum"] == result_b["checksum"]


# ---------------------------------------------------------------------------
# 6. driven_by field
# ---------------------------------------------------------------------------


def test_driven_by_field(tmp_path: pathlib.Path) -> None:
    """driven_by list is correctly parsed from frontmatter."""
    md = tmp_path / "PRIM-002.md"
    md.write_text(
        "---\n"
        "id: PRIM-002\n"
        "driven_by: [REQ-001, REQ-002]\n"
        "---\n"
        "body\n",
        encoding="utf-8",
    )

    result = parse_spec_file(md)

    assert result["driven_by"] == ["REQ-001", "REQ-002"]


# ---------------------------------------------------------------------------
# 7. Missing file — OSError path
# ---------------------------------------------------------------------------


def test_missing_file(tmp_path: pathlib.Path) -> None:
    """Passing a path that does not exist returns a dict with status='error'
    and does not raise."""
    missing = tmp_path / "does-not-exist.md"

    result = parse_spec_file(missing)

    assert isinstance(result, dict)
    assert result["status"] == "error"
    assert result["id"] == "does-not-exist"
    assert result["checksum"] is None
