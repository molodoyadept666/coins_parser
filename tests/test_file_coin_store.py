import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.adapters.formaters.coin_formater import CoinFormatter
from src.adapters.storage.file_coin_store import CoinStorage


def _coin_payload(mint: str, ts: str, symbol: str = "AAA", last_seen: str = "t1") -> dict:
    return {
        "mint_address": mint,
        "name": "Alpha",
        "symbol": symbol,
        "last_seen_time": last_seen,
        "created_at": "2024-01-01T00:00:00Z",
        "pair": {},
        "markets": {},
        "jupiter": {},
        "snapshots": [{"ts": ts, "price": {"usd": 1.0}}],
    }


def test_save_upserts_by_mint(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)

    storage.save(_coin_payload("MintA", "t1"))
    storage.save(_coin_payload("MintB", "t1"))

    payload = json.loads(storage.response_path.read_text(encoding="utf-8"))
    assert [item["mint_address"] for item in payload] == ["MintA", "MintB"]


def test_upsert_replaces_existing_mint(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    storage.upsert(_coin_payload("MintA", "t1", last_seen="t1"))

    replaced = storage.upsert(
        _coin_payload("MintA", "t2", symbol="AAA2", last_seen="t2")
    )

    assert replaced["symbol"] == "AAA2"
    assert replaced["last_seen_time"] == "t2"
    assert [snap["ts"] for snap in replaced["snapshots"]] == ["t2"]
    assert len(storage.load_responses()) == 1


def test_formatter_merge_then_upsert_keeps_delta_history(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    formatter = CoinFormatter()

    first = _coin_payload("MintA", "t1")
    storage.upsert(first)

    second = _coin_payload("MintA", "t2", symbol="AAA2", last_seen="t2")
    second["snapshots"] = [{"ts": "t2", "price": {"usd": 1.0}}]
    merged = formatter.merge_tradable(storage.get_by_mint("MintA"), second)
    storage.upsert(merged)

    stored = storage.get_by_mint("MintA")
    assert stored is not None
    assert stored["symbol"] == "AAA2"
    assert [snap["ts"] for snap in stored["snapshots"]] == ["t1", "t2"]
    # unchanged price is omitted in the delta snapshot
    assert stored["snapshots"][1] == {"ts": "t2"}


def test_save_many_replaces_by_mint(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    path = storage.save_many(
        [
            _coin_payload("MintA", "t1"),
            _coin_payload("MintA", "t2"),
            _coin_payload("MintB", "t1"),
        ]
    )

    assert path == storage.response_path.resolve()
    items = storage.load_responses()
    assert len(items) == 2
    assert [snap["ts"] for snap in storage.get_by_mint("MintA")["snapshots"]] == ["t2"]


def test_replace_all_overwrites_entire_file(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    storage.replace_all(
        [
            _coin_payload("MintA", "t1"),
            _coin_payload("MintB", "t1"),
        ]
    )

    path = storage.replace_all([_coin_payload("MintC", "t2")])

    assert path == storage.response_path.resolve()
    items = storage.load_responses()
    assert [item["mint_address"] for item in items] == ["MintC"]


def test_replace_all_can_clear_file(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    storage.replace_all([_coin_payload("MintA", "t1")])

    storage.replace_all([])

    assert storage.load_responses() == []


def test_mark_seen_and_is_seen(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)

    assert storage.is_seen("MintA") is False

    storage.mark_seen("MintA")

    assert storage.is_seen("MintA") is True
    seen = storage.load_seen()
    assert "MintA" in seen
    assert "first_seen_at" in seen["MintA"]
    assert "last_seen_at" in seen["MintA"]


def test_is_seen_respects_ttl(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    old = (datetime.now(timezone.utc) - timedelta(hours=20)).isoformat()
    storage.lookup_path.write_text(
        json.dumps({"MintOld": {"first_seen_at": old, "last_seen_at": old}}),
        encoding="utf-8",
    )

    assert storage.is_seen("MintOld", ttl_hours=12) is False
    assert storage.is_seen("MintOld", ttl_hours=24) is True
    assert storage.is_seen("MintOld", ttl_hours=None) is True


def test_mark_seen_keeps_first_seen_at(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    storage.mark_seen("MintA")
    first = storage.load_seen()["MintA"]["first_seen_at"]

    storage.mark_seen("MintA")
    second = storage.load_seen()["MintA"]

    assert second["first_seen_at"] == first
    assert second["last_seen_at"] >= first


def test_load_seen_handles_missing_and_corrupt_file(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    assert storage.load_seen() == {}

    storage.lookup_path.write_text("{not-json", encoding="utf-8")
    assert storage.load_seen() == {}


def test_drop_seen(tmp_path: Path):
    storage = CoinStorage(data_dir=tmp_path)
    storage.mark_seen("MintA")
    storage.drop_seen("MintA")

    assert storage.is_seen("MintA") is False
