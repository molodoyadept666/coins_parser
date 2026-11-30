from src.adapters.enrichers.dexscreener_enricher import DexscreenerEnricher
from src.adapters.filters.pre_coin_filter import PreCoinFilter
from src.adapters.formaters.coin_formater import CoinFormatter
from src.adapters.sources.jupiter_source import JupiterSource
from src.adapters.storage.file_coin_store import CoinStorage


def main():
    with JupiterSource() as source:
        discovered = source.find_coins()  # recent + toptrending + toptraded
        print(f"discovered: {len(discovered)}")

    with CoinStorage() as storage:
        new_coins = [coin for coin in discovered if not storage.is_seen(coin.mint_address)]
        tracked_coins = [coin for coin in discovered if storage.is_seen(coin.mint_address)]
        print(f"new: {len(new_coins)}, tracked: {len(tracked_coins)}")

    with PreCoinFilter() as prefilter:
        new_coins = prefilter.filter(new_coins)
        print(f"prefiltered new: {len(new_coins)}")

    coins = new_coins + tracked_coins
    if not coins:
        print("nothing to enrich")
        return

    with DexscreenerEnricher() as enricher:
        coins = enricher.enrich(coins)

    with CoinFormatter() as formatter, CoinStorage() as storage:
        for coin in coins:
            payload = formatter.to_tradable_json(coin)
            existing = storage.get_by_mint(coin.mint_address)
            if existing is not None:
                payload = formatter.merge_tradable(existing, payload)
            storage.upsert(payload)
            storage.mark_seen(coin.mint_address)
            stored = storage.get_by_mint(coin.mint_address)
            snap_count = len(stored["snapshots"]) if stored else 0
            print(f"{coin.symbol} snapshots={snap_count}")

        print(f"upserted {len(coins)} coins -> {storage.response_path.resolve()}")


if __name__ == "__main__":
    main()
