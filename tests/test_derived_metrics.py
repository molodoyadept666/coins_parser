from src.adapters.mappers.derived_metrics import DerivedMetricsCalculator
from src.domain.coin import PairData, Snapshot, StatsPeriod


def test_flags_mark_unmature_copied_stats_windows():
    snap = Snapshot(
        ts="t",
        stats_1h=StatsPeriod(volume=100.0, price_change=2.0),
        stats_6h=StatsPeriod(volume=100.0, price_change=2.0),
        stats_24h=StatsPeriod(volume=100.0, price_change=2.0),
    )
    pair = PairData(pair_age_hours=3.0)

    flags = DerivedMetricsCalculator().build_flags(snap, pair)

    assert "stats_6h_unmature" in flags
    assert "stats_24h_unmature" in flags


def test_flags_skip_unmature_when_windows_differ():
    snap = Snapshot(
        ts="t",
        stats_1h=StatsPeriod(volume=100.0, price_change=2.0),
        stats_6h=StatsPeriod(volume=300.0, price_change=5.0),
        stats_24h=StatsPeriod(volume=900.0, price_change=8.0),
    )
    pair = PairData(pair_age_hours=3.0)

    flags = DerivedMetricsCalculator().build_flags(snap, pair)

    assert "stats_6h_unmature" not in flags
    assert "stats_24h_unmature" not in flags


def test_flags_mark_exotic_quote():
    snap = Snapshot(ts="t")
    pair = PairData(
        quote_token="SPCX",
        quote_token_address="SpcxMint111",
        quote_is_sol=False,
        quote_is_stable=False,
    )

    flags = DerivedMetricsCalculator().build_flags(snap, pair)

    assert "exotic_quote" in flags
