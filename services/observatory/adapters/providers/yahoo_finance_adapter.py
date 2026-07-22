"""
Yahoo Finance adapter — V1 data provider.

This is the only file in Observatory that imports yfinance.
All yfinance-specific quirks (inconsistent field names, timezone handling,
rate limiting) are contained here and do not leak into the domain.

Known limitations of this provider (acceptable for V1):
  - No SLA or uptime guarantees
  - Rate limiting is implicit and undocumented
  - Adjustment factors may differ from paid providers
  - Fundamental data is sparse and sometimes stale
  - No intraday data

When these limitations become blocking, write a new adapter and swap.
The domain sees no change.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
import yfinance as yf

from services.observatory.adapters.interfaces.data_source_adapter import RawRecord
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.value_objects.date_range import DateRange

logger = logging.getLogger(__name__)

# Stable UUID for Yahoo Finance — must never change
_YAHOO_SOURCE_ID = uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")

_FIELD_MAP: dict[MarketDataField, str] = {
    MarketDataField.OPEN: "Open",
    MarketDataField.HIGH: "High",
    MarketDataField.LOW: "Low",
    MarketDataField.CLOSE: "Close",
    MarketDataField.ADJUSTED_CLOSE: "Close",  # yfinance auto-adjusts
    MarketDataField.VOLUME: "Volume",
}

_FUNDAMENTAL_MAP: dict[MarketDataField, str] = {
    MarketDataField.MARKET_CAP: "marketCap",
    MarketDataField.PE_RATIO: "trailingPE",
    MarketDataField.EPS: "trailingEps",
    MarketDataField.BOOK_VALUE: "bookValue",
    MarketDataField.DIVIDEND_YIELD: "dividendYield",
}


class YahooFinanceAdapter:
    """
    Yahoo Finance implementation of DataSourceAdapter.
    Pyright Any exemption applies to this file — yfinance is untyped.
    """

    def source_id(self) -> uuid.UUID:
        return _YAHOO_SOURCE_ID

    def source_name(self) -> str:
        return "YAHOO_FINANCE"

    async def fetch_prices(
        self,
        ticker: str,
        date_range: DateRange,
        fields: list[MarketDataField],
    ) -> list[RawRecord]:
        """
        Fetch OHLCV data from Yahoo Finance.
        Runs synchronous yfinance call in a thread pool to avoid blocking
        the async event loop.
        """
        def _fetch() -> list[RawRecord]:  # type: ignore[return]
            try:
                t = yf.Ticker(ticker)
                df = t.history(
                    start=date_range.start_date.isoformat(),
                    end=date_range.end_date.isoformat(),
                    auto_adjust=True,
                )
                if df.empty:
                    logger.warning(
                        "yahoo_finance_empty_response",
                        extra={"ticker": ticker, "date_range": str(date_range)},
                    )
                    return []

                records: list[RawRecord] = []
                fetched_at = datetime.now(UTC)

                for field in fields:
                    yf_col = _FIELD_MAP.get(field)
                    if yf_col is None or yf_col not in df.columns:
                        logger.warning(
                            "yahoo_finance_field_not_available",
                            extra={"ticker": ticker, "field": field},
                        )
                        continue

                    for idx, row in df.iterrows():
                        raw = row[yf_col]
                        if pd.isna(raw):
                            continue
                        try:
                            value = Decimal(str(raw))
                        except InvalidOperation:
                            logger.warning(
                                "yahoo_finance_unparseable_value",
                                extra={"ticker": ticker, "field": field, "raw": raw},
                            )
                            continue

                        records.append(
                            RawRecord(
                                source_ticker=ticker,
                                source_field=field.value,
                                date=idx.date() if hasattr(idx, "date") else idx,
                                raw_value=value,
                                currency="USD",
                                fetched_at=fetched_at,
                                metadata={},
                            )
                        )
                return records

            except Exception as exc:
                logger.exception(
                    "yahoo_finance_fetch_failed",
                    extra={"ticker": ticker, "error": str(exc)},
                )
                return []

        return await asyncio.get_event_loop().run_in_executor(None, _fetch)

    async def fetch_fundamentals(
        self,
        ticker: str,
        date_range: DateRange,
        fields: list[MarketDataField],
    ) -> list[RawRecord]:
        """
        Fetch fundamental data. Yahoo Finance provides point-in-time snapshots,
        not historical fundamental series — this is a V1 limitation.
        """
        def _fetch() -> list[RawRecord]:  # type: ignore[return]
            try:
                t = yf.Ticker(ticker)
                info: dict[str, Any] = t.info
                fetched_at = datetime.now(UTC)
                records: list[RawRecord] = []

                for field in fields:
                    yf_key = _FUNDAMENTAL_MAP.get(field)
                    if yf_key is None:
                        continue
                    raw = info.get(yf_key)
                    if raw is None:
                        continue
                    try:
                        value = Decimal(str(raw))
                    except InvalidOperation:
                        continue

                    records.append(
                        RawRecord(
                            source_ticker=ticker,
                            source_field=field.value,
                            date=fetched_at.date(),
                            raw_value=value,
                            currency="USD",
                            fetched_at=fetched_at,
                            metadata={"point_in_time": True},
                        )
                    )
                return records
            except Exception as exc:
                logger.exception(
                    "yahoo_finance_fundamentals_failed",
                    extra={"ticker": ticker, "error": str(exc)},
                )
                return []

        return await asyncio.get_event_loop().run_in_executor(None, _fetch)

    async def fetch_macro_series(
        self,
        series_id: str,
        date_range: DateRange,
    ) -> list[RawRecord]:
        """
        Fetch macro series via Yahoo Finance ticker (e.g. "^VIX", "^TNX").
        For FRED series, a dedicated FRED adapter should be used in V2.
        """
        return await self.fetch_prices(
            ticker=series_id,
            date_range=date_range,
            fields=[MarketDataField.ADJUSTED_CLOSE],
        )

    async def test_connectivity(self) -> bool:
        """Test by fetching one day of SPY data."""
        try:
            from datetime import timedelta
            today = datetime.now(UTC).date()
            yesterday = today - timedelta(days=5)
            records = await self.fetch_prices(
                "SPY",
                DateRange(yesterday, today),
                [MarketDataField.ADJUSTED_CLOSE],
            )
            return len(records) > 0
        except Exception:
            return False

    async def get_supported_fields(self) -> list[MarketDataField]:
        return list(_FIELD_MAP.keys()) + list(_FUNDAMENTAL_MAP.keys())
