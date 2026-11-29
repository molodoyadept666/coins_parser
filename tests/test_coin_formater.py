from src.adapters.formaters.coin_formater import CoinFormatter
from src.domain.coin import Coin, Snapshot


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
