"""
Observatory domain events.

Every event carries enough information that a consumer does not
need to re-query Observatory to understand what occurred.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

from shared.domain.base_event import BaseDomainEvent


def _now_utc() -> datetime:
    return datetime.now(UTC)


def _new_uuid() -> uuid.UUID:
    return uuid.uuid4()


@dataclass(frozen=True)
class DataIngestionCompleted(BaseDomainEvent):
    event_type: str = "Observatory.DataIngestionCompleted"
    context: str = "Observatory"
    source_id: uuid.UUID = field(default_factory=_new_uuid)
    as_of_date: date = field(default_factory=lambda: datetime.now(UTC).date())
    records_ingested: int = 0
    records_flagged: int = 0
    records_rejected: int = 0
    completed_at: datetime = field(default_factory=_now_utc)


@dataclass(frozen=True)
class DataIngestionFailed(BaseDomainEvent):
    event_type: str = "Observatory.DataIngestionFailed"
    context: str = "Observatory"
    source_id: uuid.UUID = field(default_factory=_new_uuid)
    as_of_date: date = field(default_factory=lambda: datetime.now(UTC).date())
    failure_reason: str = ""
    failed_at: datetime = field(default_factory=_now_utc)


@dataclass(frozen=True)
class RegimeChanged(BaseDomainEvent):
    event_type: str = "Observatory.RegimeChanged"
    context: str = "Observatory"
    prior_classification_id: uuid.UUID = field(default_factory=_new_uuid)
    new_classification_id: uuid.UUID = field(default_factory=_new_uuid)
    new_regime_label: str = ""
    effective_date: date = field(default_factory=lambda: datetime.now(UTC).date())
    changed_at: datetime = field(default_factory=_now_utc)


@dataclass(frozen=True)
class InstrumentScreened(BaseDomainEvent):
    event_type: str = "Observatory.InstrumentScreened"
    context: str = "Observatory"
    screen_id: uuid.UUID = field(default_factory=_new_uuid)
    screen_result_id: uuid.UUID = field(default_factory=_new_uuid)
    as_of_date: date = field(default_factory=lambda: datetime.now(UTC).date())
    instruments_in: list[uuid.UUID] = field(default_factory=list)
    instruments_out: list[uuid.UUID] = field(default_factory=list)
    run_at: datetime = field(default_factory=_now_utc)


@dataclass(frozen=True)
class AlertTriggered(BaseDomainEvent):
    event_type: str = "Observatory.AlertTriggered"
    context: str = "Observatory"
    alert_id: uuid.UUID = field(default_factory=_new_uuid)
    alert_type: str = ""
    instrument_id: uuid.UUID | None = None
    triggered_at: datetime = field(default_factory=_now_utc)
    condition_snapshot: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DataGapDetected(BaseDomainEvent):
    event_type: str = "Observatory.DataGapDetected"
    context: str = "Observatory"
    instrument_id: uuid.UUID = field(default_factory=_new_uuid)
    field_name: str = ""
    gap_start: date = field(default_factory=lambda: datetime.now(UTC).date())
    gap_end: date = field(default_factory=lambda: datetime.now(UTC).date())
    detected_at: datetime = field(default_factory=_now_utc)
