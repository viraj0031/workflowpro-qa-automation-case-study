"""
Builds TEST_CASES.xlsx from structured data. Run once to (re)generate the
workbook: `python scripts/build_test_cases_xlsx.py`
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FONT_NAME = "Arial"
HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF", size=10)
BODY_FONT = Font(name=FONT_NAME, size=10)
WRAP = Alignment(wrap_text=True, vertical="top")
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

PRIORITY_COLORS = {"Critical": "C00000", "High": "E36C09", "Medium": "BF9000", "Low": "548235"}

HEADERS = [
    "Test Case ID", "Scenario ID", "Title", "Test Type", "Preconditions",
    "Test Steps", "Test Data", "Expected Result", "Priority", "Severity",
    "Automated (Y/N)", "Automation Ref",
]

# Each row: (id, scenario_id, title, type, preconditions, steps, data, expected, priority, severity, automated, automation_ref)
ROWS = [
    # --- AUTH ---
    ("TC-AUTH-001", "SCN-AUTH-01", "Login succeeds with valid credentials, no 2FA", "Positive",
     "User admin@company1.com exists, active, requires_2fa=false; app reachable",
     "1. Navigate to /login\n2. Enter valid email\n3. Enter valid password\n4. Click Login",
     "email=admin@company1.com, password=password123",
     "User is redirected to /dashboard within timeout; welcome message is visible",
     "Critical", "Blocker", "Y", "tests/ui/test_login.py::test_login_success_no_2fa"),

    ("TC-AUTH-002", "SCN-AUTH-03", "Login fails with invalid password", "Negative",
     "User admin@company1.com exists",
     "1. Navigate to /login\n2. Enter valid email\n3. Enter wrong password\n4. Click Login",
     "email=admin@company1.com, password=wrong-password",
     "Login rejected; generic inline error shown; user remains on /login",
     "High", "Major", "Y", "tests/ui/test_login.py::test_login_invalid_password"),

    ("TC-AUTH-003", "SCN-AUTH-04", "Login fails with non-existent email", "Negative",
     "Email does not exist in the system",
     "1. Navigate to /login\n2. Enter unknown email\n3. Enter any password\n4. Click Login",
     "email=nonexistent@company1.com, password=wrongpassword",
     "Same generic error as invalid-password case (no user-enumeration signal)",
     "High", "Major", "Y", "tests/ui/test_login.py::test_login_nonexistent_email"),

    ("TC-AUTH-004", "SCN-AUTH-05", "Login blocked with empty email and password", "Boundary",
     "None", "1. Navigate to /login\n2. Leave both fields empty\n3. Click Login",
     "email='', password=''", "Form does not submit / navigation does not occur; validation shown",
     "Medium", "Minor", "Y", "tests/ui/test_login.py::test_login_empty_or_partial_form"),

    ("TC-AUTH-005", "SCN-AUTH-05", "Login blocked with only email filled", "Boundary",
     "None", "1. Navigate to /login\n2. Fill email only\n3. Click Login",
     "email=admin@company1.com, password=''", "Form does not submit; validation shown",
     "Medium", "Minor", "Y", "tests/ui/test_login.py::test_login_empty_or_partial_form"),

    ("TC-AUTH-006", "SCN-AUTH-02", "Login succeeds for user requiring 2FA", "Positive",
     "User employee@company1.com exists with requires_2fa=true",
     "1. Navigate to /login\n2. Enter valid email/password\n3. Submit\n4. Enter OTP\n5. Submit OTP",
     "email=employee@company1.com, password=password123, otp=123456",
     "2FA challenge appears after step 3; user reaches /dashboard after step 5",
     "Critical", "Blocker", "Y", "tests/ui/test_login.py::test_login_with_2fa"),

    ("TC-AUTH-007", "SCN-AUTH-07", "Deep link is preserved through login redirect", "Edge Case",
     "User is logged out; attempts to open a specific project URL directly",
     "1. Navigate directly to /projects/123 while unauthenticated\n2. Get redirected to /login\n3. Log in successfully",
     "Any valid tenant1 user; project 123 exists for that tenant",
     "After login, user lands on /projects/123, not the generic dashboard",
     "Low", "Minor", "N", "Backlog — not yet automated, requires deep-link redirect param confirmation"),

    # --- TENANT ISOLATION ---
    ("TC-TENANT-001", "SCN-TENANT-01", "Dashboard shows only own-tenant projects (UI)", "Positive",
     "Tenant2 admin logged in; at least one Company2 project exists",
     "1. Log in as tenant2 admin\n2. Load dashboard\n3. Inspect all visible project cards",
     "user@company2.com", "Every visible project card belongs to Company2",
     "Critical", "Blocker", "Y", "tests/ui/test_multi_tenant_access.py::test_dashboard_shows_only_own_tenant_projects"),

    ("TC-TENANT-005", "SCN-TENANT-05", "API project list excludes other tenants' data", "Security",
     "Tenant1 admin token/header available; projects exist across tenants",
     "1. Authenticate as tenant1 admin\n2. GET /projects\n3. Inspect tenant_id of every item returned",
     "N/A", "All returned projects have tenant_id == company1",
     "Critical", "Blocker", "Y", "tests/ui/test_multi_tenant_access.py::test_api_project_list_excludes_other_tenants"),

    ("TC-SEC-002", "SCN-TENANT-03", "API rejects mismatched token/header tenant", "Security/Negative",
     "Valid tenant1 token available",
     "1. Build request with tenant1 Bearer token\n2. Set X-Tenant-ID header to company2\n3. GET /projects",
     "token=tenant1, header=company2", "403 Forbidden, error=tenant_mismatch",
     "Critical", "Blocker", "Y", "tests/ui/test_multi_tenant_access.py::test_api_rejects_mismatched_tenant_header"),

    ("TC-SEC-003", "SCN-TENANT-04", "API blocks cross-tenant project access by ID (IDOR)", "Security/Negative",
     "A project exists that belongs to Company1; Company2 admin is authenticated",
     "1. Create project as tenant1 admin, capture ID\n2. Authenticate as tenant2 admin\n3. GET /projects/{id}",
     "Known tenant1 project ID, tenant2 credentials", "404 Not Found (never 200, never a different confirming error)",
     "Critical", "Blocker", "Y", "tests/ui/test_multi_tenant_access.py::test_api_cross_tenant_project_id_access_denied"),

    ("TC-SEC-004", "SCN-TENANT-06", "New project invisible to other tenant across API+Web", "Security",
     "Fresh project created via API for tenant1",
     "1. Create project as tenant1\n2. As tenant2: GET /projects/{id}\n3. As tenant2: GET /projects (list)\n4. As tenant2 in browser: navigate to /projects/{id}",
     "Fresh unique project name", "404 on direct fetch; absent from list; UI shows not-found state",
     "Critical", "Blocker", "Y", "tests/integration/test_project_creation_flow.py::test_project_creation_flow_tenant_isolation"),

    # --- PROJECT LIFECYCLE / API ---
    ("TC-API-001", "SCN-PROJ-01", "Create project with valid data", "Positive",
     "Authenticated tenant1 Admin", "1. POST /projects with valid name/description/team_members",
     "name='QA Automation Rollout'", "201 Created; response echoes name, status=active, has id",
     "Critical", "Blocker", "Y", "tests/api/test_projects_api.py::test_create_project_success"),

    ("TC-API-004", "SCN-PROJ-04", "Create project missing required name", "Negative",
     "Authenticated tenant1 Admin", "1. POST /projects with no 'name' field",
     "description only, no name", "422 Unprocessable Entity; field=name",
     "High", "Major", "Y", "tests/api/test_projects_api.py::test_create_project_missing_name"),

    ("TC-API-005", "SCN-PROJ-03", "Create project with 1-character name (lower boundary)", "Boundary",
     "Authenticated tenant1 Admin", "1. POST /projects with name='A'",
     "name='A'", "201 Created", "Medium", "Minor", "Y",
     "tests/api/test_projects_api.py::test_create_project_name_boundary_min"),

    ("TC-API-006", "SCN-PROJ-03", "Create project with 200-char name (assumed max boundary)", "Boundary",
     "Authenticated tenant1 Admin", "1. POST /projects with a 200-character name",
     "name='P'*200", "201 Created; name returned unmodified",
     "Medium", "Minor", "Y", "tests/api/test_projects_api.py::test_create_project_name_boundary_max_200"),

    ("TC-API-007", "SCN-PROJ-03", "Create project with 201-char name (over max boundary)", "Boundary/Negative",
     "Authenticated tenant1 Admin", "1. POST /projects with a 201-character name",
     "name='P'*201", "422 Unprocessable Entity; reason=max_length_200",
     "Medium", "Minor", "Y", "tests/api/test_projects_api.py::test_create_project_name_over_max_201"),

    ("TC-API-008", "SCN-PROJ-01", "Create project with unicode/emoji/special characters in name", "Edge Case",
     "Authenticated tenant1 Admin", "1. POST /projects with name containing unicode, emoji, quotes, angle brackets",
     'name=\'Q4 Rollout — "Phase 2" <Beta> & More \U0001F680\'',
     "201 Created; name returned exactly as submitted, no mangling/truncation",
     "Low", "Minor", "Y", "tests/api/test_projects_api.py::test_create_project_special_characters_name"),

    ("TC-API-009", "SCN-PROJ-07", "Create project with large team_members array", "Edge Case",
     "Authenticated tenant1 Admin", "1. POST /projects with team_members array of 250 emails",
     "team_members = 250 synthetic emails", "201 Created; all 250 members preserved in response",
     "Medium", "Minor", "Y", "tests/api/test_projects_api.py::test_create_project_large_team_members"),

    ("TC-API-010", "SCN-AUTH-08", "Create project fails without authentication", "Security/Negative",
     "No Authorization header supplied", "1. POST /projects with no token",
     "N/A", "401 Unauthorized", "Critical", "Blocker", "Y",
     "tests/api/test_projects_api.py::test_create_project_unauthenticated"),

    ("TC-INT-001", "SCN-PROJ-01", "API-created project renders correctly in web UI", "Positive/Integration",
     "Project created via API for tenant1", "1. Create project via API\n2. Log in (storage-state)\n3. Navigate to /projects/{id}\n4. Verify title/description/status",
     "Project payload from API create step", "UI shows exact name, description, and status=active",
     "Critical", "Blocker", "Y", "tests/integration/test_project_creation_flow.py::test_project_creation_flow_api_to_web_ui"),

    ("TC-INT-002", "SCN-PROJ-02", "API-created project renders correctly on mobile viewport", "Positive/Integration",
     "Project created via API for tenant1", "1. Create project via API\n2. Open project on 390x844 mobile viewport\n3. Verify content + no horizontal overflow",
     "Project payload from API create step", "Title/description visible; scrollWidth <= clientWidth (no overflow)",
     "High", "Major", "Y", "tests/integration/test_project_creation_flow.py::test_project_creation_flow_mobile_viewport"),

    # --- RBAC ---
    ("TC-RBAC-001", "SCN-RBAC-01", "Admin can create a project", "Positive",
     "Authenticated as tenant1 Admin", "1. POST /projects with valid payload",
     "role=Admin", "201 Created", "High", "Major", "Y",
     "tests/api/test_projects_api.py::test_admin_can_create_project"),

    ("TC-RBAC-004", "SCN-RBAC-04", "Employee is blocked from creating a project (server-side)", "Negative/Security",
     "Authenticated as tenant1 Employee", "1. POST /projects with valid payload using Employee token",
     "role=Employee", "403 Forbidden; error=insufficient_role (enforced server-side, not just hidden in UI)",
     "Critical", "Blocker", "Y", "tests/api/test_projects_api.py::test_employee_cannot_create_project"),

    ("TC-RBAC-002", "SCN-RBAC-02", "Manager can create/edit but not delete a project", "Positive/Negative",
     "Authenticated as tenant1 Manager; RBAC matrix confirmed with product owner",
     "1. POST /projects (expect success)\n2. PUT /projects/{id} (expect success)\n3. DELETE /projects/{id} (expect 403)",
     "role=Manager", "Create/edit succeed; delete returns 403",
     "High", "Major", "N", "BLOCKED — RBAC permission matrix not specified in case study (see TEST_PLAN §7, Open Question #3); cannot safely assume delete permission"),

    # --- RESILIENCE / EDGE ---
    ("TC-RESIL-001", "SCN-RESIL-01", "Dashboard loading state handles async data gracefully", "Edge Case",
     "User authenticated; dashboard has async-loaded content", "1. Log in\n2. Observe loading spinner (if present)\n3. Wait for content to appear\n4. Assert load time within soft budget",
     "perf_budget_ms=5000", "Spinner disappears; welcome message becomes visible; load time logged (warns, doesn't hard-fail, if budget exceeded)",
     "Medium", "Minor", "Y", "pages/dashboard_page.py::wait_for_dashboard_loaded (used by tests/ui/test_login.py)"),

    ("TC-RESIL-002", "SCN-RESIL-02", "API client surfaces network timeout as an explicit error", "Edge Case",
     "Simulated network timeout on project-create call", "1. Mock a ConnectTimeout on POST /projects\n2. Attempt to create a project",
     "N/A", "ConnectTimeout exception is raised/propagated, not silently swallowed or hung",
     "Medium", "Minor", "Y", "tests/integration/test_project_creation_flow.py::test_project_creation_api_timeout_handled_gracefully"),

    ("TC-RESIL-003", "SCN-RESIL-03", "Rapid double-submit does not corrupt data (documents current behavior)", "Edge Case",
     "Authenticated tenant1 Admin", "1. POST /projects twice in rapid succession with identical name",
     "Identical name for both requests", "Documents actual behavior (currently: 2 distinct projects created) — flagged in BUG-006 for product-level idempotency fix",
     "Medium", "Minor", "Y", "tests/integration/test_project_creation_flow.py::test_double_submit_does_not_create_duplicate_projects"),

    ("TC-COMPAT-001", "SCN-COMPAT-01", "Core login->dashboard flow passes on Chrome, Firefox, WebKit", "Regression",
     "CI browser matrix configured", "1. Run TC-AUTH-001 against each of chromium/firefox/webkit",
     "N/A", "Test passes identically on all three engines",
     "High", "Major", "Y", ".github/workflows/tests.yml (browser matrix) + tests/ui/test_login.py"),

    ("TC-COMPAT-002", "SCN-COMPAT-02", "Core flow passes on real iOS/Android devices via BrowserStack", "Regression",
     "BrowserStack credentials configured; release-gate smoke run", "1. Run smoke-marked tests against DEVICE_SMOKE_MATRIX entries",
     "See utils/browserstack_config.py::DEVICE_SMOKE_MATRIX", "All smoke tests pass on iPhone 15/Safari and Pixel 8/Chrome",
     "High", "Major", "Y", ".github/workflows/tests.yml (browserstack-smoke job)"),

    ("TC-A11Y-001", "N/A", "Login form is keyboard-navigable with labeled inputs", "Exploratory/Accessibility",
     "None", "1. Tab through the login form using only keyboard\n2. Inspect accessible names of email/password/login controls",
     "N/A", "Focus order is logical; each control has an accessible name (via label or aria-label)",
     "Low", "Minor", "N", "Manual exploratory only — automation backlog item (axe-playwright spike, see RTM.md)"),
]

SCENARIO_ROWS = [
    ("SCN-EXP-01", "Explore project creation form for tenant-isolation leaks via network tab", "Exploratory", "30 min", "QA Engineer"),
    ("SCN-EXP-02", "Explore mobile responsive behavior at unusual viewport sizes / OS text scaling", "Exploratory", "30 min", "QA Engineer"),
    ("SCN-EXP-03", "Explore concurrent-session behavior across two devices/tenants", "Exploratory", "20 min", "QA Engineer"),
    ("SCN-EXP-04", "Explore behavior when a tenant is suspended mid-session", "Exploratory", "20 min", "QA Engineer"),
]


def style_header(ws, ncols):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"


def autosize(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def build():
    wb = openpyxl.Workbook()

    # --- Sheet 1: Test Cases ---
    ws = wb.active
    ws.title = "Test Cases"
    ws.append(HEADERS)
    style_header(ws, len(HEADERS))

    for row in ROWS:
        ws.append(list(row))

    for r in range(2, ws.max_row + 1):
        priority_cell = ws.cell(row=r, column=9)
        color = PRIORITY_COLORS.get(priority_cell.value, "000000")
        priority_cell.font = Font(name=FONT_NAME, size=10, bold=True, color=color)
        for c in range(1, len(HEADERS) + 1):
            cell = ws.cell(row=r, column=c)
            if c != 9:
                cell.font = BODY_FONT
            cell.alignment = WRAP
            cell.border = BORDER
        ws.row_dimensions[r].height = 60

    autosize(ws, [14, 13, 34, 16, 26, 40, 26, 40, 10, 10, 12, 40])

    # --- Sheet 2: Exploratory Charters ---
    ws2 = wb.create_sheet("Exploratory Charters")
    exp_headers = ["Charter ID", "Charter Description", "Type", "Time-Box", "Owner"]
    ws2.append(exp_headers)
    style_header(ws2, len(exp_headers))
    for row in SCENARIO_ROWS:
        ws2.append(list(row))
    for r in range(2, ws2.max_row + 1):
        for c in range(1, len(exp_headers) + 1):
            cell = ws2.cell(row=r, column=c)
            cell.font = BODY_FONT
            cell.alignment = WRAP
            cell.border = BORDER
        ws2.row_dimensions[r].height = 30
    autosize(ws2, [14, 55, 16, 12, 14])

    # --- Sheet 3: Summary ---
    ws3 = wb.create_sheet("Summary")
    ws3.append(["Metric", "Value"])
    style_header(ws3, 2)

    total = len(ROWS)
    automated = sum(1 for r in ROWS if r[10] == "Y")
    by_type = {}
    by_priority = {}
    for r in ROWS:
        by_type[r[3]] = by_type.get(r[3], 0) + 1
        by_priority[r[8]] = by_priority.get(r[8], 0) + 1

    summary_data = [
        ("Total Test Cases", total),
        ("Automated", automated),
        ("Manual / Blocked / Backlog", total - automated),
        ("Automation Coverage (%)", round(100 * automated / total, 1)),
        ("", ""),
        ("-- By Priority --", ""),
    ] + [(f"  {k}", v) for k, v in sorted(by_priority.items())] + [
        ("", ""),
        ("-- By Test Type --", ""),
    ] + [(f"  {k}", v) for k, v in sorted(by_type.items())]

    for row in summary_data:
        ws3.append(list(row))
    for r in range(2, ws3.max_row + 1):
        for c in range(1, 3):
            cell = ws3.cell(row=r, column=c)
            cell.font = BODY_FONT
            cell.border = BORDER
    autosize(ws3, [30, 14])

    wb.save("/home/claude/qa-automation-case-study/TEST_CASES.xlsx")
    print(f"Saved workbook with {total} test cases, {automated} automated.")


if __name__ == "__main__":
    build()
