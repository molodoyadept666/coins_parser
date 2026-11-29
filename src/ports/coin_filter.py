from typing import Protocol

from src.domain.coin import Coin

class CoinFilter(Protocol):
    def filter(self, coin_list: list[Coin]) -> list[Coin]: ...