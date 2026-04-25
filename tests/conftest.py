from __future__ import annotations

import pandas as pd
import pytest

from options_alpha.config import Config


@pytest.fixture
def config() -> Config:
    return Config()


@pytest.fixture
def market_index() -> pd.DatetimeIndex:
    return pd.date_range("2025-01-02 09:30", periods=8, freq="1min", tz="US/Eastern")
