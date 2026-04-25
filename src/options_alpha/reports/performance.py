"""Performance outputs for research reports."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Union

import pandas as pd

from options_alpha.config import Config
from options_alpha.types import Trade


def trades_to_frame(trades: Iterable[Trade]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "entry_ts": t.entry_ts,
                "exit_ts": t.exit_ts,
                "side": t.side,
                "entry_price": t.entry_price,
                "exit_price": t.exit_price,
                "reason": t.reason,
                "underlying_ret": t.underlying_ret,
                "option_pnl": t.option_pnl,
                "actual_delta": t.actual_delta,
                "option_type": t.option_type,
                "strike_price": t.strike_price,
                "expiration_date": t.expiration_date,
                "volatility": t.volatility,
            }
            for t in trades
        ]
    )


def quantstats_returns(trades: Iterable[Trade], config: Config) -> pd.Series:
    """Return a daily return series compatible with quantstats."""

    frame = trades_to_frame(trades)
    if frame.empty:
        return pd.Series(dtype=float, name="returns")
    pnl = frame.set_index("exit_ts")["option_pnl"].sort_index()
    daily_pnl = pnl.groupby(pd.Grouper(freq="D")).sum()
    returns = daily_pnl / config.starting_cash
    returns.name = "returns"
    return returns


def write_quantstats_report(trades: Iterable[Trade], config: Config, output_path: Union[str, Path]) -> Optional[Path]:
    """Write a quantstats HTML report when quantstats is installed."""

    returns = quantstats_returns(trades, config)
    if returns.empty:
        return None
    import quantstats as qs

    path = Path(output_path)
    qs.reports.html(returns, output=str(path), title=f"{config.symbol} Options Alpha Research")
    return path
