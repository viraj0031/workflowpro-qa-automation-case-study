# Test Plan — WorkFlow Pro (B2B Multi-Tenant SaaS)

## 1. Introduction

### 1.1 Purpose
This plan defines the scope, approach, resources, and schedule of testing
activities for WorkFlow Pro's core project-management workflows, across web,
mobile, and API layers, with a focus on **multi-tenant data isolation**,
**authentication reliability**, and **cross-platform consistency**.

### 1.2 Product Under Test
"WorkFlow Pro" — a B2B project management SaaS platform. Multi-tenant
(subdomain-per-company), supports web browsers and native/mobile-web
clients, and integrates with third-party services.

### 1.3 Document Scope
This plan covers the three assessment areas end-to-end: flaky-test root
causing (Part 1), framework design (Part 2), and API+UI+mobile integration
testing with tenant isolation (Part 3).

## 2. Test Objectives

1. Verify authentication (including 2FA) is reliable and secure across tenants and roles.
2. Verify strict tenant data isolation at the API, web UI, and mobile UI layers — no client can ever see another tenant's data, whether through the UI, direct API calls, or ID enumeration.
3. Verify core project CRUD operations behave consistently across web and mobile.
4. Verify role-based access control (Admin / Manager / Employee) is enforced consistently across all surfaces.
5. Establish an automation framework that is maintainable, scalable to new tenants/roles/platforms, and produces actionable reporting.

## 3. Scope

### 3.1 In Scope
- Login / authentication / 2FA / session handling
- Multi-tenant access boundaries (web + API)
- Project creation, read, and listing (API → Web UI → Mobile UI flow)
- Role-based permission checks (Admin/Manager/Employee)
- Cross-browser (Chrome, Firefox, Safari/WebKit) and cross-device (iOS, Android via BrowserStack) execution of critical-path tests
- API contract validation for `/api/v1/projects` and the login endpoint
- Non-functional: page-load performance budget (smoke check only, not full perf testing), basic accessibility smoke checks, error-state UX

### 3.2 Out of Scope (flagged, would clarify with stakeholders — see §7)
- Full performance/load testing (would require a dedicated tool, e.g. k6/Locust, and a non-prod perf environment)
- Full security penetration testing (tenant isolation *functional* tests are in scope; formal pen-testing is not)
- Native mobile app deep-linking / push notifications (unclear if a native app exists vs. responsive web — see assumption)
- Billing/subscription flows (not mentioned in the case study)
- Third-party integration testing beyond confirming the integration point exists (unspecified which third-party services)
- Localization/i18n (no requirement given)

## 4. Requirements Analysis

### 4.1 Functional Requirements (derived from the case study)

| ID | Requirement |
|---|---|
| FR-01 | Users can log in with email + password |
| FR-02 | Some users require a second authentication factor (2FA) at login |
| FR-03 | On successful login, the user is redirected to their tenant dashboard |
| FR-04 | Dashboard content (welcome message, projects) loads asynchronously after initial page load |
| FR-05 | A logged-in user sees only projects/data belonging to their own tenant |
| FR-06 | Projects can be created via a REST API (`POST /api/v1/projects`) scoped to a tenant via `X-Tenant-ID` header and an auth `Bearer` token |
| FR-07 | A project created via API becomes visible in the web UI for the correct tenant |
| FR-08 | A project created via API is accessible/visible on the mobile client for the correct tenant |
| FR-09 | Users have one of three roles — Admin, Manager, Employee — with differing permissions |
| FR-10 | The platform supports multiple named tenants, each with its own subdomain (e.g., `company1.workflowpro.com`) |

### 4.2 Non-Functional Requirements (derived + reasonably inferred)

| ID | Requirement |
|---|---|
| NFR-01 | **Security/Isolation:** No tenant can access another tenant's data under any circumstance, including direct API calls with a mismatched/forged `X-Tenant-ID` |
| NFR-02 | **Reliability:** Core login/dashboard flow must not be flaky — this is explicitly the trigger for this assessment |
| NFR-03 | **Cross-browser compatibility:** Core flows work on Chrome, Firefox, and Safari |
| NFR-04 | **Cross-device compatibility:** Core flows work on representative iOS and Android devices |
| NFR-05 | **Performance (smoke-level):** Dashboard becomes interactive within an acceptable budget (proposed: <5s on broadband CI network conditions — to be confirmed with stakeholders) |
| NFR-06 | **Usability/Accessibility (smoke-level):** Key interactive elements are reachable via keyboard and have accessible labels |
| NFR-07 | **Maintainability:** Test automation must isolate selectors (POM) so UI changes require single-point updates |
| NFR-08 | **CI/CD compatibility:** Suite must run headlessly and deterministically in CI, on multiple browsers/screen sizes, without environment-specific flakiness |

