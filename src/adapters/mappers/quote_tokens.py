"""Known Solana quote mints for pair classification."""

WSOL_MINT = "So11111111111111111111111111111111111111112"

STABLE_MINTS = frozenset(
    {
        "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",  # USDC
        "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",  # USDT
        "USDH1SM1ojwWUga67PGrgFWUHibbjqMvuMaDkRJTgkX",  # USDH
        "A1KLoBrKBde8Ty9qtNQUtq3C2ortoC3u7twggz7sEto6",  # USDY
    }
)


def is_sol_mint(mint: str | None) -> bool:
    return mint == WSOL_MINT


def is_stable_mint(mint: str | None) -> bool:
    return bool(mint) and mint in STABLE_MINTS
