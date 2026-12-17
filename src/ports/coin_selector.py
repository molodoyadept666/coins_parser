from __future__ import annotations

from typing import Protocol

from src.domain.coin import Coin


class CoinSelector(Protocol):
    def select_mints(self, coins: list[Coin]) -> list[str]: ...
