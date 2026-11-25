from src.adapters.sources.jupiter_source import JupiterSource
from pprint import pprint

def main():
    result = JupiterSource().find_coins()
    pprint(result)

if __name__ == '__main__':
    main()