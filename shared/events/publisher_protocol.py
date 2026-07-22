"""
Event publisher protocol.

This is the only interface domain services use to emit events.
The implementation — in-process (V1) or Redis Streams (V2+) — is injected
at application startup and never imported by domain code.

Replacing the event transport requires zero domain code changes.
"""

from __future__ import annotations

from typing import Protocol

from shared.domain.base_event import BaseDomainEvent


class EventPublisher(Protocol):
    """
    Minimal event publishing contract.

    publish() is fire-and-forget from the domain's perspective.
    Delivery guarantees depend on the implementation, not the interface.
    """

    async def publish(self, event: BaseDomainEvent) -> None:
        """Publish a domain event to all registered subscribers."""
        ...

    def subscribe(self, event_type: str, handler: object) -> None:
        """Register a handler for a specific event type."""
        ...
