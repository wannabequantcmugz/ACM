"""
RegimeClassification — a labelled period of coherent market character.

Append-only: reclassification produces a new entity that supersedes
the prior one. The prior entity is never deleted or overwritten.

Only one RegimeClassification may be OPEN (valid_to = None) at a time.
This invariant is enforced at the repository level.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any


@dataclass(frozen=True)
class RegimeClassification:
    """
    Assignment of a time period to a labelled market regime.

    regime_label examples: "RISK_ON_TRENDING", "HIGH_VOL_MEAN_REVERTING",
    "RISK_OFF_DEFENSIVE", "LOW_VOL_RANGE_BOUND"

    Labels are strings, not a closed enum, because regime taxonomy
    evolves as the model improves. The model_version field records
    which version of the regime model produced this classification.

    confidence: 0.0–1.0. The model's self-reported confidence in
    the classification. Used by Lens when surfacing regime context.

    input_metrics: the specific values that produced this classification.
    Stored as a dict for auditability. The regime model owns the schema
    of this dict — Observatory just persists it.
    """

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    owner_id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    # Lineage — for regime reclassification
    derived_from: uuid.UUID | None = None
    superseded_by: uuid.UUID | None = None
    superseded_reason: str | None = None

    regime_label: str = ""
    valid_from: date = field(default_factory=lambda: datetime.now(UTC).date())
    valid_to: date | None = None       # None = current regime
    confidence: float = 1.0
    model_version: str = ""
    input_metrics: dict[str, Any] = field(default_factory=dict)
    classified_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.regime_label:
            raise ValueError("regime_label cannot be empty")
        if not (0.0 <= self.confidence <= 1.0):
            raise ValueError(f"confidence must be in [0.0, 1.0], got {self.confidence}")
        if self.valid_to is not None and self.valid_to < self.valid_from:
            raise ValueError(
                f"valid_to ({self.valid_to}) cannot be before valid_from ({self.valid_from})"
            )
        if not self.model_version:
            raise ValueError("model_version cannot be empty — regime classifications must be reproducible")

    @property
    def is_current(self) -> bool:
        """The current regime has no closing date."""
        return self.valid_to is None

    def close(
        self,
        closed_on: date,
        replacement_id: uuid.UUID,
        reason: str,
    ) -> "RegimeClassification":
        """
        Produce a closed copy of this classification.

        Does not mutate self. Returns a new instance with valid_to,
        superseded_by, and superseded_reason populated.
        """
        if not self.is_current:
            raise ValueError(
                f"Cannot close a RegimeClassification that is already closed "
                f"(valid_to={self.valid_to})"
            )
        return RegimeClassification(
            id=self.id,
            owner_id=self.owner_id,
            created_at=self.created_at,
            derived_from=self.derived_from,
            superseded_by=replacement_id,
            superseded_reason=reason,
            regime_label=self.regime_label,
            valid_from=self.valid_from,
            valid_to=closed_on,
            confidence=self.confidence,
            model_version=self.model_version,
            input_metrics=self.input_metrics,
            classified_at=self.classified_at,
        )
