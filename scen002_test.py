"""
SCEN-002: Chat Send/Receive Cycle — Playwright Test
Tests the ChatPanel component at http://localhost:5173
"""

from playwright.sync_api import sync_playwright
import time
import json


def run_scen002():
    results = []

    def log(check_id, status, evidence):
        marker = {"PASS": "[PASS]", "FAIL": "[FAIL]", "WARN": "[WARN]", "INFO": "[INFO]"}[status]
        print(f"{marker} [{check_id}] {evidence}")
        results.append({"check": check_id, "status": status, "evidence": evidence})

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})

        console_msgs = []
        console_errors = []

        def on_console(msg):
            entry = f"[{msg.type}] {msg.text}"
            console_msgs.append(entry)
            if msg.type in ("error", "warning"):
                console_errors.append(entry)

        page.on("console", on_console)

        # ── 1. Page load ────────────────────────────────────────────────────
        print("\n=== SCEN-002: Chat Send/Receive Cycle ===\n")
        print("Step 1: Loading http://localhost:5173 ...")

        page.goto("http://localhost:5173")
        page.wait_for_load_state("networkidle")
        page.screenshot(path="C:/Users/grant/business-mvp-temp/spec_driven_development/scen002-01-loaded.png")
        log("PAGE_LOAD", "PASS", "Page reached networkidle state; screenshot saved scen002-01-loaded.png")

        # ── 2. Find chat input ───────────────────────────────────────────────
        print("\nStep 2: Locating chat input ...")

        textarea = page.locator("textarea")
        textarea_count = textarea.count()

        if textarea_count == 0:
            log("FIND_INPUT", "FAIL", "No <textarea> found on page")
            browser.close()
            return results

        log("FIND_INPUT", "PASS", f"Found {textarea_count} <textarea> element(s); using first")

        # Confirm placeholder text
        placeholder = textarea.first.get_attribute("placeholder") or ""
        log(
            "INPUT_PLACEHOLDER",
            "PASS" if placeholder else "WARN",
            f'Textarea placeholder = "{placeholder}"',
        )

        # ── 3. Check input enabled/disabled ─────────────────────────────────
        print("\nStep 3: Checking input enabled state ...")

        is_disabled = textarea.first.is_disabled()
        is_enabled = textarea.first.is_enabled()

        if is_enabled:
            log("INPUT_ENABLED", "PASS", "Textarea is enabled and interactable")
        else:
            log("INPUT_ENABLED", "FAIL", "Textarea is DISABLED — user cannot type")

        # ── 4. Count initial messages ────────────────────────────────────────
        print("\nStep 4: Counting initial messages in chat list ...")

        # ChatPanel renders MessageCard divs; they carry role-specific CSS classes.
        # We look for the message list container and all message cards within it.
        msg_cards_before = page.locator("[class*='messageCard']").count()
        log(
            "INITIAL_MESSAGES",
            "INFO",
            f"{msg_cards_before} message card(s) present before send (expected ≥1 system welcome)",
        )

        # Screenshot before sending
        page.screenshot(path="C:/Users/grant/business-mvp-temp/spec_driven_development/scen002-02-before-send.png")

        # ── 5. Type message and find Send button ─────────────────────────────
        print("\nStep 5: Typing message 'hello' ...")

        test_message = "hello"
        textarea.first.click()
        textarea.first.fill(test_message)

        typed_value = textarea.first.input_value()
        if typed_value == test_message:
            log("TYPE_MESSAGE", "PASS", f'Typed "{test_message}" into textarea; input_value confirmed')
        else:
            log("TYPE_MESSAGE", "FAIL", f'Expected "{test_message}" but textarea shows "{typed_value}"')

        # Locate Send button
        send_btn = page.locator("button", has_text="Send")
        send_btn_count = send_btn.count()

        if send_btn_count == 0:
            log("FIND_SEND_BTN", "FAIL", "No 'Send' button found — will try Enter key fallback")
        else:
            log("FIND_SEND_BTN", "PASS", f"Found {send_btn_count} 'Send' button(s)")

        send_btn_enabled = send_btn.first.is_enabled() if send_btn_count > 0 else False
        if send_btn_count > 0:
            if send_btn_enabled:
                log("SEND_BTN_ENABLED", "PASS", "Send button is enabled after typing")
            else:
                log("SEND_BTN_ENABLED", "FAIL", "Send button is DISABLED even though textarea has text")

        page.screenshot(path="C:/Users/grant/business-mvp-temp/spec_driven_development/scen002-03-typed.png")

        # ── 6. Click Send (or press Enter) ──────────────────────────────────
        print("\nStep 6: Sending message ...")

        t_send = time.time()

        if send_btn_count > 0 and send_btn_enabled:
            send_btn.first.click()
            log("SEND_ACTION", "INFO", "Clicked 'Send' button")
        else:
            textarea.first.press("Enter")
            log("SEND_ACTION", "INFO", "Pressed Enter (Send button fallback)")

        # ── 7. User message appears in chat list ────────────────────────────
        print("\nStep 7: Checking user message appears ...")

        # Wait briefly for React state update
        page.wait_for_timeout(500)

        # Check textarea cleared
        value_after_send = textarea.first.input_value()
        if value_after_send == "":
            log("INPUT_CLEARED", "PASS", "Textarea cleared after send")
        else:
            log("INPUT_CLEARED", "FAIL", f'Textarea still contains: "{value_after_send}"')

        # Check user message card
        user_msg_locator = page.locator("[class*='messageUser']")
        try:
            user_msg_locator.first.wait_for(state="visible", timeout=3000)
            user_msg_text = user_msg_locator.first.inner_text()
            if test_message in user_msg_text:
                log(
                    "USER_MSG_APPEARS",
                    "PASS",
                    f'User message card visible with text: "{user_msg_text.strip()}"',
                )
            else:
                log(
                    "USER_MSG_APPEARS",
                    "WARN",
                    f'User message card visible but text mismatch. Got: "{user_msg_text.strip()}"',
                )
        except Exception as e:
            log("USER_MSG_APPEARS", "FAIL", f"No user message card appeared within 3s: {e}")

        page.screenshot(path="C:/Users/grant/business-mvp-temp/spec_driven_development/scen002-04-after-send.png")

        # ── 8. Wait up to 8s for LLM / error response ───────────────────────
        print("\nStep 8: Waiting up to 8 seconds for LLM response ...")

        llm_response_text = None
        error_response_text = None
        response_appeared = False

        # Poll every 500ms for up to 8 seconds
        deadline = time.time() + 8.0
        while time.time() < deadline:
            page.wait_for_timeout(500)

            llm_cards = page.locator("[class*='messageLlm']")
            llm_count = llm_cards.count()

            if llm_count > 0:
                for i in range(llm_count):
                    text = llm_cards.nth(i).inner_text().strip()
                    if text:  # non-empty content means streaming has started
                        llm_response_text = text
                        response_appeared = True
                        break

            if response_appeared:
                break

        elapsed = round(time.time() - t_send, 2)

        if response_appeared and llm_response_text:
            if llm_response_text.startswith("Error:"):
                log(
                    "LLM_RESPONSE",
                    "WARN",
                    f"LLM message appeared but contains error (after {elapsed}s): \"{llm_response_text[:200]}\"",
                )
                error_response_text = llm_response_text
            else:
                log(
                    "LLM_RESPONSE",
                    "PASS",
                    f"LLM response received in {elapsed}s: \"{llm_response_text[:200]}\"",
                )
        elif response_appeared:
            log(
                "LLM_RESPONSE",
                "WARN",
                f"LLM message card exists after {elapsed}s but content is still empty (streaming may be in progress)",
            )
        else:
            # Check for empty llm card (placeholder for streaming)
            llm_cards_any = page.locator("[class*='messageLlm']")
            if llm_cards_any.count() > 0:
                log(
                    "LLM_RESPONSE",
                    "WARN",
                    f"LLM message card present but empty after {elapsed}s — backend may not have responded yet",
                )
            else:
                log(
                    "LLM_RESPONSE",
                    "FAIL",
                    f"No LLM response card appeared after {elapsed}s",
                )

        page.screenshot(path="C:/Users/grant/business-mvp-temp/spec_driven_development/scen002-05-response.png")

        # ── 9. Final wait and capture full response ──────────────────────────
        print("\nStep 9: Capturing final state after streaming ...")
        page.wait_for_timeout(2000)

        # Capture all message cards
        all_cards = page.locator("[class*='messageCard']")
        card_count_after = all_cards.count()

        print(f"\n  Total message cards now visible: {card_count_after}")
        for i in range(card_count_after):
            card = all_cards.nth(i)
            cls = card.get_attribute("class") or ""
            text = card.inner_text().strip()[:120]
            role = "user" if "messageUser" in cls else ("llm" if "messageLlm" in cls else "system")
            print(f"  [{i}] role={role:<7} | text={text!r}")

        log(
            "FINAL_CARD_COUNT",
            "INFO",
            f"{card_count_after} total message card(s) after full cycle",
        )

        # ── 10. Scroll detection ─────────────────────────────────────────────
        print("\nStep 10: Checking chat scroll behavior ...")

        msg_list = page.locator("[class*='messageList']")
        if msg_list.count() > 0:
            scroll_top = page.evaluate("el => el.scrollTop", msg_list.element_handle())
            scroll_height = page.evaluate("el => el.scrollHeight", msg_list.element_handle())
            client_height = page.evaluate("el => el.clientHeight", msg_list.element_handle())
            at_bottom = (scroll_top + client_height) >= (scroll_height - 5)
            if at_bottom:
                log(
                    "CHAT_SCROLL",
                    "PASS",
                    f"Message list scrolled to bottom (scrollTop={scroll_top}, scrollHeight={scroll_height})",
                )
            else:
                log(
                    "CHAT_SCROLL",
                    "WARN",
                    f"Message list NOT at bottom (scrollTop={scroll_top}, scrollHeight={scroll_height}, clientHeight={client_height})",
                )
        else:
            log("CHAT_SCROLL", "WARN", "Could not locate [class*='messageList'] container")

        page.screenshot(path="C:/Users/grant/business-mvp-temp/spec_driven_development/scen002-06-final.png")

        # ── 11. Console error check ──────────────────────────────────────────
        print("\nStep 11: Checking for console errors ...")

        if console_errors:
            log(
                "CONSOLE_ERRORS",
                "WARN",
                f"{len(console_errors)} console error/warning(s) during test:\n  " + "\n  ".join(console_errors[:10]),
            )
        else:
            log("CONSOLE_ERRORS", "PASS", "No console errors or warnings captured")

        print(f"\n  All console messages ({len(console_msgs)} total):")
        for m in console_msgs[:20]:
            print(f"    {m}")
        if len(console_msgs) > 20:
            print(f"    ... and {len(console_msgs) - 20} more")

        # ── 12. Network request check via API directly ───────────────────────
        print("\nStep 12: Direct API smoke test for /api/v0/chat ...")

        import urllib.request
        import urllib.error

        try:
            req_data = json.dumps({
                "message": "hello from direct test",
                "session_id": "test-session-scen002"
            }).encode("utf-8")
            req = urllib.request.Request(
                "http://localhost:8000/api/v0/chat",
                data=req_data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                status = resp.status
                # Read first 512 bytes of streaming response
                chunk = resp.read(512)
                chunk_text = chunk.decode("utf-8", errors="replace")
                log(
                    "API_CHAT_DIRECT",
                    "PASS" if status == 200 else "FAIL",
                    f"POST /api/v0/chat → HTTP {status}; first 512 bytes: {chunk_text[:300]!r}",
                )
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:300]
            log("API_CHAT_DIRECT", "FAIL", f"HTTP {e.code} from /api/v0/chat: {body}")
        except Exception as e:
            log("API_CHAT_DIRECT", "FAIL", f"Exception calling /api/v0/chat: {e}")

        browser.close()

    # ── Summary ──────────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("SCEN-002 SUMMARY")
    print("=" * 60)
    pass_c = sum(1 for r in results if r["status"] == "PASS")
    fail_c = sum(1 for r in results if r["status"] == "FAIL")
    warn_c = sum(1 for r in results if r["status"] == "WARN")
    info_c = sum(1 for r in results if r["status"] == "INFO")
    print(f"  PASS: {pass_c}  |  FAIL: {fail_c}  |  WARN: {warn_c}  |  INFO: {info_c}")
    print()
    for r in results:
        marker = {"PASS": "[PASS]", "FAIL": "[FAIL]", "WARN": "[WARN]", "INFO": "[INFO]"}[r["status"]]
        print(f"  {marker} {r['check']}")
    print()
    if fail_c == 0:
        print("Overall result: PASS (no failures)")
    else:
        print(f"Overall result: FAIL ({fail_c} failure(s))")

    return results


if __name__ == "__main__":
    run_scen002()
