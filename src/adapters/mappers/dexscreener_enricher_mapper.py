from typing import Any

from src.domain.coin import Coin


class DexscreenerEnricherMapper:
    def mapping(self, raw: dict[str, Any]) -> Coin:
        raise NotImplementedError
