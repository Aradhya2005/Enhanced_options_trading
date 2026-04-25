from __future__ import annotations

import numpy as np
import pandas as pd

from options_alpha.features.indicators import FeatureEngine, compute_ema, compute_vwap


def test_compute_ema_matches_pandas(market_index):
    series = pd.Series([1.0, 2.0, 3.0, 4.0], index=market_index[:4])
    expected = series.ewm(span=3, adjust=False).mean()

    result = compute_ema(series, 3)

    pd.testing.assert_series_equal(result, expected)


def test_compute_vwap_resets_daily():
    index = pd.to_datetime(["2025-01-02 09:30", "2025-01-02 09:31", "2025-01-03 09:30"]).tz_localize("US/Eastern")
    df = pd.DataFrame(
        {
            "open": [10.0, 20.0, 50.0],
            "high": [10.0, 20.0, 50.0],
            "low": [10.0, 20.0, 50.0],
            "close": [10.0, 20.0, 50.0],
            "volume": [100, 100, 10],
        },
        index=index,
    )

    result = compute_vwap(df)

    assert result.iloc[0] == 10.0
    assert result.iloc[1] == 15.0
    assert result.iloc[2] == 50.0


def test_feature_engine_adds_phase_one_features(config, market_index):
    df = pd.DataFrame(
        {
            "open": np.linspace(100, 101, len(market_index)),
            "high": np.linspace(100.1, 101.1, len(market_index)),
            "low": np.linspace(99.9, 100.9, len(market_index)),
            "close": np.linspace(100, 101, len(market_index)),
            "volume": [100, 100, 100, 100, 300, 100, 100, 100],
        },
        index=market_index,
    )

    features = FeatureEngine(config).transform(df)

    expected_columns = {
        "realized_volatility_20",
        "vwap_distance",
        "ema_trend_strength",
        "volume_spike_ratio",
        "minute_of_day",
        "minutes_from_open",
        "minutes_to_close",
        "session_progress",
        "return_1m",
        "return_3m",
        "return_5m",
        "rolling_return_5m",
        "rolling_return_15m",
    }
    assert expected_columns.issubset(features.columns)
    assert features["in_session"].eq(1).all()
