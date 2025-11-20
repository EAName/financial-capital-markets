"""pandas_datareader market data provider implementation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

import pandas as pd
import pandas_datareader.data as web

from .base import MarketDataProvider


@dataclass
class PandasDataReaderProvider(MarketDataProvider):
    """
    Market data provider using pandas_datareader.
    
    Supports multiple data sources:
    - 'yahoo' (default): Yahoo Finance
    - 'stooq': Stooq
    - 'iex': IEX Cloud (requires API key)
    - 'alpha_vantage': Alpha Vantage (requires API key)
    """

    source: str = "yahoo"
    """Data source: 'yahoo', 'stooq', 'iex', or 'alpha_vantage'"""
    
    api_key: str | None = None
    """API key for sources that require it (e.g., IEX, Alpha Vantage)"""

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
            Exception: If data download fails
        """
        if not tickers:
            return pd.DataFrame()

        # Fetch each ticker individually and combine
        price_dfs = []
        for ticker in tickers:
            try:
                if self.source == "yahoo":
                    # Yahoo Finance via pandas_datareader
                    data = web.DataReader(
                        ticker,
                        data_source=self.source,
                        start=start,
                        end=end,
                    )
                    # Use 'Adj Close' if available, otherwise 'Close'
                    if "Adj Close" in data.columns:
                        prices = data["Adj Close"]
                    else:
                        prices = data["Close"]
                elif self.source == "stooq":
                    # Stooq doesn't need API key
                    # Note: Stooq uses different ticker format (e.g., "AAPL.US" for US stocks)
                    # For indices, use format like "^GSPC" -> "SPX.US"
                    stooq_ticker = ticker
                    original_ticker = ticker  # Keep original for naming
                    if ticker.startswith("^"):
                        # Convert Yahoo-style indices to Stooq format
                        index_map = {
                            "^GSPC": "SPX.US",
                            "^DJI": "INDU.US",
                            "^IXIC": "COMP.US",
                        }
                        stooq_ticker = index_map.get(ticker, ticker.replace("^", "") + ".US")
                    elif "." not in ticker:
                        # Add .US suffix for US stocks
                        stooq_ticker = ticker + ".US"
                    
                    data = web.DataReader(
                        stooq_ticker,
                        data_source=self.source,
                        start=start,
                        end=end,
                    )
                    # Stooq uses 'Close' column
                    if "Close" in data.columns:
                        prices = data["Close"]
                    elif len(data.columns) > 0:
                        # Fallback to first column if Close not found
                        prices = data.iloc[:, 0]
                    else:
                        raise ValueError(f"No data columns found for {stooq_ticker}")
                    
                    # Use original ticker name for consistency
                    prices.name = original_ticker
                elif self.source == "iex" and self.api_key:
                    # IEX Cloud requires API key
                    data = web.DataReader(
                        ticker,
                        data_source=self.source,
                        start=start,
                        end=end,
                        api_key=self.api_key,
                    )
                    prices = data["close"]
                elif self.source == "alpha_vantage" and self.api_key:
                    # Alpha Vantage requires API key
                    data = web.DataReader(
                        ticker,
                        data_source=self.source,
                        start=start,
                        end=end,
                        api_key=self.api_key,
                    )
                    # Alpha Vantage returns different structure
                    if isinstance(data, pd.DataFrame):
                        prices = data["close"] if "close" in data.columns else data.iloc[:, 0]
                    else:
                        prices = data
                else:
                    raise ValueError(
                        f"Source '{self.source}' requires an API key. "
                        "Set api_key in provider config."
                    )

                prices.name = ticker
                price_dfs.append(prices)

            except Exception as e:
                # Log warning but continue with other tickers
                import warnings
                warnings.warn(
                    f"Failed to fetch data for {ticker} from {self.source}: {e}",
                    UserWarning,
                )
                continue

        if not price_dfs:
            return pd.DataFrame()

        # Combine into wide DataFrame
        prices_df = pd.concat(price_dfs, axis=1)
        prices_df = prices_df.sort_index()
        prices_df = prices_df.loc[
            (prices_df.index >= pd.to_datetime(start))
            & (prices_df.index <= pd.to_datetime(end))
        ]

        return prices_df

