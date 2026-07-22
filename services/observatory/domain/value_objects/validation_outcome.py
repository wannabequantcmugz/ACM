from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationOutcome:
    check_name: str
    passed: bool
    detail: str | None = None

    def __post_init__(self) -> None:
        if not self.check_name:
            raise ValueError("check_name cannot be empty")


@dataclass(frozen=True)
class DataSourceReference:
    source_id: uuid.UUID
    source_name: str       # e.g. "YAHOO_FINANCE", "POLYGON", "FRED"
    source_field: str      # the exact field name as the provider calls it

    def __post_init__(self) -> None:
        if not self.source_name:
            raise ValueError("source_name cannot be empty")
        if not self.source_field:
            raise ValueError("source_field cannot be empty")
