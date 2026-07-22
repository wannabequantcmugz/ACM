"""
Observatory persistence table definitions.

These are SQLAlchemy table definitions only — not domain entities.
Domain entities are plain frozen dataclasses in domain/entities/.
Repositories map between them.

This module is imported by Alembic's env.py so migrations
can detect schema changes automatically.
"""

from .tables import (
    AlertTable,
    HistoricalAnalogueTable,
    IngestionRunTable,
    InstrumentTable,
    NormalisedRecordTable,
    RawRecordTable,
    RegimeClassificationTable,
    ScreenResultTable,
    ScreenTable,
)

__all__ = [
    "AlertTable",
    "HistoricalAnalogueTable",
    "IngestionRunTable",
    "InstrumentTable",
    "NormalisedRecordTable",
    "RawRecordTable",
    "RegimeClassificationTable",
    "ScreenResultTable",
    "ScreenTable",
]
