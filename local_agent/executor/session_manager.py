"""Manages LinkedIn session lifecycle — login, cookie persistence, expiry detection."""
from playwright.async_api import Page

from ..automation.browser_manager import BrowserManager
from ..automation.linkedin_actions import is_session_expired, manual_login
from ..config import settings


class SessionManager:
    def __init__(self, browser_manager: BrowserManager):
        self._browser = browser_manager
        self._logged_in = False

    async def ensure_logged_in(self) -> Page:
        """Start browser and ensure user is logged into LinkedIn."""
        page = await self._browser.start()

        if self._logged_in:
            if await is_session_expired(page):
                print("[session] Session expired — re-authenticating")
                self._logged_in = False
            else:
                return page

        # Try using saved cookies first
        logged_in = await self._browser.is_logged_in()
        if logged_in:
            print("[session] Session restored from cookies")
            self._logged_in = True
            return page

        # Fall back to manual login
        await manual_login(page)
        await self._browser.save_cookies()
        self._logged_in = True
        return page

    async def check_session(self, page: Page) -> bool:
        """Verify session is still valid mid-execution."""
        if await is_session_expired(page):
            self._logged_in = False
            return False
        return True

    async def close(self) -> None:
        await self._browser.close()
        self._logged_in = False
