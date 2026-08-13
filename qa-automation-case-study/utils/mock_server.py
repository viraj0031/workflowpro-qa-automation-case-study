"""
Lightweight in-memory mock backend, mounted onto a `requests.Session` via a
custom Transport Adapter.

WHY THIS EXISTS
----------------
The case study describes WorkFlow Pro but provides no live/staging
environment. A submission that only *talks about* tests a reviewer can't
run is weaker than one they can. This module simulates just enough of the
described API surface (login, 2FA, project CRUD, tenant isolation, RBAC)
so `pytest` is genuinely green out of the box with `MOCK_MODE=true`
(the default), while every test is written exactly as it would be against
the real API — flip `MOCK_MODE=false` and point `API_BASE_URL` at a real
backend and no test code changes.

This is intentionally simple (in-memory dict, no persistence) — it is a
*test double*, not a product implementation.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone

from requests.adapters import BaseAdapter
from requests.models import Response

# --- In-memory "database" -------------------------------------------------

USERS = {
    ("admin@company1.com", "password123"): {
        "user_id": "u-1001", "tenant_id": "company1", "role": "Admin", "requires_2fa": False,
    },
    ("manager@company1.com", "password123"): {
        "user_id": "u-1002", "tenant_id": "company1", "role": "Manager", "requires_2fa": False,
    },
    ("employee@company1.com", "password123"): {
        "user_id": "u-1003", "tenant_id": "company1", "role": "Employee", "requires_2fa": True,
    },
    ("user@company2.com", "password123"): {
        "user_id": "u-2001", "tenant_id": "company2", "role": "Admin", "requires_2fa": False,
    },
}

TOKENS: dict[str, dict] = {}  # token -> user record
PROJECTS: dict[int, dict] = {}
_next_id = [123]


def _new_token(user: dict) -> str:
    token = f"mock-token-{uuid.uuid4().hex[:12]}"
    TOKENS[token] = user
    return token


def _json_response(status_code: int, payload: dict) -> Response:
    resp = Response()
    resp.status_code = status_code
    resp._content = json.dumps(payload).encode("utf-8")
    resp.headers["Content-Type"] = "application/json"
    return resp


class MockAdapter(BaseAdapter):
    """Routes requests by method+path pattern to handler functions."""

    ROUTES = [
        ("POST", re.compile(r".*/auth/login$"), "_login"),
        ("POST", re.compile(r".*/auth/2fa/verify$"), "_verify_2fa"),
        ("POST", re.compile(r".*/projects$"), "_create_project"),
        ("GET", re.compile(r".*/projects/(?P<id>\d+)$"), "_get_project"),
        ("GET", re.compile(r".*/projects$"), "_list_projects"),
    ]

    def send(self, request, **kwargs):
        for method, pattern, handler_name in self.ROUTES:
            if request.method == method and pattern.match(request.url):
                match = pattern.match(request.url)
                handler = getattr(self, handler_name)
                return handler(request, **(match.groupdict() if match else {}))
        return _json_response(404, {"error": "not_found", "path": request.url})

    def close(self):
        pass

    # --- Handlers -----------------------------------------------------

    def _login(self, request):
        body = json.loads(request.body or "{}")
        email, password = body.get("email"), body.get("password")
        user = USERS.get((email, password))
        if not user:
            return _json_response(401, {"error": "invalid_credentials"})
        if user["requires_2fa"]:
            return _json_response(200, {
                "requires_2fa": True,
                "challenge_id": f"chal-{uuid.uuid4().hex[:8]}",
            })
        token = _new_token(user)
        return _json_response(200, {
            "requires_2fa": False,
            "token": token,
            "user_id": user["user_id"],
            "tenant_id": user["tenant_id"],
            "role": user["role"],
        })

    def _verify_2fa(self, request):
        body = json.loads(request.body or "{}")
        otp = body.get("otp")
        # Mock accepts a fixed test OTP; real backend would validate per-challenge.
        if otp != "123456":
            return _json_response(401, {"error": "invalid_otp"})
        # In this mock, look up the pending user by email passed alongside OTP.
        email = body.get("email")
        user = next((u for (e, p), u in USERS.items() if e == email), None)
        if not user:
            return _json_response(400, {"error": "unknown_user"})
        token = _new_token(user)
        return _json_response(200, {
            "token": token, "user_id": user["user_id"],
            "tenant_id": user["tenant_id"], "role": user["role"],
        })

    def _auth(self, request):
        auth_header = request.headers.get("Authorization", "")
        token = auth_header.replace("Bearer ", "").strip()
        return TOKENS.get(token)

    def _create_project(self, request):
        user = self._auth(request)
        if not user:
            return _json_response(401, {"error": "unauthenticated"})
        header_tenant = request.headers.get("X-Tenant-ID")
        if header_tenant != user["tenant_id"]:
            # Tenant isolation enforcement: token's tenant must match header.
            return _json_response(403, {"error": "tenant_mismatch"})
        if user["role"] == "Employee":
            return _json_response(403, {"error": "insufficient_role"})

        body = json.loads(request.body or "{}")
        if not body.get("name"):
            return _json_response(422, {"error": "validation_error", "field": "name"})
        if len(body.get("name", "")) > 200:
            return _json_response(422, {"error": "validation_error",
                                         "field": "name", "reason": "max_length_200"})

        project_id = _next_id[0]
        _next_id[0] += 1
        project = {
            "id": project_id,
            "name": body["name"],
            "description": body.get("description", ""),
            "team_members": body.get("team_members", []),
            "status": "active",
            "tenant_id": header_tenant,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        PROJECTS[project_id] = project
        return _json_response(201, project)

    def _get_project(self, request, id: str):
        user = self._auth(request)
        if not user:
            return _json_response(401, {"error": "unauthenticated"})
        header_tenant = request.headers.get("X-Tenant-ID")
        project = PROJECTS.get(int(id))
        if not project:
            return _json_response(404, {"error": "not_found"})
        # Critical isolation check (see BUG-005): must match BOTH token tenant
        # and header tenant against the project's owning tenant.
        if project["tenant_id"] != user["tenant_id"] or project["tenant_id"] != header_tenant:
            return _json_response(404, {"error": "not_found"})  # 404, not 403: don't leak existence
        return _json_response(200, project)

    def _list_projects(self, request):
        user = self._auth(request)
        if not user:
            return _json_response(401, {"error": "unauthenticated"})
        header_tenant = request.headers.get("X-Tenant-ID")
        if header_tenant != user["tenant_id"]:
            return _json_response(403, {"error": "tenant_mismatch"})
        results = [p for p in PROJECTS.values() if p["tenant_id"] == header_tenant]
        return _json_response(200, {"projects": results})


def install_mock_adapter(session):
    adapter = MockAdapter()
    session.mount("http://", adapter)
    session.mount("https://", adapter)
