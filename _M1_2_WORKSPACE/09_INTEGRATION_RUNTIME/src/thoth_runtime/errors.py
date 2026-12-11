"""THOTH.ai Canonical Error Taxonomy (ThothError — REV7.1 & Addendum M1-F).

Private & Proprietary (D-019).
Matches THOTH_INTERFACE_CONTRACTS_v0.7.md §5 and THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md §3.6.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any


class ThothErrorCode(StrEnum):
    SCHEMA_400 = "THOTH-ERR-SCHEMA-400"
    VERSION_400 = "THOTH-ERR-VERSION-400"
    AUTH_401 = "THOTH-ERR-AUTH-401"
    POLICY_403 = "THOTH-ERR-POLICY-403"
    TIMEOUT_408 = "THOTH-ERR-TIMEOUT-408"
    IDEMPOTENCY_409 = "THOTH-ERR-IDEMPOTENCY-409"
    CONFLICT_409 = "THOTH-ERR-CONFLICT-409"
    CYCLE_422 = "THOTH-ERR-CYCLE-422"
    INTEGRITY_500 = "THOTH-ERR-INTEGRITY-500"
    NEURAL_UNAVAILABLE_503 = "THOTH-ERR-NEURAL-UNAVAILABLE-503"


class ThothError(Exception):
    """Fail-closed domain/security/contract exception for THOTH.ai."""

    def __init__(
        self,
        code: ThothErrorCode | str,
        reason: str,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = ThothErrorCode(code)
        self.reason = reason
        self.details = details or {}
        full_msg = f"{self.code.value}:{self.reason}"
        if message:
            full_msg = f"{full_msg} — {message}"
        super().__init__(full_msg)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code.value,
            "reason": self.reason,
            "message": str(self),
            "details": self.details,
        }
