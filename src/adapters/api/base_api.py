import time
from typing import Any, Self

import httpx

from src.domain.exceptions import ApiError


class BaseApi:
    TIMEOUT = 30.0
    MIN_INTERVAL_SEC = 1.2
    MAX_RETRIES = 5

    def __init__(self):
        self._last_request_at = 0.0
        self._client = httpx.Client(timeout=self.TIMEOUT)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.MIN_INTERVAL_SEC:
            time.sleep(self.MIN_INTERVAL_SEC - elapsed)

    def get_api_response(
        self,
        url: str,
        headers: dict | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self._request("GET", url, headers=headers, params=params)

    def post_api_response(
        self,
        url: str,
        *,
        headers: dict | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self._request("POST", url, headers=headers, params=params, json=json)

    def _request(
        self,
        method: str,
        url: str,
        *,
        headers: dict | None = None,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        for attempt in range(self.MAX_RETRIES):
            self._throttle()
            response = self._send(method, url, headers=headers, params=params, json=json)
            self._last_request_at = time.monotonic()

            if response.status_code == 429:
                time.sleep(2 ** attempt)
                continue

            if response.status_code >= 400:
                try:
                    body = response.json()
                except Exception:
                    body = response.text
                raise ApiError(response.status_code, body)

            return response.json()

        raise ApiError(429, {"message": "rate limited after retries"})

    def _send(
        self,
        method: str,
        url: str,
        *,
        headers: dict | None = None,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        if method.upper() == "GET":
            return self._client.get(url, headers=headers, params=params)
        if method.upper() == "POST":
            return self._client.post(url, headers=headers, params=params, json=json)
        return self._client.request(
            method,
            url,
            headers=headers,
            params=params,
            json=json,
        )
