"""
QA Test: API Health + Node/Tray Interaction
Playwright sync API, headless Chromium
Tests: Part 1 (API), Part 2 (Graph canvas), Part 3 (DOM audit)
"""

import json
import sys
import time
import requests
from playwright.sync_api import sync_playwright, Page, expect

FRONTEND = "http://localhost:5173"
BACKEND  = "http://localhost:8000"
RESULTS  = []


def record(label: str, status: str, detail: str = ""):
    icon = {"PASS": "[PASS]", "FAIL": "[FAIL]", "WARN": "[WARN]", "INFO": "[INFO]"}[status]
    line = f"{icon}  {label}"
    if detail:
        line += f"\n         {detail}"
    RESULTS.append((status, label, detail))
    print(line)


# ─────────────────────────────────────────────────────────────────────────────
# PART 1 — API endpoint health
# ─────────────────────────────────────────────────────────────────────────────

def test_api_health():
    print("\n" + "="*70)
    print("PART 1 — API Endpoint Health")
    print("="*70)

    # --- GET /api/v0/nodes ---
    try:
        r = requests.get(f"{BACKEND}/api/v0/nodes", timeout=10)
        if r.status_code == 200:
            data = r.json()
            has_nodes  = "nodes"  in data
            has_edges  = "edges"  in data
            has_health = "health" in data
            if has_nodes and has_edges and has_health:
                record("GET /api/v0/nodes → 200 + {nodes,edges,health}", "PASS",
                       f"nodes={len(data['nodes'])}, edges={len(data['edges'])}, health={data['health']}")
            else:
                missing = [k for k in ("nodes","edges","health") if k not in data]
                record("GET /api/v0/nodes shape", "FAIL", f"Missing keys: {missing}")
        else:
            record("GET /api/v0/nodes → 200", "FAIL", f"Got {r.status_code}")
    except Exception as e:
        record("GET /api/v0/nodes", "FAIL", str(e))

    # --- GET /api/v0/startup ---
    try:
        r = requests.get(f"{BACKEND}/api/v0/startup", timeout=30)
        if r.status_code == 200:
            data = r.json()
            record("GET /api/v0/startup → 200", "PASS", f"Response keys: {list(data.keys()) if isinstance(data, dict) else str(data)[:120]}")
        else:
            record("GET /api/v0/startup → 200", "FAIL", f"Got {r.status_code}: {r.text[:200]}")
    except Exception as e:
        record("GET /api/v0/startup", "FAIL", str(e))

    # --- Check: startup actually populated nodes ---
    try:
        r = requests.get(f"{BACKEND}/api/v0/nodes", timeout=10)
        if r.status_code == 200:
            data = r.json()
            node_count = len(data.get("nodes", []))
            if node_count > 0:
                record("Startup populates graph nodes from ./docs", "PASS",
                       f"{node_count} nodes found after /startup call")
                # Sample a few node types
                types = list({n.get("type","?") for n in data["nodes"]})
                levels = list({n.get("level","?") for n in data["nodes"]})
                print(f"         Node types seen: {types[:8]}")
                print(f"         Node levels seen: {levels[:8]}")
            else:
                record("Startup populates graph nodes from ./docs", "WARN",
                       "0 nodes returned — /startup may not have scanned ./docs")
    except Exception as e:
        record("Post-startup node count check", "FAIL", str(e))

    # --- GET /api/v0/settings ---
    try:
        r = requests.get(f"{BACKEND}/api/v0/settings", timeout=10)
        if r.status_code == 200:
            data = r.json()
            has_api_key = "api_key_configured" in data
            has_paths   = "watched_paths" in data
            if has_api_key and has_paths:
                record("GET /api/v0/settings → 200 + {api_key_configured,watched_paths}", "PASS",
                       f"api_key_configured={data['api_key_configured']}, watched_paths={data.get('watched_paths')}")
            else:
                missing = [k for k in ("api_key_configured","watched_paths") if k not in data]
                record("GET /api/v0/settings shape", "WARN", f"Missing expected keys: {missing}. Got: {list(data.keys())}")
        else:
            record("GET /api/v0/settings → 200", "FAIL", f"Got {r.status_code}: {r.text[:200]}")
    except Exception as e:
        record("GET /api/v0/settings", "FAIL", str(e))

    # --- POST /api/v0/chat (no body) → expect 200 or 422 ---
    try:
        r = requests.post(f"{BACKEND}/api/v0/chat", timeout=10)
        if r.status_code in (200, 422):
            record(f"POST /api/v0/chat (no body) → {r.status_code} (200 or 422 acceptable)", "PASS",
                   f"Response: {r.text[:120]}")
        else:
            record("POST /api/v0/chat (no body)", "WARN",
                   f"Expected 200 or 422, got {r.status_code}: {r.text[:120]}")
    except Exception as e:
        record("POST /api/v0/chat", "FAIL", str(e))


