from typing import Any
from unittest.mock import Mock, patch

import pytest

from src.adapters.api.dexscreener_api import DexscreenerApi
from src.domain.exceptions import ApiError


def _response(status_code: int, json_data: Any = None, text: str = "") -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = json_data
    response.text = text
    return response


@pytest.fixture
def api():
    client = DexscreenerApi()
    client.MIN_INTERVAL_SEC = 0
    client._client = Mock()
    yield client
    client.close()


def test_get_formatted_token_addresses_joins_with_comma():
    assert DexscreenerApi.get_formatted_token_addresses(["A", "B", "C"]) == "A,B,C"


def test_get_formatted_token_addresses_single():
    assert DexscreenerApi.get_formatted_token_addresses(["A"]) == "A"


def test_get_formatted_token_addresses_empty():
    assert DexscreenerApi.get_formatted_token_addresses([]) == ""


def test_get_tokens_data_returns_list(api: DexscreenerApi):
    pairs = [{"pairAddress": "p1"}, {"pairAddress": "p2"}]
    api._client.get.return_value = _response(200, pairs)

    result = api.get_tokens_data(["MintA", "MintB"])

    assert result == pairs
    api._client.get.assert_called_once_with(
        "https://api.dexscreener.com/token-pairs/v1/solana/MintA,MintB",
        headers=None,
        params={"limit": 30},
    )


def test_get_tokens_data_raises_when_response_not_list(api: DexscreenerApi):
    api._client.get.return_value = _response(200, {"error": "unexpected"})

    with pytest.raises(ApiError) as exc_info:
        api.get_tokens_data(["MintA"])

    assert exc_info.value.status_code == 200
    assert exc_info.value.body == {"error": "unexpected"}


def test_get_tokens_data_raises_on_http_error(api: DexscreenerApi):
    api._client.get.return_value = _response(500, {"message": "boom"})

    with pytest.raises(ApiError) as exc_info:
        api.get_tokens_data(["MintA"])

    assert exc_info.value.status_code == 500


@patch("src.adapters.api.base_api.time.sleep", return_value=None)
def test_get_tokens_data_retries_on_429_then_succeeds(mock_sleep: Mock, api: DexscreenerApi):
    pairs = [{"pairAddress": "p1"}]
    api._client.get.side_effect = [
        _response(429, {"message": "rate limited"}),
        _response(200, pairs),
    ]

    assert api.get_tokens_data(["MintA"]) == pairs
    assert api._client.get.call_count == 2
    mock_sleep.assert_called()


@patch("src.adapters.api.base_api.time.sleep", return_value=None)
def test_get_tokens_data_raises_after_429_retries_exhausted(mock_sleep: Mock, api: DexscreenerApi):
    api.MAX_RETRIES = 3
    api._client.get.return_value = _response(429, {"message": "rate limited"})

    with pytest.raises(ApiError) as exc_info:
        api.get_tokens_data(["MintA"])

    assert exc_info.value.status_code == 429
    assert api._client.get.call_count == 3


def test_context_manager_closes_client():
    api = DexscreenerApi()
    mock_client = Mock()
    api._client = mock_client

    with api:
        pass

    mock_client.close.assert_called_once()
