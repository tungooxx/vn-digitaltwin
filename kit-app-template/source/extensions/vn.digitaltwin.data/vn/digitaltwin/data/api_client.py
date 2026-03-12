"""
API Client for communicating with the ASEAN Resilience Twin FastAPI backend.

Supports both synchronous (for background threads) and async patterns.
Handles connection errors gracefully - the twin can operate in offline mode.
"""

import json
from typing import Any, Optional
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

import carb


class APIClient:
    """HTTP client for the ASEAN Resilience Twin backend API."""

    def __init__(self, base_url: str = "http://localhost:8888"):
        self._base_url = base_url.rstrip("/")
        self._connected = False
        self._timeout = 5  # seconds

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def is_connected(self) -> bool:
        return self._connected

    def get_sync(self, path: str) -> Optional[dict]:
        """Synchronous GET request (for use in background threads)."""
        url = f"{self._base_url}{path}"
        try:
            req = Request(url, headers={"Accept": "application/json"})
            with urlopen(req, timeout=self._timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self._connected = True
                return data
        except HTTPError as e:
            carb.log_warn(f"[APIClient] HTTP {e.code} from {url}")
            self._connected = True  # server reachable, just error
            return None
        except URLError as e:
            carb.log_warn(f"[APIClient] Connection failed: {url} - {e.reason}")
            self._connected = False
            return None
        except Exception as e:
            carb.log_warn(f"[APIClient] Error fetching {url}: {e}")
            self._connected = False
            return None

    def post_sync(self, path: str, data: dict) -> Optional[dict]:
        """Synchronous POST request."""
        url = f"{self._base_url}{path}"
        try:
            body = json.dumps(data).encode("utf-8")
            req = Request(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            with urlopen(req, timeout=self._timeout) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                self._connected = True
                return result
        except HTTPError as e:
            carb.log_warn(f"[APIClient] HTTP {e.code} POST {url}")
            return None
        except URLError as e:
            carb.log_warn(f"[APIClient] Connection failed: {url} - {e.reason}")
            self._connected = False
            return None
        except Exception as e:
            carb.log_warn(f"[APIClient] Error posting to {url}: {e}")
            return None

    def check_health(self) -> bool:
        """Check if the backend API is reachable."""
        result = self.get_sync("/api/dashboard")
        return result is not None
