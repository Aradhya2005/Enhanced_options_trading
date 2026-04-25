"""Configuration for short-dated SPY/QQQ options research."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Config:
    symbol: str = "SPY"
    tz: str = "US/Eastern"
    bar_seconds: int = 60

    ema_fast: int = 9
    ema_slow: int = 20
    vwap_reset: str = "D"
    trigger_lookback: int = 3
    vol_spike_window: int = 5
    vol_spike_mult: float = 1.5

    stop_pct: float = 0.30 / 100
    tp_pct: float = 0.20 / 100
    trail_pct: float = 0.10 / 100
    trail_activate_pct: float = 0.10 / 100
    time_stop_min: int = 3

    session_start: str = "09:30"
    session_end: str = "16:00"
    max_open_trades: int = 1
    cooloff_min: int = 1

    max_daily_loss: float = -300.0
    max_trades_per_day: int = 6
    consecutive_loss_limit: int = 3
    position_size_limit: int = 1

    option_delta: float = 0.35
    option_premium: float = 1.50
    option_stop_pct: float = 0.10
    multiplier: int = 100
    contracts: int = 1
    fees_per_contract: float = 0.65
    slippage_cents_per_share: float = 0.01

    starting_cash: float = 10_000.0


CONFIG = Config()
