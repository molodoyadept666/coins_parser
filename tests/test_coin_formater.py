from copy import deepcopy

from src.adapters.formaters.coin_formater import CoinFormatter
from src.domain.coin import (
    AuditDynamic,
    Coin,
    DerivedMetrics,
    JupiterSpecific,
    LiquidityData,
    MarketData,
    PriceData,
    Snapshot,
    StatsPeriod,
)


def _snapshot(
    ts: str,
    *,
    price: float = 1.0,
    liquidity: float = 1000.0,
    fdv: float = 10000.0,
    holders: int = 100,
    price_change_1h: float | None = 5.0,
    organic_score: float | None = 50.0,
    flags: list[str] | None = None,
    is_sus: bool | None = False,
) -> Snapshot:
    return Snapshot(
        ts=ts,
        price=PriceData(usd=price),
        liquidity=LiquidityData(usd=liquidity),
        market=MarketData(fdv=fdv, holder_count=holders),
        stats_1h=StatsPeriod(price_change=price_change_1h),
        metrics=DerivedMetrics(flags=list(flags or [])),
        jupiter=JupiterSpecific(
            organic_score=organic_score,
            tags=["meme"],
            audit=AuditDynamic(is_sus=is_sus),
        ),
    )


def _coin(*snapshots: Snapshot) -> Coin:
    return Coin(
        mint_address="MintA",
        name="Alpha",
        symbol="AAA",
        last_seen_time=snapshots[-1].ts if snapshots else "",
        created_at="2024-01-01T00:00:00Z",
        snapshots=list(snapshots),
    )


def test_to_json_serializes_dataclass_tree():
    coin = Coin(
        mint_address="MintA",
        name="Alpha",
        symbol="AAA",
        snapshots=[Snapshot(ts="2024-01-01T00:00:00Z")],
    )

    payload = CoinFormatter().to_json(coin)

    assert payload["mint_address"] == "MintA"
    assert payload["name"] == "Alpha"
    assert payload["symbol"] == "AAA"
    assert payload["snapshots"][0]["ts"] == "2024-01-01T00:00:00Z"
    assert isinstance(payload, dict)


def test_to_tradable_json_keeps_compact_shape():
    coin = _coin(_snapshot("t1"))

    payload = CoinFormatter().to_tradable_json(coin)

    assert set(payload) == {
        "mint_address",
        "name",
        "symbol",
        "last_seen_time",
        "created_at",
        "pair",
        "markets",
        "jupiter",
        "snapshots",
    }
    assert "media" not in payload
    assert "status" not in payload
    assert "icon" not in payload
    assert payload["jupiter"]["first_pool"] == {"created_at": None}
    assert set(payload["jupiter"]["audit"]) == {
        "mint_authority_disabled",
        "freeze_authority_disabled",
    }

    snap = payload["snapshots"][0]
    assert snap["ts"] == "t1"
    assert snap["price"] == {"usd": 1.0}
    assert snap["liquidity"] == {"usd": 1000.0}
    assert "mcap" not in snap["market"]
    assert "organic_score_label" not in snap["jupiter"]
    assert "supply" not in snap["jupiter"]
    assert "price_change" in snap["stats_1h"]
    assert snap["stats_1h"]["price_change"] == 5.0
    assert snap["stats_1h"]["num_buys"] is None


def test_snapshots_omit_unchanged_fields():
    first = _snapshot("t1", price=1.0, liquidity=1000.0, price_change_1h=5.0)
    second = _snapshot("t2", price=1.5, liquidity=1000.0, price_change_1h=5.0)
    third = _snapshot(
        "t3",
        price=1.5,
        liquidity=1200.0,
        price_change_1h=8.0,
        holders=150,
    )

    snaps = CoinFormatter().to_tradable_json(_coin(first, second, third))["snapshots"]

    assert snaps[0]["ts"] == "t1"
    assert snaps[0]["price"]["usd"] == 1.0
    assert snaps[0]["liquidity"]["usd"] == 1000.0

    assert snaps[1] == {"ts": "t2", "price": {"usd": 1.5}}
    assert "liquidity" not in snaps[1]
    assert "stats_1h" not in snaps[1]
    assert "jupiter" not in snaps[1]

    assert snaps[2]["ts"] == "t3"
    assert snaps[2]["liquidity"] == {"usd": 1200.0}
    assert snaps[2]["stats_1h"]["price_change"] == 8.0
    assert snaps[2]["market"] == {"holder_count": 150}
    assert "price" not in snaps[2]
    assert "fdv" not in snaps[2]["market"]


