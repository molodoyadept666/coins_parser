from __future__ import annotations

import os
from typing import Any

from src.adapters.api.base_api import BaseApi
from src.domain.exceptions import ApiError


class OpenAIApi(BaseApi):
    TIMEOUT = 120.0
    MIN_INTERVAL_SEC = 0.5
    OPENAI_BASE_URL = "https://api.x.ai/v1"
    DEFAULT_MODEL = "grok-4.3-latest"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        super().__init__()
        self.api_key = api_key if api_key is not None else os.getenv("OPENAI_API_KEY")
        self.model = model if model is not None else os.getenv("OPENAI_MODEL", self.DEFAULT_MODEL)

    def create_headers(self) -> dict[str, str]:
        if not self.api_key:
            raise ApiError(401, {"message": "OPENAI_API_KEY is not set"})
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def chat_completion(
        self,
        *,
        system: str,
        user: str,
        temperature: float = 0.0,
        model: str | None = None,
    ) -> str:
        """Return assistant message content as plain text."""
        payload: dict[str, Any] = {
            "model": model or self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        data = self.post_api_response(
            f"{self.OPENAI_BASE_URL}/chat/completions",
            headers=self.create_headers(),
            json=payload,
        )
        return self._extract_content(data)

    @staticmethod
    def _extract_content(data: Any) -> str:
        if not isinstance(data, dict):
            raise ApiError(200, data)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ApiError(200, data) from exc
        if not isinstance(content, str):
            raise ApiError(200, data)
        return content
