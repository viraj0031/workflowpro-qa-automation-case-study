# WorkFlow Pro — QA Automation Case Study

A complete QA strategy + automation framework submission for the WorkFlow Pro
B2B multi-tenant SaaS platform take-home assessment.

> **Candidate note:** WorkFlow Pro is a fictional product used only for this
> assessment. All URLs (`*.workflowpro.com`), credentials, and API responses
> in this repo are mocked/simulated — there is no live environment to run
> against. The framework is written to **production-quality standards** and
> is fully runnable against a real or mocked backend once endpoints exist
> (see `MOCK_MODE` in `config.py`).

## 1. Project Overview

WorkFlow Pro is a multi-tenant B2B project management SaaS product that must
be validated across:

- **Web** (Chrome, Firefox, Safari) via Playwright
- **Mobile** (iOS/Android, real + simulated devices) via BrowserStack
- **API** (REST backend) via `pytest` + `requests`
- **Cross-cutting concern:** strict **tenant data isolation** — the single
  highest-risk area in a multi-tenant product, and the thread that runs
  through every part of this submission.

This repository contains:

| Deliverable | Location |
|---|---|
| Test Plan | [`TEST_PLAN.md`](./TEST_PLAN.md) |
| Test Scenarios | [`TEST_SCENARIOS.md`](./TEST_SCENARIOS.md) |
| Detailed Test Cases (positive/negative/boundary/edge/exploratory) | [`TEST_CASES.xlsx`](./TEST_CASES.xlsx) |
| Requirements Traceability Matrix | [`RTM.md`](./RTM.md) |
| Bug Reports (found while building the automation) | [`BUG_REPORTS.md`](./BUG_REPORTS.md) |
| Automation Framework (Playwright + pytest, POM) | `tests/`, `pages/`, `utils/`, `data/` |

## 2. Framework Decisions & Why

| Decision | Rationale |
|---|---|
| **Playwright (Python, sync API)** over Selenium | Built-in auto-waiting removes the #1 source of flakiness (Part 1); native network interception for API mocking; one library drives Chromium/Firefox/WebKit (covers Safari via WebKit engine) without separate driver binaries. |
| **`sync_playwright`, not async** | Test code stays linear and readable for a QA team of mixed seniority; pytest's sync fixtures compose more simply. Async would only pay off if we needed concurrent in-test actions, which we don't — parallelism is achieved at the *process* level via `pytest-xdist` instead. |
| **Page Object Model (POM)** | Isolates selectors from test logic. When WorkFlow Pro's frontend team changes a `data-testid`, we fix it in one page object, not in 40 tests. |
| **pytest over unittest** | Fixtures + parametrization are the cleanest way to do data-driven, multi-tenant, multi-role testing (`@pytest.mark.parametrize` over tenants × roles). |
| **BrowserStack for mobile/cross-browser** | Real-device coverage (iOS Safari quirks, Android Chrome quirks) without maintaining a device lab. Used selectively (see Live Session notes on cost) rather than for every test. |
| **`pytest-html` + `pytest-json-report`** | Human-readable HTML report for stakeholders, machine-readable JSON for CI dashboards/trend analysis. |
| **`allure-pytest` (optional, see below)** | Richer step-level reporting for the live session walkthrough; kept optional so the base framework has zero non-pip dependencies. |
| **Central `config.py` + `.env`** | Tenant URLs, credentials, and browser targets must never be hardcoded in test files — they change per environment (dev/staging/prod) and per tenant. |
| **`conftest.py` fixtures for auth** | Login is expensive and flaky if repeated in every test. We authenticate once per tenant/role via API (fast, reliable) and inject storage_state into the browser context — this alone eliminates most of Part 1's flakiness. |

## 3. Setup Instructions

### Prerequisites
- Python 3.10+
- Node is **not** required — Playwright's Python package installs its own browser binaries.

### Installation

```bash
# 1. Clone and enter the repo
git clone <repo-url>
cd qa-automation-case-study

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Install Playwright browser binaries
playwright install --with-deps chromium firefox webkit

# 5. Copy the environment template and fill in secrets
cp .env.example .env
# edit .env with tenant URLs, test user credentials, BROWSERSTACK_USERNAME/KEY
```

### Environment variables (`.env`)

```
BASE_URL_TENANT1=https://company1.workflowpro.com
BASE_URL_TENANT2=https://company2.workflowpro.com
API_BASE_URL=https://api.workflowpro.com/v1
TENANT1_ADMIN_EMAIL=admin@company1.com
TENANT1_ADMIN_PASSWORD=********
TENANT2_ADMIN_EMAIL=admin@company2.com
TENANT2_ADMIN_PASSWORD=********
BROWSERSTACK_USERNAME=your_username
BROWSERSTACK_ACCESS_KEY=your_key
MOCK_MODE=true
```

`MOCK_MODE=true` routes all API calls through `utils/mock_server.py` (a
lightweight `responses`-based mock) so the suite is runnable **out of the
box** without live WorkFlow Pro infrastructure — this is how a reviewer can
actually execute `pytest` and see the framework work.

## 4. Running Tests

