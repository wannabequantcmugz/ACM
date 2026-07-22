from __future__ import annotations

import uuid
from datetime import date
from typing import Protocol

from services.observatory.domain.entities.market_data_record import NormalisedRecord
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.value_objects.date_range import DateRange


class DataSeriesRepository(Protocol):
    async def find_records(
        self,
        instrument_id: uuid.UUID,
        field: MarketDataField,
        date_range: DateRange,
    ) -> list[NormalisedRecord]: ...

    async def get_latest_date(
        self,
        instrument_id: uuid.UUID,
        field: MarketDataField,
    ) -> date | None: ...

    async def append_records(
        self,
        records: list[NormalisedRecord],
    ) -> int: ...  # returns count of records appended

    async def detect_gaps(
        self,
        instrument_id: uuid.UUID,
        field: MarketDataField,
        date_range: DateRange,
    ) -> list[DateRange]: ...
