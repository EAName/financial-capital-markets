"""Input validation utilities for fm_proto."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

import pandas as pd

from .config import AppConfig
from .exceptions import ConfigurationError, DataQualityError, ValidationError

if TYPE_CHECKING:
    pass


def validate_config(cfg: AppConfig) -> None:
    """
    Validate configuration for common errors.

    Args:
        cfg: Application configuration to validate

    Raises:
        ConfigurationError: If configuration is invalid
    """
    errors = []

    # Validate dates
    try:
        start = datetime.fromisoformat(cfg.data.start_date)
        end = datetime.fromisoformat(cfg.data.end_date)
    except ValueError as e:
        errors.append(f"Invalid date format: {e}")
    else:
        if start >= end:
            errors.append("start_date must be before end_date")
        if end > datetime.now():
            errors.append("end_date cannot be in the future")

    # Validate frequency
    valid_frequencies = {"D", "W", "M", "Q", "A"}
    if cfg.data.frequency not in valid_frequencies:
        errors.append(
            f"Invalid frequency '{cfg.data.frequency}'. Must be one of: {valid_frequencies}"
        )

    # Validate universe
    if not cfg.universe.benchmark:
        errors.append("benchmark must be specified")
    if not cfg.universe.securities:
        errors.append("At least one security must be specified")
    if cfg.universe.benchmark in cfg.universe.securities:
        errors.append("benchmark should not be in securities list")

    # Validate portfolio weights
    if cfg.portfolio.weights:
        total_weight = sum(cfg.portfolio.weights.values())
        if abs(total_weight - 1.0) > 0.01:  # Allow small floating point errors
            errors.append(
                f"Portfolio weights must sum to 1.0, got {total_weight:.4f}"
            )
        negative_weights = [k for k, v in cfg.portfolio.weights.items() if v < 0]
        if negative_weights and not cfg.markowitz.allow_short:
            errors.append(
                f"Negative weights found for {negative_weights} but allow_short is False"
            )

    # Validate CAPM
    if cfg.capm.expected_market_return <= 0:
        errors.append("expected_market_return must be positive")

    # Validate markowitz
    if cfg.markowitz.num_points < 2:
        errors.append("num_points must be at least 2")

    if errors:
        raise ConfigurationError(f"Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors))


def validate_data_quality(
    prices: pd.DataFrame,
    returns: pd.DataFrame,
    min_observations: int = 30,
) -> None:
    """
    Validate data quality for analysis.

    Args:
        prices: Price DataFrame
        returns: Returns DataFrame
        min_observations: Minimum number of observations required

    Raises:
        DataQualityError: If data quality is insufficient
    """
    errors = []

    if prices.empty:
        errors.append("Price data is empty")
    elif len(prices) < min_observations:
        errors.append(
            f"Insufficient price data: {len(prices)} observations, need at least {min_observations}"
        )

    if returns.empty:
        errors.append("Returns data is empty")
    elif len(returns) < min_observations:
        errors.append(
            f"Insufficient returns data: {len(returns)} observations, need at least {min_observations}"
        )

    # Check for too many missing values
    if not prices.empty:
        missing_pct = prices.isna().sum().sum() / (len(prices) * len(prices.columns))
        if missing_pct > 0.5:
            errors.append(
                f"Too many missing values in price data: {missing_pct:.1%}"
            )

    if not returns.empty:
        missing_pct = returns.isna().sum().sum() / (len(returns) * len(returns.columns))
        if missing_pct > 0.5:
            errors.append(
                f"Too many missing values in returns data: {missing_pct:.1%}"
            )

    if errors:
        raise DataQualityError(f"Data quality validation failed:\n" + "\n".join(f"  - {e}" for e in errors))


def validate_returns_for_analysis(
    returns: pd.DataFrame,
    market_col: str,
    min_observations: int = 30,
) -> None:
    """
    Validate returns DataFrame for risk metrics computation.

    Args:
        returns: Returns DataFrame
        market_col: Name of market benchmark column
        min_observations: Minimum number of observations required

    Raises:
        ValidationError: If returns are invalid for analysis
    """
    errors = []

    if returns.empty:
        errors.append("Returns DataFrame is empty")

    if market_col not in returns.columns:
        errors.append(f"Market column '{market_col}' not found in returns")

    if not returns.empty and market_col in returns.columns:
        market_returns = returns[market_col].dropna()
        if len(market_returns) < min_observations:
            errors.append(
                f"Insufficient market return data: {len(market_returns)} observations, need at least {min_observations}"
            )

    if errors:
        raise ValidationError(f"Returns validation failed:\n" + "\n".join(f"  - {e}" for e in errors))


def validate_portfolio_weights(
    weights: pd.Series,
    returns_columns: pd.Index,
    tolerance: float = 0.01,
) -> None:
    """
    Validate portfolio weights.

    Args:
        weights: Portfolio weights Series
        returns_columns: Available columns in returns DataFrame
        tolerance: Tolerance for weight sum validation

    Raises:
        ValidationError: If weights are invalid
    """
    errors = []

    if weights.empty:
        errors.append("Portfolio weights are empty")

    if not weights.empty:
        weight_sum = weights.sum()
        if abs(weight_sum - 1.0) > tolerance:
            errors.append(
                f"Weights must sum to 1.0, got {weight_sum:.4f}"
            )

        missing_assets = set(weights.index) - set(returns_columns)
        if missing_assets:
            errors.append(
                f"Weights specified for assets not in returns: {missing_assets}"
            )

    if errors:
        raise ValidationError(f"Weights validation failed:\n" + "\n".join(f"  - {e}" for e in errors))

