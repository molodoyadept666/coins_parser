from __future__ import annotations

from src.adapters.api.jupiter_api import JupiterApi
from src.adapters.mappers.jupiter_mapper import JupiterMapper
from src.adapters.sources.base_source import BaseCoinSource
from src.domain.coin import Coin
from src.domain.exceptions import ApiError


class JupiterSource(BaseCoinSource[JupiterApi]):
    CATEGORIES = ("recent", "toptrending", "toptraded")

    def __init__(
        self,
        api: JupiterApi | None = None,
        mapper: JupiterMapper | None = None,
    ) -> None:
        super().__init__(api or JupiterApi())
        self.mapper = mapper or JupiterMapper()

    def find_coins(self) -> list[Coin]:
        """Merge recent + toptrending + toptraded, dedupe by mint."""
        return self.find_coins_categories(self.CATEGORIES)

    def find_coins_toptrending(self) -> list[Coin]:
        return self.find_coins_category(category="toptrending")

    def find_coins_toptraded(self) -> list[Coin]:
        return self.find_coins_category(category="toptraded")

    def find_coins_recent(self) -> list[Coin]:
        return self.find_coins_category(category="recent")

    def find_coins_categories(self, categories: tuple[str, ...] | list[str]) -> list[Coin]:
        coins: list[Coin] = []
        seen: set[str] = set()

        for category in categories:
            for coin in self.find_coins_category(category):
                if coin.mint_address in seen:
                    continue
                seen.add(coin.mint_address)
                coins.append(coin)

        return coins

    def find_coins_category(self, category: str) -> list[Coin]:
        categories_caller = {
            "toptrending": self.api.get_toptrending,
            "toptraded": self.api.get_toptraded,
            "recent": self.api.get_recent,
        }
        if category not in categories_caller:
            raise ValueError(f"unknown category: {category}")

        try:
            raw_tokens = categories_caller[category]()
        except ApiError:
            return []

        coins: list[Coin] = []
        seen: set[str] = set()

        for raw in raw_tokens:
            coin = self.mapper.mapping(raw)
            if coin and coin.mint_address not in seen:
                seen.add(coin.mint_address)
                coins.append(coin)

        return coins
