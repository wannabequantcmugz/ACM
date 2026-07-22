from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.connection import get_session

router = APIRouter()


class RegimeResponse(BaseModel):
    id: uuid.UUID
    regime_label: str
    valid_from: date
    valid_to: date | None
    confidence: float
    model_version: str
    input_metrics: dict[str, Any]
    is_current: bool


@router.get("/regime/current", response_model=RegimeResponse)
async def get_current_regime(
    session: AsyncSession = Depends(get_session),
) -> RegimeResponse:
    from services.observatory.repositories.implementations.postgres_regime_repository import (
        PostgresRegimeClassificationRepository,
    )
    repo = PostgresRegimeClassificationRepository(session)
    regime = await repo.find_current()
    if regime is None:
        raise HTTPException(status_code=404, detail="No current regime classification found")
    return RegimeResponse(
        id=regime.id,
        regime_label=regime.regime_label,
        valid_from=regime.valid_from,
        valid_to=regime.valid_to,
        confidence=regime.confidence,
        model_version=regime.model_version,
        input_metrics=regime.input_metrics,
        is_current=regime.is_current,
    )


@router.get("/regime/history", response_model=list[RegimeResponse])
async def get_regime_history(
    start_date: date,
    end_date: date,
    session: AsyncSession = Depends(get_session),
) -> list[RegimeResponse]:
    from services.observatory.domain.value_objects.date_range import DateRange
    from services.observatory.repositories.implementations.postgres_regime_repository import (
        PostgresRegimeClassificationRepository,
    )
    repo = PostgresRegimeClassificationRepository(session)
    history = await repo.find_history(DateRange(start_date, end_date))
    return [
        RegimeResponse(
            id=r.id,
            regime_label=r.regime_label,
            valid_from=r.valid_from,
            valid_to=r.valid_to,
            confidence=r.confidence,
            model_version=r.model_version,
            input_metrics=r.input_metrics,
            is_current=r.is_current,
        )
        for r in history
    ]
