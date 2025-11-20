"""
fm_proto: Financial Markets prototype analytics library.

Provides:
- Data ingestion (market + macro)
- Return and risk metrics
- Portfolio analytics and efficient frontier
- CAPM / WACC utilities
- Simple CLI for running end-to-end analyses
"""

# Import exceptions first (no dependencies)
from .exceptions import (
    ConfigurationError,
    DataProviderError,
    DataQualityError,
    FMProtoError,
    OptimizationError,
    ValidationError,
)

# Import core modules (may have optional dependencies)
try:
    from . import (
        capm_wacc,
        config,
        data_io,
        portfolio,
        reporting,
        risk_metrics,
        transforms,
    )
except ImportError as e:
    # If data providers can't be imported, that's okay for basic usage
    import warnings
    warnings.warn(
        f"Some modules could not be imported (missing dependencies?): {e}",
        ImportWarning,
    )

__all__ = [
    # Modules
    "config",
    "data_io",
    "transforms",
    "risk_metrics",
    "portfolio",
    "capm_wacc",
    "reporting",
    # Exceptions
    "FMProtoError",
    "ConfigurationError",
    "DataProviderError",
    "DataQualityError",
    "ValidationError",
    "OptimizationError",
]
