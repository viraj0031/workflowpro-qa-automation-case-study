"""
DashboardPage — Page Object for /dashboard.

Handles the "dynamic loading for dashboard elements" behavior mentioned
in the case study's Additional Context: the welcome banner and project
list are fetched asynchronously after initial navigation, so every read
here waits on the *specific element becoming visible/populated*, not on
a fixed delay — different tenants load at different speeds per the case
study, and a fixed sleep would either be too short (flaky) or too long
(slow suite) depending on which tenant is under test.
"""
from __future__ import annotations

import time

from playwright.sync_api import Page, expect

from config import settings
from pages.base_page import BasePage
from utils.logger import get_logger

logger = get_logger(__name__)


class DashboardPage(BasePage):
    WELCOME_MESSAGE = ".welcome-message"
    PROJECT_CARD = ".project-card"
    PROJECT_CARD_TENANT_LABEL = ".project-card [data-testid='project-tenant-label']"
    LOADING_SPINNER = '[data-testid="dashboard-loading"]'

    def wait_for_dashboard_loaded(self, perf_budget_ms: int = 5000):
        """Waits for async dashboard content and asserts a soft perf budget
        (NFR-05). Perf assertion is a *smoke* check, not full perf testing."""
        start = time.monotonic()
        # If a loading spinner exists, wait for it to disappear first.
        spinner = self.page.locator(self.LOADING_SPINNER)
        if spinner.count() > 0:
            spinner.wait_for(state="hidden", timeout=settings.NAVIGATION_TIMEOUT_MS)

        self.expect_visible(self.WELCOME_MESSAGE)
        elapsed_ms = (time.monotonic() - start) * 1000
        logger.info(f"Dashboard content visible after {elapsed_ms:.0f}ms")
        if elapsed_ms > perf_budget_ms:
            logger.warning(
                f"Dashboard load ({elapsed_ms:.0f}ms) exceeded perf budget "
                f"({perf_budget_ms}ms) — see NFR-05"
            )
        return elapsed_ms

    def get_visible_project_names(self) -> list[str]:
        self.page.locator(self.PROJECT_CARD).first.wait_for(
            state="visible", timeout=settings.DEFAULT_TIMEOUT_MS
        )
        return self.visible_text_of_all(self.PROJECT_CARD)

    def assert_all_projects_belong_to(self, tenant_label: str):
        """UI-level tenant isolation smoke check. NOTE (see BUG-004): this
        is necessary but NOT sufficient proof of isolation — it only
        proves rendered text matches, not that the underlying API
        response was tenant-scoped. Always paired with an API-level
        assertion (see tests/api/test_projects_api.py)."""
        names = self.get_visible_project_names()
        assert names, "Expected at least one project card to assert isolation against"
        for name in names:
            assert tenant_label in name, (
                f"Tenant isolation violation: project card '{name}' does not "
                f"belong to expected tenant '{tenant_label}'"
            )
