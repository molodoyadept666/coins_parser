from datetime import datetime, timedelta, timezone

from src.adapters.filters.pre_coin_filter import PreCoinFilter
from src.domain.coin import (
    AuditDynamic,
    AuditStatic,
    Coin,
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
    liquidity_usd: float | None = 25_000,
    top_holders_percentage: float | None = 30.0,
    dev_balance_percentage: float | None = 5.0,
    is_sus: bool | None = None,
    price_change_1h: float | None = -5.0,
    price_change_6h: float | None = -10.0,
    price_change_24h: float | None = -10.0,
    mint_auth_disabled: bool | None = True,
    freeze_auth_disabled: bool | None = True,
    created_at: str | None = None,
    first_pool_created_at: str | None = None,
    organic_score: float | None = 20,
    organic_score_label: str | None = "low",
) -> Coin:
    if created_at is None:
        created_at = (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()

    snapshot = Snapshot(
        ts="2024-01-01T00:00:00Z",
        liquidity=LiquidityData(usd=liquidity_usd),
        stats_1h=StatsPeriod(price_change=price_change_1h),
        stats_6h=StatsPeriod(price_change=price_change_6h),
        stats_24h=StatsPeriod(price_change=price_change_24h),
        jupiter=JupiterSpecific(
            organic_score=organic_score,
            organic_score_label=organic_score_label,
            audit=AuditDynamic(
                is_sus=is_sus,
                top_holders_percentage=top_holders_percentage,
                dev_balance_percentage=dev_balance_percentage,
            ),
        ),
    )
    first_pool = None
    pool_created = first_pool_created_at
    if pool_created is not None:
        first_pool = PoolInfo(id="pool1", created_at=pool_created)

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
    failed = _coin("fail", liquidity_usd=1_000)

    result = PreCoinFilter().filter([passed, failed])

    assert [coin.mint_address for coin in result] == ["pass"]


def test_filter_rejects_hard_dump_1h_or_6h_or_24h():
    assert PreCoinFilter().filter([_coin("d1", price_change_1h=-40.0)]) == []
    assert PreCoinFilter().filter([_coin("d6", price_change_6h=-55.0)]) == []
    assert PreCoinFilter().filter([_coin("d24", price_change_24h=-60.0)]) == []


def test_filter_rejects_consumed_move_on_fresh_pool():
    fresh = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    coin = _coin(
        "solbro",
        first_pool_created_at=fresh,
        created_at=fresh,
        price_change_1h=150.0,
    )

    assert PreCoinFilter().filter([coin]) == []


def test_filter_allows_large_move_on_older_pool():
    older = (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()
    coin = _coin(
        "later",
        first_pool_created_at=older,
        created_at=older,
        price_change_1h=150.0,
    )

    assert [c.mint_address for c in PreCoinFilter().filter([coin])] == ["later"]


def test_filter_rejects_instant_dump_risks():
    assert PreCoinFilter().filter([_coin("mint-live", mint_auth_disabled=False)]) == []
    assert PreCoinFilter().filter([_coin("freeze-live", freeze_auth_disabled=False)]) == []
    assert PreCoinFilter().filter([_coin("sus", is_sus=True)]) == []
    assert PreCoinFilter().filter([_coin("dev", dev_balance_percentage=30.0)]) == []
    assert PreCoinFilter().filter([_coin("tops", top_holders_percentage=60.0)]) == []


def test_filter_allows_missing_optional_risk_fields():
    coin = _coin(
        "unknown",
        mint_auth_disabled=None,
        freeze_auth_disabled=None,
        is_sus=None,
        top_holders_percentage=None,
        dev_balance_percentage=None,
        price_change_1h=None,
        price_change_6h=None,
        price_change_24h=None,
    )

    assert [c.mint_address for c in PreCoinFilter().filter([coin])] == ["unknown"]


def test_filter_does_not_reject_low_organic_or_unverified_noise():
    # L1 must not cut on organic/social/verification style signals.
    coin = _coin("noisy", organic_score=10, organic_score_label="low")

    assert [c.mint_address for c in PreCoinFilter().filter([coin])] == ["noisy"]
