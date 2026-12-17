from typing import Any
from unittest.mock import Mock

import pytest

from src.adapters.api.open_ai_api import OpenAIApi
from src.domain.exceptions import ApiError


def _response(status_code: int, json_data: Any = None, text: str = "") -> Mock:
    response = Mock()
    response.status_code = status_code
    response.json.return_value = json_data
    response.text = text
    return response


@pytest.fixture
def api():
    client = OpenAIApi(api_key="test-key", model="gpt-test")
    client.MIN_INTERVAL_SEC = 0
    client._client = Mock()
    yield client
    client.close()


def test_create_headers_requires_api_key():
    client = OpenAIApi(api_key="", model="gpt-test")
    with pytest.raises(ApiError) as exc_info:
        client.create_headers()
    assert exc_info.value.status_code == 401
    client.close()


def test_chat_completion_returns_assistant_content(api: OpenAIApi):
    api._client.post.return_value = _response(
        200,
        {
            "choices": [
                {"message": {"role": "assistant", "content": "MintA\nMintB\n"}},
            ]
        },
    )

    content = api.chat_completion(system="pick mints", user='[{"mint_address":"MintA"}]')

    assert content == "MintA\nMintB\n"
    api._client.post.assert_called_once()
    args, kwargs = api._client.post.call_args
    assert args[0] == "https://api.x.ai/v1/chat/completions"
    assert kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert kwargs["json"]["model"] == "gpt-test"
    assert kwargs["json"]["temperature"] == 0.0
    assert kwargs["json"]["messages"][0] == {"role": "system", "content": "pick mints"}
    assert kwargs["json"]["messages"][1]["role"] == "user"


def test_chat_completion_raises_on_malformed_body(api: OpenAIApi):
    api._client.post.return_value = _response(200, {"choices": []})

    with pytest.raises(ApiError) as exc_info:
        api.chat_completion(system="s", user="u")

    assert exc_info.value.status_code == 200


def test_chat_completion_raises_on_http_error(api: OpenAIApi):
    api._client.post.return_value = _response(500, {"error": {"message": "boom"}})

    with pytest.raises(ApiError) as exc_info:
        api.chat_completion(system="s", user="u")

    assert exc_info.value.status_code == 500
