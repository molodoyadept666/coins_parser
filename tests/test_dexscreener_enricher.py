from typing import Any

from src.adapters.enrichers.dexscreener_enricher import DexscreenerEnricher
from src.domain.coin import Coin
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


def test_enrich_returns_original_coins_on_api_error():
    coins = [Coin(mint_address="A"), Coin(mint_address="B")]
    enricher = DexscreenerEnricher(api=FakeDexApi(error=ApiError(500, "boom")))

    result = enricher.enrich(coins)

    assert result is coins


def test_enrich_requests_token_data_by_mint_addresses():
    coins = [Coin(mint_address="A"), Coin(mint_address="B")]
    raw = [{"pairAddress": "p1"}]
    api = FakeDexApi(data=raw)
    enricher = DexscreenerEnricher(api=api)

    result = enricher.enrich(coins)

    assert api.last_mints == ["A", "B"]
    # current WIP behavior: returns raw API payload until mapper is wired
    assert result == raw


def test_enrich_with_empty_coins_still_calls_api():
    api = FakeDexApi(data=[])
    enricher = DexscreenerEnricher(api=api)

    result = enricher.enrich([])

    assert api.last_mints == []
    assert result == []


def test_context_manager_closes_api():
    api = FakeDexApi()

    with DexscreenerEnricher(api=api):
        pass

    assert api.closed is True
