import os
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.backend.core.llm_client import LLMClient
from app.backend.core.watcher import SpecWatcher

router = APIRouter()

# .env lives at the project root (two levels above app/backend/)
_ENV_PATH = Path(__file__).resolve().parents[4] / ".env"


def _read_env_file() -> dict[str, str]:
    """Read .env file into a key→value dict. Returns empty dict if file absent."""
    result: dict[str, str] = {}
    if not _ENV_PATH.exists():
        return result
    for line in _ENV_PATH.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" in stripped:
            key, _, value = stripped.partition("=")
            result[key.strip()] = value.strip()
    return result


def _write_env_file(data: dict[str, str]) -> None:
    """Write key→value dict back to .env file, preserving order and comments."""
    if _ENV_PATH.exists():
        lines = _ENV_PATH.read_text(encoding="utf-8").splitlines()
    else:
        lines = []

    updated_keys: set[str] = set()
    new_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            new_lines.append(line)
            continue
        if "=" in stripped:
            key = stripped.partition("=")[0].strip()
            if key in data:
                new_lines.append(f"{key}={data[key]}")
                updated_keys.add(key)
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)

    # Append any keys not already in the file
    for key, value in data.items():
        if key not in updated_keys:
            new_lines.append(f"{key}={value}")

    _ENV_PATH.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def _mask_api_key(key: str) -> str | None:
    if not key:
        return None
    if len(key) <= 10:
        return key[:3] + "***"
    return key[:10] + "***"


def _current_settings(env: dict[str, str]) -> dict:
    api_key = env.get("ANTHROPIC_API_KEY", "")
    watched_paths_raw = env.get("WATCHED_PATHS", "./docs")
    watched_paths = [p.strip() for p in watched_paths_raw.split(",") if p.strip()]

    return {
        "api_key_configured": bool(api_key),
        "api_key_masked": _mask_api_key(api_key),
        "watched_paths": watched_paths,
        "node_types": ["requirement", "primitive", "contract", "scenario", "seed"],
        "theme": env.get("THEME", "warm"),
    }


class SettingsUpdate(BaseModel):
    api_key: str | None = None
    watched_paths: list[str] | None = None
    theme: str | None = None


@router.get("/settings")
def get_settings() -> dict:
    env = _read_env_file()
    return _current_settings(env)


@router.put("/settings")
async def update_settings(request: Request, body: SettingsUpdate) -> dict:
    env = _read_env_file()
    key_changed = False

    if body.api_key is not None:
        env["ANTHROPIC_API_KEY"] = body.api_key
        key_changed = True

    if body.watched_paths is not None:
        env["WATCHED_PATHS"] = ",".join(body.watched_paths)

    if body.theme is not None:
        env["THEME"] = body.theme

    _write_env_file(env)

    # Reinitialize llm_client if key changed
    if key_changed:
        new_key = body.api_key or ""
        model = env.get("LLM_MODEL", "claude-opus-4-6")
        if new_key:
            request.app.state.llm_client = LLMClient(api_key=new_key, model=model)
        else:
            request.app.state.llm_client = None

    # Restart SpecWatcher if watched_paths changed
    if body.watched_paths is not None:
        new_paths = [Path(p) for p in body.watched_paths]
        existing_watcher: SpecWatcher | None = request.app.state.watcher
        if existing_watcher is not None:
            existing_watcher.stop()

        # Only restart if we have a callback already set up (post-startup)
        # If watcher was None, just leave it None — startup will create it
        if existing_watcher is not None:
            from app.backend.api.routes.startup import _make_watcher_callback
            callback = _make_watcher_callback(request.app.state)
            new_watcher = SpecWatcher(paths=new_paths, callback=callback)
            new_watcher.start()
            request.app.state.watcher = new_watcher
        else:
            request.app.state.watcher = None

    return _current_settings(env)
