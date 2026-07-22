from enum import StrEnum


class ValidationStatus(StrEnum):
    VALID = "VALID"
    FLAGGED = "FLAGGED"      # Fails a non-critical check. Used with caution.
    REJECTED = "REJECTED"    # Fails a critical check. Never used in computation.
