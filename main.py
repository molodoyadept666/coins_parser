from src.adapters.sources.jupiter_source import JupiterSource
from pprint import pprint

def main():
    with JupiterSource() as source:
        result = source.find_coins()
        pprint(result)

if __name__ == '__main__':
    main()