"""
LinkedIn-specific Playwright actions.
All selectors use LinkedIn's current DOM structure (as of 2025).
"""
import asyncio
import random

from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from ..executor.behavior_engine import simulate_hesitation, simulate_mouse_drift, simulate_scroll


async def search_people(page: Page, search_url: str) -> bool:
    """Navigate to a LinkedIn people search URL."""
    try:
        await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(random.uniform(2, 4))
        return True
    except PlaywrightTimeout:
        print(f"[linkedin] Timeout loading search: {search_url}")
        return False


async def send_connection_request(
    page: Page,
    profile_url: str,
    message: str | None = None,
) -> tuple[bool, str]:
    """
    Navigate to a LinkedIn profile and send a connection request.
    Returns (success, error_message).
    """
    try:
        await page.goto(profile_url, wait_until="domcontentloaded", timeout=20000)
        await asyncio.sleep(random.uniform(2, 3))
    except PlaywrightTimeout:
        return False, "Timeout loading profile"

    # Detect states where sending is not applicable
    early_exit = await _check_non_connectable_state(page)
    if early_exit:
        return False, early_exit

    await simulate_scroll(page)
    await simulate_mouse_drift(page)

    # Find the Connect button — may be in main actions or the "More" dropdown
    connected = await _try_connect_button(page, message)
    if connected:
        return True, ""

    # Try the "More" actions menu if direct button not found
    connected = await _try_connect_via_more_menu(page, message)
    if connected:
        return True, ""

    # Save a debug screenshot so selector failures can be diagnosed
    try:
        await page.screenshot(path="connect_failed_debug.png", full_page=False)
        print(f"  [linkedin] Debug screenshot saved to connect_failed_debug.png")
    except Exception:
        pass

    return False, "Connect button not found"


async def _check_non_connectable_state(page: Page) -> str | None:
    """Return a reason string if connection can't be sent, or None to proceed."""
    # Already 1st-degree → Message button visible
    for sel in ['button:has-text("Message")', '[aria-label^="Message"]']:
        try:
            if await page.wait_for_selector(sel, timeout=1500, state="visible"):
                return "Already connected"
        except PlaywrightTimeout:
            pass

    # Invitation already sent → Pending/Withdraw button visible
    for sel in ['button:has-text("Pending")', 'button:has-text("Withdraw")',
                '[aria-label="Pending"]', '[aria-label="Withdraw invitation"]']:
        try:
            if await page.wait_for_selector(sel, timeout=1500, state="visible"):
                return "Invitation already pending"
        except PlaywrightTimeout:
            pass

    return None


async def _try_connect_button(page: Page, message: str | None) -> bool:
    """Try clicking the primary Connect button."""
    selectors = [
        'button:has-text("Connect")',
        '[aria-label="Connect"]',
        '[data-control-name="connect"]',
        '.pvs-profile-actions button:has-text("Connect")',
        '.ph5 button:has-text("Connect")',
        'main button:has-text("Connect")',
        '.pv-top-card-v2-ctas button:has-text("Connect")',
    ]
    for selector in selectors:
        try:
            btn = await page.wait_for_selector(selector, timeout=2000, state="visible")
            if btn:
                await simulate_hesitation(page)
                await btn.click()
                await asyncio.sleep(random.uniform(1, 2))
                return await _handle_connect_modal(page, message)
        except PlaywrightTimeout:
            continue
    return False


async def _try_connect_via_more_menu(page: Page, message: str | None) -> bool:
    """Open the 'More' dropdown and look for Connect."""
    more_selectors = [
        'button:has-text("More")',
        '[aria-label="More actions"]',
        '[aria-label="More member options"]',
    ]
    for selector in more_selectors:
        try:
            more_btn = await page.wait_for_selector(selector, timeout=2000, state="visible")
            if more_btn:
                await simulate_hesitation(page)
                await more_btn.click()
                await asyncio.sleep(random.uniform(0.5, 1.5))

                connect_item = await page.wait_for_selector(
                    '[aria-label="Connect"], li-icon[type="connect"] + span, '
                    'div[role="listitem"]:has-text("Connect")',
                    timeout=3000,
                )
                if connect_item:
                    await connect_item.click()
                    await asyncio.sleep(random.uniform(1, 2))
                    return await _handle_connect_modal(page, message)
        except PlaywrightTimeout:
            continue
    return False


async def _handle_connect_modal(page: Page, message: str | None) -> bool:
    """Handle the 'Add a note?' modal that appears after clicking Connect."""
    await asyncio.sleep(random.uniform(1, 2))

    if message:
        try:
            add_note_btn = await page.wait_for_selector(
                'button:has-text("Add a note")', timeout=3000
            )
            if add_note_btn:
                await add_note_btn.click()
                await asyncio.sleep(random.uniform(0.8, 1.5))

                textarea = await page.wait_for_selector(
                    '#custom-message, textarea[name="message"]', timeout=3000
                )
                if textarea:
                    await textarea.click()
                    await asyncio.sleep(random.uniform(0.3, 0.8))
                    # Type with realistic speed
                    for char in message:
                        await textarea.type(char)
                        await asyncio.sleep(random.uniform(0.03, 0.12))
                    await asyncio.sleep(random.uniform(0.5, 1.5))
        except PlaywrightTimeout:
            pass

    # Click Send / Done
    send_selectors = [
        'button:has-text("Send")',
        'button:has-text("Send now")',
        '[aria-label="Send now"]',
    ]
    for selector in send_selectors:
        try:
            send_btn = await page.wait_for_selector(selector, timeout=3000, state="visible")
            if send_btn:
                await simulate_hesitation(page)
                await send_btn.click()
                await asyncio.sleep(random.uniform(1.5, 3))
                print(f"  [linkedin] Connection request sent!")
                return True
        except PlaywrightTimeout:
            continue

    # Try dismissing if already connected / pending
    try:
        dismiss = await page.wait_for_selector(
            'button:has-text("Dismiss"), button[aria-label="Dismiss"]', timeout=2000
        )
        if dismiss:
            await dismiss.click()
    except PlaywrightTimeout:
        pass

    return False


async def is_session_expired(page: Page) -> bool:
    """Check if LinkedIn has redirected to login."""
    current_url = page.url
    return "linkedin.com/login" in current_url or "linkedin.com/uas/login" in current_url


async def manual_login(page: Page) -> None:
    """Navigate to LinkedIn login and wait for the user to log in manually."""
    await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
    print("\n[linkedin] Please log in to LinkedIn in the browser window.")
    print("[linkedin] Waiting for login to complete...")
    # Wait until the user lands on the feed (up to 3 minutes)
    await page.wait_for_url("**/feed/**", timeout=180000)
    print("[linkedin] Logged in successfully!")
