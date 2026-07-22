"""Observatory initial schema

Revision ID: 0001
Revises:
Create Date: 2026-01-01 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "instruments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("asset_class", sa.String(50), nullable=False),
        sa.Column("primary_ticker", sa.String(20), nullable=False),
        sa.Column("exchange", sa.String(20), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, default=True),
        sa.Column("metadata", sa.JSON, nullable=False, default=dict),
        sa.UniqueConstraint("primary_ticker", "exchange", name="uq_instrument_ticker_exchange"),
        schema="observatory",
    )
    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("source_id", sa.String(36), nullable=False),
        sa.Column("owner_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("as_of_date", sa.Date, nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("records_ingested", sa.Integer, nullable=False, default=0),
        sa.Column("records_flagged", sa.Integer, nullable=False, default=0),
        sa.Column("records_rejected", sa.Integer, nullable=False, default=0),
        sa.Column("validation_outcomes", sa.JSON, nullable=False, default=list),
        sa.Column("failure_reason", sa.Text, nullable=True),
        schema="observatory",
    )
    op.create_table(
        "raw_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instrument_id", sa.String(36), nullable=False),
        sa.Column("source_id", sa.String(36), nullable=False),
        sa.Column("ingestion_run_id", sa.String(36), nullable=False),
        sa.Column("field", sa.String(50), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("value", sa.Numeric(precision=20, scale=6), nullable=False),
        sa.Column("raw_value", sa.Numeric(precision=20, scale=6), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        schema="observatory",
    )
    op.create_table(
        "normalised_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("raw_record_id", sa.String(36), nullable=False),
        sa.Column("instrument_id", sa.String(36), nullable=False),
        sa.Column("field", sa.String(50), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("value", sa.Numeric(precision=20, scale=6), nullable=False),
        sa.Column("adjustment_factor", sa.Numeric(precision=10, scale=6), nullable=False),
        sa.Column("adjustment_type", sa.String(20), nullable=False),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("validation_status", sa.String(20), nullable=False),
        sa.Column("validation_notes", sa.Text, nullable=True),
        sa.UniqueConstraint("instrument_id", "field", "date", name="uq_normalised_instrument_field_date"),
        schema="observatory",
    )
    op.create_table(
        "regime_classifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("derived_from", sa.String(36), nullable=True),
        sa.Column("superseded_by", sa.String(36), nullable=True),
        sa.Column("superseded_reason", sa.Text, nullable=True),
        sa.Column("regime_label", sa.String(100), nullable=False),
        sa.Column("valid_from", sa.Date, nullable=False),
        sa.Column("valid_to", sa.Date, nullable=True),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("model_version", sa.String(50), nullable=False),
        sa.Column("input_metrics", sa.JSON, nullable=False),
        sa.Column("classified_at", sa.DateTime(timezone=True), nullable=False),
        schema="observatory",
    )
    op.create_table(
        "alerts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("alert_type", sa.String(50), nullable=False),
        sa.Column("instrument_id", sa.String(36), nullable=True),
        sa.Column("triggered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("condition_snapshot", sa.JSON, nullable=False),
        sa.Column("acknowledged", sa.Boolean, nullable=False, default=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        schema="observatory",
    )
    op.create_table(
        "screens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=False, default=""),
        sa.Column("asset_class", sa.String(50), nullable=False),
        sa.Column("criteria", sa.JSON, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, default=True),
        schema="observatory",
    )
    op.create_table(
        "screen_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("screen_id", sa.String(36), nullable=False),
        sa.Column("run_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("as_of_date", sa.Date, nullable=False),
        sa.Column("instrument_ids", sa.JSON, nullable=False),
        sa.Column("instrument_count", sa.Integer, nullable=False),
        sa.Column("metadata", sa.JSON, nullable=False, default=dict),
        schema="observatory",
    )
    op.create_table(
        "historical_analogues",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("regime_id", sa.String(36), nullable=False),
        sa.Column("reference_period_start", sa.Date, nullable=False),
        sa.Column("reference_period_end", sa.Date, nullable=False),
        sa.Column("analogue_period_start", sa.Date, nullable=False),
        sa.Column("analogue_period_end", sa.Date, nullable=False),
        sa.Column("similarity_score", sa.Float, nullable=False),
        sa.Column("dimensions", sa.JSON, nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
        schema="observatory",
    )


def downgrade() -> None:
    op.drop_table("historical_analogues", schema="observatory")
    op.drop_table("screen_results", schema="observatory")
    op.drop_table("screens", schema="observatory")
    op.drop_table("alerts", schema="observatory")
    op.drop_table("regime_classifications", schema="observatory")
    op.drop_table("normalised_records", schema="observatory")
    op.drop_table("raw_records", schema="observatory")
    op.drop_table("ingestion_runs", schema="observatory")
    op.drop_table("instruments", schema="observatory")
