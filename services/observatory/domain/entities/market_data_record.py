from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal

from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.enums.validation_status import ValidationStatus


@dataclass(frozen=True)
class MarketDataRecord:
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    instrument_id: uuid.UUID = field(default_factory=uuid.uuid4)
    source_id: uuid.UUID = field(default_factory=uuid.uuid4)
    ingestion_run_id: uuid.UUID = field(default_factory=uuid.uuid4)
    data_field: MarketDataField = MarketDataField.ADJUSTED_CLOSE
    date: date = field(default_factory=lambda: datetime.now(UTC).date())
    value: Decimal = Decimal("0")
    raw_value: Decimal = Decimal("0")
    currency: str = "USD"
    ingested_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class NormalisedRecord:
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    raw_record_id: uuid.UUID = field(default_factory=uuid.uuid4)
    instrument_id: uuid.UUID = field(default_factory=uuid.uuid4)
    data_field: MarketDataField = MarketDataField.ADJUSTED_CLOSE
    date: date = field(default_factory=lambda: datetime.now(UTC).date())
    value: Decimal = Decimal("0")
    adjustment_factor: Decimal = Decimal("1")
    adjustment_type: str = "NONE"
    validated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    validation_status: ValidationStatus = ValidationStatus.VALID
    validation_notes: str | None = None

    def __post_init__(self) -> None:
        valid_adjustment_types = {"NONE", "SPLIT", "DIVIDEND", "RESTATEMENT"}
        if self.adjustment_type not in valid_adjustment_types:
            raise ValueError(
                f"adjustment_type must be one of {valid_adjustment_types}, "
                f"got '{self.adjustment_type}'"
            )

    @property
    def is_usable(self) -> bool:
        return self.validation_status != ValidationStatus.REJECTED