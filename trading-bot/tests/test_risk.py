from bot.risk import daily_loss_breached, position_qty, stop_price


def test_position_qty_respects_pct_of_equity():
    # 10 % av 10 000 = 1 000 -> 9 aktier à 110
    assert position_qty(equity=10_000, buying_power=50_000, price=110, max_pct=0.10) == 9


def test_position_qty_limited_by_buying_power():
    assert position_qty(equity=10_000, buying_power=300, price=110, max_pct=0.10) == 2


def test_position_qty_zero_when_too_expensive():
    assert position_qty(equity=1_000, buying_power=1_000, price=500, max_pct=0.10) == 0


def test_position_qty_zero_on_bad_price():
    assert position_qty(equity=1_000, buying_power=1_000, price=0, max_pct=0.10) == 0


def test_daily_loss():
    assert daily_loss_breached(equity=9_600, last_equity=10_000, max_loss_pct=0.03)
    assert not daily_loss_breached(equity=9_800, last_equity=10_000, max_loss_pct=0.03)
    assert not daily_loss_breached(equity=9_000, last_equity=0, max_loss_pct=0.03)


def test_stop_price():
    assert stop_price(100, 0.05) == 95.0
