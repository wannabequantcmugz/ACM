"""
Shared base domain event for all ACM bounded contexts.

Domain events are immutable records of something that happened.
They are never deleted. They carry enough information that a consumer
does not need to re-query the source context to understand what occurred.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime


def _now_utc() -> datetime:
    return datetime.now(UTC)


def _new_uuid() -> uuid.UUID:
    return uuid.uuid4()


@dataclass(frozen=True)
class BaseDomainEvent:
    """
    Immutable base for all ACM domain events.

    event_id
        Unique identity for this specific event occurrence.

    event_type
        Fully qualified event name. Convention: ContextName.EventName
        e.g. "Observatory.RegimeChanged", "EdgeCore.HypothesisCreated"

    aggregate_id
        The id of the aggregate root that produced this event.

    occurred_at
        Immutable. The moment this event occurred in the domain,
        not when it was persisted or published.
        Always UTC.

    context
        The bounded context that emitted this event.
        Consumers use this to route and filter.
    """

    event_id: uuid.UUID = field(default_factory=_new_uuid)
    event_type: str = ""
    aggregate_id: uuid.UUID = field(default_factory=_new_uuid)
    occurred_at: datetime = field(default_factory=_now_utc)
    context: str = ""
