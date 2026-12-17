from __future__ import annotations

from src.adapters.filters.base_coin_filter import BaseCoinFilter
from src.domain.coin import Coin, Snapshot


class PreCoinFilter(BaseCoinFilter):
    """Hard rejects that kill the exit window before AI selection.

    Notes:
    - Dex liquidity $0 alone is not a reject: common while still on the bonding curve.
    - Reject only when we see a real but near-empty book (units/hundreds, not $5–15k).
    """

    # Positive book below this is "almost empty" vs the $5–15k working range.
    MINIMUM_BOOK_LIQUIDITY_USD = 5_000

    # Example reject: $CAT book $1,345 / volume $32 ≈ 0.024.
    MINIMUM_VOLUME_TO_LIQUIDITY = 0.05

    # ~50% already gone from recent peak / window close.
    MAXIMUM_DRAWDOWN_5M = -50.0
    DEAD_WINDOW_PEAK_RATIO = 0.5

    def filter(self, coin_list: list[Coin]) -> list[Coin]:
        return [coin for coin in coin_list if coin.snapshots and self.get_verdict(coin)]

    def get_verdict(self, coin: Coin) -> bool:
        snapshot = coin.snapshots[-1]
        return (
            self.empty_book_check(coin, snapshot)
            and self.turnover_check(coin, snapshot)
            and self.dead_window_check(coin, snapshot)
        )

    def empty_book_check(self, coin: Coin, snapshot: Snapshot) -> bool:
        """Reject near-empty books; allow missing/zero (curve / unknown)."""
        liquidity = self._book_liquidity_usd(coin, snapshot)
        if liquidity is None or liquidity <= 0:
            return True
        return liquidity >= self.MINIMUM_BOOK_LIQUIDITY_USD

    def turnover_check(self, coin: Coin, snapshot: Snapshot) -> bool:
        """Reject when volume is too thin to exit even near ~3% slippage."""
        liquidity = self._book_liquidity_usd(coin, snapshot)
        if liquidity is None or liquidity <= 0:
            return True

        volume = self._recent_volume_usd(snapshot)
        if volume is None:
            return True

        return (volume / liquidity) >= self.MINIMUM_VOLUME_TO_LIQUIDITY

    def dead_window_check(self, coin: Coin, snapshot: Snapshot) -> bool:
        """Reject if price is already ~50% below recent peak / window close."""
        change_5m = snapshot.stats_5m.price_change
        if isinstance(change_5m, (int, float)) and change_5m <= self.MAXIMUM_DRAWDOWN_5M:
            return False

        prices = [
            snap.price.usd
            for snap in coin.snapshots
            if isinstance(snap.price.usd, (int, float))
        ]
        if len(prices) >= 2:
            peak = max(prices)
            current = prices[-1]
            if peak > 0 and current <= peak * self.DEAD_WINDOW_PEAK_RATIO:
                return False

        return True

    @staticmethod
    def _book_liquidity_usd(coin: Coin, snapshot: Snapshot) -> float | None:
        candidates = [snapshot.liquidity.usd, coin.markets.total_liquidity_usd]
        values = [value for value in candidates if isinstance(value, (int, float))]
        if not values:
            return None
        return max(values)

    @staticmethod
    def _recent_volume_usd(snapshot: Snapshot) -> float | None:
        for period in (snapshot.stats_5m, snapshot.stats_1h):
            volume = period.volume
            if isinstance(volume, (int, float)):
                return float(volume)
            buy = period.buy_volume
            sell = period.sell_volume
            if isinstance(buy, (int, float)) or isinstance(sell, (int, float)):
                return float(buy or 0) + float(sell or 0)
        return None
