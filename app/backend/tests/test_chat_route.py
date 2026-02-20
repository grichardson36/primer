"""Integration tests for POST /api/v0/chat.

LLM calls are mocked via unittest.mock.patch — no real Anthropic API calls
are made.
"""

import json
import pathlib
from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.backend.core.llm_client import LLMAuthError, LLMRateLimitError
from app.backend.db.models import Base
from app.backend.db.session import get_db


# ---------------------------------------------------------------------------
# Fixture — isolated client with a mock LLMClient injected into app.state
# ---------------------------------------------------------------------------


@pytest.fixture()
def chat_client(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """TestClient whose app.state.llm_client is a MagicMock so that no real
    API calls are made.  Returns (client, mock_llm_client)."""
    db_path = tmp_path / "test_chat.db"
    db_url = f"sqlite:///{db_path}"

    monkeypatch.setenv("DATABASE_URL", db_url)
    # Set a fake key so app.lifespan creates an LLMClient that we will replace
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key-for-test")
    monkeypatch.setenv("WATCHED_PATHS", str(tmp_path))

    test_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(test_engine)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    from app.backend.main import app

    app.dependency_overrides[get_db] = override_get_db

    mock_llm = MagicMock()
    mock_llm._model = "claude-opus-4-6"

    with TestClient(app, raise_server_exceptions=False) as client:
        # Override the llm_client on app state after lifespan has run
        client.app.state.llm_client = mock_llm
        yield client, mock_llm

    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


# ---------------------------------------------------------------------------
# Helper: parse SSE stream text into a list of data payloads
# ---------------------------------------------------------------------------


def _parse_sse(text: str) -> list[dict]:
    payloads: list[dict] = []
    for line in text.splitlines():
        if line.startswith("data: "):
            raw = line[6:].strip()
            try:
                payloads.append(json.loads(raw))
            except json.JSONDecodeError:
                pass
    return payloads


# ---------------------------------------------------------------------------
# 1. Happy path — conversational response streamed back
# ---------------------------------------------------------------------------


def test_chat_conversational_response(chat_client) -> None:
    """Mock stream_message yields text chunks; SSE stream contains them."""
    client, mock_llm = chat_client

    def fake_stream(**kwargs) -> Generator[str, None, None]:
        yield "Hello, "
        yield "I can help."

    mock_llm.stream_message.side_effect = fake_stream

    response = client.post(
        "/api/v0/chat",
        json={"message": "hello", "session_id": "test-session", "input_type": "text"},
    )

    assert response.status_code == 200

    payloads = _parse_sse(response.text)
    chunk_contents = [p["content"] for p in payloads if p.get("type") == "chunk"]
    full_text = "".join(chunk_contents)
    assert "Hello, " in full_text or "I can help." in full_text


# ---------------------------------------------------------------------------
# 2. LLMAuthError -> error event with code 401
# ---------------------------------------------------------------------------


def test_chat_auth_error(chat_client) -> None:
    """When stream_message raises LLMAuthError, the SSE stream contains an
    error event with code 401."""
    client, mock_llm = chat_client

    def raise_auth(**kwargs) -> Generator[str, None, None]:
        raise LLMAuthError("Invalid API key.")
        yield  # make it a generator

    mock_llm.stream_message.side_effect = raise_auth

    response = client.post(
        "/api/v0/chat",
        json={"message": "trigger auth error", "session_id": "err-session", "input_type": "text"},
    )

    assert response.status_code == 200

    payloads = _parse_sse(response.text)
    error_payloads = [p for p in payloads if p.get("type") == "error"]
    assert len(error_payloads) >= 1
    assert error_payloads[0]["code"] == 401


# ---------------------------------------------------------------------------
# 3. LLMRateLimitError -> error event with code 429
# ---------------------------------------------------------------------------


def test_chat_rate_limit_error(chat_client) -> None:
    """When stream_message raises LLMRateLimitError, the SSE stream contains
    an error event with code 429 and retry_after."""
    client, mock_llm = chat_client

    def raise_ratelimit(**kwargs) -> Generator[str, None, None]:
        raise LLMRateLimitError(retry_after=30)
        yield  # make it a generator

    mock_llm.stream_message.side_effect = raise_ratelimit

    response = client.post(
        "/api/v0/chat",
        json={"message": "trigger rate limit", "session_id": "rl-session", "input_type": "text"},
    )

    assert response.status_code == 200

    payloads = _parse_sse(response.text)
    error_payloads = [p for p in payloads if p.get("type") == "error"]
    assert len(error_payloads) >= 1
    assert error_payloads[0]["code"] == 429
    assert error_payloads[0].get("retry_after") == 30
