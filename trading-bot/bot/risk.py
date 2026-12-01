"""Riskregler. Rena funktioner så att de går att testa."""
import math


def position_qty(equity: float, buying_power: float, price: float, max_pct: float) -> int:
    """Antal hela aktier att köpa: max `max_pct` av kontot och aldrig mer än köpkraften."""
    if price <= 0 or equity <= 0:
        return 0
    budget = min(equity * max_pct, buying_power)
    return max(0, math.floor(budget / price))


def daily_loss_breached(equity: float, last_equity: float, max_loss_pct: float) -> bool:
    """Sant om kontot tappat mer än `max_loss_pct` sedan gårdagens stängning."""
    if last_equity <= 0:
        return False
    return (last_equity - equity) / last_equity >= max_loss_pct


def stop_price(entry_price: float, stop_loss_pct: float) -> float:
    return round(entry_price * (1 - stop_loss_pct), 2)
