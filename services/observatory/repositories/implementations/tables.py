"""
SQLAlchemy table definitions for the Observatory bounded context.

All tables live in the `observatory` schema.
No foreign keys reference any other schema — ever.
Column names mirror domain entity field names for clarity.
"""

from __future__ import annotations

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.connection import Base

SCHEMA = "observatory"


class InstrumentTable(Base):
    __tablename__ = "instruments"
    __table_args__ = (
        UniqueConstraint("primary_ticker", "exchange", name="uq_instrument_ticker_exchange"),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    owner_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_class: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    primary_ticker: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(20), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    metadata_: Mapped[object] = mapped_column("metadata", JSON, nullable=False, default=dict)


class RawRecordTable(Base):
    __tablename__ = "raw_records"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    instrument_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    source_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    ingestion_run_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    field: Mapped[str] = mapped_column(String(50), nullable=False)
    date: Mapped[object] = mapped_column(Date, nullable=False, index=True)
    value: Mapped[object] = mapped_column(Numeric(precision=20, scale=6), nullable=False)
    raw_value: Mapped[object] = mapped_column(Numeric(precision=20, scale=6), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    ingested_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)


class NormalisedRecordTable(Base):
    __tablename__ = "normalised_records"
    __table_args__ = (
        UniqueConstraint(
            "instrument_id", "field", "date",
            name="uq_normalised_instrument_field_date"
        ),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    raw_record_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    instrument_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    field: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    date: Mapped[object] = mapped_column(Date, nullable=False, index=True)
    value: Mapped[object] = mapped_column(Numeric(precision=20, scale=6), nullable=False)
    adjustment_factor: Mapped[object] = mapped_column(Numeric(precision=10, scale=6), nullable=False)
    adjustment_type: Mapped[str] = mapped_column(String(20), nullable=False)
    validated_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    validation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class RegimeClassificationTable(Base):
    __tablename__ = "regime_classifications"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    owner_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    derived_from: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    superseded_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    superseded_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    regime_label: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    valid_from: Mapped[object] = mapped_column(Date, nullable=False)
    valid_to: Mapped[object] = mapped_column(Date, nullable=True, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    input_metrics: Mapped[object] = mapped_column(JSON, nullable=False)
    classified_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)


class IngestionRunTable(Base):
    __tablename__ = "ingestion_runs"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    source_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    as_of_date: Mapped[object] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    started_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=True)
    records_ingested: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_flagged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_rejected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_outcomes: Mapped[object] = mapped_column(JSON, nullable=False, default=list)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class AlertTable(Base):
    __tablename__ = "alerts"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    owner_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    instrument_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    triggered_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    condition_snapshot: Mapped[object] = mapped_column(JSON, nullable=False)
    acknowledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    acknowledged_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=True)


class ScreenTable(Base):
    __tablename__ = "screens"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    owner_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    asset_class: Mapped[str] = mapped_column(String(50), nullable=False)
    criteria: Mapped[object] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ScreenResultTable(Base):
    __tablename__ = "screen_results"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    screen_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    run_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    as_of_date: Mapped[object] = mapped_column(Date, nullable=False)
    instrument_ids: Mapped[object] = mapped_column(JSON, nullable=False)
    instrument_count: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_: Mapped[object] = mapped_column("metadata", JSON, nullable=False, default=dict)


class HistoricalAnalogueTable(Base):
    __tablename__ = "historical_analogues"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    regime_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    reference_period_start: Mapped[object] = mapped_column(Date, nullable=False)
    reference_period_end: Mapped[object] = mapped_column(Date, nullable=False)
    analogue_period_start: Mapped[object] = mapped_column(Date, nullable=False)
    analogue_period_end: Mapped[object] = mapped_column(Date, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    dimensions: Mapped[object] = mapped_column(JSON, nullable=False)
    computed_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
