"""Tunn wrapper runt Alpacas API (alpaca-py)."""
from datetime import datetime, timedelta, timezone

from zoneinfo import ZoneInfo

import pandas as pd
from alpaca.data.enums import DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderClass, OrderSide, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetOrdersRequest, MarketOrderRequest, StopLossRequest

from .config import Config

NY = ZoneInfo("America/New_York")


class Broker:
    def __init__(self, cfg: Config):
        if not cfg.api_key or not cfg.secret_key:
            raise SystemExit("Saknar ALPACA_API_KEY / ALPACA_SECRET_KEY i .env")
        self.cfg = cfg
        self.trading = TradingClient(cfg.api_key, cfg.secret_key, paper=not cfg.is_live)
        self.data = StockHistoricalDataClient(cfg.api_key, cfg.secret_key)

    # ---- konto ----
    def account(self):
        return self.trading.get_account()

    def market_is_open(self) -> bool:
        return self.trading.get_clock().is_open

    def next_open(self) -> datetime:
        return self.trading.get_clock().next_open

    def positions(self) -> dict:
        return {p.symbol: p for p in self.trading.get_all_positions()}

    def open_orders(self, symbol: str) -> list:
        req = GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=[symbol])
        return self.trading.get_orders(req)

    def has_pending_buy(self, symbol: str) -> bool:
        # Stop-loss-ordrar ligger alltid öppna; räkna bara köp-ordrar som väntande
        return any(o.side == OrderSide.BUY for o in self.open_orders(symbol))

    # ---- data ----
    def daily_bars(self, symbol: str, days: int = 400, end: datetime | None = None,
                   completed_only: bool = True) -> pd.DataFrame:
        """Dagsstaplar. completed_only tar bort dagens ofärdiga stapel."""
        end = end or datetime.now(timezone.utc) - timedelta(minutes=20)  # gratisdata är fördröjd
        req = StockBarsRequest(
            symbol_or_symbols=symbol,
            timeframe=TimeFrame.Day,
            start=end - timedelta(days=days),
            end=end,
            feed=DataFeed(self.cfg.data_feed),
        )
        df = self.data.get_stock_bars(req).df
        if df.empty:
            return df
        df = df.xs(symbol, level="symbol")[["open", "high", "low", "close", "volume"]]
        if completed_only:
            today_ny = datetime.now(NY).date()
            df = df[df.index.tz_convert(NY).date < today_ny]
        return df

    # ---- ordrar ----
    def buy_with_stop(self, symbol: str, qty: int, stop: float):
        """Marknadsköp + automatisk stop-loss-order (OTO)."""
        req = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=OrderSide.BUY,
            time_in_force=TimeInForce.GTC,
            order_class=OrderClass.OTO,
            stop_loss=StopLossRequest(stop_price=stop),
        )
        return self.trading.submit_order(req)

    def close(self, symbol: str):
        """Avbryter öppna ordrar (t.ex. stop-loss som låser aktierna) och säljer hela innehavet."""
        for o in self.open_orders(symbol):
            self.trading.cancel_order_by_id(o.id)
        return self.trading.close_position(symbol)
