from __future__ import annotations

import pandas as pd

from options_alpha.backtesting.engine import run_backtest


def test_backtest_handles_no_trade_edge_case(config):
    index = pd.date_range("2025-01-02 09:30", periods=30, freq="1min", tz=config.tz)
    df = pd.DataFrame(
        {
            "open": [100.0] * len(index),
            "high": [100.0] * len(index),
            "low": [100.0] * len(index),
            "close": [100.0] * len(index),
            "volume": [100] * len(index),
        },
        index=index,
    )

    result = run_backtest(df, config)

    assert result.trades == []
    assert result.stats.n_trades == 0
    assert result.stats.total_pnl == 0.0
