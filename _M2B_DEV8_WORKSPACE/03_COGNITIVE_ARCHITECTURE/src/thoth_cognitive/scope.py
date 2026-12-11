"""Temporal and Domain Scope Primitives for THOTH Cognitive Engine (M2-B Phase B1).

Private & Proprietary (D-019).
Strictly delegates temporal and identifier normalization to immutable M1.2 `thoth_memory.thoth_norm_v1`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Mapping

from thoth_memory.thoth_norm_v1 import (
    format_utc_rfc3339,
    normalize_identifier_lower,
    normalize_qualifiers,
    scopes_temporally_overlap,
    validate_positive_temporal_interval,
)
from thoth_runtime.errors import ThothError, ThothErrorCode


@dataclass(frozen=True, slots=True)
class QueryIntervalRecord:
    """Strictly positive semi-open UTC query interval [start_utc, end_utc) (start < end)."""

    start_utc: str
    end_utc: str
    start_dt: datetime
    end_dt: datetime

    @classmethod
    def from_utc(cls, start_utc: str, end_utc: str) -> QueryIntervalRecord:
        if end_utc is None:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_TEMPORAL_INTERVAL",
                "QueryInterval requires finite end_utc > start_utc.",
            )
        start_dt, end_dt = validate_positive_temporal_interval(start_utc, end_utc)
        assert end_dt is not None
        return cls(
            start_utc=format_utc_rfc3339(start_dt),
            end_utc=format_utc_rfc3339(end_dt),
            start_dt=start_dt,
            end_dt=end_dt,
        )

    def to_wire_dict(self) -> dict[str, str]:
        return {"start_utc": self.start_utc, "end_utc": self.end_utc}


@dataclass(frozen=True, slots=True)
class ScopeRecord:
    """Canonical entity scope with normalized domain/qualifiers and [valid_from, valid_to)."""

    domain: str
    qualifiers: tuple[tuple[str, str], ...]
    valid_from: str
    valid_to: str | None
    start_dt: datetime
    end_dt: datetime | None

    def __post_init__(self) -> None:
        if isinstance(self.qualifiers, Mapping):
            frozen_q = tuple(sorted((str(k), str(v)) for k, v in self.qualifiers.items()))
        else:
            frozen_q = tuple((str(k), str(v)) for k, v in self.qualifiers)
        object.__setattr__(self, "qualifiers", frozen_q)

    @classmethod
    def from_raw(
        cls,
        *,
        domain: str,
        qualifiers: dict[str, str] | Iterable[tuple[str, str]],
        valid_from: str,
        valid_to: str | None,
    ) -> ScopeRecord:
        dom_n = normalize_identifier_lower(domain, "domain")
        qual_n = normalize_qualifiers(qualifiers)
        start_dt, end_dt = validate_positive_temporal_interval(valid_from, valid_to)
        return cls(
            domain=dom_n,
            qualifiers=tuple(sorted(qual_n.items())),
            valid_from=format_utc_rfc3339(start_dt),
            valid_to=format_utc_rfc3339(end_dt) if end_dt is not None else None,
            start_dt=start_dt,
            end_dt=end_dt,
        )

    def qualifiers_dict(self) -> dict[str, str]:
        return dict(self.qualifiers)

    def same_domain_and_qualifiers(self, other: ScopeRecord) -> bool:
        return self.domain == other.domain and self.qualifiers == other.qualifiers

    def to_wire_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "qualifiers": dict(self.qualifiers),
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
        }


def covers(scope: ScopeRecord, slice_interval: QueryIntervalRecord) -> bool:
    """REV7.1 §3.1: TRUE iff scope.valid_from <= slice.start and (scope.valid_to is None or slice.end <= scope.valid_to)."""
    if scope.start_dt > slice_interval.start_dt:
        return False
    if scope.end_dt is not None and slice_interval.end_dt > scope.end_dt:
        return False
    return True


def intersects_query_interval(scope: ScopeRecord, query_interval: QueryIntervalRecord) -> bool:
    """TRUE iff semi-open scope [valid_from, valid_to) has non-empty intersection with [q_start, q_end)."""
    return scopes_temporally_overlap(
        scope.start_dt,
        scope.end_dt,
        query_interval.start_dt,
        query_interval.end_dt,
    )
