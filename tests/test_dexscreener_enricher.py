from typing import Any

from src.adapters.enrichers.dexscreener_enricher import DexscreenerEnricher
from src.adapters.mappers.quote_tokens import WSOL_MINT
from src.domain.coin import Coin, Snapshot, TxnStats
from src.domain.exceptions import ApiError


class FakeDexApi:
    def __init__(
        self,
        data: list[dict[str, Any]] | None = None,
        error: Exception | None = None,
    ):
        self._data = data or []
        self._error = error
        self.last_mints: list[str] | None = None
        self.closed = False

    def get_tokens_data(self, mint_addresses: list[str]) -> list[dict[str, Any]]:
        self.last_mints = mint_addresses
        if self._error:
            raise self._error
        return self._data

    def close(self) -> None:
        self.closed = True


def _coin(mint: str) -> Coin:
    return Coin(mint_address=mint, snapshots=[Snapshot(ts="2024-01-01T00:00:00Z")])


def test_enrich_returns_original_coins_on_api_error():
    coins = [_coin("A"), _coin("B")]
    enricher = DexscreenerEnricher(api=FakeDexApi(error=ApiError(500, "boom")))

    result = enricher.enrich(coins)

    assert result is coins


def test_enrich_returns_empty_without_api_call_when_no_coins():
    api = FakeDexApi(data=[{"pairAddress": "p1"}])
    enricher = DexscreenerEnricher(api=api)

    result = enricher.enrich([])

    assert result == []
    assert api.last_mints is None


def test_enrich_applies_best_pair_and_aggregates_markets():
    coins = [_coin("MintA"), _coin("MintB")]
    raw = [
        {
            "chainId": "solana",
            "dexId": "raydium",
            "pairAddress": "weak",
            "baseToken": {"address": "MintA"},
            "quoteToken": {"symbol": "SOL", "address": WSOL_MINT},
            "liquidity": {"usd": 100.0},
            "txns": {"h1": {"buys": 1, "sells": 2}},
            "volume": {"h1": 10.0},
            "fdv": 1000.0,
        },
        {
            "chainId": "solana",
            "dexId": "orca",
            "pairAddress": "strong",
            "baseToken": {"address": "MintA"},
            "quoteToken": {"symbol": "SOL", "address": WSOL_MINT},
            "liquidity": {"usd": 5000.0, "base": 1.0, "quote": 2.0},
            "txns": {
                "m5": {"buys": 3, "sells": 1},
                "h1": {"buys": 10, "sells": 5},
                "h6": {"buys": 20, "sells": 8},
                "h24": {"buys": 40, "sells": 20},
            },
            "priceUsd": "0.5",
            "priceNative": "0.002",
            "volume": {"m5": 100.0, "h1": 12000.0, "h6": 20000.0, "h24": 50000.0},
            "priceChange": {"h1": 2.5},
            "fdv": 100000.0,
            "marketCap": 80000.0,
            "pairCreatedAt": 1_700_000_000_000,
            "info": {"imageUrl": "https://example.com/a.png", "socials": []},
        },
    ]
    api = FakeDexApi(data=raw)
    enricher = DexscreenerEnricher(api=api)

    result = enricher.enrich(coins)

    assert result is coins
    assert api.last_mints == ["MintA", "MintB"]

    coin_a = coins[0]
    assert coin_a.pair.pair_address == "strong"
    assert coin_a.pair.dex_id == "orca"
    assert coin_a.pair.quote_token == "SOL"
    assert coin_a.pair.quote_is_sol is True
    assert coin_a.pair.pair_age_hours is not None
    assert coin_a.pair.pair_created_ago is not None
    assert coin_a.markets.has_sol_pair is True
    assert coin_a.markets.pool_count == 2
    assert coin_a.markets.total_liquidity_usd == 5100.0

    assert coin_a.media.image_url == "https://example.com/a.png"
    assert coin_a.icon == "https://example.com/a.png"

    snap = coin_a.snapshots[-1]
    assert snap.price.usd == 0.5
    assert snap.price.native == "0.002"
    assert snap.txns_h1 == TxnStats(buys=10, sells=5)
    assert snap.txns_m5 == TxnStats(buys=3, sells=1)
    assert snap.liquidity.usd == 5000.0
    assert snap.stats_5m.volume == 100.0
    assert snap.stats_1h.volume == 12000.0
    assert snap.stats_6h.volume == 20000.0
    assert snap.stats_24h.volume == 50000.0
    assert snap.stats_1h.price_change == 2.5
    assert snap.market.fdv == 100000.0
    assert snap.market.mcap == 80000.0
    assert snap.metrics.fdv_to_liquidity == 20.0
    assert snap.metrics.volume_h1_to_liquidity == 2.4
    assert snap.metrics.buy_sell_ratio_h1 == 2.0
    assert snap.metrics.trend_h1 == "up"
    assert "buy_pressure_h1" in snap.metrics.flags
    assert "high_turnover_h1" in snap.metrics.flags

    assert coins[1].pair.pair_address is None
    assert coins[1].snapshots[-1].txns_h1 is None
    assert coins[1].markets.pool_count == 0


def test_context_manager_closes_api():
    api = FakeDexApi()

    with DexscreenerEnricher(api=api):
        pass

    assert api.closed is True
