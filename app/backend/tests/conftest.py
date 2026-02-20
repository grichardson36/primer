"""pytest fixtures shared across the backend test suite."""

import os
import pathlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.backend.db.models import Base
from app.backend.db.session import get_db

# ---------------------------------------------------------------------------
# tmp_spec_dir — a temporary directory pre-populated with sample .md files
# ---------------------------------------------------------------------------

_SAMPLE_MD_1 = """\
---
id: REQ-001
type: requirement
level: L2
status: fresh
confidence: 0.95
driven_by: []
tags: [core, mvp]
---
# REQ-001 — User Authentication
Users must be able to authenticate using an API key.
"""

_SAMPLE_MD_2 = """\
---
id: PRIM-002
type: primitive
level: L2
status: fresh
confidence: 1.0
driven_by: [REQ-001]
tags: [auth]
---
# PRIM-002 — Auth Token
Issue a short-lived JWT upon successful authentication.
"""

_SAMPLE_MD_3 = """\
---
id: CONTR-003
type: contract
level: L3
status: stale
confidence: 0.7
driven_by: [PRIM-002]
tags: []
---
# CONTR-003 — API Contract
POST /api/v0/auth returns 200 with {token: string}.
"""


@pytest.fixture()
def tmp_spec_dir(tmp_path: pathlib.Path) -> pathlib.Path:
    """Return a temporary directory that contains three sample .md spec files."""
    (tmp_path / "REQ-001.md").write_text(_SAMPLE_MD_1, encoding="utf-8")
    (tmp_path / "PRIM-002.md").write_text(_SAMPLE_MD_2, encoding="utf-8")
    (tmp_path / "CONTR-003.md").write_text(_SAMPLE_MD_3, encoding="utf-8")
    return tmp_path


# ---------------------------------------------------------------------------
# sample_nodes / sample_edges — plain dicts for graph unit tests
# ---------------------------------------------------------------------------


@pytest.fixture()
def sample_nodes() -> list[dict]:
    return [
        {"id": "REQ-001", "status": "fresh", "driven_by": []},
        {"id": "PRIM-002", "status": "fresh", "driven_by": ["REQ-001"]},
        {"id": "CONTR-003", "status": "stale", "driven_by": ["PRIM-002"]},
    ]


@pytest.fixture()
def sample_edges() -> list[dict]:
    return [
        {
            "id": "e1",
            "source_node_id": "REQ-001",
            "target_node_id": "PRIM-002",
            "edge_type": "drives",
            "confidence": 1.0,
            "impact_weight": 1.0,
            "evidence": None,
        },
        {
            "id": "e2",
            "source_node_id": "PRIM-002",
            "target_node_id": "CONTR-003",
            "edge_type": "drives",
            "confidence": 1.0,
            "impact_weight": 0.8,
            "evidence": None,
        },
    ]


# ---------------------------------------------------------------------------
# test_client — FastAPI TestClient backed by an in-memory SQLite database
# ---------------------------------------------------------------------------


@pytest.fixture()
def test_client(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """
    Provide a FastAPI TestClient that:
    - uses a per-test in-memory SQLite URL (file-based in tmp_path to support
      SQLAlchemy's check_same_thread workaround)
    - overrides the get_db dependency to use the test engine
    - sets ANTHROPIC_API_KEY to an empty string so LLMClient is not created
    - cleans up the DB file after the test
    """
    db_path = tmp_path / "test_primer.db"
    db_url = f"sqlite:///{db_path}"

    # Patch env before importing main so DATABASE_URL is picked up
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")

    # Build a test engine and create tables
    test_engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(test_engine)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Import app after patching env
    from app.backend.main import app

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client

    # Cleanup
    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()
