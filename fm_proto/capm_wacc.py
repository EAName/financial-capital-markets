"""CAPM and WACC calculations for financial analysis."""

from __future__ import annotations

from dataclasses import dataclass


def capm_expected_return(
    risk_free_rate: float,
    beta: float,
    expected_market_return: float,
) -> float:
    """
    Calculate expected return using Capital Asset Pricing Model (CAPM).

    Formula: E[R] = Rf + β * (E[Rm] - Rf)

    Args:
        risk_free_rate: Risk-free rate (as decimal, e.g., 0.02 for 2%)
        beta: Beta coefficient (asset's sensitivity to market)
        expected_market_return: Expected market return (as decimal)

    Returns:
        Expected return (as decimal)
    """
    return risk_free_rate + beta * (expected_market_return - risk_free_rate)


def sharpe_ratio(
    mean_return: float,
    std_dev: float,
    risk_free_rate: float,
) -> float:
    """
    Calculate Sharpe ratio (risk-adjusted return metric).

    Formula: (R - Rf) / σ

    Args:
        mean_return: Mean return (as decimal)
        std_dev: Standard deviation (volatility)
        risk_free_rate: Risk-free rate (as decimal)

    Returns:
        Sharpe ratio, or NaN if std_dev is zero
    """
    if std_dev == 0:
        return float("nan")
    return (mean_return - risk_free_rate) / std_dev


@dataclass
class WACCInputs:
    """Inputs for Weighted Average Cost of Capital calculation."""

    cost_of_equity: float
    """Cost of equity (as decimal)."""
    cost_of_debt: float
    """Cost of debt (as decimal)."""
    tax_rate: float
    """Corporate tax rate (as decimal, e.g., 0.21 for 21%)."""
    equity_value: float
    """Market value of equity."""
    debt_value: float
    """Market value of debt."""


def wacc(inputs: WACCInputs) -> float:
    """
    Calculate Weighted Average Cost of Capital (WACC).

    Formula: WACC = (E/V) * Re + (D/V) * Rd * (1 - Tc)

    Args:
        inputs: WACCInputs dataclass with all required values

    Returns:
        WACC (as decimal), or NaN if total value is zero
    """
    V = inputs.equity_value + inputs.debt_value
    if V == 0:
        return float("nan")
    return (
        (inputs.equity_value / V) * inputs.cost_of_equity
        + (inputs.debt_value / V) * inputs.cost_of_debt * (1.0 - inputs.tax_rate)
    )
