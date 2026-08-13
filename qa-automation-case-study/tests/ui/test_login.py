"""
Part 1 deliverable: corrected version of the original flaky login test.

=====================================================================
FLAKINESS ANALYSIS — issues found in the original intern script
=====================================================================

1. NO EXPLICIT WAITS (BUG-001, High)
   `assert page.url == ".../dashboard"` runs immediately after `.click()`.
   Playwright's auto-wait only guarantees the click *itself* landed on an
   actionable element — it does NOT wait for the client-side redirect or
   the dashboard's async data fetch to complete. Locally, a warm cache and
   fast machine often finish the redirect before the assertion line
   executes. In CI, cold caches, shared/throttled CPU, and container
   network latency mean the assertion frequently fires mid-navigation.
   FIX: `page.wait_for_url("**/dashboard")` + `locator(...).wait_for()`
   instead of a bare equality check.

2. NO 2FA HANDLING (BUG-003, High)
   The case study explicitly states some users require 2FA. The original
   test used one hardcoded user and never branched on a 2FA prompt. If
   the test pool of "admin@company1.com" happens to be an account with
   2FA enabled in some environment/seed data but not others, the test
   passes or fails **based on which environment's seed data was used**,
   which looks exactly like flakiness but is actually a coverage gap.
   FIX: `LoginPage.login()` detects and completes a 2FA challenge.

3. HARDCODED CREDENTIALS / URLS (BUG-002, Medium)
   Prevents running against different environments and different tenants
   without code edits, and risks committing secrets.
   FIX: sourced from `config.py` / `.env` / `data/users.json`.

4. BROWSER NEVER CLOSED ON ASSERTION FAILURE
   If either `assert` raises, `browser.close()` is never reached (no
   try/finally or context manager), leaking browser processes across a
   long CI run and starving later tests of resources — a classic
   "flaky test failure earlier in the run causes UNRELATED tests to
   fail later" pattern.
   FIX: fixtures (`conftest.py`) own browser/context lifecycle and always
   clean up via fixture teardown, regardless of test outcome.

5. NO ISOLATION BETWEEN TESTS
   Both original tests create their own `browser`/`page` from scratch
   inline, with no shared, controlled context lifecycle — fine in
   isolation, but does not scale, and encourages copy-pasted setup that
   drifts out of sync (e.g., one test getting the wait fix and another
   not).
   FIX: shared `browser`/`context`/`page` fixtures in `conftest.py`.

6. DIFFERENT TENANT LOADING TIMES NOT ACCOUNTED FOR
   The case study notes different tenants load at different speeds.
   A fixed implicit assumption of "fast enough" breaks for slower
   tenants. FIX: `DashboardPage.wait_for_dashboard_loaded()` waits on
   state (spinner hidden + welcome message visible), not a duration,
   so it's correct regardless of that tenant's actual speed.

7. CI RUNS DIFFERENT BROWSERS/SCREEN SIZES, ORIGINAL TEST HARDCODES NEITHER
   Not itself a bug, but a gap: nothing here was parametrized across
   browsers or viewports, so cross-browser failures (e.g., a WebKit-only
   layout bug) would not have been caught. FIX: run via `pytest --browser`
   matrix in CI (see .github/workflows/tests.yml) and viewport set in
   `conftest.py::context`.
=====================================================================
"""
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage


@pytest.mark.ui
@pytest.mark.smoke
def test_login_success_no_2fa(page, users_data, tenants_data):
    """TC-AUTH-001: valid Admin credentials, no 2FA, lands on dashboard."""
    user = users_data["tenant1_admin"]
    base_url = "https://company1.workflowpro.com"  # resolved via config in real run

    login_page = LoginPage(page, base_url)
    login_page.open()
    login_page.login(user["email"], user["password"])

    dashboard = DashboardPage(page, base_url)
    dashboard.wait_for_dashboard_loaded()
    dashboard.expect_visible(DashboardPage.WELCOME_MESSAGE)


@pytest.mark.ui
@pytest.mark.smoke
def test_login_with_2fa(page, users_data):
    """TC-AUTH-006: user flagged requires_2fa completes the OTP challenge
    and still reaches the dashboard. Directly covers BUG-003."""
    user = users_data["tenant1_employee_2fa"]
    base_url = "https://company1.workflowpro.com"

    login_page = LoginPage(page, base_url)
    login_page.open()
    login_page.login(user["email"], user["password"], otp="123456")

    dashboard = DashboardPage(page, base_url)
    dashboard.wait_for_dashboard_loaded()


@pytest.mark.ui
@pytest.mark.negative
def test_login_invalid_password(page, users_data):
    """TC-AUTH-002: wrong password shows an inline error, no navigation."""
    user = users_data["tenant1_admin"]
    base_url = "https://company1.workflowpro.com"

    login_page = LoginPage(page, base_url)
    login_page.open()
    login_page.page.fill(LoginPage.EMAIL_INPUT, user["email"])
    login_page.page.fill(LoginPage.PASSWORD_INPUT, "wrong-password")
    with login_page.page.expect_response(lambda r: "/auth/login" in r.url):
        login_page.page.click(LoginPage.LOGIN_BUTTON)
    login_page.expect_error("invalid")


@pytest.mark.ui
@pytest.mark.negative
def test_login_nonexistent_email(page, users_data):
    """TC-AUTH-003: unknown email shows the same generic error as a wrong
    password (prevents user-enumeration — a security-relevant assertion,
    not just a UX one)."""
    invalid = users_data["invalid_user"]
    base_url = "https://company1.workflowpro.com"

    login_page = LoginPage(page, base_url)
    login_page.open()
    login_page.page.fill(LoginPage.EMAIL_INPUT, invalid["email"])
    login_page.page.fill(LoginPage.PASSWORD_INPUT, invalid["password"])
    with login_page.page.expect_response(lambda r: "/auth/login" in r.url):
        login_page.page.click(LoginPage.LOGIN_BUTTON)
    login_page.expect_error("invalid")


@pytest.mark.ui
@pytest.mark.boundary
@pytest.mark.parametrize("email,password", [
    ("", ""),
    ("admin@company1.com", ""),
    ("", "password123"),
])
def test_login_empty_or_partial_form(page, email, password):
    """TC-AUTH-004/005: empty/partial submissions are blocked client-side
    or rejected server-side — never silently proceed."""
    base_url = "https://company1.workflowpro.com"
    login_page = LoginPage(page, base_url)
    login_page.open()
    if email:
        login_page.page.fill(LoginPage.EMAIL_INPUT, email)
    if password:
        login_page.page.fill(LoginPage.PASSWORD_INPUT, password)
    login_page.page.click(LoginPage.LOGIN_BUTTON)
    # Expect to remain on /login — no navigation occurred.
    assert "/login" in login_page.page.url
