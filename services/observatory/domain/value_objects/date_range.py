"""
DateRange value object.

Immutable. Defined entirely by its fields.
Validation is enforced at construction — an invalid DateRange cannot exist.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DateRange:
    start_date: date
    end_date: date  # inclusive

    def __post_init__(self) -> None:
        if self.end_date < self.start_date:
            raise ValueError(
                f"DateRange end_date ({self.end_date}) must be >= start_date ({self.start_date})"
            )

    @property
    def days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    def contains(self, d: date) -> bool:
        return self.start_date <= d <= self.end_date

    def overlaps(self, other: "DateRange") -> bool:
        return self.start_date <= other.end_date and self.end_date >= other.start_date
