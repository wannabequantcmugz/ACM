"""
Instrument — the central aggregate root of Observatory.

All market data in Observatory exists in relation to an Instrument.
An Instrument is never deleted — it may be deactivated.

An Instrument has one canonical identity regardless of how many tickers
or codes reference it across data sources.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from services.observatory.domain.enums.asset_class import AssetClass


@dataclass(frozen=True)
class Instrument:
    """
    Canonical identity of a tradeable security or market series.

    metadata carries extensible, source-agnostic attributes:
    ISIN, CUSIP, sector, industry, market cap tier, etc.
    It is never queried by the domain layer — it is for display
    and future enrichment only.
    """

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    owner_id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    name: str = ""
    asset_class: AssetClass = AssetClass.EQUITY
    primary_ticker: str = ""
    exchange: str = ""
    currency: str = "USD"
    is_active: bool = True
    metadata: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Instrument name cannot be empty")
        if not self.primary_ticker:
            raise ValueError("Instrument primary_ticker cannot be empty")
        if not self.currency or len(self.currency) != 3:  # noqa: PLR2004
            raise ValueError(f"currency must be a 3-character ISO code, got '{self.currency}'")

    def deactivate(self) -> "Instrument":
        """Return a deactivated copy. Does not mutate self."""
        return Instrument(
            id=self.id,
            owner_id=self.owner_id,
            created_at=self.created_at,
            name=self.name,
            asset_class=self.asset_class,
            primary_ticker=self.primary_ticker,
            exchange=self.exchange,
            currency=self.currency,
            is_active=False,
            metadata=self.metadata,
        )
