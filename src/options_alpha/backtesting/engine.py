"""Paper backtesting engine for short-dated options research."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

import numpy as np
import pandas as pd

from options_alpha.config import CONFIG, Config
from options_alpha.contract_selection.base import AtmZeroDteContractSelector, ContractSelector
from options_alpha.greeks.black_scholes import BlackScholesGreeks, estimate_volatility_from_prices
from options_alpha.risk.manager import RiskManager
from options_alpha.strategies.base import Strategy
from options_alpha.strategies.momentum_scalp import MomentumScalpStrategy
from options_alpha.types import Signal, Stats, Trade


@dataclass(frozen=True)
class BacktestResult:
    trades: List[Trade]
    stats: Stats
    features: pd.DataFrame
    signals: Sequence[Signal]


def simulate_trades(
    df: pd.DataFrame,
    signals: Sequence[Signal],
    cfg: Config,
    risk_manager: Optional[RiskManager] = None,
    contract_selector: Optional[ContractSelector] = None,
) -> List[Trade]:
    trades: List[Trade] = []
    risk = risk_manager or RiskManager(cfg)
    selector = contract_selector or AtmZeroDteContractSelector(cfg)
    bs_calculator = BlackScholesGreeks(risk_free_rate=0.05)
    volatility = estimate_volatility_from_prices(df["close"])

    for sig in signals:
        decision = risk.can_enter(sig.ts, cfg.contracts)
        if not decision.allowed:
            continue

        entry_ts = sig.ts
        entry_px = float(df.at[entry_ts, "close"])
        contract = selector.select(entry_px, entry_ts, sig.side)
        time_to_exp = 1 / 365
        entry_greeks = bs_calculator.calculate_all_greeks(
            S=entry_px,
            K=contract.strike,
            T=time_to_exp,
            sigma=volatility,
            option_type=contract.option_type,
        )
        actual_delta = entry_greeks.delta if entry_greeks else cfg.option_delta
        delta_for_stop = max(abs(actual_delta), 0.01)
        opt_stop_underlying = (cfg.option_stop_pct * cfg.option_premium) / (delta_for_stop * entry_px)
        stop_pct_eff = max(opt_stop_underlying, 0.0001)
        stop_px = entry_px * (1 - stop_pct_eff) if sig.side == "long" else entry_px * (1 + stop_pct_eff)
        tp_px = entry_px * (1 + cfg.tp_pct) if sig.side == "long" else entry_px * (1 - cfg.tp_pct)

        bars = df.loc[entry_ts:]
        reason = "time"
        exit_ts = entry_ts
        exit_px = entry_px
        highwater = entry_px
        lowwater = entry_px
        activated_trail = False
        trail_stop = stop_px

        for i, (ts, row) in enumerate(bars.iterrows()):
            if i == 0:
                continue
            cur_high = float(row["high"])
            cur_low = float(row["low"])
            cur_close = float(row["close"])

            if sig.side == "long":
                move = (cur_high - entry_px) / entry_px
                if not activated_trail and move >= cfg.trail_activate_pct:
                    activated_trail = True
                if activated_trail:
                    highwater = max(highwater, cur_high)
                    trail_stop = highwater * (1 - cfg.trail_pct)
            else:
                move = (entry_px - cur_low) / entry_px
                if not activated_trail and move >= cfg.trail_activate_pct:
                    activated_trail = True
                if activated_trail:
                    lowwater = min(lowwater, cur_low)
                    trail_stop = lowwater * (1 + cfg.trail_pct)

            if sig.side == "long":
                if cur_low <= stop_px:
                    exit_ts, exit_px, reason = ts, stop_px, "stop"
                    break
                if cur_high >= tp_px:
                    exit_ts, exit_px, reason = ts, tp_px, "tp"
                    break
                if activated_trail and cur_low <= trail_stop:
                    exit_ts, exit_px, reason = ts, trail_stop, "trail"
                    break
            else:
                if cur_high >= stop_px:
                    exit_ts, exit_px, reason = ts, stop_px, "stop"
                    break
                if cur_low <= tp_px:
                    exit_ts, exit_px, reason = ts, tp_px, "tp"
                    break
                if activated_trail and cur_high >= trail_stop:
                    exit_ts, exit_px, reason = ts, trail_stop, "trail"
                    break

            if (ts - entry_ts).total_seconds() >= cfg.time_stop_min * 60:
                exit_ts, exit_px, reason = ts, cur_close, "time"
                break

        if exit_ts == entry_ts:
            try:
                next_ts = bars.index[1]
                exit_ts = next_ts
                exit_px = float(df.at[next_ts, "close"])
            except IndexError:
                exit_px = entry_px

        exit_time_to_exp = max(0.0, time_to_exp - (exit_ts - entry_ts).total_seconds() / (365.25 * 24 * 3600))
        exit_greeks = (
            bs_calculator.calculate_all_greeks(
                S=exit_px,
                K=contract.strike,
                T=exit_time_to_exp,
                sigma=volatility,
                option_type=contract.option_type,
            )
            if exit_time_to_exp > 0
            else None
        )
        underlying_ret = (exit_px - entry_px) / entry_px if sig.side == "long" else (entry_px - exit_px) / entry_px
        slippage = cfg.slippage_cents_per_share * cfg.multiplier * cfg.contracts * 2
        fees = cfg.fees_per_contract * cfg.contracts * 2
        if entry_greeks and exit_greeks:
            gross_change = (
                (exit_greeks.theoretical_price - entry_greeks.theoretical_price) * cfg.multiplier * cfg.contracts
            )
        else:
            gross_change = underlying_ret * actual_delta * entry_px * cfg.multiplier * cfg.contracts
        option_pnl = gross_change - slippage - fees

        trade = Trade(
            entry_ts=entry_ts,
            exit_ts=exit_ts,
            side=sig.side,
            entry_price=entry_px,
            exit_price=exit_px,
            reason=reason,
            underlying_ret=float(underlying_ret),
            option_pnl=float(option_pnl),
            entry_greeks=entry_greeks,
            exit_greeks=exit_greeks,
            actual_delta=float(actual_delta),
            option_type=contract.option_type,
            strike_price=contract.strike,
            expiration_date=contract.expiration,
            volatility=volatility,
        )
        trades.append(trade)
        risk.record_trade(trade)
    return trades


def summarize(trades: Sequence[Trade]) -> Stats:
    if not trades:
        return Stats(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    pnl = np.array([trade.option_pnl for trade in trades])
    cum = pnl.cumsum()
    peak = np.maximum.accumulate(cum)
    drawdown = np.max(peak - cum) if len(cum) else 0.0
    return Stats(
        n_trades=len(trades),
        win_rate=float(np.mean(pnl > 0)),
        avg_pnl=float(np.mean(pnl)),
        total_pnl=float(np.sum(pnl)),
        median_pnl=float(np.median(pnl)),
        avg_underlying_ret_bp=float(np.mean([trade.underlying_ret for trade in trades]) * 10_000),
        max_drawdown=float(drawdown),
    )


def run_backtest(
    df: pd.DataFrame,
    cfg: Config = CONFIG,
    strategy: Optional[Strategy] = None,
    risk_manager: Optional[RiskManager] = None,
    contract_selector: Optional[ContractSelector] = None,
) -> BacktestResult:
    market = df.copy()
    if market.index.tz is None:
        market.index = market.index.tz_localize(cfg.tz)
    active_strategy = strategy or MomentumScalpStrategy(cfg)
    features = active_strategy.prepare_features(market)
    signals = active_strategy.generate_signals(features)
    trades = simulate_trades(features, signals, cfg, risk_manager, contract_selector)
    return BacktestResult(trades=trades, stats=summarize(trades), features=features, signals=signals)


def print_report(trades: Sequence[Trade], stats: Stats) -> None:
    print("\n=== Trade Summary ===")
    print(
        f"Trades: {stats.n_trades} | Win%: {stats.win_rate:.1%} | "
        f"Avg PnL: ${stats.avg_pnl:.2f} | Median: ${stats.median_pnl:.2f}"
    )
    print(
        f"Total PnL: ${stats.total_pnl:.2f} | Max DD: ${stats.max_drawdown:.2f} | "
        f"Avg Underlying Ret: {stats.avg_underlying_ret_bp:.1f} bp"
    )
    for trade in trades[:5]:
        delta = f" delta={trade.actual_delta:.3f}" if trade.actual_delta is not None else ""
        print(
            f"{trade.entry_ts} {trade.side:5s} -> {trade.exit_ts} [{trade.reason}] "
            f"ret={trade.underlying_ret * 100:.3f}% pnl=${trade.option_pnl:.2f}{delta}"
        )
