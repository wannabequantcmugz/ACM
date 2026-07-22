"""
IngestionRun — one execution of the data acquisition pipeline.

The unit of auditability for all inbound data.
A FAILED run must be retried explicitly — never auto-discarded and re-run,
because retries must be traceable.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from services.observatory.domain.enums.ingestion_status import IngestionStatus
from services.observatory.domain.value_objects.validation_outcome import ValidationOutcome


@dataclass(frozen=True)
class IngestionRun:
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    source_id: uuid.UUID = field(default_factory=uuid.uuid4)
    owner_id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    as_of_date: date = field(default_factory=lambda: datetime.now(UTC).date())
    status: IngestionStatus = IngestionStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None

    records_ingested: int = 0
    records_flagged: int = 0
    records_rejected: int = 0

    validation_outcomes: list[ValidationOutcome] = field(default_factory=list)
    failure_reason: str | None = None

    def start(self) -> "IngestionRun":
        if self.status != IngestionStatus.PENDING:
            raise ValueError(f"Cannot start an IngestionRun in status {self.status}")
        return IngestionRun(
            **{**self.__dict__, "status": IngestionStatus.RUNNING, "started_at": datetime.now(UTC)}
        )

    def complete(
        self,
        records_ingested: int,
        records_flagged: int,
        records_rejected: int,
        outcomes: list[ValidationOutcome],
    ) -> "IngestionRun":
        if self.status != IngestionStatus.RUNNING:
            raise ValueError(f"Cannot complete an IngestionRun in status {self.status}")
        final_status = (
            IngestionStatus.COMPLETED_WITH_WARNINGS
            if records_flagged > 0 or records_rejected > 0
            else IngestionStatus.COMPLETED
        )
        return IngestionRun(
            **{
                **self.__dict__,
                "status": final_status,
                "completed_at": datetime.now(UTC),
                "records_ingested": records_ingested,
                "records_flagged": records_flagged,
                "records_rejected": records_rejected,
                "validation_outcomes": outcomes,
            }
        )

    def fail(self, reason: str) -> "IngestionRun":
        return IngestionRun(
            **{
                **self.__dict__,
                "status": IngestionStatus.FAILED,
                "completed_at": datetime.now(UTC),
                "failure_reason": reason,
            }
        )
