"""Manages Playwright browser lifecycle with persistent session (cookies)."""
import json
import os
from pathlib import Path

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright

from ..config import settings


class BrowserManager:
    def __init__(self):
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    async def start(self) -> Page:
        if self._page and not self._page.is_closed():
            return self._page

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=settings.HEADLESS,
            slow_mo=settings.SLOW_MO,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ],
        )

        context_args = {
            "viewport": {"width": 1366, "height": 768},
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            "locale": "en-US",
            "timezone_id": "America/New_York",
        }

        cookies_path = Path(settings.COOKIES_FILE)
        if cookies_path.exists():
            with open(cookies_path) as f:
                saved = json.load(f)
            context_args["storage_state"] = saved
            print("[browser] Loaded saved session cookies")

        self._context = await self._browser.new_context(**context_args)

        # Mask automation signals
        await self._context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            window.chrome = { runtime: {} };
        """)

        self._page = await self._context.new_page()
        return self._page

    async def save_cookies(self) -> None:
        if not self._context:
            return
        storage = await self._context.storage_state()
        cookies_path = Path(settings.COOKIES_FILE)
        cookies_path.parent.mkdir(parents=True, exist_ok=True)
        with open(cookies_path, "w") as f:
            json.dump(storage, f)
        print("[browser] Session cookies saved")

    async def close(self) -> None:
        await self.save_cookies()
        if self._page and not self._page.is_closed():
            await self._page.close()
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None
        print("[browser] Browser closed")

    async def is_logged_in(self) -> bool:
        if not self._page or self._page.is_closed():
            return False
        try:
            await self._page.goto(
                "https://www.linkedin.com/feed/",
                wait_until="domcontentloaded",
                timeout=15000,
            )
            return "feed" in self._page.url
        except Exception:
            return False

    @property
    def page(self) -> Page | None:
        return self._page
