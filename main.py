from pprint import pprint

from src.adapters.enrichers.dexscreener_enricher import DexscreenerEnricher
from src.adapters.sources.jupiter_source import JupiterSource


def main():
    with JupiterSource() as source:
        coins = source.find_coins()
        pprint(coins[0] if coins else None)

    with DexscreenerEnricher() as enricher:
        result = enricher.enrich(coins)
        pprint(result)


if __name__ == "__main__":
    main()
