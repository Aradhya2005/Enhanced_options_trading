"""Simple options contract selection interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import pandas as pd

from options_alpha.config import Config


@dataclass(frozen=True)
class OptionContract:
    symbol: str
    option_type: str
    strike: float
    expiration: str
    target_delta: float
    contracts: int


class ContractSelector(Protocol):
    def select(self, underlying_price: float, ts: pd.Timestamp, side: str) -> OptionContract:
        """Select an options contract for a signal."""


class AtmZeroDteContractSelector:
    """Phase 1 placeholder: ATM same-day call/put based on signal side."""

    def __init__(self, config: Config):
        self.config = config

    def select(self, underlying_price: float, ts: pd.Timestamp, side: str) -> OptionContract:
        option_type = "call" if side == "long" else "put"
        expiration = ts.tz_convert(self.config.tz).date() if ts.tz is not None else ts.date()
        return OptionContract(
            symbol=self.config.symbol,
            option_type=option_type,
            strike=float(underlying_price),
            expiration=str(expiration),
            target_delta=self.config.option_delta,
            contracts=self.config.contracts,
        )
