from __future__ import annotations

from src.adapters.api.jupiter_api import JupiterApi
from src.adapters.mappers.jupiter_mapper import JupiterMapper
from src.adapters.sources.base_source import BaseCoinSource
from src.domain.coin import Coin
from src.domain.exceptions import ApiError


class JupiterSource(BaseCoinSource[JupiterApi]):
    def __init__(self,
                 api: JupiterApi | None = None,
                 mapper: JupiterMapper | None = None
                 ) -> None:
        super().__init__(api or JupiterApi())
        self.mapper = mapper or JupiterMapper()

    def find_coins(self) -> list[Coin]:
        try:
            raw_tokens = self.api.get_toptrending()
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
