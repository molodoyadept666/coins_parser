from src.adapters.filters.base_coin_filter import BaseCoinFilter

from src.domain.coin import Coin, Snapshot


class PreCoinFilter(BaseCoinFilter):
    MINIMUM_AGREED_LIQUIDITY = 20000
    MAXIMUM_AGREED_FDV_TO_LIQ = 50
    MAXIMUM_AGREED_TOP_HOLDERS_PERCENTAGE = 20
    MAXIMUM_AGREED_DUMP_6H = -50
    MAXIMUM_AGREED_DUMP_1H = -35

    def filter(self, coin_list: list[Coin]) -> list[Coin]:
        filtered_coins = []

        for coin in coin_list:
            if self.get_verdict(coin):
                filtered_coins.append(coin)

        return filtered_coins

    def get_verdict(self, coin: Coin) -> bool:
        snapshot = coin.snapshots[-1]

        audit_status = self.audit_check(coin)
        liquidity_status = self.liquidity_check(snapshot)
        fdv_to_liquidity_status = self.fdv_to_liquidity_check(snapshot)
        top_holders_percentage_status = self.top_holders_percentage_check(snapshot)
        dump_status = self.dump_status_check(snapshot)

        return (audit_status and
                liquidity_status and
                fdv_to_liquidity_status and
                top_holders_percentage_status and
                dump_status)

    @staticmethod
    def audit_check(coin: Coin) -> bool:
        mint_auth_d = coin.jupiter.audit.mint_authority_disabled
        freeze_auth_d = coin.jupiter.audit.freeze_authority_disabled

        if mint_auth_d is not None and freeze_auth_d is not None:
            return mint_auth_d and freeze_auth_d
        return False

    def liquidity_check(self, snapshot: Snapshot) -> bool:
        liquidity = snapshot.liquidity.usd

        if liquidity is None:
            return False

        return liquidity > self.MINIMUM_AGREED_LIQUIDITY

    def fdv_to_liquidity_check(self, snapshot: Snapshot) -> bool:
        fdv_to_liquidity = snapshot.metrics.fdv_to_liquidity

        if fdv_to_liquidity is None:
            return False

        return fdv_to_liquidity < self.MAXIMUM_AGREED_FDV_TO_LIQ

    def top_holders_percentage_check(self, snapshot: Snapshot) -> bool:
        top_holders_percentage = snapshot.jupiter.audit.top_holders_percentage

        if top_holders_percentage is None:
            return False

        return top_holders_percentage < self.MAXIMUM_AGREED_TOP_HOLDERS_PERCENTAGE

    def dump_status_check(self, snapshot: Snapshot) -> bool:
        stats_1h_price_change = snapshot.stats_1h.price_change
        stats_6h_price_change = snapshot.stats_6h.price_change

        if isinstance(stats_1h_price_change, float) and isinstance(stats_6h_price_change, float):
            return (stats_6h_price_change > self.MAXIMUM_AGREED_DUMP_6H
                    and stats_1h_price_change > self.MAXIMUM_AGREED_DUMP_1H)
        elif isinstance(stats_6h_price_change, float):
            return stats_6h_price_change > self.MAXIMUM_AGREED_DUMP_6H
        elif isinstance(stats_1h_price_change, float):
            return stats_1h_price_change > self.MAXIMUM_AGREED_DUMP_1H
        return False
