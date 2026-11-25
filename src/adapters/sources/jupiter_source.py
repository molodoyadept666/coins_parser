from __future__ import annotations

from src.adapters.api.jupiter_api import JupiterApi, JupiterApiClient
from src.adapters.mappers.jupiter_mapper import JupiterMapper
from src.domain.coin import Coin
from src.domain.exceptions import JupiterApiError
from src.ports.coin_source import CoinSource


class JupiterSource(CoinSource):
    def __init__(self, api: JupiterApiClient | None = None, mapper: JupiterMapper | None = None):
        self.api = api or JupiterApi()
        self.mapper = mapper or JupiterMapper()

    def find_coins(self) -> list[Coin]:
        try:
            raw_tokens = self.api.get_toptrending()
        except JupiterApiError:
            return []

        coins = []
        seen = set()

        for raw in raw_tokens:
            coin = self.mapper.to_coin(raw)
            if coin and coin.mint_address not in seen:
                seen.add(coin.mint_address)
                coins.append(coin)

        return coins