## 5. Test Approach / Strategy

| Layer | Tooling | Approach |
|---|---|---|
| API | pytest + `requests` | Contract + negative + tenant-isolation tests, run first in the pipeline (fastest, cheapest signal) |
| Web UI | Playwright (Python) + POM | Explicit waits on state (network idle / element visible), not fixed sleeps; auth via API-seeded storage state |
| Mobile | Playwright (mobile web emulation) for fast local checks + BrowserStack (real devices) for release-gate smoke | Two-tier: emulated devices in every CI run, real-device BrowserStack subset before release |
| Integration | pytest orchestrating API → UI → Mobile in one flow | Validates that data created at one layer is correctly and exclusively surfaced at the others |

### 5.1 Test Levels
- **Smoke** — subset run on every commit (login, dashboard load, project create/visible)
- **Regression** — full suite, nightly and pre-release
- **Exploratory** — manual, time-boxed sessions targeting tenant-isolation edge cases and new features before they're automated

### 5.2 Test Types Applied
Positive, Negative, Boundary, Edge-case, Exploratory, Security (isolation-focused), Cross-platform/compatibility, Regression.

## 6. Entry / Exit Criteria

**Entry:** Build deployed to test environment; test data/tenants provisioned; API endpoints reachable; credentials available for all roles × tenants.

**Exit:** 100% of Smoke suite passing; ≥95% of Regression suite passing with no open Critical/High severity defects; all tenant-isolation tests passing (zero tolerance — any isolation failure blocks release); reports published.

## 7. Assumptions & Open Questions (would ask the stakeholder/PM)

1. Is 2FA per-user or configurable per-tenant? *(Assumed: per-user flag)*
2. Is "mobile" a native app (iOS/Android) or responsive/mobile-web? This significantly changes tooling (Appium vs. Playwright mobile emulation + BrowserStack). *(Assumed: responsive web app, tested via mobile viewport emulation + BrowserStack real-device web sessions, since no app store links/bundle IDs were provided)*
3. What is the actual RBAC permission matrix for Admin/Manager/Employee? Not specified — needed to write meaningful role-based test cases beyond "role X can/cannot see project settings."
4. Is there a rate limit / lockout policy on failed logins (relevant to negative + security tests)?
5. What third-party integrations exist, and are there sandbox/mock credentials for them?
6. Is there a dedicated, resettable QA/staging environment per tenant, or do tests share a persistent environment (affects test data cleanup strategy)?
7. What's the SLA/budget for BrowserStack usage — parallel session limit — since this drives our parallelization strategy?
8. Is there an existing design system with stable `data-testid` attributes, or do we need to request them from engineering? *(Assumed: yes, or that we can request them — flagged as a process risk since the original login script used fragile `#id` selectors)*

## 8. Live Session Talking Points (prepared)

- **Flaky test prevention:** auto-waiting via Playwright's web-first assertions, API-seeded auth instead of UI login-per-test, explicit `wait_for_load_state("networkidle")` + element-state waits instead of sleeps, retry-on-CI-only via pytest-rerunfailures for genuinely transient network blips (not as a crutch for real bugs), isolating test data per test run (UUID-suffixed project names) to avoid cross-test collisions.
- **Framework scalability:** adding a tenant = one entry in `data/tenants.json`, no code change; adding a role = one fixture parametrization; adding a platform = one BrowserStack capability entry.
- **Multi-tenant test data:** provision via API in `setup`, tear down in `teardown`/fixture finalizer, namespaced (`{tenant}-{run_id}-{purpose}`) to allow safe parallel execution.
- **BrowserStack cost optimization:** real-device matrix only for a curated smoke set (~10-15 tests) pre-release; full regression runs on Playwright's local WebKit/Chromium/Firefox + emulated mobile viewports; use BrowserStack's local testing sparingly and always via parallel session pooling, not sequential.
- **CI/CD & parallel execution:** shard by test file via `pytest-xdist` (`-n auto`), split API/UI/integration into separate CI jobs that run concurrently, fail fast on the API job since it's cheapest/fastest signal.
- **Monitoring/reporting:** trend pass-rate and flaky-test-rate over time from the JSON report artifacts (a test that flips pass/fail across recent runs without code changes is flagged for triage, not just re-run).
