import pandas as pd

from bot.backtest import run_backtest


def bars(closes, lows=None):
    closes = [float(c) for c in closes]
    lows = lows or closes
    return pd.DataFrame({"open": closes, "high": closes, "low": lows, "close": closes})


def test_flat_market_no_trades():
    r = run_backtest(bars([100] * 120), fast=5, slow=20)
    assert r.trades == 0
    assert r.final_equity == 10_000


def test_uptrend_then_crash_exits_and_beats_buy_and_hold():
    up = [100 + i * 0.5 + (1.5 if i % 2 else -1.5) for i in range(80)]
    down = [up[-1] - i * 2 for i in range(1, 60)]
    r = run_backtest(bars(up + down), fast=5, slow=20, rsi_max=90, stop_loss_pct=0.5)
    assert r.trades >= 1
    assert r.total_return > r.buy_and_hold_return


def test_stop_loss_triggers():
    up = [100 + i * 0.5 + (1.5 if i % 2 else -1.5) for i in range(60)]
    closes = up + [up[-1]] * 5
    lows = list(closes)
    lows[-3] = closes[-3] * 0.5  # krasch intradag
    r = run_backtest(bars(closes, lows), fast=5, slow=20, rsi_max=90, stop_loss_pct=0.05)
    assert r.stops_hit == 1
    assert r.max_drawdown > 0


def test_no_lookahead_buys_next_open():
    up = [100 + i * 0.5 + (1.5 if i % 2 else -1.5) for i in range(60)]
    r = run_backtest(bars(up), fast=5, slow=20, rsi_max=90)
    # första köpet sker dagen EFTER signalen
    assert r.trade_log[0]["index"] >= 20  # tidigaste signal på bar 19
