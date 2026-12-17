from __future__ import annotations

import json
from pathlib import Path
from typing import Self

from src.adapters.api.open_ai_api import OpenAIApi
from src.adapters.formaters.coin_formater import CoinFormatter
from src.adapters.storage.paths import PROJECT_ROOT
from src.domain.coin import Coin


class OpenAICoinSelector:
    PROMPT_PATH = PROJECT_ROOT / "promts" / "tradable_select.txt"
    CHUNK_SIZE = 40

    def __init__(
        self,
        api: OpenAIApi | None = None,
        *,
        prompt_path: Path | None = None,
        formatter: CoinFormatter | None = None,
        chunk_size: int = CHUNK_SIZE,
    ) -> None:
        self.api = api or OpenAIApi()
        self._owns_api = api is None
        self.prompt_path = prompt_path or self.PROMPT_PATH
        self.formatter = formatter or CoinFormatter()
        self.chunk_size = chunk_size

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_api:
            self.api.close()

    def select_mints(self, coins: list[Coin]) -> list[str]:
        if not coins:
            return []

        prompt = self.prompt_path.read_text(encoding="utf-8")
        known = {coin.mint_address for coin in coins}
        selected: list[str] = []
        seen: set[str] = set()

        for start in range(0, len(coins), self.chunk_size):
            chunk = coins[start : start + self.chunk_size]
            payload = [self.formatter.to_tradable_json(coin) for coin in chunk]
            raw = self.api.chat_completion(
                system=prompt,
                user=json.dumps(payload, ensure_ascii=False),
                temperature=0
            )
            for mint in self.parse_mints(raw):
                if mint not in known or mint in seen:
                    continue
                seen.add(mint)
                selected.append(mint)

        return selected

    @staticmethod
    def parse_mints(text: str) -> list[str]:
        cleaned = text.strip().strip("()[]")
        normalized = cleaned.replace("\n", ",")
        mints: list[str] = []
        for part in normalized.split(","):
            mint = part.strip().strip("()[]\"'`")
            if mint:
                mints.append(mint)
        return mints
