"""
IngestionService — orchestrates a full data acquisition pipeline run.

Sequence:
  1. Create IngestionRun, set to RUNNING
  2. Fetch raw records from DataSourceAdapter
  3. Normalise via NormalisationService
  4. Persist raw and normalised records
  5. Detect gaps in the resulting series
  6. Close IngestionRun with outcome counts
  7. Emit DataIngestionCompleted or DataIngestionFailed event
  8. Emit DataGapDetected events for any gaps found

This service owns the transaction boundary for one ingestion run.
If the run fails, the IngestionRun is marked FAILED and the error
is recorded — partial data already persisted is retained, not rolled back,
because partial data is better than no data and is auditable.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from services.observatory.adapters.interfaces.data_source_adapter import DataSourceAdapter
from services.observatory.domain.entities.ingestion_run import IngestionRun
from services.observatory.domain.enums.market_data_field import MarketDataField
from services.observatory.domain.enums.validation_status import ValidationStatus
from services.observatory.domain.events import (
    DataGapDetected,
    DataIngestionCompleted,
    DataIngestionFailed,
)
from services.observatory.domain.value_objects.date_range import DateRange
from services.observatory.repositories.implementations.postgres_data_series_repository import (
    PostgresDataSeriesRepository,
)
from services.observatory.repositories.implementations.postgres_instrument_repository import (
    PostgresInstrumentRepository,
)
from services.observatory.repositories.implementations.ingestion_run_repository import (
    PostgresIngestionRunRepository,
)
from services.observatory.services.normalisation_service import NormalisationService
from shared.events.publisher_protocol import EventPublisher

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(
        self,
        adapter: DataSourceAdapter,
        instrument_repo: PostgresInstrumentRepository,
        data_series_repo: PostgresDataSeriesRepository,
        ingestion_run_repo: PostgresIngestionRunRepository,
        normalisation_service: NormalisationService,
        event_publisher: EventPublisher,
        owner_id: uuid.UUID,
    ) -> None:
        self._adapter = adapter
        self._instrument_repo = instrument_repo
        self._data_series_repo = data_series_repo
        self._ingestion_run_repo = ingestion_run_repo
        self._normaliser = normalisation_service
        self._publisher = event_publisher
        self._owner_id = owner_id

    async def run(
        self,
        ticker: str,
        date_range: DateRange,
        fields: list[MarketDataField] | None = None,
    ) -> IngestionRun:
        """
        Execute a full ingestion run for one ticker over a date range.
        Returns the completed (or failed) IngestionRun.
        """
        if fields is None:
            fields = [
                MarketDataField.OPEN, MarketDataField.HIGH,
                MarketDataField.LOW, MarketDataField.CLOSE,
                MarketDataField.ADJUSTED_CLOSE, MarketDataField.VOLUME,
            ]

        instrument = await self._instrument_repo.find_by_ticker(ticker, "")
        if instrument is None:
            raise ValueError(
                f"Instrument with ticker '{ticker}' is not registered. "
                f"Register it via POST /api/v1/instruments before ingesting data."
            )

        run = IngestionRun(
            source_id=self._adapter.source_id(),
            owner_id=self._owner_id,
            as_of_date=date_range.end_date,
        )
        run = run.start()
        run = await self._ingestion_run_repo.save(run)

        try:
            raw_records = await self._adapter.fetch_prices(ticker, date_range, fields)
            logger.info(
                "ingestion_fetched_raw",
                extra={"ticker": ticker, "count": len(raw_records), "run_id": str(run.id)},
            )

            results = self._normaliser.normalise_batch(
                raw_records,
                instrument_id=instrument.id,
                source_id=self._adapter.source_id(),
                ingestion_run_id=run.id,
                field=MarketDataField.ADJUSTED_CLOSE,  # V1: normalise per-field in batch
            )

            valid = [r.normalised_record for r in results if r.normalised_record.validation_status == ValidationStatus.VALID]
            flagged = [r.normalised_record for r in results if r.normalised_record.validation_status == ValidationStatus.FLAGGED]
            rejected = [r.normalised_record for r in results if r.normalised_record.validation_status == ValidationStatus.REJECTED]

            appended = await self._data_series_repo.append_records(valid + flagged)
            logger.info(
                "ingestion_records_appended",
                extra={"appended": appended, "rejected": len(rejected), "run_id": str(run.id)},
            )

            outcomes = [r.outcomes[0] if r.outcomes else None for r in results]
            flat_outcomes = [o for o in outcomes if o is not None]

            run = run.complete(
                records_ingested=appended,
                records_flagged=len(flagged),
                records_rejected=len(rejected),
                outcomes=flat_outcomes,
            )
            run = await self._ingestion_run_repo.save(run)

            await self._publisher.publish(DataIngestionCompleted(
                aggregate_id=run.id,
                source_id=self._adapter.source_id(),
                as_of_date=date_range.end_date,
                records_ingested=appended,
                records_flagged=len(flagged),
                records_rejected=len(rejected),
                completed_at=datetime.now(UTC),
            ))

            # Detect and emit gaps
            gaps = await self._data_series_repo.detect_gaps(
                instrument.id, MarketDataField.ADJUSTED_CLOSE, date_range
            )
            for gap in gaps:
                await self._publisher.publish(DataGapDetected(
                    aggregate_id=instrument.id,
                    instrument_id=instrument.id,
                    field_name=MarketDataField.ADJUSTED_CLOSE.value,
                    gap_start=gap.start_date,
                    gap_end=gap.end_date,
                ))

        except Exception as exc:
            logger.exception("ingestion_run_failed", extra={"run_id": str(run.id)})
            run = run.fail(str(exc))
            run = await self._ingestion_run_repo.save(run)
            await self._publisher.publish(DataIngestionFailed(
                aggregate_id=run.id,
                source_id=self._adapter.source_id(),
                as_of_date=date_range.end_date,
                failure_reason=str(exc),
                failed_at=datetime.now(UTC),
            ))

        return run
