"""Custom exceptions for fm_proto."""

from __future__ import annotations


class FMProtoError(Exception):
    """Base exception for fm_proto errors."""

    pass


class ConfigurationError(FMProtoError):
    """Raised when configuration is invalid."""

    pass


class DataProviderError(FMProtoError):
    """Raised when data provider operations fail."""

    pass


class DataQualityError(FMProtoError):
    """Raised when data quality checks fail."""

    pass


class ValidationError(FMProtoError):
    """Raised when input validation fails."""

    pass


class OptimizationError(FMProtoError):
    """Raised when portfolio optimization fails."""

    pass

