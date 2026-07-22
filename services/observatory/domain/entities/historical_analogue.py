from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from services.observatory.domain.value_objects.date_range import DateRange


@dataclass(frozen=True)
class HistoricalAnalogue:
    """
    A past period identified as structurally similar to a reference period
    across a defined set of dimensions.

    similarity_score: 0.0–1.0, weighted composite across dimensions.
    dimensions: per-dimension scores stored for researcher inspection.
    regime_id: the RegimeClassification that triggered this analogue search.
    """

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    regime_id: uuid.UUID = field(default_factory=uuid.uuid4)
    reference_period: DateRange = field(
        default_factory=lambda: DateRange(
            datetime.now(UTC).date(), datetime.now(UTC).date()
        )
    )
    analogue_period: DateRange = field(
        default_factory=lambda: DateRange(
            datetime.now(UTC).date(), datetime.now(UTC).date()
        )
    )
    similarity_score: float = 0.0
    dimensions: dict[str, float] = field(default_factory=dict)
    computed_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not (0.0 <= self.similarity_score <= 1.0):
            raise ValueError(
                f"similarity_score must be in [0.0, 1.0], got {self.similarity_score}"
            )
