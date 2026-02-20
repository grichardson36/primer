"""
tests/conftest.py — Shared pytest fixtures for all test types.

Every test module inherits these. Scenario tests use the extended
fixtures in tests/scenarios/conftest.py on top of these.
"""

import os
import shutil
import subprocess
import tempfile
import time
import pytest
import requests


# ---------------------------------------------------------------------------
# LLM Twin
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session", autouse=False)
def llm_twin():
    """
    Activate the LLM twin: deterministic, no real API calls.

    Sets ENV=TWIN so that llm_client.py returns preset responses
    for known input hashes (see level3_draft.md §4.3.4 Twin Spec).

    Usage: include `llm_twin` as a parameter in any test that exercises
    LLM-dependent code paths.
    """
    os.environ["LLM_TWIN_MODE"] = "true"
    original_key = os.environ.get("ANTHROPIC_API_KEY")
    os.environ["ANTHROPIC_API_KEY"] = "sk-ant-test-twin-key-000"
    yield
    os.environ.pop("LLM_TWIN_MODE", None)
    if original_key:
        os.environ["ANTHROPIC_API_KEY"] = original_key
    else:
        os.environ.pop("ANTHROPIC_API_KEY", None)


@pytest.fixture(scope="session")
def twin_fail_401():
    """Inject a 401 response from the LLM twin."""
    os.environ["LLM_TWIN_MODE"] = "true"
    os.environ["LLM_TWIN_FAIL"] = "401"
    yield
    os.environ.pop("LLM_TWIN_MODE", None)
    os.environ.pop("LLM_TWIN_FAIL", None)


@pytest.fixture(scope="session")
def twin_fail_429():
    """Inject a 429 response from the LLM twin."""
    os.environ["LLM_TWIN_MODE"] = "true"
    os.environ["LLM_TWIN_FAIL"] = "429"
    yield
    os.environ.pop("LLM_TWIN_MODE", None)
    os.environ.pop("LLM_TWIN_FAIL", None)


# ---------------------------------------------------------------------------
# Temporary spec directories
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_spec_dir():
    """
    Empty temporary directory for a fresh spec environment.
    Cleaned up after each test.
    """
    d = tempfile.mkdtemp(prefix="primer_test_")
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def spec_dir_3node(tmp_spec_dir):
    """
    Temporary spec dir pre-populated with 3 nodes and 2 edges.
    REQ-001 depends_on PRIM-002; PRIM-002 depends_on CONTR-003.
    Matches the base_3node fixture files in tests/fixtures/spec_files/base_3node/.
    """
    fixture_src = os.path.join(os.path.dirname(__file__), "fixtures", "spec_files", "base_3node")
    for fname in os.listdir(fixture_src):
        shutil.copy(os.path.join(fixture_src, fname), tmp_spec_dir)
    return tmp_spec_dir


@pytest.fixture
def spec_dir_chain_abc(tmp_spec_dir):
    """
    Temporary spec dir with chain A→B→C (for circular dependency tests).
    """
    fixture_src = os.path.join(os.path.dirname(__file__), "fixtures", "spec_files", "chain_abc")
    for fname in os.listdir(fixture_src):
        shutil.copy(os.path.join(fixture_src, fname), tmp_spec_dir)
    return tmp_spec_dir


@pytest.fixture
def spec_dir_single(tmp_spec_dir):
    """
    Temporary spec dir with a single node (minimal valid graph).
    """
    fixture_src = os.path.join(os.path.dirname(__file__), "fixtures", "spec_files", "single_node")
    for fname in os.listdir(fixture_src):
        shutil.copy(os.path.join(fixture_src, fname), tmp_spec_dir)
    return tmp_spec_dir


# ---------------------------------------------------------------------------
# App server (backend)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def backend_server(tmp_path_factory, llm_twin):
    """
    Start the FastAPI backend server for integration/E2E tests.
    Yields the base URL. Stops the server after the module completes.

    Scope is module-level: one server per test module, not per test.
    """
    spec_dir = tmp_path_factory.mktemp("spec")
    # Copy base_3node fixtures in by default; individual tests can add files
    fixture_src = os.path.join(os.path.dirname(__file__), "fixtures", "spec_files", "base_3node")
    for fname in os.listdir(fixture_src):
        shutil.copy(os.path.join(fixture_src, fname), spec_dir)

    env = {
        **os.environ,
        "WATCHED_PATHS": str(spec_dir),
        "DATABASE_URL": f"sqlite:///{spec_dir}/primer_test.db",
        "LLM_TWIN_MODE": "true",
    }

    proc = subprocess.Popen(
        ["uvicorn", "app.backend.main:app", "--host", "127.0.0.1", "--port", "8001"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Wait for server to be ready
    base_url = "http://127.0.0.1:8001"
    for _ in range(20):
        try:
            requests.get(f"{base_url}/health", timeout=1)
            break
        except Exception:
            time.sleep(0.5)
    else:
        proc.terminate()
        pytest.fail("Backend server did not start within 10 seconds")

    yield base_url

    proc.terminate()
    proc.wait(timeout=5)
