import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


def _list(name: str, default: str) -> list[str]:
    return [s.strip().upper() for s in os.getenv(name, default).split(",") if s.strip()]


@dataclass(frozen=True)
class Config:
    api_key: str
    secret_key: str
    mode: str  # "paper" eller "live"
    symbols: list[str] = field(default_factory=list)
    fast_sma: int = 20
    slow_sma: int = 50
    rsi_period: int = 14
    rsi_max_entry: float = 70
    max_position_pct: float = 0.10
    max_open_positions: int = 5
    stop_loss_pct: float = 0.05
    max_daily_loss_pct: float = 0.03
    data_feed: str = "iex"

    @property
    def is_live(self) -> bool:
        return self.mode == "live"


def load_config() -> Config:
    load_dotenv()
    mode = os.getenv("TRADING_MODE", "paper").strip().lower()
    if mode not in ("paper", "live"):
        raise SystemExit(f"TRADING_MODE måste vara 'paper' eller 'live', inte '{mode}'")
    cfg = Config(
        api_key=os.getenv("ALPACA_API_KEY", ""),
        secret_key=os.getenv("ALPACA_SECRET_KEY", ""),
        mode=mode,
        symbols=_list("SYMBOLS", "AAPL,MSFT,NVDA,AMZN,GOOGL"),
        fast_sma=int(os.getenv("FAST_SMA", 20)),
        slow_sma=int(os.getenv("SLOW_SMA", 50)),
        rsi_period=int(os.getenv("RSI_PERIOD", 14)),
        rsi_max_entry=float(os.getenv("RSI_MAX_ENTRY", 70)),
        max_position_pct=float(os.getenv("MAX_POSITION_PCT", 0.10)),
        max_open_positions=int(os.getenv("MAX_OPEN_POSITIONS", 5)),
        stop_loss_pct=float(os.getenv("STOP_LOSS_PCT", 0.05)),
        max_daily_loss_pct=float(os.getenv("MAX_DAILY_LOSS_PCT", 0.03)),
        data_feed=os.getenv("DATA_FEED", "iex").strip().lower(),
    )
    if cfg.fast_sma >= cfg.slow_sma:
        raise SystemExit("FAST_SMA måste vara mindre än SLOW_SMA")
    if not 0 < cfg.max_position_pct <= 1:
        raise SystemExit("MAX_POSITION_PCT måste vara mellan 0 och 1")
    return cfg
