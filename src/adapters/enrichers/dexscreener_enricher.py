from __future__ import annotations

from src.adapters.api.dexscreener_api import DexscreenerApi
from src.adapters.enrichers.base_enricher import BaseCoinEnricher
from src.adapters.mappers.dexscreener_enricher_mapper import DexscreenerEnricherMapper
from src.domain.coin import Coin
from src.domain.exceptions import ApiError


class DexscreenerEnricher(BaseCoinEnricher[DexscreenerApi]):
    def __init__(
        self,
        api: DexscreenerApi | None = None,
        mapper: DexscreenerEnricherMapper | None = None,
    ) -> None:
        super().__init__(api or DexscreenerApi())
        self.mapper = mapper or DexscreenerEnricherMapper()

    def enrich(self, coins: list[Coin]) -> list[Coin]:
        try:
            mint_addresses = [coin.mint_address for coin in coins]
            raw_tokens = self.api.get_tokens_data(mint_addresses)
        except ApiError:
            return coins

        # TODO: map raw_tokens onto coins via DexscreenerEnricherMapper
        return raw_tokens  # type: ignore[return-value]
