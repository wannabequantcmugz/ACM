from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from services.observatory.domain.enums.alert_type import AlertType


@dataclass(frozen=True)
class Alert:
    """
    System-generated notification that a pre-defined condition has been met.

    Alerts are append-only. Acknowledging an alert produces a new copy
    with acknowledged=True. The original unacknowledged record is retained.
    """

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    owner_id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    alert_type: AlertType = AlertType.DATA_QUALITY_FLAG
    instrument_id: uuid.UUID | None = None   # None for macro/system alerts
    triggered_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    condition_snapshot: dict[str, Any] = field(default_factory=dict)
    acknowledged: bool = False
    acknowledged_at: datetime | None = None

    def acknowledge(self) -> "Alert":
        if self.acknowledged:
            raise ValueError(f"Alert {self.id} is already acknowledged")
        return Alert(
            **{
                **self.__dict__,
                "acknowledged": True,
                "acknowledged_at": datetime.now(UTC),
            }
        )
