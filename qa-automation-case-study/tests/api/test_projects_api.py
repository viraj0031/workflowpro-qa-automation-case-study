"""
API-layer test cases for POST /api/v1/projects and GET /api/v1/projects[/:id].

Data-driven via `data/projects.json` + `data/users.json` — covers
positive, negative, boundary, and RBAC scenarios independent of the UI so
failures here are fast to diagnose (API layer runs first/fastest in CI,
per TEST_PLAN.md §8).
"""
import pytest

from utils.api_client import ApiClient
from utils.auth_helper import api_login


@pytest.fixture
def tenant1_admin_api(users_data):
    user = users_data["tenant1_admin"]
    auth = api_login(user["email"], user["password"])
    return ApiClient(token=auth["token"], tenant_id=auth["tenant_id"])


@pytest.mark.api
@pytest.mark.smoke
def test_create_project_success(tenant1_admin_api, projects_data):
    """TC-API-001: valid project creation returns 201 with echoed fields."""
    payload = {
        "name": projects_data["valid_project"]["name"],
        "description": projects_data["valid_project"]["description"],
        "team_members": projects_data["valid_project"]["team_members"],
    }
    resp = tenant1_admin_api.post("/projects", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == payload["name"]
    assert body["status"] == "active"
    assert "id" in body


@pytest.mark.api
@pytest.mark.negative
def test_create_project_missing_name(tenant1_admin_api):
    """TC-API-004: missing required `name` field returns 422, not 500/201."""
    resp = tenant1_admin_api.post("/projects", json={"description": "no name given"})
    assert resp.status_code == 422
    assert resp.json()["field"] == "name"


@pytest.mark.api
@pytest.mark.boundary
def test_create_project_name_boundary_min(tenant1_admin_api):
    """TC-API-005: single-character name (lower boundary) is accepted."""
    resp = tenant1_admin_api.post("/projects", json={"name": "A"})
    assert resp.status_code == 201


@pytest.mark.api
@pytest.mark.boundary
def test_create_project_name_boundary_max_200(tenant1_admin_api):
    """TC-API-006: name at exactly the assumed 200-char max is accepted."""
    name = "P" * 200
    resp = tenant1_admin_api.post("/projects", json={"name": name})
    assert resp.status_code == 201
    assert resp.json()["name"] == name


@pytest.mark.api
@pytest.mark.boundary
@pytest.mark.negative
def test_create_project_name_over_max_201(tenant1_admin_api):
    """TC-API-007: name one character over the max boundary is rejected,
    proving the boundary is enforced exactly rather than approximately."""
    name = "P" * 201
    resp = tenant1_admin_api.post("/projects", json={"name": name})
    assert resp.status_code == 422
    assert resp.json()["reason"] == "max_length_200"


@pytest.mark.api
@pytest.mark.edge_case
def test_create_project_special_characters_name(tenant1_admin_api, projects_data):
    """TC-API-008: unicode/emoji/HTML-special characters in the name are
    stored and echoed back verbatim (no silent truncation/mangling, and
    implicitly checks the API isn't naively vulnerable to raw HTML
    injection by requiring the exact string round-trip)."""
    name = projects_data["special_characters_name"]["name"]
    resp = tenant1_admin_api.post("/projects", json={"name": name})
    assert resp.status_code == 201
    assert resp.json()["name"] == name


@pytest.mark.api
@pytest.mark.edge_case
def test_create_project_large_team_members(tenant1_admin_api, projects_data):
    """TC-API-009: large team_members array (boundary/edge case for list
    handling) is accepted and fully preserved, not silently truncated."""
    count = projects_data["large_team_boundary"]["team_members_count"]
    members = [f"user{i}@company1.com" for i in range(count)]
    resp = tenant1_admin_api.post("/projects", json={
        "name": "Large Team Boundary Project",
        "team_members": members,
    })
    assert resp.status_code == 201
    assert len(resp.json()["team_members"]) == count


@pytest.mark.api
@pytest.mark.negative
def test_create_project_unauthenticated(projects_data):
    """TC-API-010: no Authorization header returns 401, never 500."""
    api = ApiClient()  # no token
    resp = api.post("/projects", json={"name": "Should Not Be Created"})
    assert resp.status_code == 401


@pytest.mark.api
@pytest.mark.rbac
@pytest.mark.negative
def test_employee_cannot_create_project(users_data):
    """TC-RBAC-004: server-side enforcement — an Employee-role token
    hitting the create endpoint directly (bypassing any UI hiding of the
    create button) must still be rejected with 403."""
    employee = users_data["tenant1_employee_2fa"]
    auth = api_login(employee["email"], employee["password"])
    api = ApiClient(token=auth["token"], tenant_id=auth["tenant_id"])
    resp = api.post("/projects", json={"name": "Employee Should Not Create This"})
    assert resp.status_code == 403
    assert resp.json()["error"] == "insufficient_role"


@pytest.mark.api
@pytest.mark.rbac
def test_admin_can_create_project(tenant1_admin_api):
    """TC-RBAC-001: Admin role is permitted to create projects."""
    resp = tenant1_admin_api.post("/projects", json={"name": "Admin Created Project"})
    assert resp.status_code == 201
