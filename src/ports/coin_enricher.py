from typing import Protocol

from src.domain.coin import Coin


class CoinEnricher(Protocol):
    def enrich(self, coins: list[Coin]) -> list[Coin]: ...
