from __future__ import annotations

from dataclasses import asdict
from typing import Any, Self

from src.domain.coin import Coin


class CoinFormatter:
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def to_json(self, coin: Coin) -> dict[str, Any]:
        return asdict(coin)
