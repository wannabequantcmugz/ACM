"""
ContextWindow value object.

A computed statistical summary of a DataSeries over a rolling horizon.
Never the source of truth — always recomputable from underlying data.
Cached in Redis; invalidated when new NormalisedRecords arrive.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime

from services.observatory.domain.enums.market_data_field import MarketDataField


@dataclass(frozen=True)
class ContextWindow:
    instrument_id: uuid.UUID
    field: MarketDataField
    as_of_date: date
    horizon_days: int
    mean: float
    std_dev: float
    z_score: float | None       # None when std_dev == 0 (constant series)
    percentile_rank: float      # 0.0 – 100.0
    min_value: float
    max_value: float
    sample_size: int            # actual number of observations used
    computed_at: datetime

    def __post_init__(self) -> None:
        if self.horizon_days <= 0:
            raise ValueError(f"horizon_days must be positive, got {self.horizon_days}")
        if not (0.0 <= self.percentile_rank <= 100.0):
            raise ValueError(
                f"percentile_rank must be in [0, 100], got {self.percentile_rank}"
            )
        if self.sample_size <= 0:
            raise ValueError(f"sample_size must be positive, got {self.sample_size}")

    @property
    def is_statistically_meaningful(self) -> bool:
        """
        A context window with fewer than 20 observations should not be
        used for regime classification or hypothesis seeding.
        """
        return self.sample_size >= 20
