"""Instruments API — CRUD and data access for registered instruments."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.connection import get_session
from services.observatory.domain.enums.asset_class import AssetClass
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.value_objects.date_range import DateRange

router = APIRouter()


class InstrumentResponse(BaseModel):
    id: uuid.UUID
    name: str
    primary_ticker: str
    exchange: str
    currency: str
    asset_class: AssetClass
    is_active: bool


class CreateInstrumentRequest(BaseModel):
    name: str
    primary_ticker: str
    exchange: str
    currency: str = "USD"
    asset_class: AssetClass = AssetClass.EQUITY
    metadata: dict[str, str] = {}


@router.get("/instruments", response_model=list[InstrumentResponse])
async def list_instruments(
    asset_class: AssetClass | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> list[InstrumentResponse]:
    """List all active instruments, optionally filtered by asset class."""
    from services.observatory.repositories.implementations.postgres_instrument_repository import (
        PostgresInstrumentRepository,
    )
    repo = PostgresInstrumentRepository(session)
    instruments = await repo.find_all_active(asset_class=asset_class)
    return [
        InstrumentResponse(
            id=i.id,
            name=i.name,
            primary_ticker=i.primary_ticker,
            exchange=i.exchange,
            currency=i.currency,
            asset_class=i.asset_class,
            is_active=i.is_active,
        )
        for i in instruments
    ]


@router.get("/instruments/{instrument_id}", response_model=InstrumentResponse)
async def get_instrument(
    instrument_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> InstrumentResponse:
    from services.observatory.repositories.implementations.postgres_instrument_repository import (
        PostgresInstrumentRepository,
    )
    repo = PostgresInstrumentRepository(session)
    instrument = await repo.find_by_id(instrument_id)
    if instrument is None:
        raise HTTPException(status_code=404, detail=f"Instrument {instrument_id} not found")
    return InstrumentResponse(
        id=instrument.id,
        name=instrument.name,
        primary_ticker=instrument.primary_ticker,
        exchange=instrument.exchange,
        currency=instrument.currency,
        asset_class=instrument.asset_class,
        is_active=instrument.is_active,
    )


@router.post("/instruments", response_model=InstrumentResponse, status_code=201)
async def register_instrument(
    request: CreateInstrumentRequest,
    session: AsyncSession = Depends(get_session),
) -> InstrumentResponse:
    """Register a new instrument. Idempotent on ticker+exchange."""
    from infrastructure.settings import get_settings
    from services.observatory.domain.entities.instrument import Instrument
    from services.observatory.repositories.implementations.postgres_instrument_repository import (
        PostgresInstrumentRepository,
    )

    settings = get_settings()
    repo = PostgresInstrumentRepository(session)

    # Idempotency: return existing if ticker+exchange already registered
    existing = await repo.find_by_ticker(request.primary_ticker, request.exchange)
    if existing is not None:
        return InstrumentResponse(
            id=existing.id,
            name=existing.name,
            primary_ticker=existing.primary_ticker,
            exchange=existing.exchange,
            currency=existing.currency,
            asset_class=existing.asset_class,
            is_active=existing.is_active,
        )

    instrument = Instrument(
        owner_id=uuid.UUID(settings.default_owner_id),
        name=request.name,
        asset_class=request.asset_class,
        primary_ticker=request.primary_ticker.upper(),
        exchange=request.exchange.upper(),
        currency=request.currency.upper(),
        metadata=request.metadata,
    )
    saved = await repo.save(instrument)
    return InstrumentResponse(
        id=saved.id,
        name=saved.name,
        primary_ticker=saved.primary_ticker,
        exchange=saved.exchange,
        currency=saved.currency,
        asset_class=saved.asset_class,
        is_active=saved.is_active,
    )
