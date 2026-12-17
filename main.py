from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import Any

import httpx
from dotenv import load_dotenv

from src.adapters.enrichers.dexscreener_enricher import DexscreenerEnricher
from src.adapters.filters.pre_coin_filter import PreCoinFilter
from src.adapters.formaters.coin_formater import CoinFormatter
from src.adapters.selectors.ai_coin_selector import OpenAICoinSelector
from src.adapters.sources.jupiter_source import JupiterSource
from src.adapters.storage.file_coin_store import CoinStorage
from src.adapters.storage.paths import TRADABLE_FILE_PATH

load_dotenv()

DEFAULT_INTERVAL_SEC = 300.0


def notify_tradable_updated() -> None:
    webhook_url = os.getenv("WEBHOOK_URL")
    if not webhook_url:
        print("WEBHOOK_URL is not set -> skip webhook")
        return

    headers = {"Content-Type": "application/json"}
    auth_key = os.getenv("AUTH_KEY")
    if auth_key:
        headers["Authorization"] = f"Bearer {auth_key}"

    with httpx.Client(timeout=15.0) as client:
        response = client.post(
            webhook_url,
            headers=headers,
            json={"event": "tradable_updated"},
        )
        response.raise_for_status()


def run_once() -> None:
    with JupiterSource() as source:
        discovered = source.find_coins()
        print(f"discovered: {len(discovered)}")

    if not discovered:
        print("nothing to enrich -> write empty tradable")
        with CoinStorage(response_path=TRADABLE_FILE_PATH) as storage:
            path = storage.replace_all([])
            print(f"rewrote 0 coins -> {path}")
        try:
            notify_tradable_updated()
        except Exception as exc:
            print(f"webhook failed: {exc}")
        return

    with DexscreenerEnricher() as enricher:
        coins = enricher.enrich(discovered)
        print(f"enriched: {len(coins)}")

    with PreCoinFilter() as prefilter:
        coins = prefilter.filter(coins)
        print(f"prefiltered: {len(coins)}")

    selected_mints: set[str] = set()
    if coins:
        with OpenAICoinSelector() as selector:
            selected_mints = set(selector.select_mints(coins))
        print(f"ai selected: {selected_mints}")
    else:
        print("nothing left after prefilter")

    selected_coins = [coin for coin in coins if coin.mint_address in selected_mints]

    with CoinFormatter() as formatter, CoinStorage(response_path=TRADABLE_FILE_PATH) as storage:
        payloads = [formatter.to_tradable_json(coin) for coin in selected_coins]
        path = storage.replace_all(payloads)
        for coin in selected_coins:
            storage.mark_seen(coin.mint_address)
            print(f"{coin.symbol} snapshots={len(coin.snapshots)}")
        print(f"rewrote {len(payloads)} coins -> {path}")

    try:
        notify_tradable_updated()
    except Exception as exc:
        print(f"webhook failed: {exc}")


def run_forever(
    interval_sec: float = DEFAULT_INTERVAL_SEC,
    *,
    run_fn: Callable[[], Any] | None = None,
    sleep_fn: Callable[[float], Any] | None = None,
) -> None:
    """Run pipeline, then sleep; repeat until interrupted."""
    run = run_fn or run_once
    sleep = sleep_fn or time.sleep

    while True:
        started = time.monotonic()
        try:
            run()
        except Exception as exc:
            print(f"run failed: {exc}")
        elapsed = time.monotonic() - started
        print(f"tick done in {elapsed:.1f}s; sleeping {interval_sec:.0f}s")
        sleep(interval_sec)


def main() -> None:
    run_forever()


if __name__ == "__main__":
    main()
