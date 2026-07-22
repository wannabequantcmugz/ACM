from __future__ import annotations

import uuid
from typing import Protocol

from services.observatory.domain.entities.regime_classification import RegimeClassification
from services.observatory.domain.value_objects.date_range import DateRange


class RegimeClassificationRepository(Protocol):
    async def find_current(self) -> RegimeClassification | None: ...
    async def find_by_id(self, id: uuid.UUID) -> RegimeClassification | None: ...
    async def find_history(self, date_range: DateRange) -> list[RegimeClassification]: ...
    async def save(self, classification: RegimeClassification) -> RegimeClassification: ...
    async def count_open(self) -> int: ...  # must always return 0 or 1
