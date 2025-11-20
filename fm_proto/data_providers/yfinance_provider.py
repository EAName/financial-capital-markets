"""yfinance market data provider implementation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

import pandas as pd
import yfinance as yf

from .base import MarketDataProvider


@dataclass
class YFinanceMarketDataProvider(MarketDataProvider):
    """Market data provider based on yfinance."""

    def get_price_history(
        self,
        tickers: Sequence[str],
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """
        Fetch adjusted close prices for given tickers.

        Args:
            tickers: Sequence of ticker symbols
            start: Start date
            end: End date

        Returns:
            DataFrame with adjusted close prices (Date x Tickers)

        Raises:
            Exception: If yfinance download fails
        """
        if not tickers:
            return pd.DataFrame()

        tickers_str = " ".join(tickers)
        data = yf.download(
            tickers=tickers_str,
            start=start,
            end=end,
            auto_adjust=True,
            progress=False,
        )

        if isinstance(data.columns, pd.MultiIndex):
            prices = data["Adj Close"].copy()
        else:
            prices = data["Adj Close"].to_frame(name=tickers[0])

        prices = prices.sort_index()
        prices = prices.loc[
            (prices.index >= pd.to_datetime(start))
            & (prices.index <= pd.to_datetime(end))
        ]
        return prices
