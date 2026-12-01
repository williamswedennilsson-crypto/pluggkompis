from types import SimpleNamespace

import pandas as pd

from bot.config import Config
from bot.trader import run_cycle

UP = [100 + i * 0.5 + (1.5 if i % 2 else -1.5) for i in range(80)]
DOWN = list(range(200, 120, -1))


class FakeBroker:
    def __init__(self, data, positions=(), equity=10_000, last_equity=10_000, pending=()):
        self.data, self.pos, self.pending = data, {s: object() for s in positions}, set(pending)
        self.acct = SimpleNamespace(equity=equity, last_equity=last_equity, buying_power=equity)
        self.orders = []

    def account(self): return self.acct
    def positions(self): return dict(self.pos)
    def daily_bars(self, s): return pd.DataFrame({"close": self.data[s]})
    def has_pending_buy(self, s): return s in self.pending
    def buy_with_stop(self, s, q, st): self.orders.append(("buy", s, q, st))
    def close(self, s): self.orders.append(("close", s))


def cfg(**kw):
    base = dict(api_key="k", secret_key="s", mode="paper", symbols=["A", "B"],
                fast_sma=5, slow_sma=20, rsi_max_entry=90)
    base.update(kw)
    return Config(**base)


def test_buys_uptrend_and_sells_downtrend():
    b = FakeBroker({"A": UP, "B": DOWN}, positions=["B"])
    run_cycle(b, cfg())
    assert ("close", "B") in b.orders
    buy = [o for o in b.orders if o[0] == "buy"][0]
    assert buy[1] == "A" and buy[2] > 0 and buy[3] < UP[-1]


def test_daily_loss_blocks_buys_but_still_sells():
    b = FakeBroker({"A": UP, "B": DOWN}, positions=["B"], equity=9_000, last_equity=10_000)
    run_cycle(b, cfg())
    assert b.orders == [("close", "B")]


def test_max_positions_respected():
    b = FakeBroker({"A": UP, "B": UP})
    run_cycle(b, cfg(max_open_positions=1))
    assert len([o for o in b.orders if o[0] == "buy"]) == 1


def test_pending_buy_not_duplicated():
    b = FakeBroker({"A": UP, "B": DOWN}, pending=["A"])
    run_cycle(b, cfg())
    assert b.orders == []


def test_dry_run_places_no_orders():
    b = FakeBroker({"A": UP, "B": DOWN}, positions=["B"])
    actions = run_cycle(b, cfg(), dry_run=True)
    assert b.orders == [] and len(actions) == 2


def test_error_in_one_symbol_does_not_stop_others():
    b = FakeBroker({"B": UP})  # "A" saknas -> KeyError
    run_cycle(b, cfg())
    assert [o[1] for o in b.orders] == ["B"]
