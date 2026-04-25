"""Strategy interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

import pandas as pd

from options_alpha.types import Signal


class Strategy(ABC):
    """Base class for research strategies."""

    @abstractmethod
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return a feature-enriched market dataframe."""

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> Sequence[Signal]:
        """Return timestamped entry signals."""
