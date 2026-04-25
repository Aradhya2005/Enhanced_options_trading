"""Indicator primitives and feature engineering."""

from __future__ import annotations

import numpy as np
import pandas as pd

from options_alpha.config import Config


def compute_ema(series: pd.Series, window: int) -> pd.Series:
    return series.ewm(span=window, adjust=False).mean()


def compute_vwap(df: pd.DataFrame, by: str = "D") -> pd.Series:
    pieces = []
    for _, group in df.groupby(pd.Grouper(freq=by)):
        volume = group["volume"].replace(0, np.nan).cumsum()
        price_volume = (group["close"] * group["volume"]).cumsum()
        pieces.append(price_volume / volume)
    if not pieces:
        return pd.Series(index=df.index, dtype=float)
    return pd.concat(pieces).sort_index().ffill()


class FeatureEngine:
    """Build reusable features for SPY/QQQ intraday options research."""

    def __init__(self, config: Config):
        self.config = config

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        cfg = self.config

        out["ema_fast"] = compute_ema(out["close"], cfg.ema_fast)
        out["ema_slow"] = compute_ema(out["close"], cfg.ema_slow)
        out["vwap"] = compute_vwap(out, by=cfg.vwap_reset)
        out["above_trend"] = (out["close"] > out[["ema_slow", "vwap"]].max(axis=1)).astype(int)
        out["below_trend"] = (out["close"] < out[["ema_slow", "vwap"]].min(axis=1)).astype(int)

        out["roll_vol_avg"] = out["volume"].rolling(cfg.vol_spike_window).mean()
        out["volume_spike_ratio"] = out["volume"] / out["roll_vol_avg"]
        out["vol_spike"] = (out["volume_spike_ratio"] > cfg.vol_spike_mult).astype(int)

        out["hi_N"] = out["high"].rolling(cfg.trigger_lookback).max()
        out["lo_N"] = out["low"].rolling(cfg.trigger_lookback).min()
        out["vwap_distance"] = (out["close"] - out["vwap"]) / out["vwap"]
        out["ema_trend_strength"] = (out["ema_fast"] - out["ema_slow"]) / out["ema_slow"]

        returns = out["close"].pct_change()
        log_returns = np.log(out["close"] / out["close"].shift(1))
        out["realized_volatility_20"] = log_returns.rolling(20).std() * np.sqrt(252 * 390)
        out["return_1m"] = returns
        out["return_3m"] = out["close"].pct_change(3)
        out["return_5m"] = out["close"].pct_change(5)
        out["rolling_return_5m"] = returns.rolling(5).sum()
        out["rolling_return_15m"] = returns.rolling(15).sum()

        localized = out.index.tz_convert(cfg.tz) if out.index.tz is not None else out.index
        minutes = localized.hour * 60 + localized.minute
        start = pd.to_datetime(cfg.session_start).time()
        end = pd.to_datetime(cfg.session_end).time()
        session_start_min = start.hour * 60 + start.minute
        session_end_min = end.hour * 60 + end.minute
        session_length = max(session_end_min - session_start_min, 1)

        out["minute_of_day"] = minutes
        out["minutes_from_open"] = minutes - session_start_min
        out["minutes_to_close"] = session_end_min - minutes
        out["session_progress"] = np.clip((minutes - session_start_min) / session_length, 0, 1)
        times = localized.time
        out["in_session"] = ((times >= start) & (times <= end)).astype(int)
        return out


def add_indicators(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    return FeatureEngine(cfg).transform(df)
