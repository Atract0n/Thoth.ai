"""Exact 1D Rational Interval Algebra without Epsilon (M2-B Phase B1).

Private & Proprietary (D-019).
Operates strictly in Q U {-inf, +inf} via stdlib `fractions.Fraction` and None sentinels.
Zero floating-point arithmetic, zero epsilon constants, exact canonical wire serialization
delegated to immutable M1.2 `thoth_memory.thoth_norm_v1`.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Iterable

from thoth_memory.thoth_norm_v1 import (
    serialize_fraction,
    validate_rational_interval_wire,
)
from thoth_runtime.errors import ThothError, ThothErrorCode

from thoth_cognitive.entities import OperationTelemetry

# Exact total-order boundary key types (REV7.1 §4.2.2):
# lo_key: -inf -> (0, Fraction(0), 0); finite (val, closed) -> (1, val, 0 if closed else 1)
# hi_key: finite (val, closed) -> (1, val, 1 if closed else 0); +inf -> (2, Fraction(0), 0)
BoundKey = tuple[int, Fraction, int]


def make_lo_key(low: Fraction | None, low_closed: bool) -> BoundKey:
    if low is None:
        return (0, Fraction(0), 0)
    return (1, low, 0 if low_closed else 1)


def make_hi_key(high: Fraction | None, high_closed: bool) -> BoundKey:
    if high is None:
        return (2, Fraction(0), 0)
    return (1, high, 1 if high_closed else 0)


def is_empty_bounds(
    low: Fraction | None,
    low_closed: bool,
    high: Fraction | None,
    high_closed: bool,
) -> bool:
    if low is not None and high is not None:
        if low > high:
            return True
        if low == high and not (low_closed and high_closed):
            return True
    return False


def fraction_bit_length(val: Fraction | None) -> int:
    if val is None:
        return 0
    return max(abs(val.numerator).bit_length(), val.denominator.bit_length())


@dataclass(frozen=True, slots=True)
class RationalIntervalExact:
    """Non-empty exact 1D rational interval over Q U {-inf, +inf} (allows degenerate [c, c])."""

    low: Fraction | None
    low_closed: bool
    high: Fraction | None
    high_closed: bool
    unit_si: str | None = None

    def __post_init__(self) -> None:
        if self.low is not None and not isinstance(self.low, Fraction):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "NON_CANONICAL_RATIONAL",
                f"low bound must be Fraction or None, got {type(self.low).__name__}.",
            )
        if self.high is not None and not isinstance(self.high, Fraction):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "NON_CANONICAL_RATIONAL",
                f"high bound must be Fraction or None, got {type(self.high).__name__}.",
            )
        if self.low is None and self.low_closed:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_INFINITE_BOUND_CLOSURE",
                "Lower bound -inf MUST have low_closed == False.",
            )
        if self.high is None and self.high_closed:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_INFINITE_BOUND_CLOSURE",
                "Upper bound +inf MUST have high_closed == False.",
            )
        if is_empty_bounds(self.low, self.low_closed, self.high, self.high_closed):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "EMPTY_NUMERIC_INTERVAL",
                f"Interval is empty: ({self.low}, {self.low_closed}, {self.high}, {self.high_closed}).",
            )

    @classmethod
    def from_wire(cls, wire: dict[str, Any]) -> RationalIntervalExact:
        if not isinstance(wire, dict):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_NUMERIC_INTERVAL",
                "RationalInterval wire payload must be an object.",
            )
        lo_raw, lo_c, hi_raw, hi_c = validate_rational_interval_wire(
            wire.get("low_exact"),
            wire.get("low_closed"),  # type: ignore[arg-type]
            wire.get("high_exact"),
            wire.get("high_closed"),  # type: ignore[arg-type]
        )
        lo = None if lo_raw == "-inf" else lo_raw
        hi = None if hi_raw == "+inf" else hi_raw
        assert lo is None or isinstance(lo, Fraction)
        assert hi is None or isinstance(hi, Fraction)
        unit_si = wire.get("unit_si")
        if unit_si is not None and (not isinstance(unit_si, str) or not unit_si):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_UNIT_SI",
                "unit_si must be a non-empty string or null.",
            )
        return cls(low=lo, low_closed=lo_c, high=hi, high_closed=hi_c, unit_si=unit_si)

    def to_wire(self, include_unit_si: bool = True) -> dict[str, Any]:
        out: dict[str, Any] = {
            "low_exact": "-inf" if self.low is None else serialize_fraction(self.low),
            "low_closed": self.low_closed,
            "high_exact": "+inf" if self.high is None else serialize_fraction(self.high),
            "high_closed": self.high_closed,
        }
        if include_unit_si and self.unit_si is not None:
            out["unit_si"] = self.unit_si
        return out

    def lo_key(self) -> BoundKey:
        return make_lo_key(self.low, self.low_closed)

    def hi_key(self) -> BoundKey:
        return make_hi_key(self.high, self.high_closed)

    def is_point(self) -> bool:
        return self.low is not None and self.high is not None and self.low == self.high and self.low_closed and self.high_closed

    def max_bit_length(self) -> int:
        return max(fraction_bit_length(self.low), fraction_bit_length(self.high))

    def _assert_unit_compatible(self, other: RationalIntervalExact) -> str | None:
        if self.unit_si is not None and other.unit_si is not None and self.unit_si != other.unit_si:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                f"Incompatible SI units: {self.unit_si!r} vs {other.unit_si!r}.",
            )
        return self.unit_si if self.unit_si is not None else other.unit_si

    def intersect(
        self,
        other: RationalIntervalExact,
        telemetry: OperationTelemetry | None = None,
    ) -> RationalIntervalExact | None:
        unit = self._assert_unit_compatible(other)
        if telemetry is not None:
            telemetry.rational_comparisons += 3
            telemetry.record_bits(max(self.max_bit_length(), other.max_bit_length()))
        lk_self = self.lo_key()
        lk_other = other.lo_key()
        if lk_self >= lk_other:
            lo, lo_c = self.low, self.low_closed
        else:
            lo, lo_c = other.low, other.low_closed

        hk_self = self.hi_key()
        hk_other = other.hi_key()
        if hk_self <= hk_other:
            hi, hi_c = self.high, self.high_closed
        else:
            hi, hi_c = other.high, other.high_closed

        if is_empty_bounds(lo, lo_c, hi, hi_c):
            return None
        return RationalIntervalExact(low=lo, low_closed=lo_c, high=hi, high_closed=hi_c, unit_si=unit)

    def subset_of(
        self,
        other: RationalIntervalExact,
        telemetry: OperationTelemetry | None = None,
    ) -> bool:
        self._assert_unit_compatible(other)
        if telemetry is not None:
            telemetry.rational_comparisons += 2
            telemetry.record_bits(max(self.max_bit_length(), other.max_bit_length()))
        return other.lo_key() <= self.lo_key() and self.hi_key() <= other.hi_key()

    def subtract(
        self,
        other: RationalIntervalExact,
        telemetry: OperationTelemetry | None = None,
    ) -> tuple[RationalIntervalExact, ...]:
        """Exact set difference self \\ other yielding 0, 1, or 2 disjoint intervals (no epsilon)."""
        unit = self._assert_unit_compatible(other)
        inter = self.intersect(other, telemetry=telemetry)
        if inter is None:
            return (self,)

        out: list[RationalIntervalExact] = []
        # Left remainder: points in self strictly below inter.low
        if inter.low is not None:
            left_hi = inter.low
            left_hi_c = not inter.low_closed
            if not is_empty_bounds(self.low, self.low_closed, left_hi, left_hi_c):
                out.append(
                    RationalIntervalExact(
                        low=self.low,
                        low_closed=self.low_closed,
                        high=left_hi,
                        high_closed=left_hi_c,
                        unit_si=unit,
                    )
                )
        # Right remainder: points in self strictly above inter.high
        if inter.high is not None:
            right_lo = inter.high
            right_lo_c = not inter.high_closed
            if not is_empty_bounds(right_lo, right_lo_c, self.high, self.high_closed):
                out.append(
                    RationalIntervalExact(
                        low=right_lo,
                        low_closed=right_lo_c,
                        high=self.high,
                        high_closed=self.high_closed,
                        unit_si=unit,
                    )
                )
        return tuple(out)


def _touch_or_overlap(a: RationalIntervalExact, b: RationalIntervalExact) -> bool:
    """Assuming a.lo_key() <= b.lo_key(), TRUE iff a U b is a single contiguous interval."""
    if a.high is None:
        return True
    if b.low is None:
        return True
    if b.low < a.high:
        return True
    if b.low == a.high and (a.high_closed or b.low_closed):
        return True
    return False


def union_canonical(
    intervals: Iterable[RationalIntervalExact],
    telemetry: OperationTelemetry | None = None,
) -> tuple[RationalIntervalExact, ...]:
    """Canonical disjoint, non-adjacent, sorted union of 1D rational intervals in O(k log k)."""
    items = list(intervals)
    if not items:
        return ()
    for iv in items:
        if telemetry is not None:
            telemetry.record_bits(iv.max_bit_length())
    items.sort(key=lambda iv: (iv.lo_key(), iv.hi_key()))
    if telemetry is not None:
        telemetry.rational_comparisons += len(items) * max(1, len(items).bit_length())

    merged: list[RationalIntervalExact] = [items[0]]
    for nxt in items[1:]:
        cur = merged[-1]
        unit = cur._assert_unit_compatible(nxt)
        if telemetry is not None:
            telemetry.rational_comparisons += 2
        if _touch_or_overlap(cur, nxt):
            if nxt.hi_key() > cur.hi_key():
                merged[-1] = RationalIntervalExact(
                    low=cur.low,
                    low_closed=cur.low_closed,
                    high=nxt.high,
                    high_closed=nxt.high_closed,
                    unit_si=unit,
                )
        else:
            merged.append(nxt)
    return tuple(merged)


def intersect_all(
    intervals: Iterable[RationalIntervalExact],
    telemetry: OperationTelemetry | None = None,
) -> RationalIntervalExact | None:
    """Exact intersection of a non-empty iterable of intervals; None if empty."""
    it = iter(intervals)
    try:
        acc: RationalIntervalExact | None = next(it)
    except StopIteration:
        return None
    for nxt in it:
        if acc is None:
            return None
        acc = acc.intersect(nxt, telemetry=telemetry)
    return acc


def subtract_union(
    base: RationalIntervalExact,
    neg_intervals: Iterable[RationalIntervalExact],
    telemetry: OperationTelemetry | None = None,
) -> tuple[RationalIntervalExact, ...]:
    """Compute exact canonical disjoint intervals for base \\ Union(neg_intervals) in O(m log m)."""
    clipped: list[RationalIntervalExact] = []
    for neg in neg_intervals:
        inter = base.intersect(neg, telemetry=telemetry)
        if inter is not None:
            clipped.append(inter)
    if not clipped:
        return (base,)

    merged_neg = union_canonical(clipped, telemetry=telemetry)
    fragments: list[RationalIntervalExact] = []
    cur_lo, cur_lo_c = base.low, base.low_closed
    unit = base.unit_si

    for neg in merged_neg:
        # Remainder strictly before neg.low
        if neg.low is not None:
            rem_hi = neg.low
            rem_hi_c = not neg.low_closed
            if not is_empty_bounds(cur_lo, cur_lo_c, rem_hi, rem_hi_c):
                fragments.append(
                    RationalIntervalExact(
                        low=cur_lo,
                        low_closed=cur_lo_c,
                        high=rem_hi,
                        high_closed=rem_hi_c,
                        unit_si=unit,
                    )
                )
        # Advance cursor past neg.high
        if neg.high is None:
            return tuple(fragments)
        cur_lo = neg.high
        cur_lo_c = not neg.high_closed

    if not is_empty_bounds(cur_lo, cur_lo_c, base.high, base.high_closed):
        fragments.append(
            RationalIntervalExact(
                low=cur_lo,
                low_closed=cur_lo_c,
                high=base.high,
                high_closed=base.high_closed,
                unit_si=unit,
            )
        )
    return tuple(fragments)


def validate_within_universe(
    interval: RationalIntervalExact,
    u_pred: RationalIntervalExact,
) -> None:
    """Enforce physical predicate domain U_pred and matching SI unit (REV7.1 §4.2.2)."""
    if u_pred.unit_si is not None and interval.unit_si != u_pred.unit_si:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_QUERY_TARGET_SPEC",
            f"Interval unit_si {interval.unit_si!r} does not match predicate unit_si {u_pred.unit_si!r}.",
        )
    if not interval.subset_of(u_pred):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "OUT_OF_PHYSICAL_DOMAIN",
            f"Interval {interval.to_wire()} lies outside U_pred {u_pred.to_wire()}.",
        )
