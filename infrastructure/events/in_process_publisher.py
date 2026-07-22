"""
In-process event publisher — V1 implementation.

Synchronous, single-process pub/sub. No persistence, no delivery guarantees
beyond the current process. Correct for V1 where Observatory and EdgeCore
are co-located in one deployment.

Replace with RedisStreamsPublisher when bounded contexts are split
into separate processes. Zero domain code changes required at that point —
only the injection binding in main.py changes.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from collections.abc import Callable, Coroutine
from typing import Any

from shared.domain.base_event import BaseDomainEvent

logger = logging.getLogger(__name__)

Handler = Callable[[BaseDomainEvent], Coroutine[Any, Any, None]]


class InProcessPublisher:
    """
    In-process implementation of the EventPublisher protocol.

    Thread-safety: not guaranteed. V1 is single-process, single-threaded
    async — this is acceptable. V2+ uses Redis Streams which is inherently
    safe across processes.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: Handler) -> None:
        """
        Register an async handler for a given event type.

        event_type must match the event's event_type field exactly.
        Convention: "Observatory.RegimeChanged"
        """
        self._handlers[event_type].append(handler)
        logger.debug(
            "event_handler_registered",
            extra={"event_type": event_type, "handler": handler.__qualname__},
        )

    async def publish(self, event: BaseDomainEvent) -> None:
        """
        Publish an event to all registered handlers for its type.

        Handlers are called sequentially. A failing handler logs the error
        and does not prevent subsequent handlers from running.
        This is intentional: one broken subscriber must not silence others.
        """
        handlers = self._handlers.get(event.event_type, [])

        if not handlers:
            logger.debug(
                "event_published_no_subscribers",
                extra={"event_type": event.event_type, "event_id": str(event.event_id)},
            )
            return

        for handler in handlers:
            try:
                await handler(event)
            except Exception:
                logger.exception(
                    "event_handler_failed",
                    extra={
                        "event_type": event.event_type,
                        "event_id": str(event.event_id),
                        "handler": handler.__qualname__,
                    },
                )

    async def publish_all(self, events: list[BaseDomainEvent]) -> None:
        """Convenience method: publish a list of events in order."""
        await asyncio.gather(*[self.publish(event) for event in events])
