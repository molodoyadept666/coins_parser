from typing import Any, Protocol

from src.domain.coin import Coin


class Mapper(Protocol):
    def mapping(self, raw: dict[str, Any]) -> Coin | None: ...
