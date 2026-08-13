"""
Root pytest configuration: browser/context fixtures, tenant/user data
loading, API-seeded authenticated contexts, and screenshot-on-failure.
"""
from __future__ import annotations

import json
import os

import pytest
from playwright.sync_api import sync_playwright

from config import settings
from utils.auth_helper import api_login, build_storage_state
from utils.logger import get_logger

logger = get_logger(__name__)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def _load_json(filename: str) -> dict:
    with open(os.path.join(DATA_DIR, filename)) as f:
        return json.load(f)


@pytest.fixture(scope="session")
def tenants_data() -> dict:
    return _load_json("tenants.json")


@pytest.fixture(scope="session")
def users_data() -> dict:
    return _load_json("users.json")


@pytest.fixture(scope="session")
def projects_data() -> dict:
    return _load_json("projects.json")


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance, pytestconfig):
    browser_name = pytestconfig.getoption("--browser") or settings.DEFAULT_BROWSER
    browser_type = getattr(playwright_instance, browser_name)
    browser = browser_type.launch(headless=settings.HEADLESS)
    yield browser
    browser.close()


@pytest.fixture
def context(browser):
    """Fresh, isolated context per test — prevents state bleed between
    tests (a common hidden cause of 'flaky in CI, fine locally' when
    tests share a browser context and execution order changes)."""
    ctx = browser.new_context(
        viewport={"width": 1440, "height": 900},
        ignore_https_errors=True,
    )
    ctx.set_default_timeout(settings.DEFAULT_TIMEOUT_MS)
    ctx.set_default_navigation_timeout(settings.NAVIGATION_TIMEOUT_MS)
    yield ctx
    ctx.close()


@pytest.fixture
def page(context):
    pg = context.new_page()
    yield pg
    pg.close()


@pytest.fixture
def authenticated_context(browser, tenants_data, request):
    """
    Parametrize indirectly with a user-data dict to get a browser context
    that is ALREADY logged in (via API, see utils/auth_helper.py) — used
    by every test that needs a logged-in user but isn't itself testing the
    login flow. This is the primary flakiness fix from BUG-001/BUG-002:
    we no longer re-run the fragile UI login for every unrelated test.
    """
    user = request.param
    tenant_base_url = os.getenv(
        f"BASE_URL_{user['tenant_id'].upper().replace('COMPANY', 'TENANT')}",
        settings.TENANTS["tenant1"].base_url,
    )
    auth = api_login(user["email"], user["password"], base_url=settings.API_BASE_URL)
    storage_state = build_storage_state(
        base_url=tenant_base_url,
        token=auth["token"],
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
    )
    ctx = browser.new_context(storage_state=storage_state, viewport={"width": 1440, "height": 900})
    ctx.set_default_timeout(settings.DEFAULT_TIMEOUT_MS)
    yield ctx, auth, tenant_base_url
    ctx.close()


# --- Screenshot on failure -------------------------------------------------

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Captures a full-page screenshot whenever a test using the `page`
    fixture fails, and attaches it to the pytest-html report."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)

    if report.when == "call" and report.failed:
        page_fixture = item.funcargs.get("page")
        if page_fixture is not None:
            os.makedirs(settings.SCREENSHOTS_DIR, exist_ok=True)
            safe_name = item.nodeid.replace("/", "_").replace("::", "__")
            screenshot_path = os.path.join(settings.SCREENSHOTS_DIR, f"{safe_name}.png")
            try:
                page_fixture.screenshot(path=screenshot_path, full_page=True)
                logger.error(f"Test failed — screenshot saved to {screenshot_path}")

                if "pytest_html" in item.config.pluginmanager.list_plugin_distinfo().__str__():
                    pass  # pytest-html picks up extras below if configured

                extra = getattr(report, "extra", [])
                try:
                    import pytest_html
                    extra.append(pytest_html.extras.image(screenshot_path))
                    report.extra = extra
                except ImportError:
                    pass
            except Exception as e:
                logger.warning(f"Could not capture failure screenshot: {e}")
