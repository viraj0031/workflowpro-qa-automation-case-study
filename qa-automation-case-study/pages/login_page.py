"""
LoginPage — Page Object for /login.

Selector strategy: `data-testid` attributes are used throughout instead of
the raw `#email` / `#password` ids from the original intern script.
Rationale (see README §7, assumption #1): raw ids are fragile — they can
collide with embedded third-party widgets (common in a B2B SaaS that
"integrates with various third-party services," per the case study) and
give no signal to developers that they are a test contract. `data-testid`
is a explicit, stable contract between engineering and QA.

If the real app does not yet expose data-testid attributes, this is
flagged in README as a process risk to raise with the frontend team —
NOT silently worked around with brittle CSS/XPath.
"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from config import settings
from pages.base_page import BasePage
from utils.logger import get_logger

logger = get_logger(__name__)


class LoginPage(BasePage):
    EMAIL_INPUT = '[data-testid="email-input"]'
    PASSWORD_INPUT = '[data-testid="password-input"]'
    LOGIN_BUTTON = '[data-testid="login-button"]'
    ERROR_MESSAGE = '[data-testid="login-error"]'
    OTP_INPUT = '[data-testid="otp-input"]'
    OTP_SUBMIT = '[data-testid="otp-submit-button"]'
    TWO_FA_PROMPT = '[data-testid="2fa-prompt"]'

    def __init__(self, page: Page, base_url: str):
        super().__init__(page, base_url)

    def open(self):
        self.goto("/login")
        self.expect_visible(self.EMAIL_INPUT)

    def login(self, email: str, password: str, otp: str | None = "123456"):
        """
        Full login flow with correct waits at every async boundary
        (fixes BUG-001). Transparently completes the 2FA step if the app
        presents one (fixes BUG-003 — 2FA is no longer silently ignored).
        """
        logger.info(f"Logging in as {email}")
        self.page.fill(self.EMAIL_INPUT, email)
        self.page.fill(self.PASSWORD_INPUT, password)

        with self.page.expect_response(lambda r: "/auth/login" in r.url):
            self.page.click(self.LOGIN_BUTTON)

        # Branch on whether a 2FA challenge appears, instead of assuming
        # a fixed outcome (root cause of BUG-003's intermittent failures).
        two_fa_prompt = self.page.locator(self.TWO_FA_PROMPT)
        if two_fa_prompt.is_visible(timeout=2000) if self._safe_check(two_fa_prompt) else False:
            logger.info("2FA challenge detected, submitting OTP")
            self.page.fill(self.OTP_INPUT, otp or "123456")
            with self.page.expect_response(lambda r: "/auth/2fa/verify" in r.url):
                self.page.click(self.OTP_SUBMIT)

        # Wait for the actual post-login state, not a fixed sleep.
        self.page.wait_for_url("**/dashboard", timeout=settings.NAVIGATION_TIMEOUT_MS)

    def _safe_check(self, locator) -> bool:
        """is_visible() with a short timeout raises if the element never
        appears at all; treat 'never appeared' as 'not visible' rather
        than letting the exception propagate for the common no-2FA path."""
        try:
            locator.wait_for(state="visible", timeout=1500)
            return True
        except Exception:
            return False

    def expect_error(self, message_contains: str | None = None):
        error_locator = self.page.locator(self.ERROR_MESSAGE)
        expect(error_locator).to_be_visible(timeout=settings.DEFAULT_TIMEOUT_MS)
        if message_contains:
            expect(error_locator).to_contain_text(message_contains)
