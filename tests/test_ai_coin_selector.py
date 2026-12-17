from pathlib import Path

from src.adapters.selectors.ai_coin_selector import OpenAICoinSelector
from src.domain.coin import Coin, Snapshot


class FakeApi:
    def __init__(self, responses: list[str] | None = None) -> None:
        self.responses = list(responses or [])
        self.calls: list[dict[str, str]] = []
        self.closed = False

    def chat_completion(self, *, system: str, user: str, temperature: float = 0.0, model: str | None = None) -> str:
        self.calls.append({"system": system, "user": user})
        if not self.responses:
            return ""
        return self.responses.pop(0)

    def close(self) -> None:
        self.closed = True


def _coin(mint: str) -> Coin:
    return Coin(mint_address=mint, name=mint, symbol=mint, snapshots=[Snapshot(ts="t1")])


def test_parse_mints_comma_separated_with_parentheses():
    raw = "(MintA,MintB,MintC)"
    assert OpenAICoinSelector.parse_mints(raw) == ["MintA", "MintB", "MintC"]


def test_parse_mints_tolerates_newlines_and_spaces():
    raw = "MintA,\n MintB ,\nMintC"
    assert OpenAICoinSelector.parse_mints(raw) == ["MintA", "MintB", "MintC"]


def test_select_mints_returns_only_known_mints(tmp_path: Path):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("pick good mints", encoding="utf-8")
    api = FakeApi(responses=["(MintA,Hallucinated,MintC)"])

    selected = OpenAICoinSelector(api=api, prompt_path=prompt).select_mints(
        [_coin("MintA"), _coin("MintB"), _coin("MintC")]
    )

    assert selected == ["MintA", "MintC"]
    assert len(api.calls) == 1
    assert "pick good mints" in api.calls[0]["system"]
    assert "MintA" in api.calls[0]["user"]


def test_select_mints_chunks_requests(tmp_path: Path):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("prompt", encoding="utf-8")
    api = FakeApi(responses=["MintA,MintB", "MintC"])
    coins = [_coin("MintA"), _coin("MintB"), _coin("MintC")]

    selected = OpenAICoinSelector(
        api=api,
        prompt_path=prompt,
        chunk_size=2,
    ).select_mints(coins)

    assert selected == ["MintA", "MintB", "MintC"]
    assert len(api.calls) == 2


def test_select_mints_empty_input(tmp_path: Path):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("prompt", encoding="utf-8")
    api = FakeApi(responses=["MintA"])

    assert OpenAICoinSelector(api=api, prompt_path=prompt).select_mints([]) == []
    assert api.calls == []


def test_select_mints_dedupes_across_chunks(tmp_path: Path):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("prompt", encoding="utf-8")
    api = FakeApi(responses=["MintA", "MintA,MintB"])
    coins = [_coin("MintA"), _coin("MintB")]

    selected = OpenAICoinSelector(
        api=api,
        prompt_path=prompt,
        chunk_size=1,
    ).select_mints(coins)

    assert selected == ["MintA", "MintB"]


def test_context_manager_closes_owned_api(tmp_path: Path):
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("prompt", encoding="utf-8")

    # Injected api must not be closed by selector.
    injected = FakeApi()
    with OpenAICoinSelector(api=injected, prompt_path=prompt) as selector:
        selector.select_mints([])
    assert injected.closed is False
