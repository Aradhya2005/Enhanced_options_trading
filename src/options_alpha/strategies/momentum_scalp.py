"""VWAP/EMA/volume-spike momentum scalping strategy."""

from __future__ import annotations

from typing import List

import pandas as pd

from options_alpha.config import Config
from options_alpha.features.indicators import FeatureEngine
from options_alpha.strategies.base import Strategy
from options_alpha.types import Signal


class MomentumScalpStrategy(Strategy):
    """Preserves the original VWAP + EMA trend + volume breakout logic."""

    def __init__(self, config: Config):
        self.config = config
        self.features = FeatureEngine(config)

    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.features.transform(df)

    def generate_signals(self, df: pd.DataFrame) -> List[Signal]:
        signals: List[Signal] = []
        long_mask = (df["above_trend"] == 1) & (df["vol_spike"] == 1) & (df["close"] > df["hi_N"].shift(1))
        short_mask = (df["below_trend"] == 1) & (df["vol_spike"] == 1) & (df["close"] < df["lo_N"].shift(1))

        for ts, is_long, is_short, px in zip(df.index, long_mask, short_mask, df["close"]):
            if not bool(df.at[ts, "in_session"]):
                continue
            if bool(is_long):
                signals.append(Signal(ts=ts, side="long", trigger_price=float(px)))
            elif bool(is_short):
                signals.append(Signal(ts=ts, side="short", trigger_price=float(px)))
        return signals
