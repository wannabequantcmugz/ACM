from __future__ import annotations

import uuid
from typing import Protocol

from services.observatory.domain.entities.instrument import Instrument
from services.observatory.domain.enums.asset_class import AssetClass


class InstrumentRepository(Protocol):
    async def find_by_id(self, id: uuid.UUID) -> Instrument | None: ...
    async def find_by_ticker(self, ticker: str, exchange: str) -> Instrument | None: ...
    async def find_all_active(self, asset_class: AssetClass | None = None) -> list[Instrument]: ...
    async def save(self, instrument: Instrument) -> Instrument: ...
