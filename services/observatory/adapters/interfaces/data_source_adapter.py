"""
DataSourceAdapter protocol.

This is the only permitted boundary between Observatory domain logic
and external data providers. All domain code calls this protocol.
No domain code imports yfinance, polygon, or any provider SDK directly.

Replacing a provider requires:
  1. A new adapter file in adapters/providers/
  2. Passing the contract test suite in tests/unit/adapters/
  3. Updating the injection binding in main.py

Zero domain code changes.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Protocol

from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.value_objects.date_range import DateRange


@dataclass(frozen=True)
class RawRecord:
    """
    Untyped envelope returned by adapters before normalisation.
    This is the only type that crosses the adapter boundary into the domain.
    """
    source_ticker: str
    source_field: str
    date: date
    raw_value: Decimal
    currency: str
    fetched_at: datetime
    metadata: dict[str, Any]


class DataSourceAdapter(Protocol):
    """
    Contract that every external data provider must implement.
    """

    def source_id(self) -> uuid.UUID:
        """Stable UUID for this source. Must be consistent across restarts."""
        ...

    def source_name(self) -> str:
        """Human-readable name. e.g. 'YAHOO_FINANCE', 'POLYGON', 'FRED'"""
        ...

    async def fetch_prices(
        self,
        ticker: str,
        date_range: DateRange,
        fields: list[MarketDataField],
    ) -> list[RawRecord]: ...

    async def fetch_fundamentals(
        self,
        ticker: str,
        date_range: DateRange,
        fields: list[MarketDataField],
    ) -> list[RawRecord]: ...

    async def fetch_macro_series(
        self,
        series_id: str,
        date_range: DateRange,
    ) -> list[RawRecord]: ...

    async def test_connectivity(self) -> bool: ...

    async def get_supported_fields(self) -> list[MarketDataField]: ...
