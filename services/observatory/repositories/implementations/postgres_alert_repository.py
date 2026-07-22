from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.observatory.domain.entities.alert import Alert
from services.observatory.domain.enums.alert_type import AlertType
from services.observatory.domain.value_objects.date_range import DateRange
from services.observatory.repositories.implementations.tables import AlertTable


class PostgresAlertRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_unacknowledged(self) -> list[Alert]:
        result = await self._session.execute(
            select(AlertTable)
            .where(AlertTable.acknowledged.is_(False))
            .order_by(AlertTable.triggered_at.desc())
        )
        return [self._to_entity(row) for row in result.scalars().all()]

    async def find_by_instrument(self, instrument_id: uuid.UUID, limit: int = 50) -> list[Alert]:
        result = await self._session.execute(
            select(AlertTable)
            .where(AlertTable.instrument_id == str(instrument_id))
            .order_by(AlertTable.triggered_at.desc())
            .limit(limit)
        )
        return [self._to_entity(row) for row in result.scalars().all()]

    async def find_by_type(self, alert_type: AlertType, date_range: DateRange) -> list[Alert]:
        result = await self._session.execute(
            select(AlertTable)
            .where(
                AlertTable.alert_type == alert_type.value,
                AlertTable.triggered_at >= date_range.start_date,
                AlertTable.triggered_at <= date_range.end_date,
            )
            .order_by(AlertTable.triggered_at.desc())
        )
        return [self._to_entity(row) for row in result.scalars().all()]

    async def save(self, alert: Alert) -> Alert:
        row = await self._session.get(AlertTable, str(alert.id))
        if row is None:
            row = AlertTable(
                id=str(alert.id),
                owner_id=str(alert.owner_id),
                created_at=alert.created_at,
                alert_type=alert.alert_type.value,
                instrument_id=str(alert.instrument_id) if alert.instrument_id else None,
                triggered_at=alert.triggered_at,
                condition_snapshot=alert.condition_snapshot,
                acknowledged=alert.acknowledged,
                acknowledged_at=alert.acknowledged_at,
            )
            self._session.add(row)
        else:
            row.acknowledged = alert.acknowledged
            row.acknowledged_at = alert.acknowledged_at
        await self._session.flush()
        return alert

    async def acknowledge(self, alert_id: uuid.UUID, acknowledged_at: datetime) -> Alert:
        alert = await self._to_domain(alert_id)
        acknowledged = alert.acknowledge()
        # acknowledged_at comes from the entity method — override with provided timestamp
        acknowledged = Alert(
            **{**acknowledged.__dict__, "acknowledged_at": acknowledged_at}
        )
        return await self.save(acknowledged)

    async def _to_domain(self, alert_id: uuid.UUID) -> Alert:
        result = await self._session.execute(
            select(AlertTable).where(AlertTable.id == str(alert_id))
        )
        row = result.scalar_one_or_none()
        if row is None:
            raise ValueError(f"Alert {alert_id} not found")
        return self._to_entity(row)

    @staticmethod
    def _to_entity(row: AlertTable) -> Alert:
        return Alert(
            id=uuid.UUID(str(row.id)),
            owner_id=uuid.UUID(str(row.owner_id)),
            created_at=row.created_at,  # type: ignore[arg-type]
            alert_type=AlertType(str(row.alert_type)),
            instrument_id=uuid.UUID(str(row.instrument_id)) if row.instrument_id else None,
            triggered_at=row.triggered_at,  # type: ignore[arg-type]
            condition_snapshot=dict(row.condition_snapshot) if row.condition_snapshot else {},  # type: ignore[arg-type]
            acknowledged=bool(row.acknowledged),
            acknowledged_at=row.acknowledged_at,  # type: ignore[arg-type]
        )
