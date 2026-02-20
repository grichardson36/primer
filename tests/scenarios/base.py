"""
tests/scenarios/base.py — Abstract base class for all SCEN-NNN scenario tests.

Every behavioral scenario test extends ScenarioTest and implements:
  - scenario_id: str       e.g. "SCEN-007"
  - scenario_name: str     e.g. "All Atomics Rejected"
  - given(page, context)   → sets up the precondition state
  - when(page)             → performs the user actions
  - then_checks(page)      → returns list of ThenCheck results

The base class handles:
  - App startup via Playwright
  - LLM twin activation
  - Result recording to logs/test-results/
  - PASS/FAIL aggregation

Usage:
    class TestScen007(ScenarioTest):
        scenario_id = "SCEN-007"
        scenario_name = "All Atomics Rejected"

        def given(self, page, context):
            # navigate to precondition state

        def when(self, page):
            # perform user actions

        def then_checks(self, page) -> list[ThenCheck]:
            return [
                ThenCheck("proposal marked fully_rejected",
                          self.assert_proposal_status(page, "fully_rejected")),
                ThenCheck("no files written to disk",
                          not self.files_written_since_given),
                ...
            ]
"""

from __future__ import annotations
import os
import shutil
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pytest
from playwright.sync_api import Page, BrowserContext

from tests.scenarios.reporter import ScenarioReporter


@dataclass
class ThenCheck:
    """A single verifiable Then condition from a scenario."""
    description: str
    passed: bool
    detail: str = ""


@dataclass
class ScenarioResult:
    scenario_id: str
    scenario_name: str
    timestamp: str
    status: str          # "PASS" | "FAIL" | "ERROR"
    then_checks: list[ThenCheck] = field(default_factory=list)
    error: str = ""


class ScenarioTest:
    """
    Abstract base for Playwright-driven behavioral scenario tests.

    Subclasses must set:
        scenario_id: str
        scenario_name: str

    Subclasses must implement:
        given(page, context) -> None
        when(page) -> None
        then_checks(page) -> list[ThenCheck]

    The test runner calls run_scenario() which orchestrates the full flow
    and writes results via ScenarioReporter.
    """

    scenario_id: str = "SCEN-000"
    scenario_name: str = "Unnamed Scenario"

    # Set in given(); used by then_checks to detect unexpected file writes
    _spec_dir: str = ""
    _files_at_given: set[str] = field(default_factory=set)

    def snapshot_files(self, spec_dir: str) -> set[str]:
        """Snapshot all .md files in spec_dir with their modification times."""
        result = set()
        for root, _, files in os.walk(spec_dir):
            for f in files:
                if f.endswith(".md"):
                    path = os.path.join(root, f)
                    result.add(f"{path}:{os.path.getmtime(path):.3f}")
        return result

    @property
    def files_written_since_given(self) -> bool:
        """True if any .md file in the spec dir was written after given() ran."""
        if not self._spec_dir:
            return False
        current = self.snapshot_files(self._spec_dir)
        return bool(current - self._files_at_given)

    def given(self, page: Page, context: BrowserContext) -> None:
        """Establish the scenario precondition state. Must be implemented."""
        raise NotImplementedError

    def when(self, page: Page) -> None:
        """Perform the user actions described in When. Must be implemented."""
        raise NotImplementedError

    def then_checks(self, page: Page) -> list[ThenCheck]:
        """
        Return a list of ThenCheck results for each Then condition.
        Must be implemented.
        """
        raise NotImplementedError

    def run_scenario(self, page: Page, context: BrowserContext) -> ScenarioResult:
        """
        Execute Given → When → Then and record results.
        Called by the pytest test method.
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        checks: list[ThenCheck] = []
        error = ""

        try:
            self.given(page, context)
            self.when(page)
            checks = self.then_checks(page)
        except Exception as e:
            error = str(e)

        all_passed = bool(checks) and all(c.passed for c in checks) and not error
        status = "PASS" if all_passed else ("ERROR" if error else "FAIL")

        result = ScenarioResult(
            scenario_id=self.scenario_id,
            scenario_name=self.scenario_name,
            timestamp=timestamp,
            status=status,
            then_checks=checks,
            error=error,
        )

        ScenarioReporter.write(result)
        return result

    # ------------------------------------------------------------------
    # Shared assertion helpers (available to all scenario subclasses)
    # ------------------------------------------------------------------

    def wait_for_chat_message(self, page: Page, role: str, contains: str, timeout: int = 5000):
        """Wait for a chat message with given role containing given text."""
        selector = f"[data-role='{role}']:has-text('{contains}')"
        page.wait_for_selector(selector, timeout=timeout)

    def wait_for_node_status(self, page: Page, node_id: str, status: str, timeout: int = 3000):
        """Wait for a graph node to reach a specific status."""
        selector = f"[data-node-id='{node_id}'][data-status='{status}']"
        page.wait_for_selector(selector, timeout=timeout)

    def is_button_enabled(self, page: Page, label: str) -> bool:
        """Check if a button with given label is enabled."""
        btn = page.locator(f"button:has-text('{label}')").first
        return btn.is_enabled()

    def is_button_visible(self, page: Page, label: str) -> bool:
        """Check if a button with given label is visible."""
        btn = page.locator(f"button:has-text('{label}')").first
        return btn.is_visible()
