from typing import Any

from src.adapters.sources.jupiter_source import JupiterSource
from src.domain.exceptions import ApiError


class FakeApi:
    def __init__(
            self,
            tokens: list[dict[str, Any]] | None = None,
            error: Exception | None = None,
    ):
        self._tokens = tokens or []
        self._error = error
        self.closed = False

    def get_toptrending(self) -> list[dict[str, Any]]:
        if self._error:
            raise self._error
        return self._tokens

    def get_toptraded(self) -> list[dict[str, Any]]:
        if self._error:
            raise self._error
        return self._tokens

    def get_recent(self):
        if self._error:
            raise self._error
        return self._tokens

    def close(self) -> None:
        self.closed = True


def test_find_coins_maps_tokens():
    raw = [
        {"id": "A", "name": "One", "symbol": "A"},
        {"id": "B", "name": "Two", "symbol": "B"},
    ]

    coins = JupiterSource(api=FakeApi(raw)).find_coins_toptrending()

    assert [c.mint_address for c in coins] == ["A", "B"]
    assert coins[0].name == "One"


def test_find_coins_deduplicates_by_mint():
    raw = [
        {"id": "A", "name": "One", "symbol": "A"},
        {"id": "A", "name": "Dup", "symbol": "A"},
        {"id": "B", "name": "Two", "symbol": "B"},
    ]

    coins = JupiterSource(api=FakeApi(raw)).find_coins_toptrending()

    assert [c.mint_address for c in coins] == ["A", "B"]


def test_find_coins_skips_invalid_tokens():
    raw = [
        {"name": "NoId"},
        {"id": "A", "name": "Ok", "symbol": "A"},
        {"id": "", "name": "Empty"},
    ]

    coins = JupiterSource(api=FakeApi(raw)).find_coins_toptrending()

    assert [c.mint_address for c in coins] == ["A"]


def test_find_coins_returns_empty_on_api_error():
    coins = JupiterSource(api=FakeApi(error=ApiError(500, "boom"))).find_coins_toptrending()

    assert coins == []


def test_context_manager_closes_api():
    api = FakeApi()

    with JupiterSource(api=api):
        pass

    assert api.closed is True
