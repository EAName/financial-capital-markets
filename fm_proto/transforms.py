"""Data transformation utilities for financial time series."""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd

from .exceptions import ValidationError

Frequency = Literal["D", "W", "M", "Q", "A"]


def compute_returns(
    prices: pd.DataFrame,
    frequency: Frequency = "M",
) -> pd.DataFrame:
    """
    Compute returns from price data with optional resampling.

    Args:
        prices: Price DataFrame with DatetimeIndex
        frequency: Target frequency for resampling ("D", "W", "M", "Q", "A")

    Returns:
        DataFrame of returns (percentage changes)

    Raises:
        ValidationError: If prices DataFrame is empty
    """
    if prices.empty:
        raise ValidationError("Price DataFrame is empty")

    prices = prices.sort_index()
    if frequency != "D":
        prices = prices.resample(frequency).last()
    returns = prices.pct_change().dropna(how="all")

    if returns.empty:
        raise ValidationError("Computed returns DataFrame is empty after processing")

    return returns


def resample_series_to_frequency(
    series: pd.Series,
    frequency: Frequency = "M",
) -> pd.Series:
    """
    Resample a time series to target frequency.

    Args:
        series: Time series with DatetimeIndex
        frequency: Target frequency ("D", "W", "M", "Q", "A")

    Returns:
        Resampled Series

    Raises:
        ValidationError: If series is empty
    """
    if series.empty:
        raise ValidationError("Series is empty")

    series = series.sort_index()
    if frequency != "D":
        series = series.resample(frequency).last()
    return series


def annualization_factor(frequency: Frequency) -> int:
    """
    Get annualization factor for a given frequency.

    Args:
        frequency: Data frequency ("D", "W", "M", "Q", "A")

    Returns:
        Number of periods per year
    """
    mapping = {"D": 252, "W": 52, "M": 12, "Q": 4, "A": 1}
    return mapping.get(frequency, 12)


def annualize(
    mean_returns: pd.Series,
    volatilities: pd.Series,
    frequency: Frequency,
) -> tuple[pd.Series, pd.Series]:
    """
    Annualize mean returns and volatilities.

    Args:
        mean_returns: Mean returns (as decimals)
        volatilities: Volatilities (standard deviations)
        frequency: Original data frequency

    Returns:
        Tuple of (annualized_mean_returns, annualized_volatilities)
    """
    periods = annualization_factor(frequency)
    mu_annual = (1.0 + mean_returns) ** periods - 1.0
    vol_annual = volatilities * np.sqrt(periods)
    return mu_annual, vol_annual
