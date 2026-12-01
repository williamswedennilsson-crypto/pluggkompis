"""En handelsrunda: titta på varje aktie, bestäm, lägg ordrar."""
import logging

from .config import Config
from .risk import daily_loss_breached, position_qty, stop_price
from .strategy import Signal, decide

log = logging.getLogger("bot")


def run_cycle(broker, cfg: Config, dry_run: bool = False) -> list[str]:
    """Kör en runda. Returnerar en lista med vad som gjordes (för loggar/tester)."""
    actions = []
    acct = broker.account()
    equity, last_equity = float(acct.equity), float(acct.last_equity)
    buying_power = float(acct.buying_power)

    if getattr(acct, "trading_blocked", False):
        log.error("Kontot är blockerat för handel – avbryter.")
        return ["blocked"]

    halt_buys = daily_loss_breached(equity, last_equity, cfg.max_daily_loss_pct)
    if halt_buys:
        log.warning("Dagsförlust över %.0f %% – inga nya köp idag.", cfg.max_daily_loss_pct * 100)

    positions = broker.positions()
    log.info("Konto: %.2f USD (igår %.2f) | köpkraft %.2f | %d innehav",
             equity, last_equity, buying_power, len(positions))

    for symbol in cfg.symbols:
        try:
            bars = broker.daily_bars(symbol)
            if bars is None or len(bars) == 0:
                log.warning("%s: ingen data", symbol)
                continue
            has_pos = symbol in positions
            sig = decide(bars["close"], has_pos, cfg.fast_sma, cfg.slow_sma, cfg.rsi_period, cfg.rsi_max_entry)
            price = float(bars["close"].iloc[-1])
            log.info("%s: %.2f -> %s", symbol, price, sig.value)

            if sig == Signal.SELL:
                if not dry_run:
                    broker.close(symbol)
                actions.append(f"SELL {symbol}")
                log.info("%s: SÅLDE hela innehavet", symbol)

            elif sig == Signal.BUY:
                if halt_buys:
                    continue
                if len(positions) >= cfg.max_open_positions:
                    log.info("%s: max antal innehav (%d) nått", symbol, cfg.max_open_positions)
                    continue
                if broker.has_pending_buy(symbol):
                    log.info("%s: har redan en väntande köporder", symbol)
                    continue
                qty = position_qty(equity, buying_power, price, cfg.max_position_pct)
                if qty == 0:
                    log.info("%s: för dyr för positionsgränsen/köpkraften", symbol)
                    continue
                stop = stop_price(price, cfg.stop_loss_pct)
                if not dry_run:
                    broker.buy_with_stop(symbol, qty, stop)
                buying_power -= qty * price
                positions[symbol] = None  # räkna med den nya positionen direkt
                actions.append(f"BUY {qty} {symbol} stop {stop}")
                log.info("%s: KÖPTE %d st (~%.2f), stop-loss %.2f", symbol, qty, qty * price, stop)
        except Exception:
            log.exception("%s: fel – hoppar över denna aktie", symbol)
    return actions
