from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Self

from src.adapters.storage.paths import DATA_DIRECTORY, LOOKUP_FILE_PATH, RESPONSE_FILE_PATH


class CoinStorage:
    def __init__(
        self,
        data_dir: Path | None = None,
        response_path: Path | None = None,
        lookup_path: Path | None = None,
    ) -> None:
        self.data_dir = data_dir or DATA_DIRECTORY
        self.response_path = response_path or (self.data_dir / RESPONSE_FILE_PATH.name)
        self.lookup_path = lookup_path or (self.data_dir / LOOKUP_FILE_PATH.name)
        self._ensure_data_dir()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def save(self, coin: dict[str, Any]) -> None:
        self.upsert(coin)

    def save_many(self, coins: list[dict[str, Any]]) -> Path:
        for coin in coins:
            self.upsert(coin)
        return self.response_path.resolve()

    def upsert(self, coin: dict[str, Any]) -> dict[str, Any]:
        """Insert or replace coin record by mint_address.

        Snapshot delta-merging is done by CoinFormatter.merge_tradable before upsert.
        """
        mint = coin.get("mint_address")
        if not isinstance(mint, str) or not mint:
            raise ValueError("coin payload must contain mint_address")

        items = self.load_responses()
        for index, existing in enumerate(items):
            if existing.get("mint_address") == mint:
                items[index] = coin
                self._write_json(self.response_path, items)
                return coin

        items.append(coin)
        self._write_json(self.response_path, items)
        return coin

    def replace_all(self, coins: list[dict[str, Any]]) -> Path:
        """Atomically overwrite the whole response file with this list."""
        self._write_json(self.response_path, list(coins))
        return self.response_path.resolve()

    def get_by_mint(self, mint: str) -> dict[str, Any] | None:
        for item in self.load_responses():
            if item.get("mint_address") == mint:
                return item
        return None

    def load_responses(self) -> list[dict[str, Any]]:
        if not self.response_path.exists():
            return []
        try:
            raw = json.loads(self.response_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        if not isinstance(raw, list):
            return []
        return raw

    def load_seen(self) -> dict[str, dict[str, Any]]:
        if not self.lookup_path.exists():
            return {}
        try:
            raw = json.loads(self.lookup_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
        if not isinstance(raw, dict):
            return {}
        return raw

    def mark_seen(self, mint: str) -> None:
        seen = self.load_seen()
        now = datetime.now(timezone.utc).isoformat()
        entry = seen.get(mint) or {}
        if "first_seen_at" not in entry:
            entry["first_seen_at"] = now
        entry["last_seen_at"] = now
        seen[mint] = entry
        self._write_json(self.lookup_path, seen)

    def is_seen(self, mint: str, ttl_hours: float | None = 12) -> bool:
        entry = self.load_seen().get(mint)
        if not entry:
            return False
        if ttl_hours is None:
            return True

        last_seen_at = entry.get("last_seen_at")
        if not isinstance(last_seen_at, str):
            return False
        try:
            last_seen = datetime.fromisoformat(last_seen_at.replace("Z", "+00:00"))
        except ValueError:
            return False

        return datetime.now(timezone.utc) - last_seen < timedelta(hours=ttl_hours)

    def drop_seen(self, mint: str) -> None:
        seen = self.load_seen()
        if mint in seen:
            del seen[mint]
            self._write_json(self.lookup_path, seen)

    def _write_json(self, path: Path, payload: Any) -> None:
        self._ensure_data_dir()
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp_path.replace(path)

    def _ensure_data_dir(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
