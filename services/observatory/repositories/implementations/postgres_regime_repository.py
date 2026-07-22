"""
PostgreSQL implementation of RegimeClassificationRepository.

Enforces the invariant: only one RegimeClassification may be
OPEN (valid_to = None) at any time. count_open() is the check.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.observatory.domain.entities.regime_classification import RegimeClassification
from services.observatory.domain.value_objects.date_range import DateRange
from services.observatory.repositories.implementations.tables import RegimeClassificationTable


class PostgresRegimeClassificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_current(self) -> RegimeClassification | None:
        result = await self._session.execute(
            select(RegimeClassificationTable).where(
                RegimeClassificationTable.valid_to.is_(None)
            )
        )
        row = result.scalar_one_or_none()
        return self._to_entity(row) if row else None

    async def find_by_id(self, id: uuid.UUID) -> RegimeClassification | None:
        result = await self._session.execute(
            select(RegimeClassificationTable).where(
                RegimeClassificationTable.id == str(id)
            )
        )
        row = result.scalar_one_or_none()
        return self._to_entity(row) if row else None

    async def find_history(self, date_range: DateRange) -> list[RegimeClassification]:
        result = await self._session.execute(
            select(RegimeClassificationTable)
            .where(
                RegimeClassificationTable.valid_from <= date_range.end_date,
            )
            .order_by(RegimeClassificationTable.valid_from)
        )
        return [self._to_entity(row) for row in result.scalars().all()]

    async def count_open(self) -> int:
        result = await self._session.execute(
            select(func.count()).where(
                RegimeClassificationTable.valid_to.is_(None)
            )
        )
        return result.scalar_one()

    async def save(self, classification: RegimeClassification) -> RegimeClassification:
        row = await self._session.get(RegimeClassificationTable, str(classification.id))
        if row is None:
            row = RegimeClassificationTable(
                id=str(classification.id),
                owner_id=str(classification.owner_id),
                created_at=classification.created_at,
                derived_from=str(classification.derived_from) if classification.derived_from else None,
                superseded_by=str(classification.superseded_by) if classification.superseded_by else None,
                superseded_reason=classification.superseded_reason,
                regime_label=classification.regime_label,
                valid_from=classification.valid_from,
                valid_to=classification.valid_to,
                confidence=classification.confidence,
                model_version=classification.model_version,
                input_metrics=classification.input_metrics,
                classified_at=classification.classified_at,
            )
            self._session.add(row)
        else:
            # Only these fields may change after initial save:
            # valid_to (regime closes), superseded_by, superseded_reason
            row.valid_to = classification.valid_to
            row.superseded_by = str(classification.superseded_by) if classification.superseded_by else None
            row.superseded_reason = classification.superseded_reason
        await self._session.flush()
        return classification

    @staticmethod
    def _to_entity(row: RegimeClassificationTable) -> RegimeClassification:
        return RegimeClassification(
            id=uuid.UUID(str(row.id)),
            owner_id=uuid.UUID(str(row.owner_id)),
            created_at=row.created_at,  # type: ignore[arg-type]
            derived_from=uuid.UUID(str(row.derived_from)) if row.derived_from else None,
            superseded_by=uuid.UUID(str(row.superseded_by)) if row.superseded_by else None,
            superseded_reason=str(row.superseded_reason) if row.superseded_reason else None,
            regime_label=str(row.regime_label),
            valid_from=row.valid_from,  # type: ignore[arg-type]
            valid_to=row.valid_to,  # type: ignore[arg-type]
            confidence=float(row.confidence),  # type: ignore[arg-type]
            model_version=str(row.model_version),
            input_metrics=dict(row.input_metrics) if row.input_metrics else {},  # type: ignore[arg-type]
            classified_at=row.classified_at,  # type: ignore[arg-type]
        )