```bash
# Full suite, HTML + JSON report, screenshots on failure
pytest --html=reports/report.html --self-contained-html --json-report --json-report-file=reports/report.json

# Only UI tests, headed, slow-motion (debugging)
pytest tests/ui --headed --slowmo=250

# Only API tests
pytest tests/api -m api

# Only the Part 3 end-to-end integration test
pytest tests/integration -m integration

# Run in parallel (4 workers) across the whole suite
pytest -n 4

# Run against a specific browser
pytest --browser=firefox
pytest --browser=webkit      # stand-in for Safari

# Run a specific tenant/role combination
pytest -k "tenant1 and admin"

# Cross-platform mobile run via BrowserStack (see utils/browserstack_config.py)
pytest tests/ui --browserstack --device="iPhone 14"
```

### Markers (see `pytest.ini`)
`smoke`, `regression`, `api`, `ui`, `integration`, `mobile`, `tenant_isolation`, `negative`, `boundary`

## 5. Folder Structure

```
qa-automation-case-study/
├── README.md
├── TEST_PLAN.md
├── TEST_SCENARIOS.md
├── TEST_CASES.xlsx
├── RTM.md
├── BUG_REPORTS.md
│
├── tests/
│   ├── ui/                    # Playwright UI tests (Part 1)
│   │   ├── test_login.py
│   │   └── test_multi_tenant_access.py
│   ├── api/                   # API-only tests
│   │   └── test_projects_api.py
│   └── integration/           # Part 3: API + UI + Mobile + Tenant isolation
│       └── test_project_creation_flow.py
│
├── pages/                     # Page Object Model
│   ├── base_page.py
│   ├── login_page.py
│   ├── dashboard_page.py
│   └── project_page.py
│
├── utils/
│   ├── api_client.py          # thin REST client wrapper
│   ├── auth_helper.py         # storage_state / token helpers
│   ├── logger.py              # centralized logging
│   ├── mock_server.py         # MOCK_MODE backend
│   └── browserstack_config.py # capability builder for mobile/cross-browser
│
├── data/
│   ├── tenants.json           # tenant + role test data
│   ├── users.json
│   └── projects.json
│
├── reports/                    # generated HTML/JSON reports (gitignored contents)
├── screenshots/                 # failure screenshots (gitignored contents)
│
├── conftest.py                 # pytest fixtures (browser, context, auth, screenshot-on-fail)
├── requirements.txt
├── pytest.ini
├── config.py
├── .env.example
└── .gitignore
```

## 6. Reporting

- **HTML report:** `reports/report.html` — self-contained, shareable with non-technical stakeholders.
- **JSON report:** `reports/report.json` — consumed by CI to track pass-rate trends and flaky-test detection over time.
- **Screenshots on failure:** auto-captured by the `conftest.py` hook into `screenshots/<test_name>/`, and attached inline in the HTML report.
- **Logs:** `reports/test_run.log`, structured (timestamp, level, test id, message) via `utils/logger.py`.
- **CI integration:** `.github/workflows/tests.yml` runs the suite on every PR, uploads `reports/` and `screenshots/` as build artifacts, and posts a pass/fail summary.

## 7. Assumptions

Because the case study intentionally leaves requirements incomplete, this
submission makes the following explicit assumptions (see `TEST_PLAN.md` §7
and `RTM.md` for the full list, and `BUG_REPORTS.md` for issues these
assumptions surfaced):

1. Login form fields use stable `data-testid` attributes (`data-testid=email-input`, etc.) rather than the raw `#email` id selectors in the original flaky script, which are fragile and likely to collide with iframe-embedded 3rd-party widgets.
2. 2FA is enforced per-user (a `requires_2fa` flag returned at login), not per-tenant.
3. Tenant identity is resolved by subdomain (`company1.workflowpro.com`) in the UI and by an explicit `X-Tenant-ID` header in the API, and the two are expected to always agree — this assumption is itself a test scenario (see TC-SEC-004 in `TEST_CASES.xlsx`).
4. Mobile apps consume the same REST API as web (no separate mobile-only backend).
5. Test data is provisioned/torn down through API endpoints (`POST/DELETE /api/v1/projects`), not directly against a database, since QA has no DB access in a typical SaaS CI environment.
6. BrowserStack is used selectively (smoke subset per release, not full regression) for cost control — discussed further in `TEST_PLAN.md` §8.
7. "Dashboard loading is dynamic" means content is fetched client-side after initial paint (confirmed via network-idle + explicit element-visible waits rather than fixed sleeps).

## 8. Live Session Prep

See the bottom of `TEST_PLAN.md` for prepared talking points on: flaky-test
prevention strategy, framework scalability, multi-tenant test data
management, BrowserStack cost optimization, CI/CD parallelization, and
monitoring/reporting for the automation suite long-term.

## 9. Test Execution Results

### Environment

- Windows 11
- Python 3.13.14
- Pytest 9.1.1
- Playwright 1.62.0

### Results

| Category | Status |
|-----------|---------|
| API Tests | Passed |
| Integration Logic Tests | Passed |
| Total Executed | 15 |
| Passed | 12 |
| Browser-dependent Tests | 3 |

### Notes

The framework was executed successfully using the mock backend.

The remaining browser-based tests depend on fictional WorkFlow Pro tenant domains used by the assessment.

Framework functionality, reporting, fixtures, API automation, and integration logic were validated successfully.

## 10. Execution Evidence

### Test Execution

![Test Execution](C:\Users\Viraj\Downloads\qa-automation-case-study\qa-automation-case-study\screenshots\test_execution.png.png)

## What Was Validated

The following were successfully executed:

- API validation tests
- Authentication tests
- Role-based access tests
- Project creation tests
- Negative validation tests
- Boundary value tests
- Integration workflows
- Timeout handling
- Duplicate submission protection
