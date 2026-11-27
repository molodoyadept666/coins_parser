from __future__ import annotations

from typing import Protocol
from src.domain.coin import Coin


class CoinSource(Protocol):
    def find_coins(self) -> list[Coin]: ...
