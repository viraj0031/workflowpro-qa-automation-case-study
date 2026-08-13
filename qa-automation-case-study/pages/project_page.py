"""
ProjectPage — Page Object for viewing an individual project (web).
Used by the Part 3 integration flow to verify an API-created project
renders correctly in the UI.
"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from config import settings
from pages.base_page import BasePage


class ProjectPage(BasePage):
    PROJECT_TITLE = '[data-testid="project-title"]'
    PROJECT_DESCRIPTION = '[data-testid="project-description"]'
    PROJECT_STATUS = '[data-testid="project-status"]'
    TEAM_MEMBER_ITEM = '[data-testid="team-member-item"]'
    NOT_FOUND_BANNER = '[data-testid="project-not-found"]'

    def open_project(self, project_id: int):
        self.goto(f"/projects/{project_id}")

    def expect_project_details(self, name: str, description: str, status: str = "active"):
        expect(self.page.locator(self.PROJECT_TITLE)).to_have_text(
            name, timeout=settings.DEFAULT_TIMEOUT_MS
        )
        expect(self.page.locator(self.PROJECT_DESCRIPTION)).to_contain_text(description)
        expect(self.page.locator(self.PROJECT_STATUS)).to_contain_text(status)

    def expect_not_found(self):
        """Used for tenant-isolation negative tests: a user from Tenant B
        navigating directly to Tenant A's project ID must see a not-found
        state, never the project's real data (see BUG-005)."""
        expect(self.page.locator(self.NOT_FOUND_BANNER)).to_be_visible(
            timeout=settings.DEFAULT_TIMEOUT_MS
        )
        expect(self.page.locator(self.PROJECT_TITLE)).to_have_count(0)

    def get_team_member_count(self) -> int:
        return self.page.locator(self.TEAM_MEMBER_ITEM).count()
