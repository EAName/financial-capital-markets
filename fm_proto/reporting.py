"""Reporting and visualization utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import matplotlib.pyplot as plt
import pandas as pd

from .risk_metrics import AssetRiskMetrics
from .portfolio import PortfolioMetrics


def ensure_artifacts_dir(path: str | Path) -> Path:
    """
    Ensure artifacts directory exists, creating if necessary.

    Args:
        path: Path to artifacts directory

    Returns:
        Path object for artifacts directory
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def build_asset_metrics_table(
    asset_metrics: Dict[str, AssetRiskMetrics],
) -> pd.DataFrame:
    """
    Build DataFrame from asset risk metrics.

    Args:
        asset_metrics: Dictionary mapping asset names to AssetRiskMetrics

    Returns:
        DataFrame with asset metrics, indexed by asset name
    """
    records = []
    for name, m in asset_metrics.items():
        records.append(
            {
                "asset": name,
                "mean_return": m.mean_return,
                "std_dev": m.std_dev,
                "beta": m.beta,
                "cov_with_market": m.cov_with_market,
                "sharpe_ratio": m.sharpe_ratio,
            }
        )
    df = pd.DataFrame.from_records(records).set_index("asset")
    return df


def plot_efficient_frontier(
    frontier: pd.DataFrame,
    risk_free_rate: float | None,
    artifacts_dir: Path,
    filename: str = "efficient_frontier.png",
) -> Path:
    """
    Plot efficient frontier and save to file.

    Args:
        frontier: DataFrame with efficient frontier points (volatility, target_return)
        risk_free_rate: Optional risk-free rate to display
        artifacts_dir: Directory to save plot
        filename: Output filename

    Returns:
        Path to saved plot file
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(frontier["volatility"], frontier["target_return"], label="Frontier", s=20)

    if risk_free_rate is not None:
        ax.axhline(y=risk_free_rate, linestyle="--", label="Risk-free rate", color="gray")

    ax.set_xlabel("Volatility (std dev)")
    ax.set_ylabel("Expected return")
    ax.set_title("Efficient Frontier")
    ax.legend()
    ax.grid(True, alpha=0.3)

    out_path = artifacts_dir / filename
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def summarize_to_console(
    asset_table: pd.DataFrame,
    portfolio_metrics: PortfolioMetrics,
    risk_free_rate: float | None,
) -> None:
    """
    Print summary of analysis results to console.

    Args:
        asset_table: DataFrame with asset metrics
        portfolio_metrics: Portfolio performance metrics
        risk_free_rate: Average risk-free rate over period
    """
    print("\n=== Asset Metrics ===")
    print(asset_table.round(4))

    print("\n=== Portfolio Metrics ===")
    print(f"Mean return: {portfolio_metrics.mean_return:.4f}")
    print(f"Std dev:     {portfolio_metrics.std_dev:.4f}")
    print("\nWeights:")
    print(portfolio_metrics.weights.round(4))

    if risk_free_rate is not None:
        print(f"\nRisk-free rate (average over period): {risk_free_rate:.4f}")
