from src.adapters.mappers.dexscreener_enricher_mapper import DexscreenerEnricherMapper
from src.adapters.mappers.quote_tokens import WSOL_MINT
from src.domain.coin import Coin, Snapshot, StatsPeriod, TxnStats


def test_mapping_fills_pair_txns_price_volume_media_and_metrics():
    coin = Coin(
        mint_address="MintA",
        snapshots=[
            Snapshot(
                ts="2024-01-01T00:00:00Z",
                stats_1h=StatsPeriod(price_change=0.1),
            )
        ],
    )
    raw = {
        "chainId": "solana",
        "dexId": "raydium",
        "url": "https://dexscreener.com/solana/pair1",
        "pairAddress": "pair1",
        "quoteToken": {"symbol": "SOL", "address": WSOL_MINT},
        "priceUsd": "1.25",
        "priceNative": "0.004",
        "liquidity": {"usd": 10_000.0, "base": 1.0, "quote": 2.0},
        "volume": {"m5": 100.0, "h1": 5_000.0, "h6": 9_000.0, "h24": 20_000.0},
        "priceChange": {"m5": -0.2, "h1": 3.0, "h6": 4.0, "h24": 8.0},
        "fdv": 50_000.0,
        "marketCap": 40_000.0,
        "txns": {"h1": {"buys": 8, "sells": 2}, "m5": {"buys": 1, "sells": 1}},
        "pairCreatedAt": 1_700_000_000_000,
        "info": {
            "imageUrl": "https://example.com/dex.png",
            "websites": [{"url": "https://example.com"}],
            "socials": [{"type": "twitter", "url": "https://x.com/foo"}],
        },
    }

    result = DexscreenerEnricherMapper().mapping(raw, coin)

    assert result is coin
    assert coin.pair.pair_address == "pair1"
    assert coin.pair.chain_id == "solana"
    assert coin.pair.quote_token == "SOL"
    assert coin.pair.quote_is_sol is True
    assert coin.pair.quote_is_stable is False
    assert isinstance(coin.pair.pair_age_hours, float)
    assert coin.pair.pair_created_ago is not None
    assert coin.media.image_url == "https://example.com/dex.png"
    assert coin.icon == "https://example.com/dex.png"
    assert coin.media.websites == [{"url": "https://example.com"}]
    assert coin.media.socials == [{"type": "twitter", "url": "https://x.com/foo"}]
    assert coin.markets.has_sol_pair is True
    assert coin.markets.pool_count == 1
    assert coin.markets.total_liquidity_usd == 10_000.0

    snap = coin.snapshots[-1]
    assert snap.price.usd == 1.25
    assert snap.price.native == "0.004"
    assert snap.txns_h1 == TxnStats(buys=8, sells=2)
    assert snap.liquidity.usd == 10_000.0
    assert snap.stats_5m.volume == 100.0
    assert snap.stats_1h.volume == 5_000.0
    assert snap.stats_6h.volume == 9_000.0
    assert snap.stats_24h.volume == 20_000.0
    assert snap.stats_5m.price_change == -0.2
    assert snap.stats_1h.price_change == 3.0
    assert snap.stats_6h.price_change == 4.0
    assert snap.stats_24h.price_change == 8.0
    assert snap.metrics.fdv_to_liquidity == 5.0
    assert snap.metrics.buy_sell_ratio_h1 == 4.0
    assert snap.metrics.trend_h1 == "up"


def test_mapping_aggregates_all_pools_and_marks_exotic_quote():
    coin = Coin(mint_address="MintA", snapshots=[Snapshot(ts="t")])
    best = {
        "dexId": "raydium",
        "pairAddress": "exotic-pair",
        "quoteToken": {"symbol": "SPCX", "address": "SpcxMint111"},
        "liquidity": {"usd": 8_000.0},
        "volume": {"h1": 100.0},
        "pairCreatedAt": 1_700_000_000_000,
    }
    weaker_sol = {
        "dexId": "orca",
        "pairAddress": "sol-pair",
        "quoteToken": {"symbol": "SOL", "address": WSOL_MINT},
        "liquidity": {"usd": 2_000.0},
    }

    DexscreenerEnricherMapper().mapping(best, coin, all_pairs=[best, weaker_sol])

    assert coin.pair.pair_address == "exotic-pair"
    assert coin.pair.quote_is_sol is False
    assert coin.pair.quote_is_stable is False
    assert coin.markets.has_sol_pair is True
    assert coin.markets.pool_count == 2
    assert coin.markets.total_liquidity_usd == 10_000.0
    assert [p.pair_address for p in coin.markets.pools] == ["exotic-pair", "sol-pair"]
    assert "exotic_quote" in coin.snapshots[-1].metrics.flags


def test_mapping_without_snapshots_is_noop():
    coin = Coin(mint_address="MintA")
    raw = {"pairAddress": "pair1", "baseToken": {"address": "MintA"}}

    result = DexscreenerEnricherMapper().mapping(raw, coin)

    assert result is coin
    assert coin.pair.pair_address is None
