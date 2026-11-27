from __future__ import annotations

from typing import Protocol, Self


class Closeable(Protocol):
    def close(self) -> None: ...


class BaseCoinEnricher[TApi: Closeable]:
    def __init__(self, api: TApi) -> None:
        self.api = api

    def close(self) -> None:
        self.api.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
