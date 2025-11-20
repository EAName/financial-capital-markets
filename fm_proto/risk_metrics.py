"""Risk metrics computation for financial assets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np
import pandas as pd

from .exceptions import ValidationError


@dataclass
class AssetRiskMetrics:
    """Risk metrics for a single asset."""

    mean_return: float
    """Average return over the period."""
    std_dev: float
    """Volatility (standard deviation of returns)."""
    beta: float
    """Beta coefficient (sensitivity to market)."""
    cov_with_market: float
    """Covariance with market returns."""
    sharpe_ratio: float | None = None
    """Sharpe ratio (risk-adjusted return). None if risk-free rate not provided."""


def compute_asset_risk_metrics(
    returns: pd.DataFrame,
    market_col: str,
    risk_free_rate: float | None = None,
) -> Dict[str, AssetRiskMetrics]:
    """
    Compute risk metrics for all assets in returns DataFrame.

    Args:
        returns: Returns DataFrame with assets as columns
        market_col: Name of market benchmark column
        risk_free_rate: Optional risk-free rate for Sharpe ratio calculation

    Returns:
        Dictionary mapping asset names to AssetRiskMetrics

    Raises:
        ValidationError: If market column is missing or data is insufficient
    """
    if returns.empty:
        raise ValidationError("Returns DataFrame is empty")
    if market_col not in returns.columns:
        raise ValidationError(
            f"Market column '{market_col}' not found in returns DataFrame. "
            f"Available columns: {list(returns.columns)}"
        )

    metrics: Dict[str, AssetRiskMetrics] = {}
    r_m = returns[market_col].dropna()

    if len(r_m) < 2:
        raise ValidationError(
            f"Insufficient market return data: {len(r_m)} observations, need at least 2"
        )

    var_m = np.var(r_m, ddof=1)
    if var_m == 0:
        raise ValidationError("Market returns have zero variance, cannot compute beta")

    for col in returns.columns:
        r_i = returns[col].dropna()
        aligned = pd.concat([r_i, r_m], axis=1, join="inner").dropna()

        if aligned.empty:
            continue

        if len(aligned) < 2:
            continue  # Skip assets with insufficient overlapping data

        r_i_aligned = aligned.iloc[:, 0]
        r_m_aligned = aligned.iloc[:, 1]

        mean_ret = r_i_aligned.mean()
        std_dev = r_i_aligned.std(ddof=1)
        cov_im = np.cov(r_i_aligned, r_m_aligned, ddof=1)[0, 1]
        beta = cov_im / var_m if var_m != 0 else float("nan")

        sharpe = None
        if risk_free_rate is not None:
            excess = mean_ret - risk_free_rate
            sharpe = excess / std_dev if std_dev != 0 else float("nan")

        metrics[col] = AssetRiskMetrics(
            mean_return=mean_ret,
            std_dev=std_dev,
            beta=beta,
            cov_with_market=cov_im,
            sharpe_ratio=sharpe,
        )

    if not metrics:
        raise ValidationError(
            "No valid risk metrics computed. Check data quality and alignment."
        )

    return metrics
