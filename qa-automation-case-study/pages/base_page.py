"""
BasePage: shared helpers for every Page Object.

Key design decision (fixes BUG-001): every "wait" here is state-based
(visible / attached / network-idle) rather than a fixed `sleep()`. This is
the single biggest lever against flakiness — a fast environment doesn't
waste time waiting, a slow environment doesn't fail early.
"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class BasePage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url.rstrip("/")

    def goto(self, path: str = "/"):
        url = f"{self.base_url}{path}"
        logger.info(f"Navigating to {url}")
        self.page.goto(url, wait_until="domcontentloaded",
                        timeout=settings.NAVIGATION_TIMEOUT_MS)

    def wait_for_network_idle(self):
        self.page.wait_for_load_state("networkidle", timeout=settings.NAVIGATION_TIMEOUT_MS)

    def visible_text_of_all(self, selector: str) -> list[str]:
        locator = self.page.locator(selector)
        count = locator.count()
        return [locator.nth(i).text_content() or "" for i in range(count)]

    def take_screenshot(self, name: str):
        import os
        os.makedirs(settings.SCREENSHOTS_DIR, exist_ok=True)
        path = f"{settings.SCREENSHOTS_DIR}/{name}.png"
        self.page.screenshot(path=path, full_page=True)
        logger.info(f"Screenshot saved: {path}")
        return path

    def expect_visible(self, selector: str, timeout: int | None = None):
        expect(self.page.locator(selector)).to_be_visible(
            timeout=timeout or settings.DEFAULT_TIMEOUT_MS
        )
