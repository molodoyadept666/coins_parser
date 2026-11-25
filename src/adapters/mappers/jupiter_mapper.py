# adapters/mappers/jupiter_mapper.py
from __future__ import annotations

from typing import Any

from src.domain.coin import (
    Coin,
    Snapshot,
    StatsPeriod,
    AuditData,
    SupplyData,
    PoolInfo,
    PriceData,
    LiquidityData,
    MarketData,
    JupiterSpecific,
    MediaInfo,
)


class JupiterMapper:
    def to_coin(self, raw: dict[str, Any]) -> Coin | None:
        snapshot = self.to_snapshot(raw)
        if not snapshot:
            return None

        return Coin(
            mint_address=snapshot.token_id,
            status="not_checked",
            last_seen_time=raw.get("updatedAt", ""),
            snapshots=[snapshot],
        )

    def to_snapshot(self, raw: dict[str, Any]) -> Snapshot | None:
        token_id = raw.get("id")
        if not isinstance(token_id, str) or not token_id:
            return None

        return Snapshot(
            ts=raw.get("updatedAt", ""),
            token_id=token_id,
            name=raw.get("name", ""),
            symbol=raw.get("symbol", ""),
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
                launchpad=raw.get("launchpad"),
                dev=raw.get("dev"),
                first_pool=self._create_pool(raw.get("firstPool")),
                graduated_at=raw.get("graduatedAt"),
                graduated_pool=raw.get("graduatedPool"),
                token_program=raw.get("tokenProgram"),
                audit=self._create_audit(raw),
                supply=self._create_supply(raw),
            ),
            media=MediaInfo(image_url=raw.get("icon")),
            icon=raw.get("icon"),
            created_at=raw.get("createdAt"),
        )

    @staticmethod
    def _map_stats(stats: dict | None) -> StatsPeriod:
        if not stats:
            return StatsPeriod()
        return StatsPeriod(
            price_change=stats.get("priceChange"),
            buy_volume=stats.get("buyVolume"),
            sell_volume=stats.get("sellVolume"),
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
        )

    @staticmethod
    def _create_audit(raw: dict[str, Any]) -> AuditData:
        a = raw.get("audit") or {}
        return AuditData(
            dev_balance_percentage=a.get("devBalancePercentage"),
            top_holders_percentage=a.get("topHoldersPercentage"),
            mint_authority_disabled=a.get("mintAuthorityDisabled"),
            freeze_authority_disabled=a.get("freezeAuthorityDisabled"),
            dev_mints=a.get("devMints"),
            dev_migrations=a.get("devMigrations"),
        )

    @staticmethod
    def _create_supply(raw: dict[str, Any]) -> SupplyData:
        return SupplyData(
            decimals=raw.get("decimals"),
            circ_supply=raw.get("circSupply"),
            total_supply=raw.get("totalSupply"),
        )

    @staticmethod
    def _create_pool(pool: dict | None) -> PoolInfo | None:
        if not pool:
            return None
        return PoolInfo(id=pool.get("id"), created_at=pool.get("createdAt"))
