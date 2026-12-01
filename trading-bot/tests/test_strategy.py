import pandas as pd

from bot.strategy import Signal, decide, rsi, sma


def series(values):
    return pd.Series(values, dtype=float)


def test_sma():
    assert sma(series([1, 2, 3, 4]), 2).iloc[-1] == 3.5


def test_rsi_all_up_is_100_all_down_is_0():
    assert rsi(series(range(1, 30)), 14).iloc[-1] == 100
    assert rsi(series(range(30, 1, -1)), 14).iloc[-1] == 0


def test_hold_when_not_enough_data():
    assert decide(series([1, 2, 3]), has_position=False, fast=2, slow=5) == Signal.HOLD


def test_buy_on_uptrend_without_position():
    # Sakta stigande med lite brus -> fast > slow, RSI inte extrem
    vals = [100 + i * 0.5 + (1.5 if i % 2 else -1.5) for i in range(60)]
    assert decide(series(vals), has_position=False, fast=5, slow=20, rsi_max=90) == Signal.BUY


def test_no_buy_when_rsi_overbought():
    vals = list(range(1, 61))  # RSI = 100
    assert decide(series(vals), has_position=False, fast=5, slow=20, rsi_max=70) == Signal.HOLD


def test_no_double_buy_when_already_holding():
    vals = [100 + i * 0.5 + (1.5 if i % 2 else -1.5) for i in range(60)]
    assert decide(series(vals), has_position=True, fast=5, slow=20, rsi_max=90) == Signal.HOLD


def test_sell_on_downtrend_with_position():
    vals = list(range(160, 100, -1))
    assert decide(series(vals), has_position=True, fast=5, slow=20) == Signal.SELL


def test_no_sell_without_position():
    vals = list(range(160, 100, -1))
    assert decide(series(vals), has_position=False, fast=5, slow=20) == Signal.HOLD
