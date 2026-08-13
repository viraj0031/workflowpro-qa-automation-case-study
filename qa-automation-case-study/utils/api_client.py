"""
Thin REST client wrapper around `requests`.

Why a wrapper instead of calling `requests` directly in tests:
- Centralizes base URL, default timeout, and default headers (tenant/auth).
- Centralizes request/response logging for debugging CI failures.
- Gives us one place to swap in MOCK_MODE routing (see mock_server.py)
  so the whole suite is runnable without live WorkFlow Pro infrastructure.
"""
from __future__ import annotations

import requests

from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class ApiClient:
    def __init__(self, base_url: str | None = None, token: str | None = None,
                 tenant_id: str | None = None):
        self.base_url = (base_url or settings.API_BASE_URL).rstrip("/")
        self.token = token
        self.tenant_id = tenant_id
        self.session = requests.Session()

        if settings.MOCK_MODE:
            # Route all traffic through the local mock adapter instead of
            # a live network call — makes this framework runnable out of
            # the box for a reviewer with no access to real infra.
            from utils.mock_server import install_mock_adapter
            install_mock_adapter(self.session)

    def _headers(self, extra: dict | None = None) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if self.tenant_id:
            headers["X-Tenant-ID"] = self.tenant_id
        if extra:
            headers.update(extra)
        return headers

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def get(self, path: str, params: dict | None = None, headers: dict | None = None):
        url = self._url(path)
        logger.debug(f"GET {url} params={params}")
        resp = self.session.get(url, params=params, headers=self._headers(headers),
                                 timeout=settings.API_TIMEOUT_SECONDS)
        logger.debug(f"-> {resp.status_code}")
        return resp

    def post(self, path: str, json: dict | None = None, headers: dict | None = None):
        url = self._url(path)
        logger.debug(f"POST {url} body={json}")
        resp = self.session.post(url, json=json, headers=self._headers(headers),
                                  timeout=settings.API_TIMEOUT_SECONDS)
        logger.debug(f"-> {resp.status_code}")
        return resp

    def put(self, path: str, json: dict | None = None, headers: dict | None = None):
        url = self._url(path)
        logger.debug(f"PUT {url} body={json}")
        resp = self.session.put(url, json=json, headers=self._headers(headers),
                                 timeout=settings.API_TIMEOUT_SECONDS)
        logger.debug(f"-> {resp.status_code}")
        return resp

    def delete(self, path: str, headers: dict | None = None):
        url = self._url(path)
        logger.debug(f"DELETE {url}")
        resp = self.session.delete(url, headers=self._headers(headers),
                                    timeout=settings.API_TIMEOUT_SECONDS)
        logger.debug(f"-> {resp.status_code}")
        return resp
