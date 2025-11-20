"""Command-line interface for fm_proto financial analytics."""

from __future__ import annotations

import argparse
import sys

from .capm_wacc import capm_expected_return
from .config import load_config, AppConfig
from .data_io import (
    build_market_data_provider,
    build_macro_data_provider,
    fetch_price_history,
    fetch_risk_free_series,
)
from .exceptions import (
    ConfigurationError,
    DataProviderError,
    DataQualityError,
    FMProtoError,
    OptimizationError,
    ValidationError,
)
from .logging_utils import setup_logging
from .portfolio import (
    build_portfolio_weights,
    compute_portfolio_metrics,
    compute_efficient_frontier,
)
from .reporting import (
    ensure_artifacts_dir,
    build_asset_metrics_table,
    plot_efficient_frontier,
    summarize_to_console,
)
from .risk_metrics import compute_asset_risk_metrics
from .transforms import compute_returns, resample_series_to_frequency
from .validation import validate_config, validate_data_quality, validate_returns_for_analysis


def run_from_config(cfg: AppConfig) -> None:
    """
    Run complete financial analysis pipeline from configuration.

    Args:
        cfg: Application configuration

    Raises:
        FMProtoError: Various errors during execution
    """
    logger = setup_logging()
    logger.info("Starting fm_proto run")

    # Validate configuration
    try:
        validate_config(cfg)
        logger.debug("Configuration validation passed")
    except ConfigurationError as e:
        logger.error("Configuration validation failed: %s", e)
        raise

    # Build data providers
    try:
        market_provider = build_market_data_provider(cfg.data.provider)
        macro_provider = build_macro_data_provider(cfg.data.macro_provider)
    except DataProviderError as e:
        logger.error("Failed to build data providers: %s", e)
        raise

    # Fetch and validate data
    logger.info("Fetching price history…")
    try:
        prices = fetch_price_history(cfg, market_provider)
        logger.info("Price history shape: %s", prices.shape)
    except (DataProviderError, ValueError) as e:
        logger.error("Failed to fetch price history: %s", e)
        raise

    logger.info("Computing returns…")
    try:
        returns = compute_returns(prices, frequency=cfg.data.frequency)
        logger.info("Returns shape: %s", returns.shape)
    except ValidationError as e:
        logger.error("Failed to compute returns: %s", e)
        raise

    # Validate data quality
    try:
        validate_data_quality(prices, returns)
        logger.debug("Data quality validation passed")
    except DataQualityError as e:
        logger.error("Data quality validation failed: %s", e)
        raise

    # Fetch risk-free rate
    logger.info("Fetching risk-free series…")
    try:
        rf_raw = fetch_risk_free_series(cfg, macro_provider)
        rf_resampled = resample_series_to_frequency(rf_raw, cfg.data.frequency)
        rf_aligned = rf_resampled.reindex(returns.index).ffill().bfill()
        rf_mean = float(rf_aligned.mean())
        logger.info("Average risk-free rate over sample: %.4f", rf_mean)
    except (DataProviderError, ValueError, ValidationError) as e:
        logger.error("Failed to fetch risk-free series: %s", e)
        raise

    # Compute risk metrics
    market_col = cfg.universe.benchmark
    try:
        validate_returns_for_analysis(returns, market_col)
        asset_metrics = compute_asset_risk_metrics(
            returns=returns,
            market_col=market_col,
            risk_free_rate=rf_mean,
        )
    except (ValidationError, DataQualityError) as e:
        logger.error("Failed to compute risk metrics: %s", e)
        raise

    # Compute CAPM expected returns
    expected_mkt_return = cfg.capm.expected_market_return
    for name, m in asset_metrics.items():
        if name == market_col:
            continue
        er_capm = capm_expected_return(
            risk_free_rate=rf_mean,
            beta=m.beta,
            expected_market_return=expected_mkt_return,
        )
        logger.info(
            "CAPM expected return for %s: %.4f (beta=%.3f)",
            name,
            er_capm,
            m.beta,
        )

    # Build portfolio
    logger.info("Building portfolio weights…")
    asset_returns = returns[[s for s in cfg.universe.securities if s in returns.columns]]
    if asset_returns.empty:
        logger.error("No asset returns available for portfolio construction")
        raise ValidationError("No asset returns available after filtering")

    try:
        weights = build_portfolio_weights(cfg, asset_returns)
        portfolio_metrics = compute_portfolio_metrics(asset_returns, weights)
    except ValidationError as e:
        logger.error("Failed to build portfolio: %s", e)
        raise

    # Compute efficient frontier
    logger.info("Computing efficient frontier…")
    try:
        frontier = compute_efficient_frontier(
            returns=asset_returns,
            num_points=cfg.markowitz.num_points,
            allow_short=cfg.markowitz.allow_short,
        )
        logger.info("Computed %d points on efficient frontier", len(frontier))
    except (ValidationError, OptimizationError) as e:
        logger.error("Failed to compute efficient frontier: %s", e)
        raise

    # Generate outputs
    artifacts_dir = ensure_artifacts_dir(cfg.output.artifacts_dir)
    asset_table = build_asset_metrics_table(asset_metrics)
    asset_table_path = artifacts_dir / "asset_metrics.csv"
    asset_table.to_csv(asset_table_path, index=True)

    frontier_path = plot_efficient_frontier(
        frontier=frontier,
        risk_free_rate=rf_mean,
        artifacts_dir=artifacts_dir,
    )

    summarize_to_console(
        asset_table=asset_table,
        portfolio_metrics=portfolio_metrics,
        risk_free_rate=rf_mean,
    )

    logger.info("Saved asset metrics to %s", asset_table_path)
    logger.info("Saved efficient frontier plot to %s", frontier_path)
    logger.info("fm_proto run complete")


def main() -> None:
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Financial Markets & Capital prototype analytics CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --config config/example_config.yaml
  %(prog)s -c my_config.yaml
        """,
    )
    parser.add_argument(
        "--config",
        "-c",
        required=True,
        help="Path to YAML config file",
    )
    args = parser.parse_args()

    try:
        cfg = load_config(args.config)
        run_from_config(cfg)
    except FileNotFoundError as e:
        print(f"Error: Configuration file not found: {e}", file=sys.stderr)
        sys.exit(1)
    except ConfigurationError as e:
        print(f"Configuration Error: {e}", file=sys.stderr)
        sys.exit(1)
    except (DataProviderError, DataQualityError, ValidationError) as e:
        print(f"Data Error: {e}", file=sys.stderr)
        sys.exit(1)
    except OptimizationError as e:
        print(f"Optimization Error: {e}", file=sys.stderr)
        sys.exit(1)
    except FMProtoError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
