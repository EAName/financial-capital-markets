"""Portfolio optimization and efficient frontier computation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .config import AppConfig
from .exceptions import OptimizationError, ValidationError


@dataclass
class PortfolioMetrics:
    """Portfolio performance metrics."""

    mean_return: float
    """Expected portfolio return."""
    std_dev: float
    """Portfolio volatility (standard deviation)."""
    weights: pd.Series
    """Asset weights in the portfolio."""


def build_portfolio_weights(
    app_cfg: AppConfig,
    returns: pd.DataFrame,
) -> pd.Series:
    """
    Build portfolio weights from configuration or use equal weights.

    Args:
        app_cfg: Application configuration
        returns: Returns DataFrame with available securities

    Returns:
        Series with normalized portfolio weights

    Raises:
        ValidationError: If weights are invalid or securities are missing
    """
    securities = list(app_cfg.universe.securities)
    if not securities:
        raise ValidationError("No securities specified in universe config")

    if app_cfg.portfolio.weights:
        weights_cfg: Dict[str, float] = app_cfg.portfolio.weights
        missing = [s for s in securities if s not in weights_cfg]
        if missing:
            raise ValidationError(f"Missing weights for securities: {missing}")
        weights = pd.Series(weights_cfg, index=securities, dtype=float)
    else:
        n = len(securities)
        if n == 0:
            raise ValidationError("No securities available for portfolio")
        weights = pd.Series(
            np.repeat(1.0 / n, n),
            index=securities,
            dtype=float,
        )

    # Normalize weights
    weight_sum = weights.sum()
    if abs(weight_sum) < 1e-10:
        raise ValidationError("Portfolio weights sum to zero")
    weights = weights / weight_sum

    # Filter to available securities
    available = returns.columns.intersection(securities)
    if len(available) == 0:
        raise ValidationError(
            f"None of the configured securities are available in returns data"
        )
    weights = weights.reindex(available).dropna()

    if weights.empty:
        raise ValidationError("No valid weights after filtering to available securities")

    return weights


def compute_portfolio_metrics(
    returns: pd.DataFrame,
    weights: pd.Series,
) -> PortfolioMetrics:
    """
    Compute portfolio return and risk metrics.

    Args:
        returns: Returns DataFrame
        weights: Portfolio weights Series

    Returns:
        PortfolioMetrics with mean return, volatility, and weights

    Raises:
        ValidationError: If inputs are invalid
    """
    if returns.empty:
        raise ValidationError("Returns DataFrame is empty")
    if weights.empty:
        raise ValidationError("Weights Series is empty")

    # Ensure weights match returns columns
    missing = set(weights.index) - set(returns.columns)
    if missing:
        raise ValidationError(f"Weights specified for missing assets: {missing}")

    returns = returns[weights.index]
    mu = returns.mean()
    cov = returns.cov()

    w = weights.values.reshape(-1, 1)
    port_mean = float(w.T @ mu.values.reshape(-1, 1))
    port_var = float(w.T @ cov.values @ w)
    port_std = float(np.sqrt(max(0, port_var)))  # Ensure non-negative

    return PortfolioMetrics(
        mean_return=port_mean,
        std_dev=port_std,
        weights=weights,
    )


def _solve_min_variance(
    mu: np.ndarray,
    cov: np.ndarray,
    target_return: float,
    allow_short: bool,
) -> Tuple[np.ndarray, float]:
    """
    Solve minimum variance portfolio for a given target return.

    Args:
        mu: Expected returns vector
        cov: Covariance matrix
        target_return: Target portfolio return
        allow_short: Whether to allow short selling

    Returns:
        Tuple of (optimal weights, optimal volatility)

    Raises:
        OptimizationError: If optimization fails
    """
    n = len(mu)
    if n == 0:
        raise OptimizationError("Cannot optimize empty portfolio")

    def port_var(w: np.ndarray) -> float:
        return float(w @ cov @ w)

    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        {"type": "eq", "fun": lambda w: float(w @ mu) - target_return},
    ]

    if allow_short:
        bounds = [(None, None)] * n
    else:
        bounds = [(0.0, 1.0)] * n

    w0 = np.repeat(1.0 / n, n)
    try:
        res = minimize(port_var, w0, bounds=bounds, constraints=constraints)
        if not res.success:
            raise OptimizationError(
                f"Optimization failed for target return {target_return:.4f}: {res.message}"
            )
    except Exception as e:
        raise OptimizationError(
            f"Optimization error for target return {target_return:.4f}: {e}"
        ) from e

    w_opt = res.x
    sigma_opt = np.sqrt(max(0, port_var(w_opt)))  # Ensure non-negative
    return w_opt, sigma_opt


def compute_efficient_frontier(
    returns: pd.DataFrame,
    num_points: int,
    allow_short: bool,
) -> pd.DataFrame:
    """
    Compute efficient frontier using Markowitz optimization.

    Args:
        returns: Returns DataFrame
        num_points: Number of points to compute on the frontier
        allow_short: Whether to allow short selling

    Returns:
        DataFrame with columns: target_return, volatility, and weights (w_asset)

    Raises:
        ValidationError: If inputs are invalid
        OptimizationError: If optimization consistently fails
    """
    if returns.empty:
        raise ValidationError("Returns DataFrame is empty")
    if num_points < 2:
        raise ValidationError(f"num_points must be at least 2, got {num_points}")

    mu = returns.mean().values
    cov = returns.cov().values
    assets = list(returns.columns)

    if len(assets) == 0:
        raise ValidationError("No assets in returns DataFrame")

    mu_min = mu.min()
    mu_max = mu.max()
    if mu_min == mu_max:
        raise ValidationError(
            "All assets have the same expected return, cannot compute efficient frontier"
        )

    target_returns = np.linspace(mu_min * 0.8, mu_max * 1.2, num_points)

    records = []
    failed_count = 0
    for target in target_returns:
        try:
            w_opt, sigma_opt = _solve_min_variance(mu, cov, target, allow_short)
            records.append(
                {
                    "target_return": float(target),
                    "volatility": float(sigma_opt),
                    **{f"w_{a}": float(w_opt[i]) for i, a in enumerate(assets)},
                }
            )
        except OptimizationError:
            failed_count += 1
            continue

    if len(records) == 0:
        raise OptimizationError(
            f"Failed to compute any points on efficient frontier ({failed_count} failures)"
        )

    if failed_count > num_points * 0.5:
        # Warn if more than 50% failed, but still return what we have
        import logging

        logger = logging.getLogger("fm_proto")
        logger.warning(
            f"Optimization failed for {failed_count}/{num_points} target returns"
        )

    frontier_df = pd.DataFrame.from_records(records)
    return frontier_df
