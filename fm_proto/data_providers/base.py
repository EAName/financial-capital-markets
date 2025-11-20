from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Sequence

import pandas as pd


class MarketDataProvider(ABC):
    """Abstract interface for market data."""

    @abstractmethod
    def get_price_history(
        self,
        tickers: Sequence[str],
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """Return wide DataFrame of prices (Date x Tickers)."""
        raise NotImplementedError


class MacroDataProvider(ABC):
    """Abstract interface for macro / risk-free data."""

    @abstractmethod
    def get_series(
        self,
        series_id: str,
        start: datetime,
        end: datetime,
    ) -> pd.Series:
        """Return Series of macro data with DatetimeIndex."""
        raise NotImplementedError
