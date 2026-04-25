"""Market data loaders for research workflows."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

import pandas as pd

REQUIRED_COLUMNS = ["open", "high", "low", "close", "volume"]


def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    column_mapping = {
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
        "OPEN": "open",
        "HIGH": "high",
        "LOW": "low",
        "CLOSE": "close",
        "VOLUME": "volume",
    }
    out = df.rename(columns=column_mapping)
    missing = [column for column in REQUIRED_COLUMNS if column not in out.columns]
    if missing:
        raise ValueError(f"Missing required OHLCV columns: {missing}")
    return out[REQUIRED_COLUMNS].sort_index()


def load_csv_data(file_path: Union[str, Path], datetime_col: Optional[str] = None) -> pd.DataFrame:
    df = pd.read_csv(file_path)
    if datetime_col is None:
        for candidate in ["datetime", "timestamp", "time", "date", "Date", "Datetime"]:
            if candidate in df.columns:
                datetime_col = candidate
                break
    if datetime_col and datetime_col in df.columns:
        df["datetime"] = pd.to_datetime(df[datetime_col])
        df = df.set_index("datetime")
        if datetime_col != "datetime":
            df = df.drop(columns=[datetime_col])
    else:
        df.index = pd.to_datetime(df.index)
    return normalize_ohlcv(df)


def load_yahoo_data(symbol: str, period: str = "5d", interval: str = "1m") -> pd.DataFrame:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise ImportError("yfinance is required for Yahoo Finance data") from exc

    df = yf.Ticker(symbol).history(period=period, interval=interval)
    if df.empty:
        raise ValueError(f"No data returned for {symbol}")
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    return normalize_ohlcv(df)
