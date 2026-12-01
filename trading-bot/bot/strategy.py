"""Strategi: trendföljning med glidande medelvärden (SMA) + RSI-filter.

- KÖP när det snabba medelvärdet ligger över det långsamma (upptrend)
  och RSI inte är överköpt, och vi inte redan äger aktien.
- SÄLJ när det snabba medelvärdet går under det långsamma (trenden vänder).
Stop-loss hanteras separat av mäklaren (se broker.py).
"""
from enum import Enum

import pandas as pd


class Signal(str, Enum):
    BUY = "KÖP"
    SELL = "SÄLJ"
    HOLD = "VÄNTA"


def sma(closes: pd.Series, period: int) -> pd.Series:
    return closes.rolling(period).mean()


def rsi(closes: pd.Series, period: int = 14) -> pd.Series:
    """RSI med Wilders utjämning. 0-100."""
    delta = closes.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = gain / loss
    out = 100 - 100 / (1 + rs)
    out[(loss == 0) & (gain > 0)] = 100.0
    out[(gain == 0) & (loss > 0)] = 0.0
    return out


def decide(
    closes: pd.Series,
    has_position: bool,
    fast: int = 20,
    slow: int = 50,
    rsi_period: int = 14,
    rsi_max: float = 70,
) -> Signal:
    if len(closes) < max(slow, rsi_period + 1):
        return Signal.HOLD

    fast_now = sma(closes, fast).iloc[-1]
    slow_now = sma(closes, slow).iloc[-1]
    rsi_now = rsi(closes, rsi_period).iloc[-1]

    if has_position and fast_now < slow_now:
        return Signal.SELL
    if not has_position and fast_now > slow_now and rsi_now < rsi_max:
        return Signal.BUY
    return Signal.HOLD
