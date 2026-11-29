from __future__ import annotations

import os
import random
from typing import Any

from src.adapters.api.base_api import BaseApi
from src.domain.exceptions import ApiError


class JupiterApi(BaseApi):
    TOP_TRENDING_CATEGORY = "toptrending"
    TOP_TRADED_CATEGORY = "toptraded"
    RECENT_CATEGORY = "recent"
    INTERVALS = ("5m", "1h")
    LIMIT = 100
    JUPITER_BASE_URL = "https://api.jup.ag/tokens/v2"

    def __init__(self, api_key: str | None = None):
        super().__init__()
        self.api_key = api_key if api_key is not None else os.getenv("JUPITER_API_KEY")

    def create_headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    def get_toptrending(self) -> list[dict[str, Any]]:
        interval = random.choice(self.INTERVALS)
        url = f"{self.JUPITER_BASE_URL}/{self.TOP_TRENDING_CATEGORY}/{interval}"
        return self.get_category(url)

    def get_toptraded(self) -> list[dict[str, Any]]:
        interval = random.choice(self.INTERVALS)
        url = f"{self.JUPITER_BASE_URL}/{self.TOP_TRADED_CATEGORY}/{interval}"
        return self.get_category(url)

    def get_recent(self) -> list[dict[str, Any]]:
        url = f"{self.JUPITER_BASE_URL}/{self.RECENT_CATEGORY}"
        return self.get_category(url)

    def get_category(self, url: str) -> list[dict[str, Any]]:
        data = self.get_api_response(url, headers=self.create_headers(), params={"limit": self.LIMIT})
        if not isinstance(data, list):
            raise ApiError(200, data)
        return data