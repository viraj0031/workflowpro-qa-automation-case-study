# Test Scenarios — WorkFlow Pro

High-level scenarios grouped by feature area. Each scenario expands into one
or more detailed test cases in `TEST_CASES.xlsx` (see the `Scenario ID`
column there for the mapping).

## SCN-AUTH — Authentication & Session

| ID | Scenario |
|---|---|
| SCN-AUTH-01 | User logs in successfully with valid credentials, no 2FA required |
| SCN-AUTH-02 | User logs in successfully with valid credentials, 2FA required |
| SCN-AUTH-03 | User fails login with invalid password |
| SCN-AUTH-04 | User fails login with non-existent email |
| SCN-AUTH-05 | User submits empty/partial login form |
| SCN-AUTH-06 | User session persists across page reload; expires after configured timeout |
| SCN-AUTH-07 | User is redirected to originally requested page after login (deep-link preservation) |
| SCN-AUTH-08 | Login form resists basic injection input (security smoke) |
| SCN-AUTH-09 | Login works consistently across Chrome/Firefox/Safari and across fast/slow simulated network conditions |

## SCN-TENANT — Multi-Tenant Isolation

| ID | Scenario |
|---|---|
| SCN-TENANT-01 | Logged-in user sees only their own tenant's projects on the dashboard |
| SCN-TENANT-02 | Directly navigating to another tenant's subdomain while authenticated for tenant A does not leak tenant A session/data |
| SCN-TENANT-03 | API call with valid token for Tenant A but `X-Tenant-ID` header for Tenant B is rejected |
| SCN-TENANT-04 | API call attempting to fetch/update a project by ID belonging to another tenant (IDOR-style) is rejected |
| SCN-TENANT-05 | Search/filter functionality never returns cross-tenant results |
| SCN-TENANT-06 | Newly created project is visible ONLY within its owning tenant, across web and mobile |

## SCN-PROJ — Project Lifecycle (API + UI + Mobile)

| ID | Scenario |
|---|---|
| SCN-PROJ-01 | Project created via API appears correctly in web UI (name, description, status, team members) |
| SCN-PROJ-02 | Project created via API appears correctly on mobile (responsive layout, no truncation/overflow) |
| SCN-PROJ-03 | Project creation with boundary-length name/description (0, 1, max, max+1 chars) |
| SCN-PROJ-04 | Project creation with missing required fields returns proper validation error |
| SCN-PROJ-05 | Project creation with an already-used name within the same tenant (duplicate handling) |
| SCN-PROJ-06 | Project list reflects real-time/near-real-time updates without full page reload where applicable |
| SCN-PROJ-07 | Project with large team_members array (boundary) is handled correctly on all surfaces |

## SCN-RBAC — Role-Based Access Control

| ID | Scenario |
|---|---|
| SCN-RBAC-01 | Admin can create/edit/delete projects |
| SCN-RBAC-02 | Manager can create/edit but not delete (assumption — flagged, see TEST_PLAN §7) |
| SCN-RBAC-03 | Employee has read-only access to projects |
| SCN-RBAC-04 | A role attempting an action outside its permission via direct API call (bypassing UI) is rejected server-side, not just hidden client-side |

## SCN-COMPAT — Cross-Platform / Compatibility

| ID | Scenario |
|---|---|
| SCN-COMPAT-01 | Core login → dashboard → project-view flow passes on Chrome, Firefox, and WebKit/Safari |
| SCN-COMPAT-02 | Core flow passes on representative iOS and Android real devices (BrowserStack) |
| SCN-COMPAT-03 | Layout does not break at common breakpoints (mobile portrait/landscape, tablet, desktop) |

## SCN-RESIL — Resilience / Edge Conditions

| ID | Scenario |
|---|---|
| SCN-RESIL-01 | Dashboard handles slow/degraded network gracefully (loading state shown, no crash/blank screen) |
| SCN-RESIL-02 | API request timeout / 5xx response is handled with a user-visible, non-crashing error state |
| SCN-RESIL-03 | Rapid repeated submission of the login/create-project form does not create duplicate side effects (double-submit protection) |
| SCN-RESIL-04 | Browser back/forward navigation after login does not expose stale/cached tenant data |

## SCN-EXP — Exploratory Charters (manual, time-boxed)

| ID | Charter |
|---|---|
| SCN-EXP-01 | Explore the project creation form for 30 min looking for tenant-isolation leaks via browser devtools network tab (inspecting requests for hardcoded/guessable tenant identifiers) |
| SCN-EXP-02 | Explore mobile responsive behavior across unusual viewport sizes / OS text-scaling settings |
| SCN-EXP-03 | Explore concurrent-session behavior: same user logged in on two devices/tenants simultaneously |
| SCN-EXP-04 | Explore what happens when a tenant is deleted/suspended while a user has an active session |
