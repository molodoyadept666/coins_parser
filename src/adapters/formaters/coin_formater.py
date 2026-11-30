from __future__ import annotations

from dataclasses import asdict, fields
from typing import Any, Self

from src.domain.coin import Coin, Snapshot, StatsPeriod


class CoinFormatter:
    PAIR_FIELDS = (
        "dex_id",
        "url",
        "pair_address",
        "quote_token",
        "quote_token_address",
        "quote_is_sol",
        "quote_is_stable",
        "pair_created_ago",
        "pair_age_hours",
    )
    MARKETS_FIELDS = ("total_liquidity_usd", "has_sol_pair", "pool_count")
    JUPITER_META_FIELDS = ("launchpad", "dev", "graduated_at", "token_program")
    AUDIT_STATIC_FIELDS = ("mint_authority_disabled", "freeze_authority_disabled")
    AUDIT_DYNAMIC_FIELDS = (
        "is_sus",
        "dev_balance_percentage",
        "top_holders_percentage",
        "dev_mints",
        "dev_migrations",
    )
    METRICS_FIELDS = (
        "fdv_to_liquidity",
        "volume_h1_to_liquidity",
        "buy_sell_ratio_m5",
        "buy_sell_ratio_h1",
        "buy_sell_ratio_h24",
        "trend_h1",
        "flags",
    )
    STATS_PERIODS = ("stats_5m", "stats_1h", "stats_6h", "stats_24h")

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    @staticmethod
    def to_json(coin: Coin) -> dict[str, Any]:
        return asdict(coin)

    def to_tradable_json(self, coin: Coin) -> dict[str, Any]:
        return {
            "mint_address": coin.mint_address,
            "name": coin.name,
            "symbol": coin.symbol,
            "last_seen_time": coin.last_seen_time,
            "created_at": coin.created_at,
            "pair": self._pick(coin.pair, self.PAIR_FIELDS),
            "markets": self._pick(coin.markets, self.MARKETS_FIELDS),
            "jupiter": self._tradable_jupiter_meta(coin),
            "snapshots": self.get_tradable_snapshots(coin.snapshots),
        }

    def merge_tradable(
        self,
        existing: dict[str, Any],
        incoming: dict[str, Any],
    ) -> dict[str, Any]:
        """Merge a new observation into stored tradable JSON with delta snapshots."""
        merged = dict(existing)
        for key in (
            "name",
            "symbol",
            "last_seen_time",
            "pair",
            "markets",
            "jupiter",
        ):
            if key in incoming and incoming[key] is not None:
                merged[key] = incoming[key]

        if not merged.get("created_at") and incoming.get("created_at"):
            merged["created_at"] = incoming["created_at"]

        existing_snaps = list(merged.get("snapshots") or [])
        incoming_snaps = [
            snap
            for snap in (incoming.get("snapshots") or [])
            if isinstance(snap, dict)
        ]
        seen_ts = {
            snap.get("ts") for snap in existing_snaps if isinstance(snap, dict)
        }

        resolved_previous = (
            self.resolve_snapshots(existing_snaps)[-1] if existing_snaps else None
        )
        for full in self.resolve_snapshots(incoming_snaps):
            ts = full.get("ts")
            if ts in seen_ts:
                continue
            existing_snaps.append(self.dict_delta(resolved_previous, full))
            seen_ts.add(ts)
            resolved_previous = full

        merged["snapshots"] = existing_snaps
        return merged

    def get_tradable_snapshots(self, snapshots: list[Snapshot]) -> list[dict[str, Any]]:
        encoded: list[dict[str, Any]] = []
        previous: dict[str, Any] | None = None
        for snapshot in snapshots:
            current = self.get_tradable_snapshot(snapshot)
            encoded.append(self.dict_delta(previous, current))
            previous = current
        return encoded

    def get_tradable_snapshot(self, snapshot: Snapshot) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ts": snapshot.ts,
            "price": {"usd": snapshot.price.usd},
            "liquidity": {"usd": snapshot.liquidity.usd},
            "market": {
                "fdv": snapshot.market.fdv,
                "holder_count": snapshot.market.holder_count,
            },
            "metrics": self._pick(snapshot.metrics, self.METRICS_FIELDS),
            "jupiter": {
                "organic_score": snapshot.jupiter.organic_score,
                "tags": list(snapshot.jupiter.tags),
                "audit": self._pick(snapshot.jupiter.audit, self.AUDIT_DYNAMIC_FIELDS),
            },
        }
        for period_name in self.STATS_PERIODS:
            period = getattr(snapshot, period_name)
            payload[period_name] = self._stats_dict(period)
        return payload

    def _tradable_jupiter_meta(self, coin: Coin) -> dict[str, Any]:
        jupiter = coin.jupiter
        payload = self._pick(jupiter, self.JUPITER_META_FIELDS)
        payload["first_pool"] = {"created_at": jupiter.first_pool.created_at}
        payload["audit"] = self._pick(jupiter.audit, self.AUDIT_STATIC_FIELDS)
        return payload

    @classmethod
    def _stats_dict(cls, stats: StatsPeriod) -> dict[str, Any]:
        return {field.name: getattr(stats, field.name) for field in fields(StatsPeriod)}

    @staticmethod
    def _pick(obj: Any, field_names: tuple[str, ...]) -> dict[str, Any]:
        return {name: getattr(obj, name) for name in field_names}

    @classmethod
    def dict_delta(
        cls,
        previous: dict[str, Any] | None,
        current: dict[str, Any],
    ) -> dict[str, Any]:
        """Keep ts always; keep other fields only when changed from previous."""
        if previous is None:
            return current

        delta: dict[str, Any] = {}
        for key, value in current.items():
            if key == "ts":
                delta[key] = value
                continue

            prev_value = previous.get(key)
            if isinstance(value, dict) and isinstance(prev_value, dict):
                nested = cls.dict_delta(prev_value, value)
                # nested delta without only-ts marker: empty means unchanged
                if nested:
                    delta[key] = nested
            elif value != prev_value:
                delta[key] = value
        return delta

    @classmethod
    def resolve_snapshots(cls, snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
        resolved: list[dict[str, Any]] = []
        previous: dict[str, Any] | None = None
        for snap in snapshots:
            current = cls._apply_delta(previous, snap)
            resolved.append(current)
            previous = current
        return resolved

    @classmethod
    def _apply_delta(
        cls,
        previous: dict[str, Any] | None,
        delta: dict[str, Any],
    ) -> dict[str, Any]:
        if previous is None:
            return dict(delta)

        merged = dict(previous)
        for key, value in delta.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                merged[key] = cls._apply_delta(merged[key], value)
            else:
                merged[key] = value
        return merged
