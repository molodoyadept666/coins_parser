from __future__ import annotations

from typing import Self

from src.adapters.api.jupiter_api import JupiterApi
from src.adapters.mappers.jupiter_mapper import JupiterMapper
from src.domain.coin import Coin
from src.domain.exceptions import ApiError
from src.ports.coin_source import CoinSource
from src.ports.api import ApiClient


class JupiterSource(CoinSource):
    def __init__(self, api: ApiClient | None = None, mapper: JupiterMapper | None = None):
        self.api = api or JupiterApi()
        self.mapper = mapper or JupiterMapper()

    def close(self) -> None:
        self.api.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def find_coins(self) -> list[Coin]:
        try:
            raw_tokens = self.api.get_toptrending()
        except ApiError:
            return []

        coins = []
        seen = set()

        for raw in raw_tokens:
            coin = self.mapper.to_coin(raw)
            if coin and coin.mint_address not in seen:
                seen.add(coin.mint_address)
                coins.append(coin)

        return coins
