"""
NormalisationService — validates and normalises raw market data records.

Validation checks:
  1. Value is parseable as Decimal
  2. Date is not in the future (critical → REJECTED)
  3. Date is not before 1990-01-01 (critical → REJECTED)
  4. Value is non-negative where required (critical → REJECTED)
  5. Value is within soft upper bounds (non-critical → FLAGGED)
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation

from services.observatory.adapters.interfaces.data_source_adapter import RawRecord
from services.observatory.domain.entities.market_data_record import (
    MarketDataRecord,
    NormalisedRecord,
)
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.enums.validation_status import ValidationStatus
from services.observatory.domain.value_objects.validation_outcome import ValidationOutcome

_EARLIEST_ALLOWED_DATE = date(1990, 1, 1)

_NON_NEGATIVE_FIELDS = {
    MarketDataField.OPEN, MarketDataField.HIGH, MarketDataField.LOW,
    MarketDataField.CLOSE, MarketDataField.ADJUSTED_CLOSE, MarketDataField.VOLUME,
    MarketDataField.MARKET_CAP, MarketDataField.VOLATILITY_INDEX,
}

_SOFT_UPPER_BOUNDS: dict[MarketDataField, Decimal] = {
    MarketDataField.VOLATILITY_INDEX: Decimal("300"),
    MarketDataField.PE_RATIO: Decimal("5000"),
    MarketDataField.RISK_FREE_RATE: Decimal("100"),
}


class NormalisationResult:
    __slots__ = ("raw_record", "normalised_record", "outcomes")

    def __init__(
        self,
        raw_record: MarketDataRecord,
        normalised_record: NormalisedRecord,
        outcomes: list[ValidationOutcome],
    ) -> None:
        self.raw_record = raw_record
        self.normalised_record = normalised_record
        self.outcomes = outcomes


class NormalisationService:
    """Stateless. No I/O. Fully unit-testable without database or network."""

    def normalise(
        self,
        raw: RawRecord,
        instrument_id: uuid.UUID,
        source_id: uuid.UUID,
        ingestion_run_id: uuid.UUID,
        field: MarketDataField,
    ) -> NormalisationResult:
        outcomes: list[ValidationOutcome] = []
        today = datetime.now(UTC).date()

        try:
            value = Decimal(str(raw.raw_value))
        except InvalidOperation:
            value = Decimal("0")
            outcomes.append(ValidationOutcome(
                check_name="parseable_value", passed=False,
                detail=f"Could not parse raw_value '{raw.raw_value}' as Decimal",
            ))

        raw_record = MarketDataRecord(
            instrument_id=instrument_id,
            source_id=source_id,
            ingestion_run_id=ingestion_run_id,
            field=field,
            date=raw.date,
            value=value,
            raw_value=value,
            currency=raw.currency or "USD",
            ingested_at=raw.fetched_at,
        )

        status, outcomes = self._validate(value, field, raw.date, today, outcomes)
        notes = self._summarise_failures(outcomes) or None

        normalised = NormalisedRecord(
            raw_record_id=raw_record.id,
            instrument_id=instrument_id,
            field=field,
            date=raw.date,
            value=value,
            adjustment_factor=Decimal("1"),
            adjustment_type="NONE",
            validated_at=datetime.now(UTC),
            validation_status=status,
            validation_notes=notes,
        )

        return NormalisationResult(raw_record=raw_record, normalised_record=normalised, outcomes=outcomes)

    def normalise_batch(
        self,
        raws: list[RawRecord],
        instrument_id: uuid.UUID,
        source_id: uuid.UUID,
        ingestion_run_id: uuid.UUID,
        field: MarketDataField,
    ) -> list[NormalisationResult]:
        return [
            self.normalise(raw, instrument_id, source_id, ingestion_run_id, field)
            for raw in raws
        ]

    def _validate(
        self,
        value: Decimal,
        field: MarketDataField,
        record_date: date,
        today: date,
        outcomes: list[ValidationOutcome],
    ) -> tuple[ValidationStatus, list[ValidationOutcome]]:
        critical = False
        soft = False

        if record_date > today:
            outcomes.append(ValidationOutcome("date_not_future", False, f"{record_date} is in the future"))
            critical = True
        else:
            outcomes.append(ValidationOutcome("date_not_future", True))

        if record_date < _EARLIEST_ALLOWED_DATE:
            outcomes.append(ValidationOutcome("date_in_range", False, f"{record_date} before {_EARLIEST_ALLOWED_DATE}"))
            critical = True
        else:
            outcomes.append(ValidationOutcome("date_in_range", True))

        if field in _NON_NEGATIVE_FIELDS and value < Decimal("0"):
            outcomes.append(ValidationOutcome("non_negative_value", False, f"{field} = {value} is negative"))
            critical = True
        else:
            outcomes.append(ValidationOutcome("non_negative_value", True))

        soft_bound = _SOFT_UPPER_BOUNDS.get(field)
        if soft_bound is not None and value > soft_bound:
            outcomes.append(ValidationOutcome("soft_upper_bound", False, f"{field} = {value} > {soft_bound}"))
            soft = True
        else:
            outcomes.append(ValidationOutcome("soft_upper_bound", True))

        if critical:
            return ValidationStatus.REJECTED, outcomes
        if soft:
            return ValidationStatus.FLAGGED, outcomes
        return ValidationStatus.VALID, outcomes

    @staticmethod
    def _summarise_failures(outcomes: list[ValidationOutcome]) -> str:
        return "; ".join(
            f"{o.check_name}: {o.detail}" for o in outcomes if not o.passed
        )
