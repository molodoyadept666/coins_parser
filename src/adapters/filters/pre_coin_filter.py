from __future__ import annotations

from datetime import datetime, timezone

from src.adapters.filters.base_coin_filter import BaseCoinFilter
from src.domain.coin import Coin, Snapshot


class PreCoinFilter(BaseCoinFilter):
    MINIMUM_LIQUIDITY_USD = 20_000
    MAXIMUM_FDV_TO_LIQ = 50
    MAXIMUM_TOP_HOLDERS_PERCENTAGE = 55
    MAXIMUM_DUMP_1H = -35
    MAXIMUM_DUMP_6H = -50

    MINIMUM_TXNS_1H = 50
    MINIMUM_TRADERS_1H = 20
    MINIMUM_VOLUME_1H_USD = 5_000
    MINIMUM_VOLUME_TO_LIQ_1H = 0.1
    MINIMUM_ORGANIC_SCORE = 40
    MAXIMUM_AGE_HOURS = 144

    def filter(self, coin_list: list[Coin]) -> list[Coin]:
        return [coin for coin in coin_list if coin.snapshots and self.get_verdict(coin)]

    def get_verdict(self, coin: Coin) -> bool:
        snapshot = coin.snapshots[-1]
        return (
            self.audit_check(coin)
            and self.liquidity_check(snapshot)
            and self.fdv_to_liquidity_check(snapshot)
            and self.top_holders_percentage_check(snapshot)
            and self.dump_status_check(snapshot)
            and self.activity_check(snapshot)
            and self.organic_check(snapshot)
            and self.age_check(coin)
        )

    @staticmethod
    def audit_check(coin: Coin) -> bool:
        mint_auth_d = coin.jupiter.audit.mint_authority_disabled
        freeze_auth_d = coin.jupiter.audit.freeze_authority_disabled

        if mint_auth_d is None and freeze_auth_d is None:
            return True
        if mint_auth_d is None:
            return bool(freeze_auth_d)
        if freeze_auth_d is None:
            return bool(mint_auth_d)
        return mint_auth_d and freeze_auth_d

    def liquidity_check(self, snapshot: Snapshot) -> bool:
        liquidity = snapshot.liquidity.usd
        if liquidity is None:
            return False
        return liquidity > self.MINIMUM_LIQUIDITY_USD

    def fdv_to_liquidity_check(self, snapshot: Snapshot) -> bool:
        fdv_to_liquidity = snapshot.metrics.fdv_to_liquidity
        if fdv_to_liquidity is None:
            return True
        return fdv_to_liquidity < self.MAXIMUM_FDV_TO_LIQ

    def top_holders_percentage_check(self, snapshot: Snapshot) -> bool:
        top_holders_percentage = snapshot.jupiter.audit.top_holders_percentage
        if top_holders_percentage is None:
            return True
        return top_holders_percentage < self.MAXIMUM_TOP_HOLDERS_PERCENTAGE

    def dump_status_check(self, snapshot: Snapshot) -> bool:
        change_1h = snapshot.stats_1h.price_change
        change_6h = snapshot.stats_6h.price_change

        if isinstance(change_1h, (int, float)) and change_1h <= self.MAXIMUM_DUMP_1H:
            return False
        if isinstance(change_6h, (int, float)) and change_6h <= self.MAXIMUM_DUMP_6H:
            return False
        return True

    def activity_check(self, snapshot: Snapshot) -> bool:
        stats = snapshot.stats_1h
        buys = stats.num_buys or 0
        sells = stats.num_sells or 0
        traders = stats.num_traders
        volume = stats.volume
        turnover = snapshot.metrics.volume_h1_to_liquidity

        txns_ok = (buys + sells) >= self.MINIMUM_TXNS_1H
        traders_ok = traders is not None and traders >= self.MINIMUM_TRADERS_1H
        volume_ok = volume is not None and volume >= self.MINIMUM_VOLUME_1H_USD
        turnover_ok = turnover is not None and turnover >= self.MINIMUM_VOLUME_TO_LIQ_1H

        return (txns_ok or traders_ok) and (volume_ok or turnover_ok)

    def organic_check(self, snapshot: Snapshot) -> bool:
        score = snapshot.jupiter.organic_score
        label = snapshot.jupiter.organic_score_label

        if score is None and label is None:
            return True
        if label == "low":
            return False
        if score is not None and score < self.MINIMUM_ORGANIC_SCORE:
            return False
        return True

    def age_check(self, coin: Coin) -> bool:
        created_at = coin.created_at
        if not created_at and coin.jupiter.first_pool is not None:
            created_at = coin.jupiter.first_pool.created_at
        if not created_at:
            return True

        try:
            created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError:
            return True

        age_hours = (datetime.now(timezone.utc) - created).total_seconds() / 3600
        return age_hours <= self.MAXIMUM_AGE_HOURS
