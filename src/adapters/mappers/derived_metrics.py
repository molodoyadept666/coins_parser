from __future__ import annotations

from src.domain.coin import DerivedMetrics, PairData, Snapshot, StatsPeriod


class DerivedMetricsCalculator:
    def calculate(
        self,
        snap: Snapshot,
        pair: PairData | None = None,
    ) -> DerivedMetrics:
        liq = snap.liquidity.usd

        buys_m5 = snap.txns_m5.buys if snap.txns_m5 else snap.stats_5m.num_buys
        sells_m5 = snap.txns_m5.sells if snap.txns_m5 else snap.stats_5m.num_sells
        buys_h1 = snap.txns_h1.buys if snap.txns_h1 else snap.stats_1h.num_buys
        sells_h1 = snap.txns_h1.sells if snap.txns_h1 else snap.stats_1h.num_sells
        buys_h24 = snap.txns_h24.buys if snap.txns_h24 else snap.stats_24h.num_buys
        sells_h24 = snap.txns_h24.sells if snap.txns_h24 else snap.stats_24h.num_sells

        return DerivedMetrics(
            fdv_to_liquidity=self.safe_div(snap.market.fdv, liq),
            volume_h1_to_liquidity=self.safe_div(snap.stats_1h.volume, liq),
            buy_sell_ratio_m5=self.buy_sell_ratio(buys_m5, sells_m5),
            buy_sell_ratio_h1=self.buy_sell_ratio(buys_h1, sells_h1),
            buy_sell_ratio_h24=self.buy_sell_ratio(buys_h24, sells_h24),
            trend_h1=self.trend_from_change(snap.stats_1h.price_change),
            flags=self.build_flags(snap, pair),
        )

    def build_flags(self, snap: Snapshot, pair: PairData | None = None) -> list[str]:
        flags: list[str] = []
        liq = snap.liquidity.usd
        fdv = snap.market.fdv
        vol_h1 = snap.stats_1h.volume
        ratio_h1 = self.buy_sell_ratio(
            snap.txns_h1.buys if snap.txns_h1 else snap.stats_1h.num_buys,
            snap.txns_h1.sells if snap.txns_h1 else snap.stats_1h.num_sells,
        )

        if liq is not None and liq < 5_000:
            flags.append("low_liquidity")
        if (ratio := self.safe_div(fdv, liq)) is not None and ratio > 50:
            flags.append("high_fdv_to_liq")
        if (turnover := self.safe_div(vol_h1, liq)) is not None and turnover > 2:
            flags.append("high_turnover_h1")
        if ratio_h1 is not None and ratio_h1 >= 2:
            flags.append("buy_pressure_h1")
        if ratio_h1 is not None and ratio_h1 <= 0.5:
            flags.append("sell_pressure_h1")
        if pair and pair.pair_age_hours is not None and pair.pair_age_hours < 1:
            flags.append("fresh_pair")
        if pair and pair.quote_is_sol is False and pair.quote_is_stable is False:
            flags.append("exotic_quote")
        if snap.jupiter.audit and (snap.jupiter.audit.top_holders_percentage or 0) > 40:
            flags.append("concentrated_holders")

        age = pair.pair_age_hours if pair else None
        if age is not None:
            if age < 6 and self.stats_look_copied(snap.stats_1h, snap.stats_6h):
                flags.append("stats_6h_unmature")
            if age < 24 and self.stats_look_copied(snap.stats_1h, snap.stats_24h):
                flags.append("stats_24h_unmature")

        return flags

    @staticmethod
    def stats_look_copied(short: StatsPeriod, long: StatsPeriod) -> bool:
        pairs = [
            (short.volume, long.volume),
            (short.price_change, long.price_change),
            (short.buy_volume, long.buy_volume),
            (short.sell_volume, long.sell_volume),
            (short.num_buys, long.num_buys),
            (short.num_sells, long.num_sells),
        ]
        compared = [(a, b) for a, b in pairs if a is not None or b is not None]
        if not compared:
            return False
        return all(a == b for a, b in compared)

    @staticmethod
    def safe_div(a: float | None, b: float | None) -> float | None:
        if a is None or b is None or b == 0:
            return None
        return a / b

    @staticmethod
    def buy_sell_ratio(buys: int | None, sells: int | None) -> float | None:
        if buys is None or sells is None:
            return None
        if sells == 0:
            return float("inf") if buys > 0 else None
        return buys / sells

    @staticmethod
    def trend_from_change(price_change: float | None, flat_eps: float = 1.0) -> str | None:
        if price_change is None:
            return None
        if price_change > flat_eps:
            return "up"
        if price_change < -flat_eps:
            return "down"
        return "flat"
