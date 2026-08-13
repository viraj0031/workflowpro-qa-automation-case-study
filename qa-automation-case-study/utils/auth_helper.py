"""
Auth helper: authenticates via the API (fast, reliable) and produces a
Playwright `storage_state` dict that can be injected into a browser
context — this is the single biggest fix for the flakiness in Part 1.

Why not log in through the UI in every test?
- Every UI login re-triggers the exact race conditions in BUG-001.
- It's 5-10x slower across a full suite.
- It couples every unrelated test's stability to the login page's stability.

We keep ONE dedicated UI test (`test_login.py`) that exercises the real
login form end-to-end (with proper waits — see BUG-001 fix), and every
*other* test that merely needs "a logged-in user" seeds auth via the API
and injects cookies/localStorage directly.
"""
from __future__ import annotations

from config import settings
from utils.api_client import ApiClient
from utils.logger import get_logger

logger = get_logger(__name__)

MOCK_2FA_OTP = "123456"  # test-only bypass OTP recognized by utils/mock_server.py


def api_login(email: str, password: str, base_url: str | None = None) -> dict:
    """
    Logs in via the API. Transparently handles the 2FA challenge branch
    (BUG-003) using a test-only OTP so automated flows can proceed for
    users provisioned as 2FA-required in test data.

    Returns a dict: {token, user_id, tenant_id, role}
    """
    client = ApiClient(base_url=base_url)
    resp = client.post("/auth/login", json={"email": email, "password": password})
    if resp.status_code != 200:
        raise RuntimeError(f"Login failed for {email}: {resp.status_code} {resp.text}")

    data = resp.json()
    if data.get("requires_2fa"):
        logger.info(f"{email} requires 2FA — completing challenge with test OTP")
        verify_resp = client.post("/auth/2fa/verify", json={
            "email": email,
            "otp": MOCK_2FA_OTP,
        })
        if verify_resp.status_code != 200:
            raise RuntimeError(f"2FA verification failed for {email}: {verify_resp.text}")
        data = verify_resp.json()

    return data


def build_storage_state(base_url: str, token: str, user_id: str, tenant_id: str) -> dict:
    """
    Builds a Playwright storage_state payload that pre-authenticates a
    browser context, equivalent to what the app would set after a real
    UI login (assumption: app persists session via localStorage token —
    documented in README assumptions; adjust key names to match the real
    app once available).
    """
    origin = base_url.rstrip("/")
    return {
        "cookies": [],
        "origins": [
            {
                "origin": origin,
                "localStorage": [
                    {"name": "wfp_token", "value": token},
                    {"name": "wfp_user_id", "value": user_id},
                    {"name": "wfp_tenant_id", "value": tenant_id},
                ],
            }
        ],
    }