def test_resolve_snapshots_restores_full_state():
    formatter = CoinFormatter()
    coin = _coin(
        _snapshot("t1", price=1.0, liquidity=1000.0),
        _snapshot("t2", price=2.0, liquidity=1000.0),
        _snapshot("t3", price=2.0, liquidity=1500.0),
    )
    encoded = formatter.to_tradable_json(coin)["snapshots"]

    resolved = formatter.resolve_snapshots(encoded)

    assert resolved[0]["price"]["usd"] == 1.0
    assert resolved[0]["liquidity"]["usd"] == 1000.0
    assert resolved[1]["price"]["usd"] == 2.0
    assert resolved[1]["liquidity"]["usd"] == 1000.0
    assert resolved[2]["price"]["usd"] == 2.0
    assert resolved[2]["liquidity"]["usd"] == 1500.0


def test_merge_tradable_appends_delta_against_history():
    formatter = CoinFormatter()
    existing = formatter.to_tradable_json(_coin(_snapshot("t1", price=1.0)))
    incoming = formatter.to_tradable_json(
        _coin(_snapshot("t2", price=1.2, liquidity=1000.0))
    )

    merged = formatter.merge_tradable(existing, incoming)

    assert [snap["ts"] for snap in merged["snapshots"]] == ["t1", "t2"]
    assert merged["snapshots"][1] == {"ts": "t2", "price": {"usd": 1.2}}
    assert "liquidity" not in merged["snapshots"][1]

    resolved = formatter.resolve_snapshots(merged["snapshots"])
    assert resolved[-1]["price"]["usd"] == 1.2
    assert resolved[-1]["liquidity"]["usd"] == 1000.0


def test_merge_tradable_skips_duplicate_ts():
    formatter = CoinFormatter()
    existing = formatter.to_tradable_json(_coin(_snapshot("t1", price=1.0)))
    incoming = formatter.to_tradable_json(_coin(_snapshot("t1", price=9.0)))

    merged = formatter.merge_tradable(existing, incoming)

    assert len(merged["snapshots"]) == 1
    assert merged["snapshots"][0]["price"]["usd"] == 1.0


def test_merge_tradable_refreshes_meta_keeps_created_at():
    formatter = CoinFormatter()
    existing = formatter.to_tradable_json(_coin(_snapshot("t1")))
    existing["created_at"] = "2024-01-01T00:00:00Z"

    incoming = formatter.to_tradable_json(
        Coin(
            mint_address="MintA",
            name="Alpha Renamed",
            symbol="A2",
            last_seen_time="t2",
            created_at="2025-01-01T00:00:00Z",
            snapshots=[_snapshot("t2", price=2.0)],
        )
    )

    merged = formatter.merge_tradable(existing, incoming)

    assert merged["name"] == "Alpha Renamed"
    assert merged["symbol"] == "A2"
    assert merged["last_seen_time"] == "t2"
    assert merged["created_at"] == "2024-01-01T00:00:00Z"


def test_dict_delta_nested_partial():
    previous = {"a": {"x": 1, "y": 2}, "b": 3}
    current = {"a": {"x": 1, "y": 9}, "b": 3}

    delta = CoinFormatter.dict_delta(previous, current)

    assert delta == {"a": {"y": 9}}


def test_stats_periods_share_same_schema():
    snap = CoinFormatter().get_tradable_snapshot(_snapshot("t1"))

    keys = set(snap["stats_5m"])
    assert keys == set(snap["stats_1h"]) == set(snap["stats_6h"]) == set(snap["stats_24h"])
    assert "price_change" in keys
    assert "num_buys" in keys


def test_to_tradable_does_not_mutate_coin():
    coin = _coin(_snapshot("t1"), _snapshot("t2", price=2.0))
    before = deepcopy(coin)

    CoinFormatter().to_tradable_json(coin)

    assert coin == before
