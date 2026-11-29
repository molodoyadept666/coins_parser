from __future__ import annotations

from typing import Any

from src.adapters.api.dexscreener_api import DexscreenerApi
from src.adapters.enrichers.base_enricher import BaseCoinEnricher
from src.adapters.mappers.dexscreener_enricher_mapper import DexscreenerEnricherMapper
from src.domain.coin import Coin
from src.domain.exceptions import ApiError


class DexscreenerEnricher(BaseCoinEnricher[DexscreenerApi]):
    LIMIT = 30

    def __init__(
        self,
        api: DexscreenerApi | None = None,
        mapper: DexscreenerEnricherMapper | None = None,
    ) -> None:
        super().__init__(api or DexscreenerApi())
        self.mapper = mapper or DexscreenerEnricherMapper()

    def enrich(self, coins: list[Coin]) -> list[Coin]:
        if not coins:
            return coins

        raw_pairs: list[dict[str, Any]] = []
        try:
            for i in range(0, len(coins), self.LIMIT):
                raw_pairs_block = self.api.get_tokens_data(
                    [coin.mint_address for coin in coins[i : i + self.LIMIT]]
                )
                raw_pairs += raw_pairs_block
        except ApiError:
            return coins

        by_mint = self._group_pairs_by_mint(raw_pairs)
        for coin in coins:
            pairs = by_mint.get(coin.mint_address)
            if not pairs:
                continue
            best = max(pairs, key=self._pair_liquidity)
            self.mapper.mapping(best, coin, all_pairs=pairs)

        return coins

    @staticmethod
    def _pair_liquidity(pair: dict[str, Any]) -> float:
        value = (pair.get("liquidity") or {}).get("usd") or 0.0
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _group_pairs_by_mint(
        raw_pairs: list[dict[str, Any]],
    ) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = {}
        for pair in raw_pairs:
            base = pair.get("baseToken") or {}
            mint = base.get("address")
            if not isinstance(mint, str) or not mint:
                continue
            grouped.setdefault(mint, []).append(pair)
        return grouped
