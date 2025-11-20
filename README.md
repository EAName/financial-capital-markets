# Financial Markets Analytics Library

A Python library for quantitative financial analysis, implementing modern portfolio theory and asset pricing models. This library provides tools for historical data analysis, risk metric computation, portfolio optimization using Markowitz mean-variance optimization, and Capital Asset Pricing Model (CAPM) calculations.

## Overview

This library implements core quantitative finance methodologies for security analysis and portfolio construction. It provides a modular architecture for data ingestion, risk assessment, and portfolio optimization, with support for multiple data providers and configurable analysis parameters.

## Features

- **Market Data Integration**: Historical price data retrieval from multiple sources via pandas-datareader
- **Macroeconomic Data Integration**: Economic indicators and risk-free rate data from Federal Reserve Economic Data (FRED) API
- **Risk Metrics Computation**: Beta, Sharpe ratio, volatility, and covariance calculations
- **Portfolio Optimization**: Efficient frontier computation using Markowitz mean-variance optimization
- **Asset Pricing Models**: CAPM-based expected return calculations
- **Reporting and Visualization**: Automated generation of CSV reports and efficient frontier visualizations

## Installation

### Prerequisites

- Python 3.10 or higher
- FRED API key for macroeconomic data access ([obtain here](https://fred.stlouisfed.org/docs/api/api_key.html))

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Environment Configuration

Create a `.env` file in the project root with your FRED API key:

```bash
cp .env.example .env
# Edit .env and add your FRED_API_KEY
```

Alternatively, set the environment variable:

```bash
export FRED_API_KEY=your_api_key_here
```

The API key can be provided via:
1. `.env` file (recommended for local development)
2. Environment variable `FRED_API_KEY`
3. Configuration file `api_key` field (not recommended for security)

## Quick Start

1. **Create a configuration file** (see `config/example_config.yaml`):

```yaml
universe:
  benchmark: "SPY"  # Market benchmark
  securities:
    - "AAPL"
    - "MSFT"
    - "GOOGL"

data:
  provider:
    name: "pandas_datareader"
    source: "stooq"  # Options: "stooq", "yahoo", "iex", "alpha_vantage"
    api_key: null
  macro_provider:
    name: "fred"
    api_key: null  # Read from FRED_API_KEY environment variable
  start_date: "2015-01-01"
  end_date: "2025-01-01"
  frequency: "M"  # Monthly: D, W, M, Q, A

risk_free:
  source: "fred"
  series: "DGS3MO"  # 3-month Treasury rate
  annualize: false

portfolio:
  weights:
    AAPL: 0.4
    MSFT: 0.3
    GOOGL: 0.3

markowitz:
  num_points: 40
  allow_short: false

capm:
  expected_market_return: 0.08

output:
  artifacts_dir: "artifacts"
```

2. **Execute the analysis**:

```bash
python -m fm_proto.cli --config config/example_config.yaml
```

3. **Review results**:
   - Console output with asset and portfolio metrics
   - `artifacts/asset_metrics.csv` - Detailed risk metrics for each asset
   - `artifacts/efficient_frontier.png` - Efficient frontier visualization

## Configuration

### Universe Configuration

- `benchmark`: Market benchmark ticker symbol
- `securities`: List of security ticker symbols to analyze

### Data Configuration

- `provider.name`: Market data provider ("pandas_datareader" or "yfinance")
- `provider.source`: Data source for pandas_datareader ("stooq", "yahoo", "iex", "alpha_vantage")
- `macro_provider.name`: Macroeconomic data provider ("fred")
- `start_date`: Analysis start date in ISO format (YYYY-MM-DD)
- `end_date`: Analysis end date in ISO format (YYYY-MM-DD)
- `frequency`: Data frequency - "D" (daily), "W" (weekly), "M" (monthly), "Q" (quarterly), "A" (annual)

### Risk-Free Rate Configuration

- `source`: Data source ("fred")
- `series`: FRED series identifier (e.g., "DGS3MO" for 3-month Treasury)
- `annualize`: Whether to annualize the rate

### Portfolio Configuration

- `weights`: Optional dictionary mapping ticker symbols to portfolio weights. If omitted, equal weights are applied.

### Markowitz Optimization Configuration

- `num_points`: Number of points to compute on the efficient frontier
- `allow_short`: Whether to permit short selling (negative portfolio weights)

### CAPM Configuration

- `expected_market_return`: Expected market return as decimal (e.g., 0.08 for 8%)

## Usage Examples

### Programmatic Analysis

```python
from fm_proto.config import load_config
from fm_proto.cli import run_from_config

cfg = load_config("config/example_config.yaml")
run_from_config(cfg)
```

### Custom Portfolio Weights

```yaml
portfolio:
  weights:
    AAPL: 0.5
    MSFT: 0.3
    GOOGL: 0.2
```

### Daily Frequency Analysis

```yaml
data:
  frequency: "D"  # Daily returns
```

### Short Selling Enabled

```yaml
markowitz:
  allow_short: true  # Allow negative portfolio weights
```

## API Reference

### Core Modules

- `fm_proto.config`: Configuration loading and validation
- `fm_proto.data_io`: Data fetching and provider management
- `fm_proto.data_providers`: Abstract interfaces and implementations for data providers
- `fm_proto.transforms`: Data transformations (returns, resampling, annualization)
- `fm_proto.risk_metrics`: Risk metric calculations (beta, Sharpe ratio, volatility)
- `fm_proto.portfolio`: Portfolio optimization and efficient frontier computation
- `fm_proto.capm_wacc`: CAPM and WACC calculations
- `fm_proto.reporting`: Output generation (CSV, plots, console)

### Key Functions

#### Risk Metrics

```python
from fm_proto.risk_metrics import compute_asset_risk_metrics

metrics = compute_asset_risk_metrics(
    returns=returns_df,
    market_col="SPY",
    risk_free_rate=0.02
)
```

#### Portfolio Optimization

```python
from fm_proto.portfolio import compute_efficient_frontier

frontier = compute_efficient_frontier(
    returns=returns_df,
    num_points=40,
    allow_short=False
)
```

#### CAPM Expected Return

```python
from fm_proto.capm_wacc import capm_expected_return

expected_return = capm_expected_return(
    risk_free_rate=0.02,
    beta=1.2,
    expected_market_return=0.08
)
```

## Data Providers

### Market Data Providers

- **pandas_datareader** (Recommended): Multi-source data provider
  - No API key required for Stooq or Yahoo Finance
  - Supports: `stooq`, `yahoo`, `iex`, `alpha_vantage`
  - Installation: `pip install pandas-datareader`
  - Configuration:
    ```yaml
    data:
      provider:
        name: "pandas_datareader"
        source: "stooq"  # or "yahoo"
        api_key: null
    ```

- **yfinance**: Alternative Yahoo Finance provider
  - No API key required
  - Supports most major exchanges
  - Installation: `pip install yfinance`

### Macroeconomic Data Providers

- **FRED**: Federal Reserve Economic Data
  - Requires free API key
  - Access to economic indicators, interest rates, and other macroeconomic series
  - Common series: DGS3MO (3-month Treasury), DGS10 (10-year Treasury)

## Output

The analysis generates:

1. **Console Summary**: Asset metrics, portfolio metrics, and risk-free rate
2. **CSV Report**: `artifacts/asset_metrics.csv` containing:
   - `mean_return`: Average return
   - `std_dev`: Volatility (standard deviation)
   - `beta`: Market sensitivity coefficient
   - `cov_with_market`: Covariance with market returns
   - `sharpe_ratio`: Risk-adjusted return metric
3. **Efficient Frontier Plot**: `artifacts/efficient_frontier.png`

## Error Handling

The library implements comprehensive error handling:

- **Configuration Validation**: Validates dates, ticker symbols, and portfolio weights
- **Data Quality Checks**: Ensures sufficient data points for statistical analysis
- **API Resilience**: Retry logic with exponential backoff for API failures
- **Clear Error Messages**: Actionable error messages for troubleshooting

## Development

### Running Tests

```bash
pytest tests/
```

### Code Quality

```bash
# Type checking
mypy fm_proto/

# Linting
ruff check fm_proto/
```

## Limitations

- Efficient frontier optimization may fail for certain return ranges
- No support for real-time data streaming
- Limited to historical analysis
- Market data availability depends on provider API status

## Contributing

Contributions are welcome. Areas for improvement include:

- Additional data providers
- Enhanced visualization capabilities
- Performance optimizations
- Extended risk metrics
- Alternative optimization methods

## License

Apache License 2.0

## Support

For issues and questions, please open an issue on the repository.
