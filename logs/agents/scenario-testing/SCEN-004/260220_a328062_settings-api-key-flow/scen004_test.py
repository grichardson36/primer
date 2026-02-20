"""
SCEN-004: Settings Panel + API Key Configuration
Playwright sync API, headless Chromium
"""
import re
import sys
import time
from playwright.sync_api import sync_playwright, Page, ConsoleMessage

# ── helpers ──────────────────────────────────────────────────────────────────

PASS  = "PASS"
FAIL  = "FAIL"
WARN  = "WARN"

results: list[dict] = []
console_errors: list[str] = []

def log(step: str, status: str, evidence: str) -> None:
    tag = f"[{status}]"
    print(f"{tag:7} {step}")
    print(f"         evidence: {evidence}")
    results.append({"step": step, "status": status, "evidence": evidence})

def capture_console(msg: ConsoleMessage) -> None:
    if msg.type in ("error", "warning"):
        console_errors.append(f"[{msg.type.upper()}] {msg.text}")

# ── test ─────────────────────────────────────────────────────────────────────

def run_test() -> None:
    SCREENSHOT_DIR = "C:\\Users\\grant\\AppData\\Local\\Temp"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page: Page = ctx.new_page()
        page.on("console", capture_console)

        # ── 1. Load page ──────────────────────────────────────────────────────
        print("\n=== STEP 1: Load http://localhost:5173 ===")
        page.goto("http://localhost:5173", wait_until="networkidle", timeout=30_000)
        page.screenshot(path=f"{SCREENSHOT_DIR}\\scen004-01-loaded.png")
        title = page.title()
        log(
            "1. Page loads at http://localhost:5173",
            PASS if title else WARN,
            f"Page title: '{title}'"
        )

        # ── 2. Find settings button ───────────────────────────────────────────
        print("\n=== STEP 3: Find and click Settings button ===")
        # Try by aria-label first (per source code: aria-label="Open settings")
        settings_btn = page.get_by_role("button", name=re.compile(r"open settings|settings|gear", re.I))
        count = settings_btn.count()
        if count == 0:
            # Fallback: filter buttons containing ⚙
            settings_btn = page.locator("button").filter(has_text="⚙")
            count = settings_btn.count()

        if count == 0:
            # Last resort: check all buttons
            all_buttons = page.locator("button").all_text_contents()
            log("3. Settings button found", FAIL,
                f"No settings button located; all buttons on page: {all_buttons}")
        else:
            log("3. Settings button found", PASS, f"Located {count} candidate(s); using first")
            settings_btn.first.click()
            time.sleep(0.6)   # let transition complete

        # ── Screenshot after clicking settings ───────────────────────────────
        page.screenshot(path=f"{SCREENSHOT_DIR}\\scen004-02-settings-open.png")

        # ── 5. Settings overlay visible ───────────────────────────────────────
        print("\n=== STEPS 5-10: Inspect settings modal ===")
        # The modal has role="dialog" aria-label="Settings"
        modal = page.get_by_role("dialog", name="Settings")
        modal_visible = modal.is_visible() if modal.count() > 0 else False
        log(
            "5. Settings overlay/modal is visible",
            PASS if modal_visible else FAIL,
            f"dialog[aria-label='Settings'] visible={modal_visible}"
        )

        # ── 6. API key input field ─────────────────────────────────────────────
        api_key_input = page.locator("#apiKey")
        api_key_present = api_key_input.count() > 0 and api_key_input.is_visible()
        log(
            "6. API key input field present",
            PASS if api_key_present else FAIL,
            f"#apiKey input visible={api_key_present}"
        )

        # ── 7. Model selector dropdown ─────────────────────────────────────────
        model_select = page.locator("#model")
        model_present = model_select.count() > 0 and model_select.is_visible()
        if model_present:
            model_options = model_select.locator("option").all_text_contents()
        else:
            model_options = []
        log(
            "7. Model selector dropdown present",
            PASS if model_present else FAIL,
            f"#model select visible={model_present}; options={model_options}"
        )

        # ── 8. "Test connection" button ────────────────────────────────────────
        test_btn = page.get_by_role("button", name=re.compile(r"test connection", re.I))
        test_btn_present = test_btn.count() > 0 and test_btn.is_visible()
        log(
            "8. 'Test connection' button present",
            PASS if test_btn_present else FAIL,
            f"'Test connection' button visible={test_btn_present}"
        )

        # ── 9. Watched paths section ───────────────────────────────────────────
        watched_section = page.get_by_text("Watched Paths", exact=True)
        watched_present = watched_section.count() > 0 and watched_section.first.is_visible()
        empty_paths_msg = page.get_by_text("No paths configured", exact=False)
        paths_info = ("empty-state message visible"
                      if empty_paths_msg.count() > 0 and empty_paths_msg.first.is_visible()
                      else "paths listed or section empty state not found")
        log(
            "9. Watched paths section present",
            PASS if watched_present else FAIL,
            f"'Watched Paths' heading visible={watched_present}; detail={paths_info}"
        )

        # ── 10. Node types shown ───────────────────────────────────────────────
        node_types_section = page.get_by_text("Node Types", exact=True)
        node_types_present = node_types_section.count() > 0 and node_types_section.first.is_visible()
        # Chips for default types REQ, PRIM, CONTR, SCEN, ADR
        chips_visible = []
        for chip_label in ["REQ", "PRIM", "CONTR", "SCEN", "ADR"]:
            chip = page.get_by_text(chip_label, exact=True)
            if chip.count() > 0 and chip.first.is_visible():
                chips_visible.append(chip_label)
        log(
            "10. Node types section present with chips",
            PASS if node_types_present and len(chips_visible) > 0 else WARN if node_types_present else FAIL,
            f"'Node Types' heading visible={node_types_present}; chips found={chips_visible}"
        )

        # ── 11. Enter fake API key ─────────────────────────────────────────────
        print("\n=== STEP 11: Enter fake API key ===")
        if api_key_present:
            api_key_input.clear()
            api_key_input.fill("sk-ant-fake123")
            filled_value = api_key_input.input_value()
            log(
                "11. Fake API key entered into field",
                PASS if filled_value == "sk-ant-fake123" else FAIL,
                f"input value after fill: '{filled_value}' (password field, value confirmed via JS)"
            )
        else:
            log("11. Fake API key entered into field", FAIL, "API key input not found — skipped")

        # ── 12. Click Cancel ───────────────────────────────────────────────────
        print("\n=== STEP 12: Click Cancel ===")
        cancel_btn = page.get_by_role("button", name=re.compile(r"^cancel$", re.I))
        cancel_present = cancel_btn.count() > 0 and cancel_btn.is_visible()
        if cancel_present:
            cancel_btn.first.click()
            time.sleep(0.5)
            log("12. Cancel button clicked", PASS, "Cancel button found and clicked")
        else:
            # Fallback: close button aria-label="Close settings"
            close_btn = page.get_by_role("button", name=re.compile(r"close settings", re.I))
            if close_btn.count() > 0 and close_btn.is_visible():
                close_btn.click()
                time.sleep(0.5)
                log("12. Close (×) button clicked as Cancel fallback", PASS, "Close × button clicked")
            else:
                log("12. Cancel/Close button", FAIL, "Neither Cancel nor Close button found")

        # ── 13. Screenshot after close ─────────────────────────────────────────
        page.screenshot(path=f"{SCREENSHOT_DIR}\\scen004-03-settings-closed.png")

        # ── 14. Modal closed ───────────────────────────────────────────────────
        print("\n=== STEP 14: Check modal is closed ===")
        modal_in_dom = modal.count() > 0
        if modal_in_dom:
            modal_still_visible = modal.is_visible()
        else:
            modal_still_visible = False
        log(
            "14. Settings modal closed after Cancel",
            PASS if not modal_still_visible else FAIL,
            f"dialog in DOM={modal_in_dom}; visible={modal_still_visible}"
        )

        # ── 15. Chat panel initial text ────────────────────────────────────────
        print("\n=== STEPS 15-16: Chat panel initial state ===")
        # App.tsx initialises messages with: 'Welcome to primer. Load a spec directory to begin.'
        welcome_text = page.get_by_text("Welcome to primer", exact=False)
        welcome_visible = welcome_text.count() > 0 and welcome_text.first.is_visible()
        if welcome_visible:
            welcome_content = welcome_text.first.text_content()
        else:
            # Fallback: grab all message-like elements
            cards = page.locator('[class*="message"]').all_text_contents()
            welcome_content = str(cards[:5]) if cards else "(none found)"

        log(
            "15. Chat panel shows welcome message on load",
            PASS if welcome_visible else WARN,
            f"welcome text visible={welcome_visible}; content='{welcome_content}'"
        )

        # ── 16. Chat input state ───────────────────────────────────────────────
        chat_textarea = page.locator("textarea")
        chat_input_count = chat_textarea.count()
        if chat_input_count > 0:
            chat_ta = chat_textarea.first
            is_disabled = chat_ta.is_disabled()
            placeholder = chat_ta.get_attribute("placeholder")
            log(
                "16a. Chat textarea state (enabled/disabled)",
                PASS,
                f"textarea found; disabled={is_disabled}; placeholder='{placeholder}'"
            )
        else:
            log("16a. Chat textarea state", FAIL, "No textarea found in chat panel")

        # Send button disabled when input is empty
        send_btn = page.get_by_role("button", name=re.compile(r"^send$", re.I))
        if send_btn.count() > 0:
            send_disabled = send_btn.first.is_disabled()
            log(
                "16b. Chat Send button disabled when input empty",
                PASS if send_disabled else FAIL,
                f"Send button disabled={send_disabled} (expected True when textarea empty)"
            )
        else:
            log("16b. Chat Send button", WARN, "Send button not found by role/name")

        # ── 17. Screenshot chat state ──────────────────────────────────────────
        page.screenshot(path=f"{SCREENSHOT_DIR}\\scen004-04-chat-state.png")
        log("17. Chat panel screenshot captured", PASS,
            f"{SCREENSHOT_DIR}\\scen004-04-chat-state.png")

        # ── Clean up ───────────────────────────────────────────────────────────
        browser.close()


