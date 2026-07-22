from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

from services.observatory.domain.enums.asset_class import AssetClass


@dataclass(frozen=True)
class Screen:
    """
    A rule-based filter producing a set of instruments meeting
    specified criteria at a point in time.

    criteria is a structured rule definition stored as a dict.
    It is never raw SQL — the ScreenService interprets criteria
    into queries. This keeps the domain free of persistence concerns.
    """

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    owner_id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    name: str = ""
    description: str = ""
    asset_class: AssetClass = AssetClass.EQUITY
    criteria: dict[str, Any] = field(default_factory=dict)
    is_active: bool = True

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Screen name cannot be empty")


@dataclass(frozen=True)
class ScreenResult:
    """
    The output of a single Screen run.

    instrument_ids is ordered by signal strength descending.
    metadata carries per-instrument field values that caused inclusion —
    stored so the researcher can see *why* each instrument passed the screen.
    """

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    screen_id: uuid.UUID = field(default_factory=uuid.uuid4)
    run_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    as_of_date: date = field(default_factory=lambda: datetime.now(UTC).date())
    instrument_ids: list[uuid.UUID] = field(default_factory=list)
    instrument_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.instrument_count != len(self.instrument_ids):
            raise ValueError(
                f"instrument_count ({self.instrument_count}) must equal "
                f"len(instrument_ids) ({len(self.instrument_ids)})"
            )
