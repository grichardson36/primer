"""Integration tests for GET /api/v0/startup."""

import pathlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.backend.db.models import Base
from app.backend.db.session import get_db

# ---------------------------------------------------------------------------
# Sample spec content
# ---------------------------------------------------------------------------

_MD_A = """\
---
id: REQ-001
type: requirement
level: L2
status: fresh
confidence: 1.0
driven_by: []
tags: []
---
# REQ-001
First requirement.
"""

_MD_B = """\
---
id: PRIM-002
type: primitive
level: L2
status: fresh
confidence: 1.0
driven_by: [REQ-001]
tags: []
---
# PRIM-002
A primitive driven by REQ-001.
"""


# ---------------------------------------------------------------------------
# Fixture: isolated test client with its own SQLite DB and WATCHED_PATHS env
# ---------------------------------------------------------------------------


@pytest.fixture()
def startup_client(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """TestClient with in-memory-style SQLite, no real LLM, and WATCHED_PATHS
    pointing to a tmp directory with two sample .md files."""
    spec_dir = tmp_path / "specs"
    spec_dir.mkdir()
    (spec_dir / "REQ-001.md").write_text(_MD_A, encoding="utf-8")
    (spec_dir / "PRIM-002.md").write_text(_MD_B, encoding="utf-8")

    db_path = tmp_path / "test_startup.db"
    db_url = f"sqlite:///{db_path}"

    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("WATCHED_PATHS", str(spec_dir))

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

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture()
def empty_dir_client(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """TestClient pointing WATCHED_PATHS at an empty directory."""
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    db_path = tmp_path / "test_startup_empty.db"
    db_url = f"sqlite:///{db_path}"

    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("WATCHED_PATHS", str(empty_dir))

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

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_startup_first_run(startup_client: TestClient) -> None:
    """First call to /startup with 2 .md files returns a well-formed response
    with non-empty nodes list."""
    response = startup_client.get("/api/v0/startup")

    assert response.status_code == 200
    data = response.json()

    # Required top-level keys
    assert "nodes" in data
    assert "edges" in data
    assert "health" in data
    assert "changed_files" in data

    # Should have discovered both .md files
    assert len(data["nodes"]) >= 2

    # Health must be a float in [0, 1]
    assert isinstance(data["health"], float)
    assert 0.0 <= data["health"] <= 1.0


def test_startup_no_md_files(empty_dir_client: TestClient) -> None:
    """Startup with an empty directory returns nodes == [] without raising."""
    response = empty_dir_client.get("/api/v0/startup")

    assert response.status_code == 200
    data = response.json()

    assert data["nodes"] == []
