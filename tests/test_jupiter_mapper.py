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
        "stats5m": {"priceChange": 1.2, "numBuys": 3},
        "audit": {"mintAuthorityDisabled": True},
        "decimals": 6,
        "circSupply": 100.0,
        "totalSupply": 200.0,
        "firstPool": {"id": "pool1", "createdAt": "2023-12-02T00:00:00Z"},
    }

    coin = JupiterMapper().to_coin(raw)

    assert coin is not None
    assert coin.mint_address == "Mint111"
    assert coin.status == "not_checked"
    assert coin.last_seen_time == "2024-01-01T00:00:00Z"
    assert len(coin.snapshots) == 1

    snap = coin.snapshots[0]
    assert snap.token_id == "Mint111"
    assert snap.name == "Foo"
    assert snap.symbol == "FOO"
    assert snap.price.usd == 1.5
    assert snap.liquidity.usd == 1000.0
    assert snap.market.mcap == 4000.0
    assert snap.market.holder_count == 42
    assert snap.stats_5m.price_change == 1.2
    assert snap.stats_5m.num_buys == 3
    assert snap.jupiter.organic_score == 80.0
    assert snap.jupiter.tags == ["meme"]
    assert snap.jupiter.is_verified is True
    assert snap.jupiter.first_pool is not None
    assert snap.jupiter.first_pool.id == "pool1"
    assert snap.jupiter.audit is not None
    assert snap.jupiter.audit.mint_authority_disabled is True
    assert snap.jupiter.supply is not None
    assert snap.jupiter.supply.decimals == 6
    assert snap.media.image_url == "https://example.com/icon.png"
    assert snap.icon == "https://example.com/icon.png"
    assert snap.created_at == "2023-12-01T00:00:00Z"


def test_to_coin_returns_none_without_id():
    assert JupiterMapper().to_coin({"name": "NoId"}) is None


def test_to_coin_returns_none_for_empty_id():
    assert JupiterMapper().to_coin({"id": ""}) is None


def test_to_coin_returns_none_for_non_string_id():
    assert JupiterMapper().to_coin({"id": 123}) is None


def test_missing_optional_fields_get_safe_defaults():
    coin = JupiterMapper().to_coin({"id": "Mint222"})

    assert coin is not None
    snap = coin.snapshots[0]
    assert snap.name == ""
    assert snap.symbol == ""
    assert snap.price.usd is None
    assert snap.stats_5m.price_change is None
    assert snap.jupiter.tags == []
    assert snap.jupiter.first_pool is None
    assert snap.jupiter.audit is not None
    assert snap.jupiter.audit.mint_authority_disabled is None
