"""
Shared base entity for all ACM bounded contexts.

Every artifact in every context inherits from BaseEntity.
This is the provenance contract: id, lineage, ownership, and timestamps
are non-negotiable fields on every domain object.

Architectural principle enforced here:
  - Principle 4: Every artifact knows where it came from, why it exists,
    and what superseded it.
  - Principle 2: Authorship is recorded from the first record.
  - Principle 3: Nothing is mutated. Supersession is recorded as new fields,
    not overwrites.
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
class BaseEntity:
    """
    Immutable base for all ACM domain entities.

    frozen=True enforces that entities are not mutated after creation.
    State changes produce new entities with explicit supersession references.

    Fields
    ------
    id
        Globally unique, immutable identity. Never reused, never reassigned.

    lineage_root_id
        Points to the originating Observation that began this knowledge chain.
        For root entities (Observations themselves), this equals id.
        For all derived artifacts, this must be set to the root's id.
        This is the field that makes the provenance chain reconstructable
        across all bounded contexts.

    derived_from
        Points to the immediate predecessor in this artifact's lineage.
        None only for root entities (Observations).

    superseded_by
        Points to the artifact that replaced this one.
        None for active artifacts.
        Set when a new version or reclassification is produced.

    superseded_reason
        Human-readable explanation of why this artifact was superseded.
        Required when superseded_by is set.

    owner_id
        The ACM user who created this artifact.
        In V1 this is always the single user.
        In V2+ this becomes the basis for multi-user visibility and attribution.
        Never null — every artifact has an owner.

    created_at
        Immutable. Set once at creation, never changed.
        This is the timestamp used in all audit and provenance queries.
    """

    id: uuid.UUID = field(default_factory=_new_uuid)
    lineage_root_id: uuid.UUID = field(default_factory=_new_uuid)
    derived_from: uuid.UUID | None = None
    superseded_by: uuid.UUID | None = None
    superseded_reason: str | None = None
    owner_id: uuid.UUID = field(default_factory=_new_uuid)
    created_at: datetime = field(default_factory=_now_utc)

    def is_active(self) -> bool:
        """An artifact is active if nothing has superseded it."""
        return self.superseded_by is None

    def supersede(
        self,
        replacement_id: uuid.UUID,
        reason: str,
    ) -> "BaseEntity":
        """
        Produce a closed version of this entity pointing to its replacement.

        This method does not mutate self. It returns a new instance with
        superseded_by and superseded_reason populated.

        The replacement artifact is created separately by the caller —
        this method only closes the current artifact.
        """
        return self.__class__(
            **{
                **self.__dict__,
                "superseded_by": replacement_id,
                "superseded_reason": reason,
            }
        )
