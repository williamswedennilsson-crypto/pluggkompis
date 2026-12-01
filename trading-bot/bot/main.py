"""Kommandorad.

    python -m bot.main status            # visa konto och innehav
    python -m bot.main backtest          # testa strategin på historisk data
    python -m bot.main run --dry-run     # en runda, inga riktiga ordrar
    python -m bot.main run               # en runda med riktiga ordrar
    python -m bot.main run --loop        # kör varje handelsdag automatiskt
"""
import argparse
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .backtest import run_backtest
from .broker import Broker
from .config import load_config
from .trader import run_cycle

log = logging.getLogger("bot")


def setup_logging():
    Path("logs").mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")
    log.setLevel(logging.INFO)
    for h in (logging.StreamHandler(sys.stdout), logging.FileHandler("logs/bot.log", encoding="utf-8")):
        h.setFormatter(fmt)
        log.addHandler(h)


def confirm_live(cfg, assume_yes: bool):
    if not cfg.is_live:
        log.info("Läge: PAPER (låtsaspengar)")
        return
    print("\n" + "!" * 60)
    print("  LIVE-LÄGE: boten handlar med RIKTIGA PENGAR.")
    print(f"  Max {cfg.max_position_pct:.0%} per aktie, stop-loss {cfg.stop_loss_pct:.0%}, "
          f"dagsförlustgräns {cfg.max_daily_loss_pct:.0%}.")
    print("!" * 60 + "\n")
    if not assume_yes and input('Skriv "JA" för att fortsätta: ').strip() != "JA":
        raise SystemExit("Avbrutet.")
    log.warning("Läge: LIVE (riktiga pengar)")


def cmd_status(broker):
    a = broker.account()
    print(f"Konto:      {a.account_number} ({'LIVE' if broker.cfg.is_live else 'PAPER'})")
    print(f"Värde:      {float(a.equity):,.2f} USD   (igår {float(a.last_equity):,.2f})")
    print(f"Kontanter:  {float(a.cash):,.2f} USD   köpkraft {float(a.buying_power):,.2f}")
    print(f"Börsen:     {'ÖPPEN' if broker.market_is_open() else 'stängd'}")
    pos = broker.positions()
    if not pos:
        print("Innehav:    inga")
    for p in pos.values():
        print(f"  {p.symbol:6} {float(p.qty):>8g} st  snitt {float(p.avg_entry_price):>9.2f}  "
              f"nu {float(p.current_price):>9.2f}  {float(p.unrealized_plpc):+.2%}")


def cmd_backtest(broker, cfg, years: float):
    print(f"Backtest {years:g} år, SMA {cfg.fast_sma}/{cfg.slow_sma}, RSI<{cfg.rsi_max_entry:g}, "
          f"stop {cfg.stop_loss_pct:.0%}\n")
    print(f"{'Aktie':6} {'Strategi':>9} {'Köp&behåll':>11} {'Max DD':>7} {'Affärer':>8} {'Vinst%':>7} {'Stopp':>6}")
    for s in cfg.symbols:
        df = broker.daily_bars(s, days=int(365 * years))
        if df.empty:
            print(f"{s:6} ingen data")
            continue
        r = run_backtest(df, fast=cfg.fast_sma, slow=cfg.slow_sma, rsi_period=cfg.rsi_period,
                         rsi_max=cfg.rsi_max_entry, stop_loss_pct=cfg.stop_loss_pct)
        print(f"{s:6} {r.total_return:>9.1%} {r.buy_and_hold_return:>11.1%} {r.max_drawdown:>7.1%} "
              f"{r.trades:>8} {r.win_rate:>7.0%} {r.stops_hit:>6}")
    print("\nHistorisk avkastning garanterar inget om framtiden.")


def cmd_run(broker, cfg, loop: bool, dry_run: bool):
    if dry_run:
        log.info("DRY RUN – inga ordrar skickas")
    if not loop:
        run_cycle(broker, cfg, dry_run)
        return
    # Kör en gång per handelsdag när börsen är öppen. Beslut baseras på avslutade dagsstaplar,
    # precis som i backtesten (signal på gårdagens stängning, köp under dagen).
    last_day = None
    while True:
        try:
            clock = broker.trading.get_clock()
            today = clock.timestamp.date()
            if clock.is_open and today != last_day:
                run_cycle(broker, cfg, dry_run)
                last_day = today
            elif not clock.is_open:
                wait = (clock.next_open - datetime.now(timezone.utc)).total_seconds()
                log.info("Börsen stängd. Nästa öppning %s (om %.1f h)", clock.next_open, wait / 3600)
                time.sleep(min(max(wait + 60, 60), 3600))
                continue
        except KeyboardInterrupt:
            raise
        except Exception:
            log.exception("Fel i huvudloopen – försöker igen om 5 min")
        time.sleep(300)


def main(argv=None):
    p = argparse.ArgumentParser(prog="bot", description="Trading-bot för aktier via Alpaca")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    bt = sub.add_parser("backtest")
    bt.add_argument("--years", type=float, default=3)
    run = sub.add_parser("run")
    run.add_argument("--loop", action="store_true", help="kör automatiskt varje handelsdag")
    run.add_argument("--dry-run", action="store_true", help="visa vad som skulle göras, skicka inga ordrar")
    run.add_argument("--yes", action="store_true", help="hoppa över JA-bekräftelsen i live-läge")
    args = p.parse_args(argv)

    setup_logging()
    cfg = load_config()
    broker = Broker(cfg)

    if args.cmd == "status":
        cmd_status(broker)
    elif args.cmd == "backtest":
        cmd_backtest(broker, cfg, args.years)
    elif args.cmd == "run":
        if not args.dry_run:
            confirm_live(cfg, args.yes)
        cmd_run(broker, cfg, args.loop, args.dry_run)


if __name__ == "__main__":
    main()
