"""Tests for validation functions."""

import pytest
from datetime import datetime

from fm_proto.config import AppConfig, CapmConfig, DataConfig, MacroProviderConfig, MarkowitzConfig, MarketProviderConfig, OutputConfig, PortfolioConfig, RiskFreeConfig, UniverseConfig
from fm_proto.exceptions import ConfigurationError, DataQualityError, ValidationError
from fm_proto.validation import validate_config, validate_data_quality, validate_returns_for_analysis
import pandas as pd
import numpy as np


class TestConfigValidation:
    """Tests for configuration validation."""

    def test_valid_config(self):
        """Test validation passes for valid config."""
        cfg = AppConfig(
            universe=UniverseConfig(benchmark="^GSPC", securities=["AAPL"]),
            data=DataConfig(
                provider=MarketProviderConfig(name="yfinance"),
                macro_provider=MacroProviderConfig(name="fred", api_key="test"),
                start_date="2020-01-01",
                end_date="2023-01-01",
                frequency="M",
            ),
            risk_free=RiskFreeConfig(source="fred", series="DGS3MO"),
            portfolio=PortfolioConfig(),
            markowitz=MarkowitzConfig(),
            capm=CapmConfig(expected_market_return=0.08),
            output=OutputConfig(),
        )
        # Should not raise
        validate_config(cfg)

    def test_invalid_dates(self):
        """Test validation fails for invalid date range."""
        cfg = AppConfig(
            universe=UniverseConfig(benchmark="^GSPC", securities=["AAPL"]),
            data=DataConfig(
                provider=MarketProviderConfig(name="yfinance"),
                macro_provider=MacroProviderConfig(name="fred", api_key="test"),
                start_date="2023-01-01",
                end_date="2020-01-01",  # End before start
                frequency="M",
            ),
            risk_free=RiskFreeConfig(source="fred", series="DGS3MO"),
            portfolio=PortfolioConfig(),
            markowitz=MarkowitzConfig(),
            capm=CapmConfig(expected_market_return=0.08),
            output=OutputConfig(),
        )
        with pytest.raises(ConfigurationError, match="start_date must be before end_date"):
            validate_config(cfg)

    def test_invalid_frequency(self):
        """Test validation fails for invalid frequency."""
        cfg = AppConfig(
            universe=UniverseConfig(benchmark="^GSPC", securities=["AAPL"]),
            data=DataConfig(
                provider=MarketProviderConfig(name="yfinance"),
                macro_provider=MacroProviderConfig(name="fred", api_key="test"),
                start_date="2020-01-01",
                end_date="2023-01-01",
                frequency="X",  # Invalid
            ),
            risk_free=RiskFreeConfig(source="fred", series="DGS3MO"),
            portfolio=PortfolioConfig(),
            markowitz=MarkowitzConfig(),
            capm=CapmConfig(expected_market_return=0.08),
            output=OutputConfig(),
        )
        with pytest.raises(ConfigurationError, match="Invalid frequency"):
            validate_config(cfg)

    def test_invalid_portfolio_weights(self):
        """Test validation fails for invalid portfolio weights."""
        cfg = AppConfig(
            universe=UniverseConfig(benchmark="^GSPC", securities=["AAPL", "MSFT"]),
            data=DataConfig(
                provider=MarketProviderConfig(name="yfinance"),
                macro_provider=MacroProviderConfig(name="fred", api_key="test"),
                start_date="2020-01-01",
                end_date="2023-01-01",
                frequency="M",
            ),
            risk_free=RiskFreeConfig(source="fred", series="DGS3MO"),
            portfolio=PortfolioConfig(weights={"AAPL": 0.5, "MSFT": 0.3}),  # Sums to 0.8
            markowitz=MarkowitzConfig(),
            capm=CapmConfig(expected_market_return=0.08),
            output=OutputConfig(),
        )
        with pytest.raises(ConfigurationError, match="Portfolio weights must sum"):
            validate_config(cfg)


class TestDataQualityValidation:
    """Tests for data quality validation."""

    def test_valid_data(self):
        """Test validation passes for valid data."""
        dates = pd.date_range("2020-01-01", periods=100, freq="D")
        prices = pd.DataFrame(
            np.random.randn(100, 3).cumsum(axis=0) + 100,
            index=dates,
            columns=["AAPL", "MSFT", "GOOGL"],
        )
        returns = prices.pct_change().dropna()
        # Should not raise
        validate_data_quality(prices, returns)

    def test_empty_prices(self):
        """Test validation fails for empty prices."""
        prices = pd.DataFrame()
        returns = pd.DataFrame()
        with pytest.raises(DataQualityError, match="Price data is empty"):
            validate_data_quality(prices, returns)

    def test_insufficient_data(self):
        """Test validation fails for insufficient data."""
        dates = pd.date_range("2020-01-01", periods=10, freq="D")
        prices = pd.DataFrame(
            np.random.randn(10, 2),
            index=dates,
            columns=["AAPL", "MSFT"],
        )
        returns = prices.pct_change().dropna()
        with pytest.raises(DataQualityError, match="Insufficient"):
            validate_data_quality(prices, returns, min_observations=30)


class TestReturnsValidation:
    """Tests for returns validation."""

    def test_valid_returns(self):
        """Test validation passes for valid returns."""
        dates = pd.date_range("2020-01-01", periods=100, freq="D")
        returns = pd.DataFrame(
            np.random.randn(100, 3) * 0.01,
            index=dates,
            columns=["AAPL", "MSFT", "^GSPC"],
        )
        # Should not raise
        validate_returns_for_analysis(returns, "^GSPC")

    def test_missing_market_column(self):
        """Test validation fails for missing market column."""
        dates = pd.date_range("2020-01-01", periods=100, freq="D")
        returns = pd.DataFrame(
            np.random.randn(100, 2) * 0.01,
            index=dates,
            columns=["AAPL", "MSFT"],
        )
        with pytest.raises(ValidationError, match="Market column"):
            validate_returns_for_analysis(returns, "^GSPC")

