"""Integration tests for POST /api/v0/validate.

LLM calls are mocked — no real Anthropic API calls are made.
"""

import pathlib
from datetime import datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.backend.db.models import (
    AtomicChange,
    Base,
    ChangeProposal,
    Session as DBSession,
    SpecGraph,
    SpecNode,
)
from app.backend.db.session import get_db


# ---------------------------------------------------------------------------
# Fixture: isolated client + DB pre-seeded with graph / proposal data
# ---------------------------------------------------------------------------


@pytest.fixture()
def validate_client(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """
    Returns (client, mock_llm_client, proposal_id).

    The DB is pre-seeded with:
    - one SpecGraph
    - one SpecNode ("REQ-001")
    - one DBSession linked to the graph
    - one ChangeProposal with one AtomicChange (approval_status='approved')
    """
    db_path = tmp_path / "test_validate.db"
    db_url = f"sqlite:///{db_path}"

    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key-for-validate-test")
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

    # Seed the database
    graph_id = str(uuid4())
    node_id = "REQ-001"
    session_id = str(uuid4())
    proposal_id = str(uuid4())
    atomic_id = str(uuid4())

    # Write a real .md file so validate can write it back
    spec_file = tmp_path / "REQ-001.md"
    spec_file.write_text("# Original content\n", encoding="utf-8")

    with TestSessionLocal() as db:
        db.add(
            SpecGraph(
                id=graph_id,
                root_path=str(tmp_path),
                health_score=1.0,
                last_loaded=datetime.utcnow(),
            )
        )
        db.add(
            SpecNode(
                id=node_id,
                graph_id=graph_id,
                type="requirement",
                level="L2",
                content="# Original content\n",
                status="fresh",
                confidence=1.0,
                last_synced=datetime.utcnow(),
                driven_by=[],
                tags=[],
                file_path=str(spec_file),
                file_line=1,
                checksum="abc123",
            )
        )
        db.add(
            DBSession(
                id=session_id,
                graph_id=graph_id,
                created_at=datetime.utcnow(),
                llm_model="claude-opus-4-6",
                api_key_hash="",
            )
        )
        db.add(
            ChangeProposal(
                id=proposal_id,
                session_id=session_id,
                proposed_by="llm",
                created_at=datetime.utcnow(),
                status="deciding",
                trigger_message_id=None,
            )
        )
        db.add(
            AtomicChange(
                id=atomic_id,
                proposal_id=proposal_id,
                target_node_id=node_id,
                before_content="# Original content\n",
                after_content="# Updated content\n",
                approval_status="approved",
                validation_status="pending",
                decided_at=datetime.utcnow(),
            )
        )
        db.commit()

    from app.backend.main import app

    app.dependency_overrides[get_db] = override_get_db

    mock_llm = MagicMock()
    mock_llm._model = "claude-opus-4-6"

    with TestClient(app, raise_server_exceptions=False) as client:
        client.app.state.llm_client = mock_llm
        yield client, mock_llm, proposal_id, session_id

    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


# ---------------------------------------------------------------------------
# 1. VALIDATION_PASS -> result == "pass"
# ---------------------------------------------------------------------------


def test_validate_pass(validate_client) -> None:
    """When LLM returns VALIDATION_PASS, response contains result='pass'."""
    client, mock_llm, proposal_id, session_id = validate_client

    mock_llm.complete_message.return_value = "VALIDATION_PASS"

    response = client.post(
        "/api/v0/validate",
        json={"proposal_id": proposal_id, "session_id": session_id},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["result"] == "pass"


# ---------------------------------------------------------------------------
# 2. VALIDATION_FAIL -> result == "fail"
# ---------------------------------------------------------------------------


def test_validate_fail(validate_client) -> None:
    """When LLM returns VALIDATION_FAIL, response contains result='fail'."""
    client, mock_llm, proposal_id, session_id = validate_client

    mock_llm.complete_message.return_value = (
        "VALIDATION_FAIL: The proposed change introduces an inconsistency with PRIM-002."
    )

    response = client.post(
        "/api/v0/validate",
        json={"proposal_id": proposal_id, "session_id": session_id},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["result"] == "fail"
