"""
SCEN-001: First Spec Load + General Layout
Playwright QA test for primer web app
"""
from playwright.sync_api import sync_playwright
import json
import time
import urllib.request
import urllib.error
import os

console_msgs = []
results = []

# Use Windows temp directory for screenshots
SCREENSHOT_DIR = os.environ.get("TEMP", "C:\\Users\\grant\\AppData\\Local\\Temp")

def check(name, passed, evidence="", warn=False):
    status = "WARN" if warn else ("PASS" if passed else "FAIL")
    results.append({"check": name, "status": status, "evidence": evidence})
    print(f"[{status}] {name}")
    if evidence:
        print(f"       Evidence: {evidence}")

def api_get(url):
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        return e.code, body
    except Exception as ex:
        return None, str(ex)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 900})

    # Capture console messages
    page.on("console", lambda msg: console_msgs.append(f"[{msg.type}] {msg.text}"))
    page.on("pageerror", lambda err: console_msgs.append(f"[pageerror] {err}"))

    print("\n=== Navigating to http://localhost:5173 ===")
    page.goto("http://localhost:5173")
    page.wait_for_load_state("networkidle")
    time.sleep(1)  # extra settle time

    # Screenshot 1: initial load
    ss1 = os.path.join(SCREENSHOT_DIR, "scen001-01-initial.png")
    page.screenshot(path=ss1, full_page=True)
    print(f"Screenshot saved: {ss1}")

    # ------------------------------------------------------------------
    # CHECK 1: Toolbar visible + contains "primer"
    # ------------------------------------------------------------------
    toolbar_selectors = [
        "header", "nav", "[data-testid='toolbar']", ".toolbar",
        "#toolbar", "[class*='toolbar']", "[class*='Toolbar']",
        "[class*='header']", "[class*='Header']", "[class*='nav']",
        "[class*='Nav']", "[class*='topbar']", "[class*='Topbar']",
        "[class*='top-bar']", "[class*='app-bar']"
    ]
    toolbar_found = False
    toolbar_el = None
    toolbar_sel_used = ""
    for sel in toolbar_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                toolbar_found = True
                toolbar_el = el
                toolbar_sel_used = sel
                break
        except Exception:
            pass

    primer_in_toolbar = False
    toolbar_text = ""
    if toolbar_found and toolbar_el:
        try:
            toolbar_text = toolbar_el.inner_text()
            primer_in_toolbar = "primer" in toolbar_text.lower()
        except Exception:
            pass

    # Also check entire page text for "primer"
    page_text = ""
    try:
        page_text = page.inner_text("body")
    except Exception:
        pass
    primer_in_page = "primer" in page_text.lower()

    if toolbar_found and primer_in_toolbar:
        check("Toolbar visible + contains 'primer'", True,
              f"Toolbar found via '{toolbar_sel_used}', text snippet: '{toolbar_text[:80].strip()}'")
    elif toolbar_found and not primer_in_toolbar:
        check("Toolbar visible + contains 'primer'", False,
              f"Toolbar element found via '{toolbar_sel_used}' but 'primer' not in text. Text: '{toolbar_text[:80].strip()}'")
    elif not toolbar_found and primer_in_page:
        check("Toolbar visible + contains 'primer'", False,
              f"No toolbar element found, but 'primer' appears in page body. Page text: '{page_text[:120].strip()}'",
              warn=True)
    else:
        check("Toolbar visible + contains 'primer'", False,
              f"No toolbar element found. Page text snippet: '{page_text[:120].strip()}'")

    # ------------------------------------------------------------------
    # CHECK 2: Health score visible
    # ------------------------------------------------------------------
    health_selectors = [
        "[data-testid='health-score']", "[data-testid='healthScore']",
        ".health-score", "#health-score",
        "[class*='health']", "[class*='Health']",
        "[class*='score']", "[class*='Score']",
        "[aria-label*='health']", "[aria-label*='Health']",
        "[class*='metric']", "[class*='Metric']",
        "[class*='status']", "[class*='Status']"
    ]
    health_found = False
    health_text = ""
    health_sel_used = ""
    for sel in health_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                health_found = True
                health_text = el.inner_text()
                health_sel_used = sel
                break
        except Exception:
            pass

    health_in_page = any(kw in page_text.lower() for kw in ["health", "score", "healthy"])

    if health_found:
        check("Health score visible", True,
              f"Health element found via '{health_sel_used}', text: '{health_text[:60].strip()}'")
    elif health_in_page:
        check("Health score visible", False,
              f"No dedicated health element found but health-related text in page. Page: '{page_text[:120].strip()}'",
              warn=True)
    else:
        check("Health score visible", False,
              f"No health score element or health-related text found. Page text: '{page_text[:200].strip()}'")

    # ------------------------------------------------------------------
    # CHECK 3: Chat panel visible
    # ------------------------------------------------------------------
    chat_selectors = [
        "[data-testid='chat']", "[data-testid='chat-panel']",
        ".chat", ".chat-panel", "#chat", "#chat-panel",
        "[class*='chat']", "[class*='Chat']",
        "textarea",
        "input[placeholder*='ask']",
        "input[placeholder*='chat']",
        "input[placeholder*='type']",
        "input[placeholder*='message']",
        "[class*='message']", "[class*='Message']",
        "[class*='sidebar']", "[class*='Sidebar']",
        "[class*='panel']", "[class*='Panel']"
    ]
    chat_found = False
    chat_text = ""
    chat_sel_used = ""
    for sel in chat_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                chat_found = True
                try:
                    chat_text = el.inner_text()
                except Exception:
                    chat_text = f"<element: {sel}>"
                chat_sel_used = sel
                break
        except Exception:
            pass

    chat_in_page = any(kw in page_text.lower() for kw in ["chat", "ask", "message", "send", "type"])

    if chat_found:
        check("Chat panel visible", True,
              f"Chat element found via '{chat_sel_used}', text: '{chat_text[:60].strip()}'")
    elif chat_in_page:
        check("Chat panel visible", False,
              f"No chat panel element found but chat-related text in page. Page: '{page_text[:120].strip()}'",
              warn=True)
    else:
        check("Chat panel visible", False,
              f"No chat panel element or chat-related text found. Page text: '{page_text[:200].strip()}'")

    # ------------------------------------------------------------------
    # CHECK 4: Graph canvas element present
    # ------------------------------------------------------------------
    graph_selectors = [
        ".react-flow", "[class*='react-flow']",
        "canvas",
        "[data-testid='graph']", "[data-testid='canvas']",
        ".graph", "#graph",
        "[class*='graph']", "[class*='Graph']",
        "[class*='flow']", "[class*='Flow']",
        "[class*='canvas']", "[class*='Canvas']",
        "svg"
    ]
    graph_found = False
    graph_sel_found = ""
    for sel in graph_selectors:
        try:
            el = page.query_selector(sel)
            if el:
                graph_found = True
                graph_sel_found = sel
                break
        except Exception:
            pass

    if graph_found:
        check("Graph canvas element present", True,
              f"Graph/canvas element found via selector: '{graph_sel_found}'")
    else:
        check("Graph canvas element present", False,
              f"No canvas, SVG, or React Flow element found on page. Page text: '{page_text[:150].strip()}'")

    # ------------------------------------------------------------------
    # CHECK 5: GET /api/v0/startup
    # ------------------------------------------------------------------
    print("\n=== Hitting GET /api/v0/startup ===")
    status, body = api_get("http://localhost:8000/api/v0/startup")
    if status is None:
        check("GET /api/v0/startup responds", False, f"Request failed: {body}")
    elif status == 200:
        try:
            data = json.loads(body)
            if isinstance(data, dict):
                keys = list(data.keys())
                # Look for nodes or relevant structure
                node_count = None
                if "nodes" in data:
                    node_count = len(data["nodes"])
                snippet = json.dumps(data)[:300]
                check("GET /api/v0/startup responds", True,
                      f"HTTP 200, keys: {keys}, node_count: {node_count}, body: {snippet}")
            elif isinstance(data, list):
                check("GET /api/v0/startup responds", True,
                      f"HTTP 200, array with {len(data)} items, body: {body[:200]}")
            else:
                check("GET /api/v0/startup responds", True,
                      f"HTTP 200, body: {body[:200]}")
        except json.JSONDecodeError:
            check("GET /api/v0/startup responds", True,
                  f"HTTP 200, non-JSON body: {body[:200]}")
    else:
        check("GET /api/v0/startup responds", False,
              f"HTTP {status}, body: {body[:200]}")

    # ------------------------------------------------------------------
    # CHECK 6: GET /api/v0/nodes
    # ------------------------------------------------------------------
    print("\n=== Hitting GET /api/v0/nodes ===")
    status_n, body_n = api_get("http://localhost:8000/api/v0/nodes")
    if status_n is None:
        check("GET /api/v0/nodes responds", False, f"Request failed: {body_n}")
    elif status_n == 200:
        try:
            data_n = json.loads(body_n)
            if isinstance(data_n, list):
                first_keys = list(data_n[0].keys()) if data_n else "empty"
                check("GET /api/v0/nodes responds", True,
                      f"HTTP 200, {len(data_n)} nodes, first node keys: {first_keys}, snippet: {body_n[:250]}")
            elif isinstance(data_n, dict):
                nodes = data_n.get("nodes", data_n.get("data", []))
                node_count = len(nodes) if isinstance(nodes, list) else "N/A"
                check("GET /api/v0/nodes responds", True,
                      f"HTTP 200, dict keys: {list(data_n.keys())}, node count: {node_count}, body: {body_n[:250]}")
            else:
                check("GET /api/v0/nodes responds", True,
                      f"HTTP 200, body: {body_n[:200]}")
        except json.JSONDecodeError:
            check("GET /api/v0/nodes responds", True,
                  f"HTTP 200, non-JSON: {body_n[:200]}")
    else:
        check("GET /api/v0/nodes responds", False,
              f"HTTP {status_n}, body: {body_n[:200]}")

    # ------------------------------------------------------------------
    # CHECK 7: Screenshot after startup — check if nodes appear in graph
    # ------------------------------------------------------------------
    time.sleep(2)
    page.reload()
    page.wait_for_load_state("networkidle")
    time.sleep(2)

    ss2 = os.path.join(SCREENSHOT_DIR, "scen001-02-after-reload.png")
    page.screenshot(path=ss2, full_page=True)
    print(f"Screenshot saved: {ss2}")

    # Check if graph now has node elements
    node_selectors = [
        ".react-flow__node",
        "[class*='react-flow__node']",
        "[data-testid='node']",
        ".node",
        "[class*='node-']",
        "g.node", "circle"
    ]
    nodes_in_graph = False
    node_count_dom = 0
    node_sel_used = ""
    for sel in node_selectors:
        try:
            els = page.query_selector_all(sel)
            if els:
                nodes_in_graph = True
                node_count_dom = len(els)
                node_sel_used = sel
                break
        except Exception:
            pass

    # Parse node count from API response
    api_node_count = 0
    try:
        data_n = json.loads(body_n)
        if isinstance(data_n, list):
            api_node_count = len(data_n)
        elif isinstance(data_n, dict):
            n = data_n.get("nodes", data_n.get("data", []))
            api_node_count = len(n) if isinstance(n, list) else 0
    except Exception:
        pass

    if nodes_in_graph:
        check("Nodes appear in graph after load", True,
              f"{node_count_dom} DOM node element(s) found via '{node_sel_used}' (API reported {api_node_count} nodes)")
    elif api_node_count > 0:
        check("Nodes appear in graph after load", False,
              f"API returned {api_node_count} nodes but no graph node elements found in DOM (React Flow may not be rendering)",
              warn=True)
    elif status_n == 200 and api_node_count == 0:
        check("Nodes appear in graph after load", False,
              "API returned 0 nodes — graph is empty (expected for fresh/empty spec tree?)",
              warn=True)
    else:
        check("Nodes appear in graph after load", False,
              "API /nodes call failed; cannot verify graph population")

    # ------------------------------------------------------------------
    # CHECK 8: React error overlay / error boundaries
    # ------------------------------------------------------------------
    error_overlay_selectors = [
        "vite-error-overlay",
        "#webpack-dev-server-client-overlay",
        "[data-testid='error-overlay']",
        ".error-overlay",
        "[class*='ErrorOverlay']",
        "[class*='error-boundary']",
        "[class*='ErrorBoundary']"
    ]
    error_overlay_found = False
    error_overlay_text = ""
    for sel in error_overlay_selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                error_overlay_found = True
                try:
                    error_overlay_text = el.inner_text()
                except Exception:
                    error_overlay_text = f"<element: {sel}>"
                break
        except Exception:
            pass

    # Check Vite error overlay via shadow DOM
    vite_error = page.evaluate("""
        () => {
            const overlay = document.querySelector('vite-error-overlay');
            if (overlay && overlay.shadowRoot) {
                return overlay.shadowRoot.textContent || '';
            }
            return null;
        }
    """)

    error_keywords = [
        "something went wrong", "error boundary", "uncaught error",
        "failed to render", "cannot read", "is not a function",
        "is not defined", "unexpected token", "application error"
    ]
    page_lower = page_text.lower()
    error_text_in_page = [kw for kw in error_keywords if kw in page_lower]

    # Check console for errors
    console_errors = [m for m in console_msgs if "[error]" in m.lower() or "[pageerror]" in m.lower()]

    if error_overlay_found:
        check("No React error overlay / error boundary", False,
              f"Error overlay found! Text: '{error_overlay_text[:200]}'")
    elif vite_error:
        check("No React error overlay / error boundary", False,
              f"Vite error overlay (shadow DOM) found! Text: '{vite_error[:200]}'")
    elif error_text_in_page:
        check("No React error overlay / error boundary", False,
              f"Error keywords in page text: {error_text_in_page}")
    elif console_errors:
        check("No React error overlay / error boundary", False,
              f"Console errors detected: {console_errors[:3]}",
              warn=True)
    else:
        check("No React error overlay / error boundary", True,
              "No error overlay, error boundary text, or console errors found")

    # Final screenshot
    ss3 = os.path.join(SCREENSHOT_DIR, "scen001-03-final.png")
    page.screenshot(path=ss3, full_page=True)
    print(f"Screenshot saved: {ss3}")

    # Save page HTML
    html_path = os.path.join(SCREENSHOT_DIR, "scen001-page.html")
    try:
        html_content = page.content()
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"Page HTML saved: {html_path}")
    except Exception as ex:
        print(f"Could not save page HTML: {ex}")

    browser.close()

