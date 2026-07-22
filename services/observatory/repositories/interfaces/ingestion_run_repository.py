from __future__ import annotations

import uuid
from typing import Protocol

from services.observatory.domain.entities.ingestion_run import IngestionRun


class IngestionRunRepository(Protocol):
    async def find_by_id(self, id: uuid.UUID) -> IngestionRun | None: ...
    async def find_recent(self, limit: int = 20) -> list[IngestionRun]: ...
    async def save(self, run: IngestionRun) -> IngestionRun: ...
