from __future__ import annotations
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from services.observatory.domain.entities.ingestion_run import IngestionRun
from services.observatory.domain.enums.ingestion_status import IngestionStatus
from services.observatory.domain.value_objects.validation_outcome import ValidationOutcome
from services.observatory.repositories.implementations.tables import IngestionRunTable


class PostgresIngestionRunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_by_id(self, id: uuid.UUID) -> IngestionRun | None:
        result = await self._session.execute(
            select(IngestionRunTable).where(IngestionRunTable.id == str(id))
        )
        row = result.scalar_one_or_none()
        return self._to_entity(row) if row else None

    async def find_recent(self, limit: int = 20) -> list[IngestionRun]:
        result = await self._session.execute(
            select(IngestionRunTable)
            .order_by(IngestionRunTable.created_at.desc())
            .limit(limit)
        )
        return [self._to_entity(row) for row in result.scalars().all()]

    async def save(self, run: IngestionRun) -> IngestionRun:
        row = await self._session.get(IngestionRunTable, str(run.id))
        if row is None:
            row = IngestionRunTable(
                id=str(run.id),
                source_id=str(run.source_id),
                owner_id=str(run.owner_id),
                created_at=run.created_at,
                as_of_date=run.as_of_date,
                status=run.status.value,
                started_at=run.started_at,
                completed_at=run.completed_at,
                records_ingested=run.records_ingested,
                records_flagged=run.records_flagged,
                records_rejected=run.records_rejected,
                validation_outcomes=[
                    {"check_name": o.check_name, "passed": o.passed, "detail": o.detail}
                    for o in run.validation_outcomes
                ],
                failure_reason=run.failure_reason,
            )
            self._session.add(row)
        else:
            row.status = run.status.value
            row.started_at = run.started_at
            row.completed_at = run.completed_at
            row.records_ingested = run.records_ingested
            row.records_flagged = run.records_flagged
            row.records_rejected = run.records_rejected
            row.validation_outcomes = [
                {"check_name": o.check_name, "passed": o.passed, "detail": o.detail}
                for o in run.validation_outcomes
            ]
            row.failure_reason = run.failure_reason
        await self._session.flush()
        return run

    @staticmethod
    def _to_entity(row: IngestionRunTable) -> IngestionRun:
        outcomes = [
            ValidationOutcome(
                check_name=o["check_name"],
                passed=o["passed"],
                detail=o.get("detail"),
            )
            for o in (row.validation_outcomes or [])
        ]
        return IngestionRun(
            id=uuid.UUID(str(row.id)),
            source_id=uuid.UUID(str(row.source_id)),
            owner_id=uuid.UUID(str(row.owner_id)),
            created_at=row.created_at,  # type: ignore[arg-type]
            as_of_date=row.as_of_date,  # type: ignore[arg-type]
            status=IngestionStatus(str(row.status)),
            started_at=row.started_at,  # type: ignore[arg-type]
            completed_at=row.completed_at,  # type: ignore[arg-type]
            records_ingested=int(row.records_ingested),  # type: ignore[arg-type]
            records_flagged=int(row.records_flagged),  # type: ignore[arg-type]
            records_rejected=int(row.records_rejected),  # type: ignore[arg-type]
            validation_outcomes=outcomes,
            failure_reason=str(row.failure_reason) if row.failure_reason else None,
        )
