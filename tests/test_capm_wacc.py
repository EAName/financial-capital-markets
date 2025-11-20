"""Tests for CAPM and WACC calculations."""

import pytest

from fm_proto.capm_wacc import WACCInputs, capm_expected_return, sharpe_ratio, wacc


class TestCAPM:
    """Tests for CAPM expected return calculation."""

    def test_capm_basic(self):
        """Test basic CAPM calculation."""
        result = capm_expected_return(
            risk_free_rate=0.02,
            beta=1.2,
            expected_market_return=0.08,
        )
        expected = 0.02 + 1.2 * (0.08 - 0.02)
        assert result == pytest.approx(expected)

    def test_capm_risk_free_equals_market(self):
        """Test CAPM when risk-free equals market return."""
        result = capm_expected_return(
            risk_free_rate=0.05,
            beta=1.5,
            expected_market_return=0.05,
        )
        assert result == pytest.approx(0.05)

    def test_capm_beta_zero(self):
        """Test CAPM with zero beta (risk-free asset)."""
        result = capm_expected_return(
            risk_free_rate=0.02,
            beta=0.0,
            expected_market_return=0.08,
        )
        assert result == pytest.approx(0.02)


class TestSharpeRatio:
    """Tests for Sharpe ratio calculation."""

    def test_sharpe_basic(self):
        """Test basic Sharpe ratio calculation."""
        result = sharpe_ratio(
            mean_return=0.10,
            std_dev=0.15,
            risk_free_rate=0.02,
        )
        expected = (0.10 - 0.02) / 0.15
        assert result == pytest.approx(expected)

    def test_sharpe_zero_volatility(self):
        """Test Sharpe ratio with zero volatility."""
        result = sharpe_ratio(
            mean_return=0.10,
            std_dev=0.0,
            risk_free_rate=0.02,
        )
        assert result != result  # Should be NaN

    def test_sharpe_negative_excess(self):
        """Test Sharpe ratio with negative excess return."""
        result = sharpe_ratio(
            mean_return=0.01,
            std_dev=0.15,
            risk_free_rate=0.02,
        )
        assert result < 0


class TestWACC:
    """Tests for WACC calculation."""

    def test_wacc_basic(self):
        """Test basic WACC calculation."""
        inputs = WACCInputs(
            cost_of_equity=0.10,
            cost_of_debt=0.05,
            tax_rate=0.21,
            equity_value=100.0,
            debt_value=50.0,
        )
        result = wacc(inputs)
        # E/V = 100/150 = 2/3, D/V = 50/150 = 1/3
        # WACC = (2/3)*0.10 + (1/3)*0.05*(1-0.21)
        expected = (2/3) * 0.10 + (1/3) * 0.05 * 0.79
        assert result == pytest.approx(expected)

    def test_wacc_zero_value(self):
        """Test WACC with zero total value."""
        inputs = WACCInputs(
            cost_of_equity=0.10,
            cost_of_debt=0.05,
            tax_rate=0.21,
            equity_value=0.0,
            debt_value=0.0,
        )
        result = wacc(inputs)
        assert result != result  # Should be NaN

    def test_wacc_all_equity(self):
        """Test WACC with all equity financing."""
        inputs = WACCInputs(
            cost_of_equity=0.12,
            cost_of_debt=0.05,
            tax_rate=0.21,
            equity_value=100.0,
            debt_value=0.0,
        )
        result = wacc(inputs)
        assert result == pytest.approx(0.12)

