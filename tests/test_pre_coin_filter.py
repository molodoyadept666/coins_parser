from src.adapters.filters.pre_coin_filter import PreCoinFilter
from src.domain.coin import (
    Coin,
    LiquidityData,
    MarketsInfo,
    PriceData,
    Snapshot,
    StatsPeriod,
)


def _coin(
    mint: str,
    *,
    liquidity_usd: float | None = 10_000,
    markets_liquidity_usd: float | None = None,
    volume_5m: float | None = 2_000,
    volume_1h: float | None = None,
    price_change_5m: float | None = -5.0,
    price_usd: float | None = 1.0,
    extra_snapshots: list[Snapshot] | None = None,
) -> Coin:
    snapshot = Snapshot(
        ts="t-last",
        price=PriceData(usd=price_usd),
        liquidity=LiquidityData(usd=liquidity_usd),
        stats_5m=StatsPeriod(price_change=price_change_5m, volume=volume_5m),
        stats_1h=StatsPeriod(volume=volume_1h),
    )
    markets = MarketsInfo()
    if markets_liquidity_usd is not None:
        markets.total_liquidity_usd = markets_liquidity_usd

    snapshots = list(extra_snapshots or [])
    snapshots.append(snapshot)
    return Coin(
        mint_address=mint,
        symbol=mint,
        markets=markets,
        snapshots=snapshots,
    )


def test_filter_keeps_healthy_book():
    passed = _coin("pass")
    failed = _coin("fail", liquidity_usd=400, volume_5m=50)

    result = PreCoinFilter().filter([passed, failed])

    assert [coin.mint_address for coin in result] == ["pass"]


def test_empty_book_rejects_hundreds_but_allows_zero_or_missing():
    filt = PreCoinFilter()

    assert filt.filter([_coin("hundreds", liquidity_usd=400)]) == []
    assert filt.filter([_coin("units", liquidity_usd=8)]) == []
    assert [c.mint_address for c in filt.filter([_coin("curve", liquidity_usd=0)])] == ["curve"]
    assert [c.mint_address for c in filt.filter([_coin("unknown", liquidity_usd=None)])] == [
        "unknown"
    ]


def test_empty_book_uses_max_of_snapshot_and_markets_liquidity():
    # Dex-only $0 must not kill a coin that still has Jupiter/markets book.
    coin = _coin(
        "on-curve-dex0",
        liquidity_usd=0,
        markets_liquidity_usd=12_000,
        volume_5m=1_000,
    )

    assert [c.mint_address for c in PreCoinFilter().filter([coin])] == ["on-curve-dex0"]


def test_turnover_rejects_near_zero_volume_vs_book():
    # $CAT-like thin tape: $32 vol on a still-meaningful book.
    thin = _coin("cat", liquidity_usd=10_000, volume_5m=32)
    # Same ratio as $1,345 / $32 — also dies on empty-book floor.
    tiny_book = _coin("tiny", liquidity_usd=1_345, volume_5m=32)
    ok = _coin("ok", liquidity_usd=10_000, volume_5m=800)

    assert PreCoinFilter().filter([thin]) == []
    assert PreCoinFilter().filter([tiny_book]) == []
    assert [c.mint_address for c in PreCoinFilter().filter([ok])] == ["ok"]


def test_turnover_falls_back_to_1h_volume():
    coin = _coin("v1h", liquidity_usd=10_000, volume_5m=None, volume_1h=20)

    assert PreCoinFilter().filter([coin]) == []


def test_dead_window_rejects_50pct_drawdown_on_5m():
    dead = _coin("dead", price_change_5m=-55.0)
    alive = _coin("alive", price_change_5m=-20.0)

    assert PreCoinFilter().filter([dead]) == []
    assert [c.mint_address for c in PreCoinFilter().filter([alive])] == ["alive"]


def test_dead_window_rejects_when_current_price_half_of_peak():
    peak = Snapshot(ts="t0", price=PriceData(usd=2.0), liquidity=LiquidityData(usd=10_000))
    coin = _coin(
        "halved",
        liquidity_usd=10_000,
        volume_5m=1_000,
        price_change_5m=-10.0,
        price_usd=0.9,
        extra_snapshots=[peak],
    )

    assert PreCoinFilter().filter([coin]) == []


def test_allows_missing_volume_and_price_change():
    coin = _coin(
        "sparse",
        liquidity_usd=10_000,
        volume_5m=None,
        volume_1h=None,
        price_change_5m=None,
    )

    assert [c.mint_address for c in PreCoinFilter().filter([coin])] == ["sparse"]
