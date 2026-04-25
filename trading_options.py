"""
Compatibility entrypoint for the Options Alpha research package.

The implementation now lives under ``src/options_alpha``. This module preserves
the original public API used by the existing scripts while keeping all behavior
paper/research-only.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd

from options_alpha.backtesting.engine import print_report, simulate_trades, summarize
from options_alpha.backtesting.engine import run_backtest as _run_backtest
from options_alpha.config import CONFIG, Config
from options_alpha.features.indicators import add_indicators, compute_ema, compute_vwap
from options_alpha.greeks.black_scholes import (
    BlackScholesGreeks,
    GreeksResult,
    estimate_volatility_from_prices,
)
from options_alpha.strategies.momentum_scalp import MomentumScalpStrategy
from options_alpha.types import Signal, Stats, Trade
from options_alpha.utils.synthetic import make_synthetic_minute_data

__all__ = [
    "CONFIG",
    "BlackScholesGreeks",
    "Config",
    "GreeksResult",
    "Signal",
    "Stats",
    "Trade",
    "add_indicators",
    "compute_ema",
    "compute_vwap",
    "estimate_volatility_from_prices",
    "generate_signals",
    "make_synthetic_minute_data",
    "print_report",
    "run_backtest",
    "simulate_trades",
    "summarize",
]


def generate_signals(df: pd.DataFrame, cfg: Config) -> List[Signal]:
    return MomentumScalpStrategy(cfg).generate_signals(df)


def run_backtest(df: pd.DataFrame, cfg: Config = CONFIG) -> Tuple[List[Trade], Stats]:
    result = _run_backtest(df, cfg)
    return result.trades, result.stats


def run_live_trading(symbol: str = "SPY", config: Config = CONFIG) -> None:
    """Paper-only market snapshot workflow retained for existing users."""

    from data_loader import get_current_market_data, get_option_chain_data, is_market_open, load_live_yahoo_data

    print(f"=== Paper Research Monitor: {symbol} ===")
    if not is_market_open():
        print("Market is currently closed. Showing latest available market snapshot.")
        market_data = get_current_market_data(symbol)
        if market_data:
            print(f"{symbol} price: ${market_data.get('current_price', 0):.2f}")
            print(f"Change: {market_data.get('change_percent', 0):+.2f}%")
            print(f"Volume: {market_data.get('volume', 0):,}")
        option_data = get_option_chain_data(symbol)
        if option_data:
            print(f"Option expirations loaded: {len(option_data)}")
        print("Research/paper mode only. No live orders are submitted.")
        return

    try:
        df = load_live_yahoo_data(symbol, bars=200)
        if df.index.tz is None:
            df.index = df.index.tz_localize(config.tz)
        features = add_indicators(df, config)
        latest = features.iloc[-1]
        print(f"Loaded {len(features)} recent bars for {symbol}")
        print(f"Price: ${latest['close']:.2f} | EMA9: ${latest['ema_fast']:.2f} | EMA20: ${latest['ema_slow']:.2f}")
        print(f"VWAP: ${latest['vwap']:.2f} | Volume spike: {'yes' if latest['vol_spike'] else 'no'}")
        signals = generate_signals(features.tail(5), config)
        print(f"Recent signals: {len(signals)}")
        print("Research/paper mode only. No live orders are submitted.")
    except Exception as exc:
        print(f"Could not load live market data: {exc}")
        print("Falling back to synthetic backtest.")
        main()


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1].lower() == "live":
        symbol = sys.argv[2] if len(sys.argv) > 2 else "SPY"
        run_live_trading(symbol.upper(), CONFIG)
        return
    print("=== Backtest Mode (Synthetic Data) ===")
    df = make_synthetic_minute_data()
    trades, stats = run_backtest(df, CONFIG)
    print_report(trades, stats)


if __name__ == "__main__":
    main()
