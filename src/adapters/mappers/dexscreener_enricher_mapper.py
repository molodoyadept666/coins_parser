from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.adapters.mappers.derived_metrics import DerivedMetricsCalculator
from src.adapters.mappers.quote_tokens import is_sol_mint, is_stable_mint
from src.domain.coin import (
    Coin,
    MarketsInfo,
    PairData,
    PoolSummary,
    StatsPeriod,
    TxnStats,
)


class DexscreenerEnricherMapper:
    def __init__(self, metrics: DerivedMetricsCalculator | None = None) -> None:
        self.metrics = metrics or DerivedMetricsCalculator()

    def mapping(
        self,
        raw: dict[str, Any],
        coin: Coin,
        all_pairs: list[dict[str, Any]] | None = None,
    ) -> Coin:
        if not coin.snapshots:
            return coin

        snapshot = coin.snapshots[-1]
        pair_data = self.to_pair_data(raw)
        txns = raw.get("txns") or {}
        volume = raw.get("volume") or {}
        price_change = raw.get("priceChange") or {}
        liquidity = raw.get("liquidity") or {}

        snapshot.txns_m5 = self.to_txn_stats(txns.get("m5"))
        snapshot.txns_h1 = self.to_txn_stats(txns.get("h1"))
        snapshot.txns_h6 = self.to_txn_stats(txns.get("h6"))
        snapshot.txns_h24 = self.to_txn_stats(txns.get("h24"))

        self._apply_period_stats(snapshot.stats_5m, volume.get("m5"), price_change.get("m5"))
        self._apply_period_stats(snapshot.stats_1h, volume.get("h1"), price_change.get("h1"))
        self._apply_period_stats(snapshot.stats_6h, volume.get("h6"), price_change.get("h6"))
        self._apply_period_stats(snapshot.stats_24h, volume.get("h24"), price_change.get("h24"))

        if raw.get("priceUsd") is not None:
            try:
                snapshot.price.usd = float(raw["priceUsd"])
            except (TypeError, ValueError):
                pass
        if raw.get("priceNative") is not None:
            snapshot.price.native = str(raw["priceNative"])

        if liquidity.get("usd") is not None:
            snapshot.liquidity.usd = liquidity.get("usd")
        if liquidity.get("base") is not None:
            snapshot.liquidity.base = liquidity.get("base")
        if liquidity.get("quote") is not None:
            snapshot.liquidity.quote = liquidity.get("quote")

        if raw.get("fdv") is not None:
            snapshot.market.fdv = raw.get("fdv")
        if raw.get("marketCap") is not None:
            snapshot.market.mcap = raw.get("marketCap")

        self._apply_media(raw, coin)
        coin.pair = pair_data
        coin.markets = self.to_markets_info(all_pairs or [raw])
        snapshot.metrics = self.metrics.calculate(snapshot, pair_data)
        return coin

    def to_pair_data(self, raw: dict[str, Any]) -> PairData:
        created_at = raw.get("pairCreatedAt")
        age_hours: float | None = None
        created_ago: str | None = None
        if isinstance(created_at, (int, float)):
            now_ms = datetime.now(timezone.utc).timestamp() * 1000
            age_hours = round((now_ms - created_at) / 3_600_000, 2)

        if isinstance(age_hours, (int, float)):
            created_ago = self.age_bucket(age_hours)

        quote_token = raw.get("quoteToken") or {}
        quote_address = quote_token.get("address")

        return PairData(
            chain_id=raw.get("chainId"),
            dex_id=raw.get("dexId"),
            url=raw.get("url"),
            pair_address=raw.get("pairAddress"),
            quote_token=quote_token.get("symbol"),
            quote_token_address=quote_address,
            quote_is_sol=is_sol_mint(quote_address),
            quote_is_stable=is_stable_mint(quote_address),
            pair_created_ago=created_ago,
            pair_age_hours=age_hours,
        )

    def to_markets_info(self, pairs: list[dict[str, Any]]) -> MarketsInfo:
        pools: list[PoolSummary] = []
        total = 0.0
        has_sol = False

        for raw in pairs:
            quote = raw.get("quoteToken") or {}
            quote_address = quote.get("address")
            liq = self._liquidity_usd(raw)
            is_sol = is_sol_mint(quote_address)
            is_stable = is_stable_mint(quote_address)
            if is_sol:
                has_sol = True
            if liq is not None:
                total += liq
            pools.append(
                PoolSummary(
                    pair_address=raw.get("pairAddress"),
                    dex_id=raw.get("dexId"),
                    quote_symbol=quote.get("symbol"),
                    quote_address=quote_address,
                    liquidity_usd=liq,
                    is_sol_quote=is_sol,
                    is_stable_quote=is_stable,
                )
            )

        pools.sort(key=lambda p: p.liquidity_usd or 0.0, reverse=True)
        return MarketsInfo(
            total_liquidity_usd=total if pools else None,
            has_sol_pair=has_sol,
            pool_count=len(pools),
            pools=pools,
        )

    @staticmethod
    def _liquidity_usd(raw: dict[str, Any]) -> float | None:
        value = (raw.get("liquidity") or {}).get("usd")
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _apply_media(raw: dict[str, Any], coin: Coin) -> None:
        info = raw.get("info") or {}
        image_url = info.get("imageUrl")
        if image_url:
            coin.media.image_url = image_url
            if not coin.icon:
                coin.icon = image_url
        if info.get("header"):
            coin.media.header = info.get("header")
        if info.get("openGraph"):
            coin.media.open_graph = info.get("openGraph")
        if info.get("websites") is not None:
            coin.media.websites = info.get("websites") or []
        if info.get("socials") is not None:
            coin.media.socials = info.get("socials") or []

    @staticmethod
    def _apply_period_stats(
        stats: StatsPeriod,
        volume: Any,
        price_change: Any,
    ) -> None:
        if volume is not None:
            stats.volume = volume
        if price_change is not None:
            stats.price_change = price_change

    @staticmethod
    def to_txn_stats(raw: dict[str, Any] | None) -> TxnStats | None:
        if not isinstance(raw, dict):
            return None
        return TxnStats(
            buys=int(raw.get("buys") or 0),
            sells=int(raw.get("sells") or 0),
        )

    @staticmethod
    def age_bucket(hours: float) -> str:
        if hours < 1:
            return "fresh_<1h"
        if hours < 6:
            return "new_1-6h"
        if hours < 24:
            return "young_6-24h"
        if hours < 168:
            return "week_1-7d"
        return "old_>7d"
