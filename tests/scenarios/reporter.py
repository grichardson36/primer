"""
tests/scenarios/reporter.py — Writes scenario test results to logs/test-results/.

Result format (JSON):
{
  "scenario": "SCEN-007",
  "name": "All Atomics Rejected",
  "timestamp": "2026-02-20T10:30:00Z",
  "status": "PASS",   // "PASS" | "FAIL" | "ERROR"
  "then_checks": [
    {"check": "proposal marked fully_rejected", "result": "PASS", "detail": ""},
    {"check": "no files written to disk",        "result": "PASS", "detail": ""},
    ...
  ],
  "error": ""  // populated on unexpected exception
}

Results directory: logs/test-results/
Files:            SCEN-007_2026-02-20T10-30-00Z.json
                  SCEN-007_latest.json  (always points to the most recent run)
"""

from __future__ import annotations
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

# Resolve from project root (two levels up from this file)
RESULTS_DIR = Path(__file__).parent.parent.parent / "logs" / "test-results"


class ScenarioReporter:

    @staticmethod
    def write(result) -> None:
        """Write a ScenarioResult to logs/test-results/ as JSON."""
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)

        # Sanitize timestamp for filename
        ts = re.sub(r"[:\.]", "-", result.timestamp)[:23]

        payload = {
            "scenario": result.scenario_id,
            "name": result.scenario_name,
            "timestamp": result.timestamp,
            "status": result.status,
            "then_checks": [
                {
                    "check": c.description,
                    "result": "PASS" if c.passed else "FAIL",
                    "detail": c.detail,
                }
                for c in result.then_checks
            ],
            "error": result.error,
        }

        # Timestamped file (permanent record)
        timestamped = RESULTS_DIR / f"{result.scenario_id}_{ts}.json"
        with open(timestamped, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        # Latest file (easy access for CI and dashboards)
        latest = RESULTS_DIR / f"{result.scenario_id}_latest.json"
        with open(latest, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    @staticmethod
    def summarize() -> dict:
        """
        Read all *_latest.json files and return a summary dict.
        Called by `make scenario-report` or CI post-test step.
        """
        if not RESULTS_DIR.exists():
            return {"total": 0, "pass": 0, "fail": 0, "error": 0, "scenarios": []}

        results = []
        for path in sorted(RESULTS_DIR.glob("SCEN-*_latest.json")):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            results.append(data)

        total = len(results)
        passed = sum(1 for r in results if r["status"] == "PASS")
        failed = sum(1 for r in results if r["status"] == "FAIL")
        errored = sum(1 for r in results if r["status"] == "ERROR")

        return {
            "total": total,
            "pass": passed,
            "fail": failed,
            "error": errored,
            "satisfaction": round(passed / total, 2) if total else 0.0,
            "scenarios": results,
        }

    @staticmethod
    def print_summary() -> None:
        """Print a human-readable summary to stdout."""
        s = ScenarioReporter.summarize()
        print(f"\n{'='*50}")
        print(f"Scenario Results: {s['pass']}/{s['total']} PASS")
        print(f"Satisfaction: {s['satisfaction']*100:.0f}%  (target: ≥90%)")
        print(f"{'='*50}")
        for r in s["scenarios"]:
            icon = "✓" if r["status"] == "PASS" else ("✗" if r["status"] == "FAIL" else "!")
            print(f"  {icon} {r['scenario']} — {r['name']}")
            if r["status"] != "PASS":
                for c in r["then_checks"]:
                    if c["result"] != "PASS":
                        print(f"      FAIL: {c['check']}")
                        if c["detail"]:
                            print(f"            {c['detail']}")
        print()
