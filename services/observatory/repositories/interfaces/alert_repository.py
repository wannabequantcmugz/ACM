from __future__ import annotations

import uuid
from datetime import datetime
from typing import Protocol

from services.observatory.domain.entities.alert import Alert
from services.observatory.domain.enums.alert_type import AlertType
from services.observatory.domain.value_objects.date_range import DateRange


class AlertRepository(Protocol):
    async def find_unacknowledged(self) -> list[Alert]: ...
    async def find_by_instrument(self, instrument_id: uuid.UUID, limit: int = 50) -> list[Alert]: ...
    async def find_by_type(self, alert_type: AlertType, date_range: DateRange) -> list[Alert]: ...
    async def save(self, alert: Alert) -> Alert: ...
    async def acknowledge(self, alert_id: uuid.UUID, acknowledged_at: datetime) -> Alert: ...