# ------------------------------------------------------------------
# REPORT
# ------------------------------------------------------------------
print("\n" + "="*70)
print("SCEN-001 REPORT: First Spec Load + General Layout")
print("="*70)

pass_count = sum(1 for r in results if r["status"] == "PASS")
fail_count = sum(1 for r in results if r["status"] == "FAIL")
warn_count = sum(1 for r in results if r["status"] == "WARN")

for r in results:
    print(f"\n  [{r['status']}] {r['check']}")
    print(f"         {r['evidence']}")

print(f"\nSummary: {pass_count} PASS / {fail_count} FAIL / {warn_count} WARN")

print("\n" + "-"*70)
print("CONSOLE MESSAGES (all captured):")
print("-"*70)
if console_msgs:
    for msg in console_msgs:
        print(f"  {msg}")
else:
    print("  (none captured)")

print("\n" + "-"*70)
print("SCREENSHOTS:")
print("-"*70)
import os as _os
SDIR = _os.environ.get("TEMP", "C:\\Users\\grant\\AppData\\Local\\Temp")
print(f"  {_os.path.join(SDIR, 'scen001-01-initial.png')}")
print(f"  {_os.path.join(SDIR, 'scen001-02-after-reload.png')}")
print(f"  {_os.path.join(SDIR, 'scen001-03-final.png')}")
print(f"  {_os.path.join(SDIR, 'scen001-page.html')}  (full page HTML)")
