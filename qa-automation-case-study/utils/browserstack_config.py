"""
Builds BrowserStack connection URLs / capabilities for cross-browser and
real-device mobile testing.

Cost-optimization strategy (see TEST_PLAN.md §8):
- Only DEVICE_SMOKE_MATRIX runs on BrowserStack, and only for the
  pre-release smoke gate — NOT full regression.
- Full regression uses Playwright's local Chromium/Firefox/WebKit +
  emulated mobile viewports, which are free and fast.
"""
from __future__ import annotations

from config import settings

BROWSERSTACK_HUB_URL = "wss://cdp.browserstack.com/playwright"

# Curated smoke matrix — deliberately small. Each entry costs real money
# per session, so this list is reviewed every quarter against actual
# production traffic analytics (which devices/OS versions matter) rather
# than testing every device that exists.
DEVICE_SMOKE_MATRIX = [
    {"os": "ios", "os_version": "17", "device": "iPhone 15", "browser": "safari"},
    {"os": "android", "os_version": "14", "device": "Google Pixel 8", "browser": "chrome"},
    {"os": "windows", "os_version": "11", "browser": "chrome", "browser_version": "latest"},
    {"os": "windows", "os_version": "11", "browser": "firefox", "browser_version": "latest"},
    {"os": "os x", "os_version": "Sonoma", "browser": "safari", "browser_version": "latest"},
]


def build_capabilities(entry: dict, build_name: str, test_name: str) -> dict:
    """Builds a BrowserStack `bstack:options` capability payload for one device entry."""
    return {
        "browserName": entry.get("browser", "chrome"),
        "bstack:options": {
            "os": entry.get("os"),
            "osVersion": entry.get("os_version"),
            "deviceName": entry.get("device"),
            "browserVersion": entry.get("browser_version"),
            "projectName": "WorkFlow Pro",
            "buildName": build_name,
            "sessionName": test_name,
            "userName": settings.BROWSERSTACK_USERNAME,
            "accessKey": settings.BROWSERSTACK_ACCESS_KEY,
            "seleniumVersion": "4.0.0",
            "local": "false",
            "networkLogs": "true",
        },
    }


def connect_url(capabilities: dict) -> str:
    """Playwright connects to BrowserStack via CDP using a caps query string."""
    import json
    import urllib.parse

    caps_str = urllib.parse.quote(json.dumps(capabilities))
    return f"{BROWSERSTACK_HUB_URL}?caps={caps_str}"
