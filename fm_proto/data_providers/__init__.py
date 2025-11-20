from .base import MarketDataProvider, MacroDataProvider
from .fred_provider import FredMacroDataProvider

# Try to import providers (some may have optional dependencies)
try:
    from .yfinance_provider import YFinanceMarketDataProvider
except ImportError:
    YFinanceMarketDataProvider = None

try:
    from .pandas_datareader_provider import PandasDataReaderProvider
except ImportError:
    PandasDataReaderProvider = None

__all__ = [
    "MarketDataProvider",
    "MacroDataProvider",
    "FredMacroDataProvider",
]

if YFinanceMarketDataProvider is not None:
    __all__.append("YFinanceMarketDataProvider")

if PandasDataReaderProvider is not None:
    __all__.append("PandasDataReaderProvider")
