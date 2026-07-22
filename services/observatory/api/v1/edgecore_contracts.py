"""
EdgeCore contract endpoints.

Read-only. Versioned separately from the main API.
EdgeCore consumes these — no other context does.
Fields are strictly limited to what the Observatory spec defines.
Nothing internal leaks through this surface.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.connection import get_session
from services.observatory.domain.enums.market_data_field import MarketDataField

router = APIRouter()


class InstrumentSummary(BaseModel):
    """Typed contract — only these fields are visible to EdgeCore."""
    id: uuid.UUID
    name: str
    ticker: str
    asset_class: str
    is_active: bool


class CurrentRegimeContract(BaseModel):
    classification_id: uuid.UUID
    regime_label: str
    valid_from: date
    confidence: float
    input_metrics: dict[str, Any]


@router.get("/instruments/{instrument_id}/summary", response_model=InstrumentSummary)
async def get_instrument_summary(
    instrument_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> InstrumentSummary:
    from services.observatory.repositories.implementations.postgres_instrument_repository import (
        PostgresInstrumentRepository,
    )
    repo = PostgresInstrumentRepository(session)
    instrument = await repo.find_by_id(instrument_id)
    if instrument is None:
        raise HTTPException(status_code=404, detail=f"Instrument {instrument_id} not found")
    return InstrumentSummary(
        id=instrument.id,
        name=instrument.name,
        ticker=instrument.primary_ticker,
        asset_class=instrument.asset_class,
        is_active=instrument.is_active,
    )


@router.get("/regime/current", response_model=CurrentRegimeContract)
async def get_current_regime_for_edgecore(
    session: AsyncSession = Depends(get_session),
) -> CurrentRegimeContract:
    from services.observatory.repositories.implementations.postgres_regime_repository import (
        PostgresRegimeClassificationRepository,
    )
    repo = PostgresRegimeClassificationRepository(session)
    regime = await repo.find_current()
    if regime is None:
        raise HTTPException(status_code=404, detail="No current regime classification")
    return CurrentRegimeContract(
        classification_id=regime.id,
        regime_label=regime.regime_label,
        valid_from=regime.valid_from,
        confidence=regime.confidence,
        input_metrics=regime.input_metrics,
    )
