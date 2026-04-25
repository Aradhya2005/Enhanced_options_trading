from __future__ import annotations

import pandas as pd

from options_alpha.risk.manager import RiskManager
from options_alpha.types import Trade


def make_trade(ts: pd.Timestamp, pnl: float) -> Trade:
    return Trade(
        entry_ts=ts,
        exit_ts=ts + pd.Timedelta(minutes=1),
        side="long",
        entry_price=100.0,
        exit_price=100.1,
        reason="time",
        underlying_ret=0.001,
        option_pnl=pnl,
    )


def test_risk_manager_enforces_max_trades_per_day(config):
    config.max_trades_per_day = 1
    risk = RiskManager(config)
    ts = pd.Timestamp("2025-01-02 09:30", tz=config.tz)

    assert risk.can_enter(ts).allowed
    risk.record_trade(make_trade(ts, 10.0))

    decision = risk.can_enter(ts + pd.Timedelta(minutes=5))
    assert not decision.allowed
    assert decision.reason == "max_trades_per_day"


def test_risk_manager_enforces_cooldown(config):
    config.cooloff_min = 5
    risk = RiskManager(config)
    ts = pd.Timestamp("2025-01-02 09:30", tz=config.tz)

    risk.record_trade(make_trade(ts, 10.0))

    decision = risk.can_enter(ts + pd.Timedelta(minutes=2))
    assert not decision.allowed
    assert decision.reason == "cooldown"


def test_risk_manager_enforces_loss_and_size_limits(config):
    config.max_daily_loss = -50
    config.position_size_limit = 1
    risk = RiskManager(config)
    ts = pd.Timestamp("2025-01-02 09:30", tz=config.tz)

    assert risk.can_enter(ts, contracts=2).reason == "position_size_limit"
    risk.record_trade(make_trade(ts, -60.0))

    decision = risk.can_enter(ts + pd.Timedelta(minutes=10))
    assert not decision.allowed
    assert decision.reason == "max_daily_loss"
