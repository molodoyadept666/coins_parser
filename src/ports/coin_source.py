from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.coin import Coin


class CoinSource(ABC):
    @abstractmethod
    def find_coins(self) -> list[Coin]:
        """Находит и возвращает список монет."""
        ...