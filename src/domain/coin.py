from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StatsPeriod:
    price_change: Optional[float] = None
    buy_volume: Optional[float] = None
    sell_volume: Optional[float] = None
    buy_organic_volume: Optional[float] = None
    sell_organic_volume: Optional[float] = None
    num_buys: Optional[int] = None
    num_sells: Optional[int] = None
    num_traders: Optional[int] = None
    num_net_buyers: Optional[int] = None
    num_organic_buyers: Optional[int] = None
    volume_change: Optional[float] = None
    liquidity_change: Optional[float] = None
    holder_change: Optional[float] = None
    volume: Optional[float] = None


@dataclass
class TxnStats:
    buys: int = 0
    sells: int = 0


@dataclass
class AuditStatic:
    mint_authority_disabled: Optional[bool] = None
    freeze_authority_disabled: Optional[bool] = None


@dataclass
class AuditDynamic:
    is_sus: Optional[bool] = None
    dev_balance_percentage: Optional[float] = None
    top_holders_percentage: Optional[float] = None
    dev_mints: Optional[int] = None
    dev_migrations: Optional[int] = None


@dataclass
class SupplyData:
    circ_supply: Optional[float] = None
    total_supply: Optional[float] = None


@dataclass
class PoolInfo:
    id: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class MediaInfo:
    image_url: Optional[str] = None
    header: Optional[str] = None
    open_graph: Optional[str] = None
    websites: list[dict] = field(default_factory=list)
    socials: list[dict] = field(default_factory=list)


@dataclass
class PriceData:
    usd: Optional[float] = None
    native: Optional[str] = None


@dataclass
class LiquidityData:
    usd: Optional[float] = None
    base: Optional[float] = None
    quote: Optional[float] = None


@dataclass
class MarketData:
    fdv: Optional[float] = None
    mcap: Optional[float] = None
    holder_count: Optional[int] = None


@dataclass
class PairData:
    chain_id: Optional[str] = None
    dex_id: Optional[str] = None
    url: Optional[str] = None
    pair_address: Optional[str] = None
    quote_token: Optional[str] = None
    quote_token_address: Optional[str] = None
    quote_is_sol: Optional[bool] = None
    quote_is_stable: Optional[bool] = None
    pair_created_ago: Optional[str] = None
    pair_age_hours: Optional[float] = None


@dataclass
class PoolSummary:
    pair_address: Optional[str] = None
    dex_id: Optional[str] = None
    quote_symbol: Optional[str] = None
    quote_address: Optional[str] = None
    liquidity_usd: Optional[float] = None
    is_sol_quote: bool = False
    is_stable_quote: bool = False


@dataclass
class MarketsInfo:
    total_liquidity_usd: Optional[float] = None
    has_sol_pair: bool = False
    pool_count: int = 0
    pools: list[PoolSummary] = field(default_factory=list)


@dataclass
class DerivedMetrics:
    fdv_to_liquidity: Optional[float] = None
    volume_h1_to_liquidity: Optional[float] = None
    buy_sell_ratio_m5: Optional[float] = None
    buy_sell_ratio_h1: Optional[float] = None
    buy_sell_ratio_h24: Optional[float] = None
    trend_h1: Optional[str] = None
    flags: list[str] = field(default_factory=list)


@dataclass
class JupiterMeta:
    launchpad: Optional[str] = None
    dev: Optional[str] = None
    first_pool: PoolInfo = field(default_factory=PoolInfo)
    graduated_at: Optional[str] = None
    graduated_pool: Optional[str] = None
    token_program: Optional[str] = None
    decimals: Optional[int] = None
    audit: AuditStatic = field(default_factory=AuditStatic)


@dataclass
class JupiterSpecific:
    organic_score: Optional[float] = None
    organic_score_label: Optional[str] = None
    is_verified: Optional[bool] = None
    tags: list[str] = field(default_factory=list)
    audit: AuditDynamic = field(default_factory=AuditDynamic)
    supply: Optional[SupplyData] = None


@dataclass
class Snapshot:
    ts: str

    price: PriceData = field(default_factory=PriceData)
    liquidity: LiquidityData = field(default_factory=LiquidityData)
    market: MarketData = field(default_factory=MarketData)

    stats_5m: StatsPeriod = field(default_factory=StatsPeriod)
    stats_1h: StatsPeriod = field(default_factory=StatsPeriod)
    stats_6h: StatsPeriod = field(default_factory=StatsPeriod)
    stats_24h: StatsPeriod = field(default_factory=StatsPeriod)

    txns_m5: Optional[TxnStats] = None
    txns_h1: Optional[TxnStats] = None
    txns_h6: Optional[TxnStats] = None
    txns_h24: Optional[TxnStats] = None

    metrics: DerivedMetrics = field(default_factory=DerivedMetrics)
    jupiter: JupiterSpecific = field(default_factory=JupiterSpecific)


@dataclass
class Coin:
    mint_address: str
    name: str = ""
    symbol: str = ""
    status: str = "not_checked"
    last_seen_time: str = ""
    created_at: Optional[str] = None
    icon: Optional[str] = None
    pair: PairData = field(default_factory=PairData)
    markets: MarketsInfo = field(default_factory=MarketsInfo)
    media: MediaInfo = field(default_factory=MediaInfo)
    jupiter: JupiterMeta = field(default_factory=JupiterMeta)
    snapshots: list[Snapshot] = field(default_factory=list)
