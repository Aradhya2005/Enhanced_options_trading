"""Shared research dataclasses."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from options_alpha.greeks.black_scholes import GreeksResult


@dataclass(frozen=True)
class Signal:
    ts: pd.Timestamp
    side: str
    trigger_price: float


@dataclass
class Trade:
    entry_ts: pd.Timestamp
    exit_ts: pd.Timestamp
    side: str
    entry_price: float
    exit_price: float
    reason: str
    underlying_ret: float
    option_pnl: float
    entry_greeks: Optional[GreeksResult] = None
    exit_greeks: Optional[GreeksResult] = None
    actual_delta: Optional[float] = None
    option_type: str = "call"
    strike_price: Optional[float] = None
    expiration_date: Optional[str] = None
    volatility: Optional[float] = None


@dataclass(frozen=True)
class Stats:
    n_trades: int
    win_rate: float
    avg_pnl: float
    total_pnl: float
    median_pnl: float
    avg_underlying_ret_bp: float
    max_drawdown: float