# ─────────────────────────────────────────────────────────────────────────────
# PART 2 — Graph canvas interaction
# ─────────────────────────────────────────────────────────────────────────────

def test_graph_canvas(page: Page):
    print("\n" + "="*70)
    print("PART 2 — Graph Canvas Interaction")
    print("="*70)

    console_errors = []
    page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda err: console_errors.append(f"[pageerror] {err}"))

    # 1. Load page, wait for networkidle
    print("\n  Loading frontend...")
    page.goto(FRONTEND, timeout=30000)
    page.wait_for_load_state("networkidle", timeout=30000)
    time.sleep(2)  # allow React rendering

    # Screenshot 1
    page.screenshot(path="/tmp/tray-01-graph.png", full_page=True)
    record("Screenshot saved: /tmp/tray-01-graph.png", "INFO")

    # 2. Inspect canvas area
    # React Flow root
    rf_viewport = page.query_selector(".react-flow__viewport")
    rf_pane     = page.query_selector(".react-flow__pane")
    rf_nodes    = page.query_selector_all(".react-flow__node")
    rf_wrapper  = page.query_selector(".react-flow")

    if rf_wrapper:
        record("React Flow root (.react-flow) present", "PASS")
    else:
        record("React Flow root (.react-flow) present", "FAIL", "Could not find .react-flow in DOM")

    if rf_viewport:
        record("React Flow viewport (.react-flow__viewport) present", "PASS")
    else:
        record("React Flow viewport present", "WARN", "No .react-flow__viewport found")

    node_count = len(rf_nodes)
    if node_count > 0:
        record(f"React Flow nodes rendered", "PASS", f"{node_count} node(s) found in canvas")
    else:
        record("React Flow nodes rendered", "WARN",
               "No .react-flow__node elements — graph may be empty or still loading")

    # List node types / data-ids if present
    if rf_nodes:
        node_ids = []
        for n in rf_nodes[:10]:
            nid = n.get_attribute("data-id") or n.get_attribute("id") or "(no id)"
            node_ids.append(nid)
        print(f"         Sample node IDs: {node_ids}")

    # 3. Try clicking a node if any exist
    tray_opened = False
    clicked_node_label = None
    if rf_nodes:
        first_node = rf_nodes[0]
        # Try to get some label info before clicking
        label_el = first_node.query_selector("[class*='label'], [class*='title'], h3, h4, span")
        clicked_node_label = label_el.inner_text().strip()[:60] if label_el else "(label n/a)"
        print(f"\n  Clicking first node: {clicked_node_label}")
        first_node.click()
        page.wait_for_timeout(1000)  # wait for tray animation

        # Check if Tray slid in — look for common tray indicators
        tray_selectors = [
            "[class*='tray']",
            "[class*='Tray']",
            "[class*='panel']",
            "[class*='sidebar']",
            "[class*='drawer']",
            "[class*='detail']",
        ]
        for sel in tray_selectors:
            el = page.query_selector(sel)
            if el and el.is_visible():
                tray_opened = True
                record("Tray slides in on node click", "PASS",
                       f"Tray element found via selector: '{sel}'")
                break

        if not tray_opened:
            # Try a broader check — did any new element appear?
            record("Tray slides in on node click", "WARN",
                   "Could not detect tray element with known selectors — see screenshot")
    else:
        record("Node click (skipped — no nodes)", "WARN", "Graph appears empty")

    # Screenshot 2 (after click / tray attempt)
    page.screenshot(path="/tmp/tray-02-tray.png", full_page=True)
    record("Screenshot saved: /tmp/tray-02-tray.png", "INFO")

    # 4. Check tray contents if tray opened
    if tray_opened:
        # Use JS evaluation for robust tab text extraction
        tabs_found = page.evaluate("""
        () => {
            const candidates = [
                ...document.querySelectorAll('[role="tab"]'),
                ...document.querySelectorAll('button'),
            ];
            const texts = [];
            for (const el of candidates) {
                const txt = (el.innerText || '').trim();
                if (txt && txt.length < 40) texts.push(txt);
            }
            return [...new Set(texts)].slice(0, 15);
        }
        """)
        print(f"         All button/tab texts visible: {tabs_found}")

        expected_tabs = {"Markdown", "Diagram", "Log"}
        found_tab_set = set(tabs_found)
        if expected_tabs & found_tab_set:
            record("Tray tabs (Markdown/Diagram/Log)", "PASS",
                   f"Tabs visible: {[t for t in tabs_found if t in expected_tabs]}")
        elif tabs_found:
            record("Tray tabs", "WARN",
                   f"Buttons found but none match Markdown/Diagram/Log: {tabs_found}")
        else:
            record("Tray tabs", "WARN", "No tab/button elements detected in tray")

        # Tray full text content (first 600 chars)
        tray_text = page.evaluate("""
        () => {
            const tray = document.querySelector('[class*="tray"], [class*="Tray"], [class*="panel"], [class*="Panel"]');
            return tray ? tray.innerText.trim().slice(0, 600) : null;
        }
        """)
        if tray_text:
            print(f"\n  --- Tray text content (first 600 chars) ---")
            for line in tray_text.split('\n'):
                print(f"  | {line}")

        # Node metadata — use JS to safely extract
        meta_texts = page.evaluate("""
        () => {
            const els = [...document.querySelectorAll('dt, dd, [class*="meta"], [class*="type"], [class*="label"]')];
            return els.slice(0, 10).map(el => (el.innerText || '').trim()).filter(t => t && t.length < 100);
        }
        """)
        if meta_texts:
            record("Node metadata in tray", "PASS", f"Sample: {meta_texts[:6]}")
        else:
            record("Node metadata in tray", "WARN", "No obvious metadata elements found")

    # 5. Click canvas to close tray
    print("\n  Clicking canvas to close tray...")
    pane = page.query_selector(".react-flow__pane")
    if pane:
        pane.click()
        page.wait_for_timeout(800)
        record("Clicked canvas pane to close tray", "INFO")
    else:
        page.mouse.click(100, 300)
        page.wait_for_timeout(800)
        record("Clicked canvas (fallback coords) to close tray", "INFO")

    page.screenshot(path="/tmp/tray-03-closed.png", full_page=True)
    record("Screenshot saved: /tmp/tray-03-closed.png", "INFO")

    return console_errors


