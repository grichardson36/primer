/**
 * SCEN-004: Invalid API Key — Settings Flow
 *
 * This E2E test validates that the Settings overlay is accessible via the
 * toolbar gear button and that the API key input field is present.
 *
 * Note: Full 401 flow (triggering an LLM call with a bad key) is covered by
 * the integration test in test_chat_route.py.  This test only validates the
 * Settings UI flow is reachable.
 */

import { test, expect } from '@playwright/test'

test.describe('SCEN-004: Invalid API Key — Settings Accessibility', () => {
  test('Settings overlay opens when the gear button is clicked', async ({ page }) => {
    await page.goto('/')

    // The Toolbar renders a button with aria-label="Open settings" and text ⚙
    const settingsButton = page.locator(
      'button[aria-label="Open settings"], button[title="Settings"]'
    )
    await expect(settingsButton).toBeVisible({ timeout: 10000 })
    await settingsButton.click()

    // The Settings modal should be visible — it has role="dialog"
    const settingsDialog = page.locator('[role="dialog"]')
    await expect(settingsDialog).toBeVisible({ timeout: 5000 })
  })

  test('Settings overlay contains an API key input field', async ({ page }) => {
    await page.goto('/')

    // Open settings
    await page.locator('button[aria-label="Open settings"], button[title="Settings"]').click()

    // The modal contains an input of type="password" for the API key (id="apiKey")
    const apiKeyInput = page.locator('#apiKey, input[type="password"]')
    await expect(apiKeyInput.first()).toBeVisible({ timeout: 5000 })
  })

  test('Settings overlay closes when Cancel is clicked', async ({ page }) => {
    await page.goto('/')

    // Open settings
    await page.locator('button[aria-label="Open settings"], button[title="Settings"]').click()

    const dialog = page.locator('[role="dialog"]')
    await expect(dialog).toBeVisible({ timeout: 5000 })

    // Click Cancel
    await page.locator('button:has-text("Cancel")').click()

    // Dialog should no longer be visible
    await expect(dialog).not.toBeVisible({ timeout: 3000 })
  })
})
