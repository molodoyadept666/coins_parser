from datetime import datetime, timedelta, timezone

from src.adapters.filters.pre_coin_filter import PreCoinFilter
from src.domain.coin import (
    AuditDynamic,
    AuditStatic,
    Coin,
    DerivedMetrics,
    JupiterMeta,
    JupiterSpecific,
    LiquidityData,
    PoolInfo,
    Snapshot,
    StatsPeriod,
)


def _coin(
    mint: str,
    *,
    liquidity_usd: float = 25_000,
    fdv_to_liquidity: float = 10.0,
    volume_h1_to_liquidity: float = 0.3,
    top_holders_percentage: float | None = 30.0,
    price_change_1h: float | None = -5.0,
    price_change_6h: float | None = -10.0,
    num_buys: int | None = 40,
    num_sells: int | None = 30,
    num_traders: int | None = 35,
    volume_1h: float | None = 8_000,
    organic_score: float | None = 55,
    organic_score_label: str | None = "medium",
    mint_auth_disabled: bool | None = True,
    freeze_auth_disabled: bool | None = True,
    created_at: str | None = None,
    first_pool_created_at: str | None = None,
) -> Coin:
    if created_at is None:
        created_at = (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()

    snapshot = Snapshot(
        ts="2024-01-01T00:00:00Z",
        liquidity=LiquidityData(usd=liquidity_usd),
        metrics=DerivedMetrics(
            fdv_to_liquidity=fdv_to_liquidity,
            volume_h1_to_liquidity=volume_h1_to_liquidity,
        ),
        stats_1h=StatsPeriod(
            price_change=price_change_1h,
            num_buys=num_buys,
            num_sells=num_sells,
            num_traders=num_traders,
            volume=volume_1h,
        ),
        stats_6h=StatsPeriod(price_change=price_change_6h),
        jupiter=JupiterSpecific(
            organic_score=organic_score,
            organic_score_label=organic_score_label,
            audit=AuditDynamic(top_holders_percentage=top_holders_percentage),
        ),
    )
    first_pool = None
    if first_pool_created_at is not None:
        first_pool = PoolInfo(id="pool1", created_at=first_pool_created_at)

    return Coin(
        mint_address=mint,
        created_at=created_at,
        jupiter=JupiterMeta(
            first_pool=first_pool,
            audit=AuditStatic(
                mint_authority_disabled=mint_auth_disabled,
                freeze_authority_disabled=freeze_auth_disabled,
            ),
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

    assert PreCoinFilter().filter([dumped]) == []


def test_filter_allows_missing_fdv_to_liquidity():
    coin = _coin("no-metric", fdv_to_liquidity=None)  # type: ignore[arg-type]
    coin.snapshots[-1].metrics.fdv_to_liquidity = None

    result = PreCoinFilter().filter([coin])

    assert [c.mint_address for c in result] == ["no-metric"]


def test_filter_allows_missing_top_holders():
    coin = _coin("no-holders", top_holders_percentage=None)

    result = PreCoinFilter().filter([coin])

    assert [c.mint_address for c in result] == ["no-holders"]


def test_filter_rejects_extreme_top_holders():
    coin = _coin("whale", top_holders_percentage=70.0)

    assert PreCoinFilter().filter([coin]) == []


def test_filter_rejects_low_activity_noise():
    # +6% with ~15 tx and tiny volume — should die here
    coin = _coin(
        "noise",
        price_change_1h=6.0,
        num_buys=8,
        num_sells=7,
        num_traders=5,
        volume_1h=400,
        volume_h1_to_liquidity=0.01,
    )

    assert PreCoinFilter().filter([coin]) == []


def test_filter_rejects_low_organic():
    coin = _coin("botty", organic_score=20, organic_score_label="low")

    assert PreCoinFilter().filter([coin]) == []


def test_filter_rejects_old_coins():
    old = (
        datetime.now(timezone.utc)
        - timedelta(hours=PreCoinFilter.MAXIMUM_AGE_HOURS + 1)
    ).isoformat()
    coin = _coin("old", created_at=old)

    assert PreCoinFilter().filter([coin]) == []


def test_filter_allows_missing_price_change():
    coin = _coin("no-price", price_change_1h=None, price_change_6h=None)

    result = PreCoinFilter().filter([coin])

    assert [c.mint_address for c in result] == ["no-price"]


def test_filter_allows_unknown_audit_authorities():
    coin = _coin("unknown-audit", mint_auth_disabled=None, freeze_auth_disabled=None)

    result = PreCoinFilter().filter([coin])

    assert [c.mint_address for c in result] == ["unknown-audit"]
