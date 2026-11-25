from __future__ import annotations

import os
import random
import time
from typing import Any, Protocol

import httpx

from src.domain.exceptions import JupiterApiError


class JupiterApiClient(Protocol):
    def get_toptrending(self) -> list[dict[str, Any]]: ...


class JupiterApi:
    CATEGORY = "toptrending"
    INTERVALS = ("5m", "1h")
    LIMIT = 50
    JUPITER_BASE_URL = "https://api.jup.ag/tokens/v2"
    TIMEOUT = 30.0
    MIN_INTERVAL_SEC = 1.2
    MAX_RETRIES = 5

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key if api_key is not None else os.getenv("JUPITER_API_KEY")
        self._last_request_at = 0.0
        self._client = httpx.Client(timeout=self.TIMEOUT)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> JupiterApi:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.MIN_INTERVAL_SEC:
            time.sleep(self.MIN_INTERVAL_SEC - elapsed)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.JUPITER_BASE_URL}{path}"
        for attempt in range(self.MAX_RETRIES):
            self._throttle()
            response = self._client.get(url, headers=self._headers(), params=params)
            self._last_request_at = time.monotonic()

            if response.status_code == 429:
                time.sleep(2 ** attempt)
                continue

            if response.status_code >= 400:
                try:
                    body = response.json()
                except AttributeError:
                    body = response.text
                raise JupiterApiError(response.status_code, body)

            return response.json()

        raise JupiterApiError(429, {"message": "rate limited after retries"})

    def get_toptrending(self) -> list[dict[str, Any]]:
        interval = random.choice(self.INTERVALS)
        data = self._get(f"/{self.CATEGORY}/{interval}", params={"limit": self.LIMIT})
        if not isinstance(data, list):
            raise JupiterApiError(200, data)
        return data
