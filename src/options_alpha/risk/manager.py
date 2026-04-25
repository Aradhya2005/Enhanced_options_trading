"""Portfolio and trade throttle controls."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from options_alpha.config import Config
from options_alpha.types import Trade


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str = ""


class RiskManager:
    """Stateful daily risk controls for paper research backtests."""

    def __init__(self, config: Config):
        self.config = config
        self.current_day: Optional[object] = None
        self.daily_pnl = 0.0
        self.trades_today = 0
        self.consecutive_losses = 0
        self.last_exit_ts: Optional[pd.Timestamp] = None

    def _day_for(self, ts: pd.Timestamp):
        return ts.tz_convert(self.config.tz).date() if ts.tz is not None else ts.date()

    def _reset_if_needed(self, ts: pd.Timestamp) -> None:
        day = self._day_for(ts)
        if day != self.current_day:
            self.current_day = day
            self.daily_pnl = 0.0
            self.trades_today = 0
            self.consecutive_losses = 0
            self.last_exit_ts = None

    def can_enter(self, ts: pd.Timestamp, contracts: Optional[int] = None) -> RiskDecision:
        self._reset_if_needed(ts)
        size = self.config.contracts if contracts is None else contracts
        if self.daily_pnl <= self.config.max_daily_loss:
            return RiskDecision(False, "max_daily_loss")
        if self.trades_today >= self.config.max_trades_per_day:
            return RiskDecision(False, "max_trades_per_day")
        if self.consecutive_losses >= self.config.consecutive_loss_limit:
            return RiskDecision(False, "consecutive_loss_limit")
        if size > self.config.position_size_limit:
            return RiskDecision(False, "position_size_limit")
        if self.last_exit_ts is not None:
            elapsed = (ts - self.last_exit_ts).total_seconds()
            if elapsed < self.config.cooloff_min * 60:
                return RiskDecision(False, "cooldown")
        return RiskDecision(True)

    def record_trade(self, trade: Trade) -> None:
        self._reset_if_needed(trade.exit_ts)
        self.trades_today += 1
        self.daily_pnl += trade.option_pnl
        self.consecutive_losses = self.consecutive_losses + 1 if trade.option_pnl <= 0 else 0
        self.last_exit_ts = trade.exit_ts
