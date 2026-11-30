from src.adapters.mappers.jupiter_mapper import JupiterMapper


def test_to_coin_maps_basic_fields():
    raw = {
        "id": "Mint111",
        "name": "Foo",
        "symbol": "FOO",
        "usdPrice": 1.5,
        "liquidity": 1000.0,
        "fdv": 5000.0,
        "mcap": 4000.0,
        "holderCount": 42,
        "updatedAt": "2024-01-01T00:00:00Z",
        "createdAt": "2023-12-01T00:00:00Z",
        "icon": "https://example.com/icon.png",
        "organicScore": 80.0,
        "organicScoreLabel": "high",
        "isVerified": True,
        "tags": ["meme"],
        "stats5m": {
            "priceChange": 1.2,
            "numBuys": 3,
            "numSells": 1,
            "buyVolume": 10.0,
            "sellVolume": 4.0,
        },
        "stats1h": {
            "priceChange": 5.0,
            "numBuys": 8,
            "numSells": 2,
            "buyVolume": 100.0,
            "sellVolume": 20.0,
        },
        "audit": {
            "mintAuthorityDisabled": True,
            "freezeAuthorityDisabled": True,
            "isSus": True,
            "devBalancePercentage": 5.0,
            "topHoldersPercentage": 40.0,
            "devMints": 2,
            "devMigrations": 1,
        },
        "decimals": 6,
        "circSupply": 100.0,
        "totalSupply": 200.0,
        "firstPool": {"id": "pool1", "createdAt": "2023-12-02T00:00:00Z"},
        "launchpad": "pump",
        "dev": "DevWallet",
        "tokenProgram": "Tokenkeg...",
    }

    coin = JupiterMapper().mapping(raw)

    assert coin is not None
    assert coin.mint_address == "Mint111"
    assert coin.name == "Foo"
    assert coin.symbol == "FOO"
    assert coin.status == "not_checked"
    assert coin.last_seen_time == "2024-01-01T00:00:00Z"
    assert coin.created_at == "2023-12-01T00:00:00Z"
    assert coin.icon == "https://example.com/icon.png"
    assert coin.media.image_url == "https://example.com/icon.png"

    assert coin.jupiter.launchpad == "pump"
    assert coin.jupiter.dev == "DevWallet"
    assert coin.jupiter.token_program == "Tokenkeg..."
    assert coin.jupiter.decimals == 6
    assert coin.jupiter.first_pool is not None
    assert coin.jupiter.first_pool.id == "pool1"
    assert coin.jupiter.audit is not None
    assert coin.jupiter.audit.mint_authority_disabled is True
    assert coin.jupiter.audit.freeze_authority_disabled is True

    assert len(coin.snapshots) == 1
    snap = coin.snapshots[0]
    assert snap.ts == "2024-01-01T00:00:00Z"
    assert snap.price.usd == 1.5
    assert snap.liquidity.usd == 1000.0
    assert snap.market.mcap == 4000.0
    assert snap.market.holder_count == 42
    assert snap.stats_5m.price_change == 1.2
    assert snap.stats_5m.num_buys == 3
    assert snap.stats_5m.volume == 14.0
    assert snap.stats_1h.volume == 120.0
    assert snap.metrics.fdv_to_liquidity == 5.0
    assert snap.metrics.volume_h1_to_liquidity == 0.12
    assert snap.metrics.buy_sell_ratio_h1 == 4.0
    assert snap.metrics.trend_h1 == "up"
    assert "buy_pressure_h1" in snap.metrics.flags
    assert snap.jupiter.organic_score == 80.0
    assert snap.jupiter.tags == ["meme"]
    assert snap.jupiter.is_verified is True
    assert snap.jupiter.audit is not None
    assert snap.jupiter.audit.is_sus is True
    assert snap.jupiter.audit.dev_balance_percentage == 5.0
    assert snap.jupiter.audit.top_holders_percentage == 40.0
    assert snap.jupiter.audit.dev_mints == 2
    assert snap.jupiter.audit.dev_migrations == 1
    assert snap.jupiter.supply is not None
    assert snap.jupiter.supply.circ_supply == 100.0
    assert snap.jupiter.supply.total_supply == 200.0


def test_to_coin_returns_none_without_id():
    assert JupiterMapper().mapping({"name": "NoId"}) is None


def test_to_coin_returns_none_for_empty_id():
    assert JupiterMapper().mapping({"id": ""}) is None


def test_to_coin_returns_none_for_non_string_id():
    assert JupiterMapper().mapping({"id": 123}) is None


def test_missing_optional_fields_get_safe_defaults():
    coin = JupiterMapper().mapping({"id": "Mint222"})

    assert coin is not None
    assert coin.name == ""
    assert coin.symbol == ""
    assert coin.jupiter.first_pool.id is None
    assert coin.jupiter.first_pool.created_at is None
    assert coin.jupiter.audit is not None
    assert coin.jupiter.audit.mint_authority_disabled is None

    snap = coin.snapshots[0]
    assert snap.price.usd is None
    assert snap.stats_5m.price_change is None
    assert snap.jupiter.tags == []
    assert snap.jupiter.audit is not None
    assert snap.jupiter.audit.dev_balance_percentage is None
