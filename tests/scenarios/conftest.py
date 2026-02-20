"""
tests/scenarios/conftest.py — Playwright fixtures for scenario (E2E) tests.

Provides a running app instance (backend + frontend) with the LLM twin active.
Individual scenario tests use the fixtures here to get a live page.
"""

import os
import subprocess
import time
import shutil
import pytest
from playwright.sync_api import sync_playwright, Page, BrowserContext


FRONTEND_URL = "http://localhost:5174"   # Vite test port (different from dev :5173)
BACKEND_PORT = 8002                      # Test port (different from dev :8000)
BACKEND_URL = f"http://localhost:{BACKEND_PORT}"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """
    Start the full app (backend + frontend) with LLM twin.
    One instance per test module. Yields (backend_url, frontend_url, spec_dir).

    Each scenario module picks its fixture spec dir in its own setup.
    """
    spec_dir = tmp_path_factory.mktemp("scenario_specs")

    env = {
        **os.environ,
        "WATCHED_PATHS": str(spec_dir),
        "DATABASE_URL": f"sqlite:///{spec_dir}/primer_test.db",
        "LLM_TWIN_MODE": "true",
        "ANTHROPIC_API_KEY": "sk-ant-test-twin-000",
    }

    root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

    backend = subprocess.Popen(
        ["uvicorn", "app.backend.main:app",
         "--host", "127.0.0.1", "--port", str(BACKEND_PORT)],
        env=env, cwd=root,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    frontend = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", "5174"],
        env={**env, "VITE_API_BASE": BACKEND_URL},
        cwd=os.path.join(root, "app", "frontend"),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # Wait for both services
    import requests
    for _ in range(30):
        try:
            requests.get(f"{BACKEND_URL}/health", timeout=1)
            break
        except Exception:
            time.sleep(0.5)
    else:
        backend.terminate()
        frontend.terminate()
        pytest.fail("Backend did not start in time")

    time.sleep(2)  # Give Vite time to finish HMR init

    yield {"backend": BACKEND_URL, "frontend": FRONTEND_URL, "spec_dir": str(spec_dir)}

    backend.terminate()
    frontend.terminate()
    backend.wait(timeout=5)
    frontend.wait(timeout=5)


@pytest.fixture(scope="function")
def page_fresh(app):
    """
    Playwright page with a fresh browser context per test function.
    Navigates to the frontend URL and waits for the graph to be visible.
    """
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context: BrowserContext = browser.new_context()
        page: Page = context.new_page()
        page.goto(app["frontend"])
        # Wait for the graph canvas to be present (app loaded)
        page.wait_for_selector("[data-testid='graph-canvas']", timeout=10000)
        yield page, context
        context.close()
        browser.close()


@pytest.fixture(scope="function")
def install_fixture_files(app):
    """
    Factory fixture: copy a named fixture set into the scenario spec dir.
    Usage in a test: install_fixture_files("base_3node")
    """
    def _install(fixture_name: str):
        fixture_src = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "fixtures", "spec_files", fixture_name
        )
        for fname in os.listdir(fixture_src):
            shutil.copy(
                os.path.join(fixture_src, fname),
                app["spec_dir"]
            )
    return _install
