"""Backtest av strategin på historiska dagsdata.

Regler för att undvika fusk ("look-ahead"):
- Signalen räknas på dagens STÄNGNING, ordern fylls på NÄSTA dags öppning.
- Stop-loss fylls på stop-priset, eller på öppningen om aktien gappar under.
"""
from dataclasses import dataclass, field

import pandas as pd

from .strategy import Signal, decide


@dataclass
class Result:
    final_equity: float
    total_return: float
    buy_and_hold_return: float
    max_drawdown: float
    trades: int
    wins: int
    stops_hit: int
    trade_log: list = field(default_factory=list)

    @property
    def win_rate(self) -> float:
        return self.wins / self.trades if self.trades else 0.0


def run_backtest(
    df: pd.DataFrame,
    cash: float = 10_000,
    fast: int = 20,
    slow: int = 50,
    rsi_period: int = 14,
    rsi_max: float = 70,
    stop_loss_pct: float = 0.05,
    slippage_pct: float = 0.0005,
) -> Result:
    df = df.reset_index(drop=True)
    start_cash = cash
    qty = 0
    entry = stop = 0.0
    pending: Signal | None = None
    trades = wins = stops = 0
    log, curve = [], []

    def sell(i, price, reason):
        nonlocal cash, qty, trades, wins
        cash += qty * price
        trades += 1
        wins += price > entry
        log.append({"index": i, "side": "sell", "price": price, "reason": reason})
        qty = 0

    for i in range(len(df)):
        o, lo, c = df.at[i, "open"], df.at[i, "low"], df.at[i, "close"]

        # 1) fyll gårdagens signal på dagens öppning
        if pending == Signal.BUY and qty == 0:
            price = o * (1 + slippage_pct)
            qty = int(cash // price)
            if qty:
                cash -= qty * price
                entry, stop = price, price * (1 - stop_loss_pct)
                log.append({"index": i, "side": "buy", "price": price, "reason": "signal"})
        elif pending == Signal.SELL and qty:
            sell(i, o * (1 - slippage_pct), "signal")
        pending = None

        # 2) stop-loss under dagen
        if qty and lo <= stop:
            stops += 1
            sell(i, min(o, stop) * (1 - slippage_pct), "stop-loss")

        # 3) ny signal på stängningen
        sig = decide(df["close"].iloc[: i + 1], qty > 0, fast, slow, rsi_period, rsi_max)
        if sig != Signal.HOLD:
            pending = sig
        curve.append(cash + qty * c)

    equity = pd.Series(curve)
    drawdown = float((1 - equity / equity.cummax()).max()) if len(equity) else 0.0
    final = float(equity.iloc[-1]) if len(equity) else cash
    bh = float(df["close"].iloc[-1] / df["open"].iloc[0] - 1) if len(df) else 0.0
    return Result(final, final / start_cash - 1, bh, drawdown, trades, wins, stops, log)
