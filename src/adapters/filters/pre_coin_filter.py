from __future__ import annotations

from datetime import datetime, timezone

from src.adapters.filters.base_coin_filter import BaseCoinFilter
from src.domain.coin import Coin, Snapshot


class PreCoinFilter(BaseCoinFilter):
    """Layer-1 trade-window gate: keep only hard rejects that kill the exit window."""

    MINIMUM_LIQUIDITY_USD = 20_000

    MAXIMUM_DUMP_1H = -35
    MAXIMUM_DUMP_6H = -50
    MAXIMUM_DUMP_24H = -50

    FRESH_POOL_HOURS = 3
    CONSUMED_MOVE_1H = 100
    CONSUMED_MOVE_24H = 200

    MAXIMUM_DEV_BALANCE_PERCENTAGE = 25
    MAXIMUM_TOP_HOLDERS_PERCENTAGE = 50

    def filter(self, coin_list: list[Coin]) -> list[Coin]:
        return [coin for coin in coin_list if coin.snapshots and self.get_verdict(coin)]

    def get_verdict(self, coin: Coin) -> bool:
        snapshot = coin.snapshots[-1]
        return (
            self.liquidity_check(snapshot)
            and self.dump_status_check(snapshot)
            and self.consumed_move_check(coin, snapshot)
            and self.instant_dump_risk_check(coin, snapshot)
        )

    def liquidity_check(self, snapshot: Snapshot) -> bool:
        liquidity = snapshot.liquidity.usd
        if liquidity is None:
            return False
        return liquidity >= self.MINIMUM_LIQUIDITY_USD

    def dump_status_check(self, snapshot: Snapshot) -> bool:
        """Reject if dump is already underway."""
        change_1h = snapshot.stats_1h.price_change
        change_6h = snapshot.stats_6h.price_change
        change_24h = snapshot.stats_24h.price_change

        if isinstance(change_1h, (int, float)) and change_1h <= self.MAXIMUM_DUMP_1H:
            return False
        if isinstance(change_6h, (int, float)) and change_6h <= self.MAXIMUM_DUMP_6H:
            return False
        if isinstance(change_24h, (int, float)) and change_24h <= self.MAXIMUM_DUMP_24H:
            return False
        return True

    def consumed_move_check(self, coin: Coin, snapshot: Snapshot) -> bool:
        """Reject late entries: fresh pool whose move is already mostly done."""
        age_hours = self._pool_age_hours(coin)
        if age_hours is None or age_hours > self.FRESH_POOL_HOURS:
            return True

        change_1h = snapshot.stats_1h.price_change
        change_24h = snapshot.stats_24h.price_change

        if isinstance(change_1h, (int, float)) and change_1h >= self.CONSUMED_MOVE_1H:
            return False
        if isinstance(change_24h, (int, float)) and change_24h >= self.CONSUMED_MOVE_24H:
            return False
        return True

    def instant_dump_risk_check(self, coin: Coin, snapshot: Snapshot) -> bool:
        """Reject if someone can dump instantly or concentration is critical."""
        mint_disabled = coin.jupiter.audit.mint_authority_disabled
        freeze_disabled = coin.jupiter.audit.freeze_authority_disabled
        if mint_disabled is False or freeze_disabled is False:
            return False

        audit = snapshot.jupiter.audit
        if audit.is_sus:
            return False

        if (
            audit.dev_balance_percentage is not None
            and audit.dev_balance_percentage > self.MAXIMUM_DEV_BALANCE_PERCENTAGE
        ):
            return False

        if (
            audit.top_holders_percentage is not None
            and audit.top_holders_percentage > self.MAXIMUM_TOP_HOLDERS_PERCENTAGE
        ):
            return False

        return True

    @staticmethod
    def _pool_age_hours(coin: Coin) -> float | None:
        created_at = None
        if coin.jupiter.first_pool is not None:
            created_at = coin.jupiter.first_pool.created_at
        if not created_at:
            created_at = coin.created_at
        if not created_at:
            return None

        try:
            created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            return None

        return (datetime.now(timezone.utc) - created).total_seconds() / 3600
