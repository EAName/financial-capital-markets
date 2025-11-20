"""FRED macro data provider implementation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import pandas as pd
import requests

from .base import MacroDataProvider


@dataclass
class FredMacroDataProvider(MacroDataProvider):
    """Macro data provider using the FRED API."""

    api_key: str
    base_url: str = "https://api.stlouisfed.org/fred/series/observations"

    def get_series(
        self,
        series_id: str,
        start: datetime,
        end: datetime,
    ) -> pd.Series:
        """
        Fetch economic series from FRED API.

        Args:
            series_id: FRED series ID (e.g., "DGS3MO" for 3-month Treasury)
            start: Start date
            end: End date

        Returns:
            Series with economic data, indexed by date

        Raises:
            requests.RequestException: If API request fails
            ValueError: If response cannot be parsed
        """
        params = {
            "series_id": series_id,
            "api_key": self.api_key,
            "file_type": "json",
            "observation_start": start.strftime("%Y-%m-%d"),
            "observation_end": end.strftime("%Y-%m-%d"),
        }
        resp = requests.get(self.base_url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        observations = data.get("observations", [])

        dates = []
        values = []
        for obs in observations:
            val_str: Optional[str] = obs.get("value")
            if val_str is None or val_str == ".":
                continue
            try:
                dates.append(pd.to_datetime(obs["date"]))
                values.append(float(val_str))
            except (ValueError, KeyError) as e:
                # Skip invalid observations
                continue

        if not dates:
            return pd.Series(dtype=float, name=series_id)

        series = pd.Series(values, index=pd.DatetimeIndex(dates), name=series_id)
        series = series.sort_index()
        return series
