from __future__ import annotations
import uuid
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from services.observatory.domain.entities.instrument import Instrument
from services.observatory.domain.enums.asset_class import AssetClass
from services.observatory.repositories.implementations.tables import InstrumentTable


class PostgresInstrumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, id: uuid.UUID) -> Instrument | None:
        result = await self._session.execute(
            select(InstrumentTable).where(
                InstrumentTable.id == str(id)
            ).execution_options(no_parameters=False)
        )
        row = result.scalar_one_or_none()
        return self._to_entity(row) if row else None

    async def find_by_ticker(self, ticker: str, exchange: str) -> Instrument | None:
        result = await self._session.execute(
            select(InstrumentTable).where(
                InstrumentTable.primary_ticker == ticker.upper(),
                InstrumentTable.exchange == exchange.upper(),
            )
        )
        row = result.scalar_one_or_none()
        return self._to_entity(row) if row else None

    async def find_all_active(self, asset_class: AssetClass | None = None) -> list[Instrument]:
        stmt = select(InstrumentTable).where(InstrumentTable.is_active.is_(True))
        if asset_class is not None:
            stmt = stmt.where(InstrumentTable.asset_class == asset_class.value)
        stmt = stmt.order_by(InstrumentTable.primary_ticker)
        result = await self._session.execute(stmt)
        return [self._to_entity(row) for row in result.scalars().all()]

    async def save(self, instrument: Instrument) -> Instrument:
        id_str = str(instrument.id)
        result = await self._session.execute(
            text("SELECT id FROM observatory.instruments WHERE id = :id"),
            {"id": id_str}
        )
        existing = result.fetchone()
        if existing is None:
            row = InstrumentTable(
                id=id_str,
                owner_id=str(instrument.owner_id),
                created_at=instrument.created_at,
                name=instrument.name,
                asset_class=instrument.asset_class.value,
                primary_ticker=instrument.primary_ticker,
                exchange=instrument.exchange,
                currency=instrument.currency,
                is_active=instrument.is_active,
                metadata_=instrument.metadata,
            )
            self._session.add(row)
        else:
            await self._session.execute(
                text("UPDATE observatory.instruments SET is_active = :is_active, metadata = :metadata WHERE id = :id"),
                {"is_active": instrument.is_active, "metadata": instrument.metadata, "id": id_str}
            )
        await self._session.flush()
        return instrument

    @staticmethod
    def _to_entity(row: InstrumentTable) -> Instrument:
        return Instrument(
            id=uuid.UUID(str(row.id)),
            owner_id=uuid.UUID(str(row.owner_id)),
            created_at=row.created_at,
            name=str(row.name),
            asset_class=AssetClass(str(row.asset_class)),
            primary_ticker=str(row.primary_ticker),
            exchange=str(row.exchange),
            currency=str(row.currency),
            is_active=bool(row.is_active),
            metadata=dict(row.metadata_) if row.metadata_ else {},
        )