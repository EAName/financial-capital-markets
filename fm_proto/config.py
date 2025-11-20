from __future__ import annotations

import dataclasses
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
from typing import Any, Dict, get_type_hints

import yaml


@dataclass
class MarketProviderConfig:
    name: str
    api_key: str | None = None
    source: str | None = None  # For pandas_datareader: "yahoo", "stooq", etc.


@dataclass
class MacroProviderConfig:
    name: str
    api_key: str | None = None


@dataclass
class UniverseConfig:
    benchmark: str
    securities: list[str]


@dataclass
class DataConfig:
    provider: MarketProviderConfig
    macro_provider: MacroProviderConfig
    start_date: str
    end_date: str
    frequency: str = "M"


@dataclass
class RiskFreeConfig:
    source: str
    series: str
    annualize: bool = False


@dataclass
class PortfolioConfig:
    weights: Dict[str, float] | None = None


@dataclass
class MarkowitzConfig:
    num_points: int = 40
    allow_short: bool = False


@dataclass
class CapmConfig:
    expected_market_return: float


@dataclass
class OutputConfig:
    artifacts_dir: str = "artifacts"


@dataclass
class AppConfig:
    universe: UniverseConfig
    data: DataConfig
    risk_free: RiskFreeConfig
    portfolio: PortfolioConfig
    markowitz: MarkowitzConfig
    capm: CapmConfig
    output: OutputConfig


def _from_dict(cls: type, data: Dict[str, Any]) -> Any:
    """Simple recursive dataclass construction from a nested dict."""
    # Get resolved type hints (handles forward references and string annotations)
    type_hints = get_type_hints(cls)
    
    kwargs: Dict[str, Any] = {}
    for f in fields(cls):
        value = data.get(f.name)
        if value is None:
            # Use default value if available, otherwise None
            if hasattr(f, 'default') and f.default is not dataclasses.MISSING:
                kwargs[f.name] = f.default
            elif hasattr(f, 'default_factory') and f.default_factory is not dataclasses.MISSING:
                kwargs[f.name] = f.default_factory()
            else:
                kwargs[f.name] = None
            continue
        
        # Get the resolved type hint
        type_hint = type_hints.get(f.name, f.type)
        
        # Handle type annotations that might be unions or optionals
        if hasattr(type_hint, '__origin__'):  # Handle Union, Optional, etc.
            # Extract the actual type from Union/Optional
            args = getattr(type_hint, '__args__', ())
            # Find the first non-None type
            type_hint = next((arg for arg in args if arg is not type(None)), type_hint)
        
        # Check if the value is a dict and the type is a dataclass
        if isinstance(value, dict) and is_dataclass(type_hint):
            kwargs[f.name] = _from_dict(type_hint, value)
        elif isinstance(value, dict):
            # If it's a dict but not a dataclass, keep it as dict
            kwargs[f.name] = value
        else:
            kwargs[f.name] = value
    return cls(**kwargs)


def load_config(path: str | Path) -> AppConfig:
    """
    Load AppConfig from a YAML file.

    Args:
        path: Path to YAML configuration file

    Returns:
        AppConfig instance

    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If YAML parsing fails
        KeyError: If required configuration keys are missing
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as f:
            raw = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValueError(f"Failed to parse YAML configuration: {e}") from e

    if raw is None:
        raise ValueError("Configuration file is empty")

    # Use consistent _from_dict approach for all config sections
    try:
        universe = _from_dict(UniverseConfig, raw["universe"])
        data_cfg = _from_dict(DataConfig, raw["data"])
        risk_free = _from_dict(RiskFreeConfig, raw["risk_free"])
        portfolio = _from_dict(PortfolioConfig, raw.get("portfolio", {}))
        markowitz = _from_dict(MarkowitzConfig, raw.get("markowitz", {}))
        capm = _from_dict(CapmConfig, raw["capm"])
        output = _from_dict(OutputConfig, raw.get("output", {}))
    except KeyError as e:
        raise ValueError(f"Missing required configuration key: {e}") from e
    except TypeError as e:
        raise ValueError(f"Invalid configuration structure: {e}") from e

    return AppConfig(
        universe=universe,
        data=data_cfg,
        risk_free=risk_free,
        portfolio=portfolio,
        markowitz=markowitz,
        capm=capm,
        output=output,
    )
