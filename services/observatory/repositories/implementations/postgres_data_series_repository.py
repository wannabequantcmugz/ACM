"""
PostgreSQL implementation of DataSeriesRepository.

Handles NormalisedRecord persistence and gap detection.
append_records is explicitly NOT upsert — it inserts only.
Duplicate records on (instrument_id, field, date) violate the
unique constraint and raise, forcing the caller to handle duplicates
explicitly rather than silently overwriting existing data.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.observatory.domain.entities.market_data_record import NormalisedRecord
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.enums.validation_status import ValidationStatus
from services.observatory.domain.value_objects.date_range import DateRange
from services.observatory.repositories.implementations.tables import NormalisedRecordTable


class PostgresDataSeriesRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_records(
        self,
        instrument_id: uuid.UUID,
        field: MarketDataField,
        date_range: DateRange,
    ) -> list[NormalisedRecord]:
        result = await self._session.execute(
            select(NormalisedRecordTable)
            .where(
                NormalisedRecordTable.instrument_id == str(instrument_id),
                NormalisedRecordTable.field == field.value,
                NormalisedRecordTable.date >= date_range.start_date,
                NormalisedRecordTable.date <= date_range.end_date,
                NormalisedRecordTable.validation_status != ValidationStatus.REJECTED.value,
            )
            .order_by(NormalisedRecordTable.date)
        )
        return [self._to_entity(row) for row in result.scalars().all()]

    async def get_latest_date(
        self,
        instrument_id: uuid.UUID,
        field: MarketDataField,
    ) -> date | None:
        from sqlalchemy import func
        result = await self._session.execute(
            select(func.max(NormalisedRecordTable.date)).where(
                NormalisedRecordTable.instrument_id == str(instrument_id),
                NormalisedRecordTable.field == field.value,
                NormalisedRecordTable.validation_status != ValidationStatus.REJECTED.value,
            )
        )
        return result.scalar_one_or_none()

    async def append_records(self, records: list[NormalisedRecord]) -> int:
        """
        Append-only insert. Never updates existing records.
        Skips duplicates on (instrument_id, field, date) rather than raising —
        ingestion runs are idempotent by design.
        """
        if not records:
            return 0

        from sqlalchemy.dialects.postgresql import insert as pg_insert

        values = [
            {
                "id": str(r.id),
                "raw_record_id": str(r.raw_record_id),
                "instrument_id": str(r.instrument_id),
                "field": r.field.value,
                "date": r.date,
                "value": r.value,
                "adjustment_factor": r.adjustment_factor,
                "adjustment_type": r.adjustment_type,
                "validated_at": r.validated_at,
                "validation_status": r.validation_status.value,
                "validation_notes": r.validation_notes,
            }
            for r in records
        ]

        stmt = (
            pg_insert(NormalisedRecordTable)
            .values(values)
            .on_conflict_do_nothing(
                index_elements=["instrument_id", "field", "date"]
            )
        )
        result = await self._session.execute(stmt)
        return result.rowcount

    async def detect_gaps(
        self,
        instrument_id: uuid.UUID,
        field: MarketDataField,
        date_range: DateRange,
    ) -> list[DateRange]:
        """
        Detect missing dates in a DataSeries over a date range.
        Returns a list of DateRanges representing gaps.

        Note: gaps on weekends and market holidays are expected and not
        returned as gaps. V1 uses a simple weekday filter.
        A market calendar integration would improve this in V2.
        """
        records = await self.find_records(instrument_id, field, date_range)
        existing_dates = {r.date for r in records}

        gaps: list[DateRange] = []
        gap_start: date | None = None

        current = date_range.start_date
        while current <= date_range.end_date:
            is_weekday = current.weekday() < 5  # Mon–Fri only
            if is_weekday and current not in existing_dates:
                if gap_start is None:
                    gap_start = current
            else:
                if gap_start is not None:
                    gaps.append(DateRange(gap_start, current - timedelta(days=1)))
                    gap_start = None
            current += timedelta(days=1)

        if gap_start is not None:
            gaps.append(DateRange(gap_start, date_range.end_date))

        return gaps

    @staticmethod
    def _to_entity(row: NormalisedRecordTable) -> NormalisedRecord:
        from decimal import Decimal
        return NormalisedRecord(
            id=uuid.UUID(str(row.id)),
            raw_record_id=uuid.UUID(str(row.raw_record_id)),
            instrument_id=uuid.UUID(str(row.instrument_id)),
            field=MarketDataField(str(row.field)),
            date=row.date,  # type: ignore[arg-type]
            value=Decimal(str(row.value)),
            adjustment_factor=Decimal(str(row.adjustment_factor)),
            adjustment_type=str(row.adjustment_type),
            validated_at=row.validated_at,  # type: ignore[arg-type]
            validation_status=ValidationStatus(str(row.validation_status)),
            validation_notes=str(row.validation_notes) if row.validation_notes else None,
        )