# ─────────────────────────────────────────────────────────────────────────────
# PART 3 — DOM structure audit
# ─────────────────────────────────────────────────────────────────────────────

def test_dom_audit(page: Page, console_errors: list):
    print("\n" + "="*70)
    print("PART 3 — DOM Structure Audit")
    print("="*70)

    # Major sections
    sections = {}
    candidates = {
        "Header/Navbar":    ["header", "nav", "[class*='header']", "[class*='nav']", "[class*='Header']"],
        "Graph canvas":     [".react-flow", "[class*='graph']", "[class*='canvas']"],
        "Sidebar/Tray":     ["[class*='tray']", "[class*='sidebar']", "[class*='panel']"],
        "Health score":     ["[class*='health']", "[class*='score']", "[class*='Health']"],
        "Settings panel":   ["[class*='setting']", "[class*='config']"],
        "Error boundary":   ["[class*='error']", "[class*='Error']", "[class*='boundary']"],
        "Loading spinner":  ["[class*='load']", "[class*='spin']", "[class*='Loader']"],
        "Chat/LLM panel":   ["[class*='chat']", "[class*='llm']", "[class*='Chat']"],
    }
    for label, sels in candidates.items():
        for sel in sels:
            el = page.query_selector(sel)
            if el:
                sections[label] = sel
                break

    print("\n  Major sections found:")
    for lbl, sel in sections.items():
        print(f"    [FOUND] {lbl}  via '{sel}'")
    for lbl in candidates:
        if lbl not in sections:
            print(f"    [--]    {lbl}  (not detected)")

    # Check for error boundaries triggered
    body_text = page.evaluate("() => document.body.innerText")
    error_phrases = [
        "Something went wrong",
        "Error boundary",
        "Uncaught Error",
        "Cannot read properties",
        "is not a function",
        "is not defined",
    ]
    triggered_errors = [p for p in error_phrases if p.lower() in body_text.lower()]
    if triggered_errors:
        record("Error boundaries", "FAIL", f"Error text found in UI: {triggered_errors}")
    else:
        record("Error boundaries", "PASS", "No common error-boundary phrases found in page text")

    # Check for "undefined" or "NaN" visible in UI
    visible_undefined = "undefined" in body_text
    visible_nan       = "NaN" in body_text
    if visible_undefined:
        record("'undefined' visible in UI", "WARN",
               "The text 'undefined' appears somewhere in the rendered page")
    else:
        record("'undefined' visible in UI", "PASS", "Not found")
    if visible_nan:
        record("'NaN' visible in UI", "WARN",
               "The text 'NaN' appears somewhere in the rendered page")
    else:
        record("'NaN' visible in UI", "PASS", "Not found")

    # Health score
    health_el = page.query_selector("[class*='health'], [class*='Health'], [class*='score'], [class*='Score']")
    if health_el:
        hs_text = health_el.inner_text().strip()
        # Try to parse a number
        import re
        nums = re.findall(r'\d+\.?\d*', hs_text)
        if nums:
            record("Health score value", "PASS", f"Visible text: '{hs_text}' — numeric value detected: {nums}")
        else:
            record("Health score value", "WARN", f"Health element found but no number parsed: '{hs_text}'")
    else:
        record("Health score element", "WARN", "No health/score element found in DOM")

    # Console errors
    print("\n  Console errors captured during session:")
    if console_errors:
        for err in console_errors[:20]:
            print(f"    {err}")
        record("Browser console errors", "WARN" if len(console_errors) < 5 else "FAIL",
               f"{len(console_errors)} error(s) captured — see above")
    else:
        record("Browser console errors", "PASS", "No console errors captured")

    # Full top-level DOM skeleton
    print("\n  Top-level DOM skeleton (body > children):")
    skeleton = page.evaluate("""
    () => {
        const children = [...document.body.children];
        return children.map(el => {
            const id = el.id ? '#' + el.id : '';
            const cls = el.className ? '.' + el.className.split(' ').slice(0, 3).join('.') : '';
            return el.tagName.toLowerCase() + id + cls;
        });
    }
    """)
    for s in skeleton:
        print(f"    {s}")

    # Deeper: first div's children (usually the React root)
    print("\n  React root children (first level inside #root or first div):")
    deep = page.evaluate("""
    () => {
        const root = document.getElementById('root') || document.body.firstElementChild;
        if (!root) return ['(no root found)'];
        return [...root.querySelectorAll(':scope > *, :scope > * > *')].slice(0, 20).map(el => {
            const id = el.id ? '#' + el.id : '';
            const cls = el.className ? '.' + String(el.className).split(' ').slice(0, 2).join('.') : '';
            const txt = el.innerText ? el.innerText.trim().slice(0, 40) : '';
            return el.tagName.toLowerCase() + id + cls + (txt ? ` "${txt}"` : '');
        });
    }
    """)
    for d in deep:
        print(f"    {d}")


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────────────────────────────────────

