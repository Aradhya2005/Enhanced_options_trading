from __future__ import annotations

import pandas as pd

from options_alpha.strategies.momentum_scalp import MomentumScalpStrategy


def test_momentum_scalp_generates_long_breakout_signal(config):
    index = pd.date_range("2025-01-02 09:30", periods=7, freq="1min", tz=config.tz)
    df = pd.DataFrame(
        {
            "open": [100, 100.1, 100.2, 100.3, 100.4, 102.0, 102.1],
            "high": [100.1, 100.2, 100.3, 100.4, 100.5, 102.2, 102.3],
            "low": [99.9, 100.0, 100.1, 100.2, 100.3, 101.9, 102.0],
            "close": [100, 100.1, 100.2, 100.3, 100.4, 102.0, 102.1],
            "volume": [100, 100, 100, 100, 100, 1000, 100],
        },
        index=index,
    )
    strategy = MomentumScalpStrategy(config)

    features = strategy.prepare_features(df)
    signals = strategy.generate_signals(features)

    assert signals
    assert signals[0].side == "long"
    assert signals[0].ts == index[5]
