# adapters/mappers/jupiter_mapper.py
from __future__ import annotations

from typing import Any

from src.adapters.mappers.derived_metrics import DerivedMetricsCalculator
from src.domain.coin import (
    Coin,
    Snapshot,
    StatsPeriod,
    AuditStatic,
    AuditDynamic,
    SupplyData,
    PoolInfo,
    PriceData,
    LiquidityData,
    MarketData,
    JupiterMeta,
    JupiterSpecific,
    MediaInfo,
)


class JupiterMapper:
    def __init__(self, metrics: DerivedMetricsCalculator | None = None) -> None:
        self.metrics = metrics or DerivedMetricsCalculator()

    def mapping(self, raw: dict[str, Any]) -> Coin | None:
        token_id = raw.get("id")
        if not isinstance(token_id, str) or not token_id:
            return None

        snapshot = self.to_snapshot(raw)
        icon = raw.get("icon")

        return Coin(
            mint_address=token_id,
            name=raw.get("name", ""),
            symbol=raw.get("symbol", ""),
            status="not_checked",
            last_seen_time=raw.get("updatedAt", ""),
            created_at=raw.get("createdAt"),
            icon=icon,
            media=MediaInfo(image_url=icon),
            jupiter=self.to_jupter_meta(raw),
            snapshots=[snapshot],
        )

    def to_jupter_meta(self, raw: dict[str, Any]) -> JupiterMeta:
        return JupiterMeta(
            launchpad=raw.get("launchpad"),
            dev=raw.get("dev"),
            first_pool=self._create_pool(raw.get("firstPool")),
            graduated_at=raw.get("graduatedAt"),
            graduated_pool=raw.get("graduatedPool"),
            token_program=raw.get("tokenProgram"),
            decimals=raw.get("decimals"),
            audit=self._create_audit_static(raw),
        )

    def to_snapshot(self, raw: dict[str, Any]) -> Snapshot:
        snapshot = Snapshot(
            ts=raw.get("updatedAt", ""),
            price=PriceData(usd=raw.get("usdPrice")),
            liquidity=LiquidityData(usd=raw.get("liquidity")),
            market=MarketData(
                fdv=raw.get("fdv"),
                mcap=raw.get("mcap"),
                holder_count=raw.get("holderCount"),
            ),
            stats_5m=self._map_stats(raw.get("stats5m")),
            stats_1h=self._map_stats(raw.get("stats1h")),
            stats_6h=self._map_stats(raw.get("stats6h")),
            stats_24h=self._map_stats(raw.get("stats24h")),
            jupiter=JupiterSpecific(
                organic_score=raw.get("organicScore"),
                organic_score_label=raw.get("organicScoreLabel"),
                is_verified=raw.get("isVerified"),
                tags=raw.get("tags") or [],
                audit=self._create_audit_dynamic(raw),
                supply=self._create_supply(raw),
            ),
        )
        snapshot.metrics = self.metrics.calculate(snapshot)
        return snapshot

    @staticmethod
    def _map_stats(stats: dict | None) -> StatsPeriod:
        if not stats:
            return StatsPeriod()

        buy_volume = stats.get("buyVolume")
        sell_volume = stats.get("sellVolume")
        volume = None
        if buy_volume is not None or sell_volume is not None:
            volume = (buy_volume or 0) + (sell_volume or 0)

        return StatsPeriod(
            price_change=stats.get("priceChange"),
            buy_volume=buy_volume,
            sell_volume=sell_volume,
            buy_organic_volume=stats.get("buyOrganicVolume"),
            sell_organic_volume=stats.get("sellOrganicVolume"),
            num_buys=stats.get("numBuys"),
            num_sells=stats.get("numSells"),
            num_traders=stats.get("numTraders"),
            num_net_buyers=stats.get("numNetBuyers"),
            num_organic_buyers=stats.get("numOrganicBuyers"),
            volume_change=stats.get("volumeChange"),
            liquidity_change=stats.get("liquidityChange"),
            holder_change=stats.get("holderChange"),
            volume=volume,
        )

    @staticmethod
    def _create_audit_static(raw: dict[str, Any]) -> AuditStatic:
        a = raw.get("audit") or {}
        return AuditStatic(
            mint_authority_disabled=a.get("mintAuthorityDisabled"),
            freeze_authority_disabled=a.get("freezeAuthorityDisabled"),
        )

    @staticmethod
    def _create_audit_dynamic(raw: dict[str, Any]) -> AuditDynamic:
        a = raw.get("audit") or {}
        return AuditDynamic(
            is_sus=a.get("isSus"),
            dev_balance_percentage=a.get("devBalancePercentage"),
            top_holders_percentage=a.get("topHoldersPercentage"),
            dev_mints=a.get("devMints"),
            dev_migrations=a.get("devMigrations"),
        )

    @staticmethod
    def _create_supply(raw: dict[str, Any]) -> SupplyData:
        return SupplyData(
            circ_supply=raw.get("circSupply"),
            total_supply=raw.get("totalSupply"),
        )

    @staticmethod
    def _create_pool(pool: dict | None) -> PoolInfo:
        if not pool:
            return PoolInfo()
        return PoolInfo(id=pool.get("id"), created_at=pool.get("createdAt"))
