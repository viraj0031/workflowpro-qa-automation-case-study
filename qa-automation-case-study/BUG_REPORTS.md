# Bug Reports

Issues identified while analyzing the provided flaky test code and while
designing the automation framework. Filed in the format the team would use
in Jira. Note: BUG-001 to BUG-003 are **process/code defects in the
original intern test script** (Part 1 deliverable); BUG-004 to BUG-006 are
**hypothesized product defects** the test design is built to catch, flagged
here per the assignment's request to "generate bug reports for potential
issues found."

---

### BUG-001 — Login test uses no explicit waits; relies on implicit timing
- **Severity:** High | **Priority:** P1
- **Component:** Test Automation / `test_user_login`
- **Description:** `page.fill()` and `page.click()` are called immediately after `page.goto()` and after each other with no wait for the login form or the post-login dashboard to be interactive. Playwright's auto-waiting covers *element actionability* (it won't click a hidden/disabled button) but does **not** wait for asynchronous app state like a client-side redirect completing or dashboard data finishing its fetch.
- **Steps to Reproduce:** Run `test_user_login` repeatedly in CI, especially under CPU-throttled/shared runners.
- **Expected:** Test passes consistently regardless of environment speed.
- **Actual:** Intermittent failure on `assert page.url == ".../dashboard"` — the assertion fires before the client-side redirect resolves.
- **Root Cause:** Race condition between assertion and async navigation/render.
- **Fix:** Use `page.wait_for_url("**/dashboard")` and `page.locator(".welcome-message").wait_for(state="visible")` (web-first assertions) instead of a bare equality check immediately after a click. Implemented in `pages/login_page.py::login()`.

### BUG-002 — Hardcoded credentials and tenant URLs in test body
- **Severity:** Medium | **Priority:** P2
- **Component:** Test Automation
- **Description:** `admin@company1.com` / `password123` and the base URL are hardcoded directly in the test function.
- **Impact:** Cannot run against different environments (dev/staging/prod) without editing test code; secrets committed to source control; cannot data-drive across tenants.
- **Fix:** Externalized to `.env` + `config.py` + `data/tenants.json` / `data/users.json`, injected via pytest fixtures.

### BUG-003 — No 2FA handling despite 2FA being a stated app behavior
- **Severity:** High | **Priority:** P1
- **Component:** Test Automation
- **Description:** The case study states "login includes 2FA for some users," but neither test branches on this. Any test user that happens to require 2FA will fail unpredictably (looks flaky, is actually a coverage gap) — this is a strong candidate for the "sometimes passes, sometimes fails" symptom, if the test pool of users is not held constant.
- **Fix:** `LoginPage.login()` now checks for a 2FA challenge element after submitting credentials and handles it via a test-only OTP bypass/fixture (see `utils/auth_helper.py`); a dedicated `test_login_with_2fa` case makes this behavior explicit rather than incidental.

### BUG-004 (hypothesized product defect) — Possible tenant leakage via unscoped selector matching
- **Severity:** Critical | **Priority:** P0
- **Component:** Web UI / Dashboard
- **Description:** `test_multi_tenant_access` asserts every visible `.project-card` contains "Company2" in its text. This is a reasonable UI smoke check but is **not sufficient** to prove isolation — it doesn't verify the underlying API response is tenant-scoped, only that visible text happens to match. A backend bug that returns all tenants' projects but a frontend that merely *labels* them by tenant name would pass this assertion while being a critical data leak.
- **Recommendation:** Isolation must be verified at the **API response level** (assert the raw JSON `tenant_id` on every returned project, not just rendered text), in addition to the UI smoke check. Implemented as `TC-SEC-003`/`TC-SEC-004` and `tests/api/test_projects_api.py::test_project_list_excludes_other_tenants`.

### BUG-005 (hypothesized product defect) — Potential IDOR on project detail endpoint
- **Severity:** Critical | **Priority:** P0
- **Component:** API
- **Description:** The spec shows `POST /api/v1/projects` returning a simple incrementing `id` (`123`). If `GET /api/v1/projects/{id}` does not independently verify the requester's `X-Tenant-ID`/token against the project's owning tenant, an authenticated user from Tenant B could enumerate Tenant A's project IDs and read/modify their data.
- **Recommendation:** Explicit negative test `TC-SEC-002` — authenticate as Tenant B, request Tenant A's known project ID, assert `403`/`404` (never `200`).

### BUG-006 (hypothesized product defect) — No visible duplicate-submission guard
- **Severity:** Medium | **Priority:** P3
- **Component:** Web UI / Project Creation Form
- **Description:** Nothing in the spec indicates the create-project button is disabled after first click. On a slow network, a double-click could create two projects.
- **Recommendation:** `TC-RESIL-003` (rapid double-submit) added to the boundary/edge-case set; flagged for confirmation with the frontend team rather than assumed as broken.

---

## Severity/Priority Legend
- **Severity** = impact if it occurs (Critical = data breach/loss, High = feature broken, Medium = degraded UX, Low = cosmetic)
- **Priority** = urgency of fixing (P0 = block release, P1 = fix this sprint, P2 = next sprint, P3 = backlog)
