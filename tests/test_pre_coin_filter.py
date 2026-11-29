from src.adapters.filters.pre_coin_filter import PreCoinFilter
from src.domain.coin import (
    AuditDynamic,
    AuditStatic,
    Coin,
    DerivedMetrics,
    JupiterMeta,
    JupiterSpecific,
    LiquidityData,
    Snapshot,
    StatsPeriod,
)


def _coin(
    mint: str,
    *,
    liquidity_usd: float = 25_000,
    fdv_to_liquidity: float = 10.0,
    top_holders_percentage: float = 10.0,
    price_change_1h: float = -5.0,
    price_change_6h: float = -10.0,
    mint_auth_disabled: bool = True,
    freeze_auth_disabled: bool = True,
) -> Coin:
    snapshot = Snapshot(
        ts="2024-01-01T00:00:00Z",
        liquidity=LiquidityData(usd=liquidity_usd),
        metrics=DerivedMetrics(fdv_to_liquidity=fdv_to_liquidity),
        stats_1h=StatsPeriod(price_change=price_change_1h),
        stats_6h=StatsPeriod(price_change=price_change_6h),
        jupiter=JupiterSpecific(
            audit=AuditDynamic(top_holders_percentage=top_holders_percentage),
        ),
    )
    return Coin(
        mint_address=mint,
        jupiter=JupiterMeta(
            audit=AuditStatic(
                mint_authority_disabled=mint_auth_disabled,
                freeze_authority_disabled=freeze_auth_disabled,
            )
        ),
        snapshots=[snapshot],
    )


def test_filter_keeps_only_coins_with_positive_verdict():
    passed = _coin("pass")
    failed = _coin("fail", liquidity_usd=1000)

    result = PreCoinFilter().filter([passed, failed])

    assert [coin.mint_address for coin in result] == ["pass"]


def test_filter_rejects_hard_dump():
    dumped = _coin("dumped", price_change_1h=-60.0, price_change_6h=-70.0)

    result = PreCoinFilter().filter([dumped])

    assert result == []


def test_filter_rejects_when_fdv_to_liquidity_missing():
    coin = _coin("no-metric")
    coin.snapshots[-1].metrics.fdv_to_liquidity = None

    result = PreCoinFilter().filter([coin])

    assert result == []
