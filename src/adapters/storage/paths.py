from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIRECTORY = PROJECT_ROOT / "data"
RESPONSE_FILE_PATH = DATA_DIRECTORY / "response.json"
LOOKUP_FILE_PATH = DATA_DIRECTORY / "lookup.json"
TRADABLE_FILE_PATH = DATA_DIRECTORY / "tradable.json"
