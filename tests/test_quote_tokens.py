from src.adapters.mappers.quote_tokens import (
    WSOL_MINT,
    is_sol_mint,
    is_stable_mint,
)


def test_is_sol_mint():
    assert is_sol_mint(WSOL_MINT) is True
    assert is_sol_mint("other") is False
    assert is_sol_mint(None) is False


def test_is_stable_mint():
    assert is_stable_mint("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v") is True
    assert is_stable_mint(WSOL_MINT) is False
    assert is_stable_mint(None) is False
