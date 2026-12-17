import pytest

from main import run_forever


def test_run_forever_runs_then_sleeps_until_interrupted():
    runs: list[int] = []
    sleeps: list[float] = []

    def run_fn() -> None:
        runs.append(len(runs) + 1)

    def sleep_fn(seconds: float) -> None:
        sleeps.append(seconds)
        if len(sleeps) >= 2:
            raise KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        run_forever(interval_sec=300, run_fn=run_fn, sleep_fn=sleep_fn)

    assert runs == [1, 2]
    assert sleeps == [300, 300]


def test_run_forever_continues_after_run_failure():
    runs: list[str] = []
    sleeps: list[float] = []

    def run_fn() -> None:
        runs.append("call")
        if len(runs) == 1:
            raise RuntimeError("boom")

    def sleep_fn(seconds: float) -> None:
        sleeps.append(seconds)
        if len(sleeps) >= 2:
            raise KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        run_forever(interval_sec=5, run_fn=run_fn, sleep_fn=sleep_fn)

    assert runs == ["call", "call"]
    assert sleeps == [5, 5]
