"""
Part 1 deliverable: corrected `test_multi_tenant_access`, plus expanded
tenant-isolation coverage from SCN-TENANT.

Original issue specific to this test (in addition to the shared issues
documented in test_login.py's module docstring):

- `page.locator(".project-card").all()` is called without first waiting
  for at least one card to be attached/visible. On a tenant with zero
  projects, `.all()` legitimately returns an empty list and the `for`
  loop silently asserts nothing — a false-positive pass that would hide
  a total dashboard-render failure. FIX: `DashboardPage.get_visible_
  project_names()` explicitly waits for the first card and the test
  asserts the list is non-empty before checking isolation.
- As documented in BUG-004, asserting on rendered text alone is
  insufficient proof of isolation. This suite pairs the UI check with an
  API-level assertion.
"""
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utils.api_client import ApiClient
from utils.auth_helper import api_login


@pytest.mark.ui
@pytest.mark.tenant_isolation
@pytest.mark.smoke
def test_dashboard_shows_only_own_tenant_projects(page, users_data):
    """TC-TENANT-001: Tenant2 user's dashboard shows only Company2 projects."""
    user = users_data["tenant2_admin"]
    base_url = "https://company2.workflowpro.com"

    # Seed a project for this tenant via API first so the UI has
    # deterministic data to assert against, rather than depending on
    # whatever pre-existing data happens to be in the environment.
    auth = api_login(user["email"], user["password"])
    api = ApiClient(token=auth["token"], tenant_id=auth["tenant_id"])
    api.post("/projects", json={"name": "Company2 Isolation Check Project"})

    login_page = LoginPage(page, base_url)
    login_page.open()
    login_page.login(user["email"], user["password"])

    dashboard = DashboardPage(page, base_url)
    dashboard.wait_for_dashboard_loaded()
    dashboard.assert_all_projects_belong_to("Company2")


@pytest.mark.api
@pytest.mark.tenant_isolation
def test_api_project_list_excludes_other_tenants(users_data):
    """TC-TENANT-005 / TC-SEC-001: the API-level source of truth for
    isolation — every project returned for tenant1's token+header must
    have tenant_id == 'company1'. This is the assertion BUG-004 argued
    the original UI-only test was missing."""
    tenant1_admin = users_data["tenant1_admin"]
    auth = api_login(tenant1_admin["email"], tenant1_admin["password"])
    api = ApiClient(token=auth["token"], tenant_id=auth["tenant_id"])

    resp = api.get("/projects")
    assert resp.status_code == 200
    projects = resp.json()["projects"]
    for project in projects:
        assert project["tenant_id"] == "company1", (
            f"Isolation violation: project {project['id']} belongs to "
            f"{project['tenant_id']} but was returned to a company1 request"
        )


@pytest.mark.api
@pytest.mark.tenant_isolation
@pytest.mark.negative
def test_api_rejects_mismatched_tenant_header(users_data):
    """TC-SEC-002: token issued for tenant1 combined with an X-Tenant-ID
    header for tenant2 must be rejected outright (not silently scoped to
    either tenant). Directly covers SCN-TENANT-03."""
    tenant1_admin = users_data["tenant1_admin"]
    auth = api_login(tenant1_admin["email"], tenant1_admin["password"])

    api = ApiClient(token=auth["token"], tenant_id="company2")  # forged header
    resp = api.get("/projects")
    assert resp.status_code == 403
    assert resp.json()["error"] == "tenant_mismatch"


@pytest.mark.api
@pytest.mark.tenant_isolation
@pytest.mark.negative
def test_api_cross_tenant_project_id_access_denied(users_data):
    """TC-SEC-003 (IDOR check, BUG-005): a Company2 user must not be able
    to fetch a project ID known to belong to Company1, even though the
    numeric ID is easily guessable/enumerable."""
    tenant1_admin = users_data["tenant1_admin"]
    auth1 = api_login(tenant1_admin["email"], tenant1_admin["password"])
    api1 = ApiClient(token=auth1["token"], tenant_id=auth1["tenant_id"])
    created = api1.post("/projects", json={"name": "Company1 Private Project"})
    project_id = created.json()["id"]

    tenant2_admin = users_data["tenant2_admin"]
    auth2 = api_login(tenant2_admin["email"], tenant2_admin["password"])
    api2 = ApiClient(token=auth2["token"], tenant_id=auth2["tenant_id"])

    resp = api2.get(f"/projects/{project_id}")
    # 404, not 403 — must not even confirm the project's existence to a
    # foreign tenant (avoids leaking information via response-code
    # differences, a subtle but real information-disclosure risk).
    assert resp.status_code == 404
