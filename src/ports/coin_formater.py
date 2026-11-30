from __future__ import annotations

from typing import Any, Protocol

from src.domain.coin import Coin


class CoinFormatter(Protocol):
    def to_json(self, coin: Coin) -> dict[str, Any]: ...

    def to_tradable_json(self, coin: Coin) -> dict[str, Any]: ...

    def merge_tradable(
        self,
        existing: dict[str, Any],
        incoming: dict[str, Any],
    ) -> dict[str, Any]: ...
