"""Pytest configuration and fixtures."""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from fm_proto.config import (
    AppConfig,
    CapmConfig,
    DataConfig,
    MacroProviderConfig,
    MarkowitzConfig,
    MarketProviderConfig,
    OutputConfig,
    PortfolioConfig,
    RiskFreeConfig,
    UniverseConfig,
)


@pytest.fixture
def sample_config():
    """Create a sample AppConfig for testing."""
    return AppConfig(
        universe=UniverseConfig(
            benchmark="^GSPC",
            securities=["AAPL", "MSFT", "GOOGL"],
        ),
        data=DataConfig(
            provider=MarketProviderConfig(name="yfinance"),
            macro_provider=MacroProviderConfig(name="fred", api_key="test_key"),
            start_date="2020-01-01",
            end_date="2023-01-01",
            frequency="M",
        ),
        risk_free=RiskFreeConfig(source="fred", series="DGS3MO"),
        portfolio=PortfolioConfig(weights={"AAPL": 0.4, "MSFT": 0.3, "GOOGL": 0.3}),
        markowitz=MarkowitzConfig(num_points=20, allow_short=False),
        capm=CapmConfig(expected_market_return=0.08),
        output=OutputConfig(artifacts_dir="test_artifacts"),
    )


@pytest.fixture
def sample_prices():
    """Create sample price data."""
    dates = pd.date_range("2020-01-01", periods=100, freq="D")
    np.random.seed(42)
    prices = pd.DataFrame(
        np.random.randn(100, 3).cumsum(axis=0) + 100,
        index=dates,
        columns=["AAPL", "MSFT", "^GSPC"],
    )
    return prices


@pytest.fixture
def sample_returns(sample_prices):
    """Create sample returns data."""
    return sample_prices.pct_change().dropna()


@pytest.fixture
def sample_risk_free_series():
    """Create sample risk-free rate series."""
    dates = pd.date_range("2020-01-01", periods=100, freq="D")
    rates = pd.Series(
        np.random.uniform(0.01, 0.03, 100),
        index=dates,
        name="DGS3MO",
    )
    return rates / 100.0  # Convert to decimal

