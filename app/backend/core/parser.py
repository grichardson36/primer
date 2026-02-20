import hashlib
from pathlib import Path

import yaml


def extract_frontmatter_block(path: Path) -> str:
    """Return the raw '---\\n...\\n---\\n' frontmatter block from a file, or '' if none."""
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    if not raw.startswith("---"):
        return ""
    end = raw.find("\n---", 3)
    if end == -1:
        return ""
    # Include the closing delimiter and one trailing newline
    block_end = end + 4
    if block_end < len(raw) and raw[block_end] == "\n":
        block_end += 1
    return raw[:block_end]


def compose_file_content(path: Path, new_body: str) -> str:
    """Rebuild full file content: existing frontmatter block + new body."""
    fm = extract_frontmatter_block(path)
    if fm:
        return fm + new_body
    return new_body


def parse_spec_file(path: Path) -> dict:
    try:
        raw_bytes = path.read_bytes()
        checksum = hashlib.sha256(raw_bytes).hexdigest()
        raw_text = raw_bytes.decode("utf-8", errors="replace")
    except OSError:
        return {
            "id": path.stem,
            "type": "unknown",
            "level": "L1",
            "content": "",
            "status": "error",
            "confidence": 1.0,
            "driven_by": [],
            "tags": [],
            "file_path": str(path),
            "file_line": 1,
            "checksum": None,
        }

    frontmatter: dict = {}
    content: str = raw_text

    if raw_text.startswith("---"):
        # Find the closing --- delimiter
        end_index = raw_text.find("\n---", 3)
        if end_index != -1:
            fm_text = raw_text[3:end_index].strip()
            body_start = end_index + 4  # skip past "\n---"
            # Skip a single trailing newline after the closing delimiter
            if body_start < len(raw_text) and raw_text[body_start] == "\n":
                body_start += 1
            content = raw_text[body_start:]
            try:
                parsed = yaml.safe_load(fm_text)
                if isinstance(parsed, dict):
                    frontmatter = parsed
                else:
                    # YAML parsed but not a dict — treat as malformed
                    return {
                        "id": path.stem,
                        "type": "unknown",
                        "level": "L1",
                        "content": raw_text,
                        "status": "error",
                        "confidence": 1.0,
                        "driven_by": [],
                        "tags": [],
                        "file_path": str(path),
                        "file_line": 1,
                        "checksum": checksum,
                    }
            except yaml.YAMLError:
                return {
                    "id": path.stem,
                    "type": "unknown",
                    "level": "L1",
                    "content": raw_text,
                    "status": "error",
                    "confidence": 1.0,
                    "driven_by": [],
                    "tags": [],
                    "file_path": str(path),
                    "file_line": 1,
                    "checksum": checksum,
                }

    node_id: str = str(frontmatter.get("id", path.stem))

    # `type:` is canonical; fall back to `primitive:` (legacy key), then infer from ID prefix
    raw_type = frontmatter.get("type") or frontmatter.get("primitive")
    if raw_type:
        node_type = str(raw_type)
    else:
        _prefix_map = {
            "REQ": "requirement",
            "PRIM": "primitive",
            "CONTR": "contract",
            "SCEN": "scenario",
            "ADR": "adr",
            "ARCH": "architecture",
            "SPEC": "spec",
        }
        prefix = node_id.split("-")[0].upper() if "-" in node_id else ""
        node_type = _prefix_map.get(prefix, "unknown")

    level: str = str(frontmatter.get("level", "L1"))
    status: str = str(frontmatter.get("status", "fresh"))
    confidence: float = float(frontmatter.get("confidence", 1.0))

    driven_by_raw = frontmatter.get("driven_by", [])
    driven_by: list[str] = (
        list(driven_by_raw) if isinstance(driven_by_raw, list) else []
    )

    tags_raw = frontmatter.get("tags", [])
    tags: list[str] = list(tags_raw) if isinstance(tags_raw, list) else []

    return {
        "id": node_id,
        "type": node_type,
        "level": level,
        "content": content,
        "status": status,
        "confidence": confidence,
        "driven_by": driven_by,
        "tags": tags,
        "file_path": str(path),
        "file_line": 1,
        "checksum": checksum,
    }
