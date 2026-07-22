from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.connection import get_session
from services.observatory.domain.enums.alert_type import AlertType

router = APIRouter()


class AlertResponse(BaseModel):
    id: uuid.UUID
    alert_type: AlertType
    instrument_id: uuid.UUID | None
    triggered_at: datetime
    condition_snapshot: dict[str, Any]
    acknowledged: bool
    acknowledged_at: datetime | None


@router.get("/alerts", response_model=list[AlertResponse])
async def list_alerts(
    acknowledged: bool = False,
    session: AsyncSession = Depends(get_session),
) -> list[AlertResponse]:
    from services.observatory.repositories.implementations.postgres_alert_repository import (
        PostgresAlertRepository,
    )
    repo = PostgresAlertRepository(session)
    alerts = await repo.find_unacknowledged() if not acknowledged else []
    return [
        AlertResponse(
            id=a.id,
            alert_type=a.alert_type,
            instrument_id=a.instrument_id,
            triggered_at=a.triggered_at,
            condition_snapshot=a.condition_snapshot,
            acknowledged=a.acknowledged,
            acknowledged_at=a.acknowledged_at,
        )
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> AlertResponse:
    from services.observatory.repositories.implementations.postgres_alert_repository import (
        PostgresAlertRepository,
    )
    repo = PostgresAlertRepository(session)
    alert = await repo.acknowledge(alert_id, datetime.utcnow())
    return AlertResponse(
        id=alert.id,
        alert_type=alert.alert_type,
        instrument_id=alert.instrument_id,
        triggered_at=alert.triggered_at,
        condition_snapshot=alert.condition_snapshot,
        acknowledged=alert.acknowledged,
        acknowledged_at=alert.acknowledged_at,
    )
