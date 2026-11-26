from __future__ import annotations

from typing import Any

from src.adapters.api.base_api import BaseApi
from src.domain.exceptions import ApiError


class DexscreenerApi(BaseApi):
    CHAIN_ID = "solana"
    LIMIT = 30
    DEXSCREENER_BASE_URL = "https://api.dexscreener.com/token-pairs/v1"

    def get_tokens_data(self, mint_addresses: list) -> list[dict[str, Any]]:
        formated_mint_addresses = self.get_formatted_token_addresses(mint_addresses)
        url = f"{self.DEXSCREENER_BASE_URL}/{self.CHAIN_ID}/{formated_mint_addresses}"
        data = self.get_api_response(url, params={"limit": self.LIMIT})
        if not isinstance(data, list):
            raise ApiError(200, data)
        return data

    @staticmethod
    def get_formatted_token_addresses(mint_addresses: list) -> str:
        return ','.join(mint_addresses)
