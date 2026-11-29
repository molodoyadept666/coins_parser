from __future__ import annotations

from typing import Self

class BaseCoinFilter:
    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return
