"""Synthetic intraday data for examples and tests."""

from __future__ import annotations

import numpy as np
import pandas as pd

from options_alpha.config import CONFIG


def make_synthetic_minute_data(n_minutes: int = 300, start_price: float = 500.0, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    index = pd.date_range("2025-01-02 09:30", periods=n_minutes, freq="1min", tz=CONFIG.tz)
    drift = np.linspace(0.0002, -0.0002, n_minutes)
    noise = rng.normal(0, 0.0006, n_minutes)
    close = [start_price]
    for ret in drift + noise:
        close.append(close[-1] * (1 + ret))
    close_array = np.array(close[1:])
    high = close_array * (1 + rng.normal(0.0003, 0.0002, n_minutes).clip(min=-0.0005))
    low = close_array * (1 - rng.normal(0.0003, 0.0002, n_minutes).clip(min=-0.0005))
    open_ = np.concatenate([[start_price], close_array[:-1]])
    volume = rng.integers(200_000, 1_000_000, n_minutes)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close_array, "volume": volume}, index=index)