# ── report ────────────────────────────────────────────────────────────────────

def print_report() -> None:
    print("\n" + "=" * 70)
    print("SCEN-004 FINAL REPORT — Settings Panel + API Key Configuration")
    print("=" * 70)

    pass_count  = sum(1 for r in results if r["status"] == PASS)
    warn_count  = sum(1 for r in results if r["status"] == WARN)
    fail_count  = sum(1 for r in results if r["status"] == FAIL)
    total       = len(results)

    for r in results:
        tag = f"[{r['status']}]"
        print(f"  {tag:7} {r['step']}")
        print(f"           {r['evidence']}")

    print()
    print(f"Summary: {pass_count} PASS  {warn_count} WARN  {fail_count} FAIL  (total {total})")

    print()
    if console_errors:
        print(f"Console errors/warnings captured ({len(console_errors)}):")
        for e in console_errors:
            print(f"  {e}")
    else:
        print("Console errors: none")

    print()
    print("Screenshots saved:")
    SCREENSHOT_DIR = "C:\\Users\\grant\\AppData\\Local\\Temp"
    for name in [
        "scen004-01-loaded.png",
        "scen004-02-settings-open.png",
        "scen004-03-settings-closed.png",
        "scen004-04-chat-state.png",
    ]:
        print(f"  {SCREENSHOT_DIR}\\{name}")

    print("=" * 70)

    if fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    try:
        run_test()
    except Exception as exc:
        print(f"\n[FATAL] Unhandled exception during test run: {exc}")
        import traceback
        traceback.print_exc()
        sys.exit(2)
    finally:
        print_report()
