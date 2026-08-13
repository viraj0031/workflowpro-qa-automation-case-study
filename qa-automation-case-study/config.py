"""
Central configuration for the WorkFlow Pro QA automation framework.

Design decision: ALL environment-specific values (URLs, credentials,
timeouts, feature flags) live here and are sourced from environment
variables / `.env`. Nothing environment-specific is hardcoded in test
files or page objects — this was the #1 bug (BUG-002) found in the
original flaky test script.
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


def _bool_env(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class TenantConfig:
    tenant_id: str
    base_url: str
    admin_email: str
    admin_password: str


@dataclass(frozen=True)
class Settings:
    # --- Core environment ---
    ENV: str = os.getenv("ENV", "staging")
    MOCK_MODE: bool = _bool_env("MOCK_MODE", True)

    # --- API ---
    API_BASE_URL: str = os.getenv("API_BASE_URL", "https://api.workflowpro.com/v1")
    API_TIMEOUT_SECONDS: int = int(os.getenv("API_TIMEOUT_SECONDS", "10"))

    # --- Browser / Playwright ---
    DEFAULT_BROWSER: str = os.getenv("BROWSER", "chromium")  # chromium | firefox | webkit
    HEADLESS: bool = _bool_env("HEADLESS", True)
    DEFAULT_TIMEOUT_MS: int = int(os.getenv("DEFAULT_TIMEOUT_MS", "10000"))
    NAVIGATION_TIMEOUT_MS: int = int(os.getenv("NAVIGATION_TIMEOUT_MS", "15000"))

    # --- BrowserStack ---
    BROWSERSTACK_USERNAME: str = os.getenv("BROWSERSTACK_USERNAME", "")
    BROWSERSTACK_ACCESS_KEY: str = os.getenv("BROWSERSTACK_ACCESS_KEY", "")
    USE_BROWSERSTACK: bool = _bool_env("USE_BROWSERSTACK", False)

    # --- Reporting / paths ---
    SCREENSHOTS_DIR: str = os.getenv("SCREENSHOTS_DIR", "screenshots")
    REPORTS_DIR: str = os.getenv("REPORTS_DIR", "reports")
    LOG_FILE: str = os.getenv("LOG_FILE", "reports/test_run.log")

    # --- Tenants (multi-tenant test data) ---
    TENANTS: dict = field(default_factory=lambda: {
        "tenant1": TenantConfig(
            tenant_id="company1",
            base_url=os.getenv("BASE_URL_TENANT1", "https://company1.workflowpro.com"),
            admin_email=os.getenv("TENANT1_ADMIN_EMAIL", "admin@company1.com"),
            admin_password=os.getenv("TENANT1_ADMIN_PASSWORD", "password123"),
        ),
        "tenant2": TenantConfig(
            tenant_id="company2",
            base_url=os.getenv("BASE_URL_TENANT2", "https://company2.workflowpro.com"),
            admin_email=os.getenv("TENANT2_ADMIN_EMAIL", "user@company2.com"),
            admin_password=os.getenv("TENANT2_ADMIN_PASSWORD", "password123"),
        ),
    })


settings = Settings()
