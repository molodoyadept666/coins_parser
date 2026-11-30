from typing import Any

from src.adapters.sources.jupiter_source import JupiterSource
from src.domain.exceptions import ApiError


class FakeApi:
    def __init__(
        self,
        trending: list[dict[str, Any]] | None = None,
        traded: list[dict[str, Any]] | None = None,
        recent: list[dict[str, Any]] | None = None,
        error_categories: set[str] | None = None,
    ):
        self._trending = trending or []
        self._traded = traded or []
        self._recent = recent or []
        self._error_categories = error_categories or set()
        self.closed = False
        self.calls: list[str] = []

    def get_toptrending(self) -> list[dict[str, Any]]:
        self.calls.append("toptrending")
        if "toptrending" in self._error_categories:
            raise ApiError(500, "boom")
        return self._trending

    def get_toptraded(self) -> list[dict[str, Any]]:
        self.calls.append("toptraded")
        if "toptraded" in self._error_categories:
            raise ApiError(500, "boom")
        return self._traded

    def get_recent(self) -> list[dict[str, Any]]:
        self.calls.append("recent")
        if "recent" in self._error_categories:
            raise ApiError(500, "boom")
        return self._recent

    def close(self) -> None:
        self.closed = True


def test_find_coins_maps_tokens():
    raw = [
        {"id": "A", "name": "One", "symbol": "A"},
        {"id": "B", "name": "Two", "symbol": "B"},
    ]

    coins = JupiterSource(api=FakeApi(trending=raw)).find_coins_toptrending()

    assert [c.mint_address for c in coins] == ["A", "B"]
    assert coins[0].name == "One"


def test_find_coins_deduplicates_by_mint():
    raw = [
        {"id": "A", "name": "One", "symbol": "A"},
        {"id": "A", "name": "Dup", "symbol": "A"},
        {"id": "B", "name": "Two", "symbol": "B"},
    ]

    coins = JupiterSource(api=FakeApi(trending=raw)).find_coins_toptrending()

    assert [c.mint_address for c in coins] == ["A", "B"]


def test_find_coins_skips_invalid_tokens():
    raw = [
        {"name": "NoId"},
        {"id": "A", "name": "Ok", "symbol": "A"},
        {"id": "", "name": "Empty"},
    ]

    coins = JupiterSource(api=FakeApi(trending=raw)).find_coins_toptrending()

    assert [c.mint_address for c in coins] == ["A"]


def test_find_coins_returns_empty_on_api_error():
    coins = JupiterSource(
        api=FakeApi(error_categories={"toptrending"})
    ).find_coins_toptrending()

    assert coins == []


def test_find_coins_merges_all_categories_and_dedupes():
    api = FakeApi(
        recent=[{"id": "R", "name": "Recent", "symbol": "R"}],
        trending=[
            {"id": "R", "name": "RecentDup", "symbol": "R"},
            {"id": "T", "name": "Trend", "symbol": "T"},
        ],
        traded=[
            {"id": "T", "name": "TrendDup", "symbol": "T"},
            {"id": "D", "name": "Traded", "symbol": "D"},
        ],
    )

    coins = JupiterSource(api=api).find_coins()

    assert [c.mint_address for c in coins] == ["R", "T", "D"]
    assert coins[0].name == "Recent"
    assert api.calls == ["recent", "toptrending", "toptraded"]


def test_find_coins_continues_when_one_category_fails():
    api = FakeApi(
        recent=[{"id": "R", "name": "Recent", "symbol": "R"}],
        traded=[{"id": "D", "name": "Traded", "symbol": "D"}],
        error_categories={"toptrending"},
    )

    coins = JupiterSource(api=api).find_coins()

    assert [c.mint_address for c in coins] == ["R", "D"]


def test_context_manager_closes_api():
    api = FakeApi()

    with JupiterSource(api=api):
        pass

    assert api.closed is True