def print_summary():
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    passes  = [r for r in RESULTS if r[0] == "PASS"]
    fails   = [r for r in RESULTS if r[0] == "FAIL"]
    warns   = [r for r in RESULTS if r[0] == "WARN"]
    infos   = [r for r in RESULTS if r[0] == "INFO"]
    print(f"  PASS: {len(passes)}")
    print(f"  FAIL: {len(fails)}")
    print(f"  WARN: {len(warns)}")
    print(f"  INFO: {len(infos)}")
    if fails:
        print("\n  Failures:")
        for _, label, detail in fails:
            print(f"    [FAIL] {label}")
            if detail:
                print(f"           {detail}")
    if warns:
        print("\n  Warnings:")
        for _, label, detail in warns:
            print(f"    [WARN] {label}")
            if detail:
                print(f"           {detail}")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print("primer QA — API Health + Node/Tray Interaction")
    print(f"Frontend: {FRONTEND}  |  Backend: {BACKEND}")
    print("="*70)

    # Part 1 — pure HTTP, no browser needed
    test_api_health()

    # Parts 2 & 3 — browser
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page    = context.new_page()

        console_errors = test_graph_canvas(page)
        test_dom_audit(page, console_errors)

        browser.close()

    print_summary()


if __name__ == "__main__":
    main()
