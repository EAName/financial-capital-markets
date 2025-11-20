"""Data I/O utilities for fetching market and macro data."""

from __future__ import annotations

import os
from datetime import datetime
from functools import wraps
from pathlib import Path
from time import sleep
from typing import Callable, TypeVar

import pandas as pd

from .config import AppConfig, MarketProviderConfig, MacroProviderConfig
from .data_providers import (
    MarketDataProvider,
    MacroDataProvider,
    FredMacroDataProvider,
)
from .exceptions import DataProviderError

# Try to load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Load .env file from project root (two levels up from fm_proto/data_io.py)
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    # python-dotenv not installed, skip .env loading
    pass

# Try to import optional providers
try:
    from .data_providers import YFinanceMarketDataProvider
except ImportError:
    YFinanceMarketDataProvider = None

try:
    from .data_providers import PandasDataReaderProvider
except ImportError:
    PandasDataReaderProvider = None

T = TypeVar("T")


def retry_on_failure(max_attempts: int = 3, backoff: float = 1.0):
    """
    Decorator to retry function calls on failure.

    Args:
        max_attempts: Maximum number of retry attempts
        backoff: Backoff multiplier for wait time between retries

    Returns:
        Decorator function
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception = None
            wait_time = backoff

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        sleep(wait_time)
                        wait_time *= backoff
                    else:
                        raise DataProviderError(
                            f"Failed after {max_attempts} attempts: {e}"
                        ) from e

            # Should never reach here, but for type checking
            if last_exception:
                raise DataProviderError("Unexpected retry failure") from last_exception
            raise DataProviderError("Unexpected retry failure")

        return wrapper

    return decorator


def build_market_data_provider(cfg: MarketProviderConfig) -> MarketDataProvider:
    """
    Build a market data provider from configuration.

    Args:
        cfg: Market provider configuration

    Returns:
        MarketDataProvider instance

    Raises:
        DataProviderError: If provider name is unsupported or dependencies missing
    """
    name = cfg.name.lower()
    
    if name == "yfinance":
        if YFinanceMarketDataProvider is None:
            raise DataProviderError(
                "yfinance provider requires 'yfinance' package. "
                "Install with: pip install yfinance\n"
                "Or use 'pandas_datareader' provider instead."
            )
        return YFinanceMarketDataProvider()
    
    elif name == "pandas_datareader" or name == "pdr":
        if PandasDataReaderProvider is None:
            raise DataProviderError(
                "pandas_datareader provider requires 'pandas-datareader' package. "
                "Install with: pip install pandas-datareader"
            )
        # Default to Yahoo Finance source
        source = getattr(cfg, "source", "yahoo") or "yahoo"
        return PandasDataReaderProvider(source=source, api_key=cfg.api_key)
    
    raise DataProviderError(
        f"Unsupported market data provider: {cfg.name}. "
        "Supported providers: 'yfinance', 'pandas_datareader'"
    )


def build_macro_data_provider(cfg: MacroProviderConfig) -> MacroDataProvider:
    """
    Build a macro data provider from configuration.

    Args:
        cfg: Macro provider configuration

    Returns:
        MacroDataProvider instance

    Raises:
        DataProviderError: If provider name is unsupported or API key is missing
    """
    name = cfg.name.lower()
    if name == "fred":
        # Try to get API key from config, environment variable, or .env file
        api_key = cfg.api_key or os.getenv("FRED_API_KEY")
        if not api_key:
            raise DataProviderError(
                "FRED macro provider requires an API key. "
                "Set it in config file, environment variable FRED_API_KEY, or .env file"
            )
        return FredMacroDataProvider(api_key=api_key)
    raise DataProviderError(f"Unsupported macro data provider: {cfg.name}")


@retry_on_failure(max_attempts=3, backoff=2.0)
def fetch_price_history(
    app_cfg: AppConfig,
    market_provider: MarketDataProvider,
) -> pd.DataFrame:
    """
    Fetch price history for configured securities.

    Args:
        app_cfg: Application configuration
        market_provider: Market data provider instance

    Returns:
        DataFrame with price history (Date x Tickers)

    Raises:
        DataProviderError: If data fetching fails
        ValueError: If date parsing fails
    """
    try:
        start = datetime.fromisoformat(app_cfg.data.start_date)
        end = datetime.fromisoformat(app_cfg.data.end_date)
    except ValueError as e:
        raise ValueError(f"Invalid date format in configuration: {e}") from e

    tickers = [app_cfg.universe.benchmark] + list(app_cfg.universe.securities)
    if not tickers:
        raise DataProviderError("No tickers specified in configuration")

    try:
        prices = market_provider.get_price_history(tickers, start, end)
    except Exception as e:
        raise DataProviderError(f"Failed to fetch price history: {e}") from e

    if prices.empty:
        raise DataProviderError(
            f"No price data retrieved for tickers: {tickers}"
        )

    prices = prices.dropna(how="all")
    if prices.empty:
        raise DataProviderError("All price data is missing after cleaning")

    return prices


@retry_on_failure(max_attempts=3, backoff=2.0)
def fetch_risk_free_series(
    app_cfg: AppConfig,
    macro_provider: MacroDataProvider,
) -> pd.Series:
    """
    Fetch risk-free rate series from macro data provider.

    Args:
        app_cfg: Application configuration
        macro_provider: Macro data provider instance

    Returns:
        Series with risk-free rates (as decimals, not percentages)

    Raises:
        DataProviderError: If data fetching fails
        ValueError: If date parsing fails
    """
    try:
        start = datetime.fromisoformat(app_cfg.data.start_date)
        end = datetime.fromisoformat(app_cfg.data.end_date)
    except ValueError as e:
        raise ValueError(f"Invalid date format in configuration: {e}") from e

    series_id = app_cfg.risk_free.series
    if not series_id:
        raise DataProviderError("Risk-free series ID not specified")

    try:
        raw = macro_provider.get_series(series_id, start, end)
    except Exception as e:
        raise DataProviderError(
            f"Failed to fetch risk-free series '{series_id}': {e}"
        ) from e

    if raw.empty:
        raise DataProviderError(
            f"No data retrieved for risk-free series '{series_id}'"
        )

    # Convert from percentage to decimal
    rf = raw / 100.0
    return rf
