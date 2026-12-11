"""Completely Independent Raw-Fraction 1D Interval Reference Oracle (Mission 05.1 C-03).

Private & Proprietary (D-019).
DOES NOT import `thoth_cognitive.rational_intervals` or `thoth_cognitive.witness_fde_1d`.
Represents an interval purely as a 4-tuple `(lo, lo_closed, hi, hi_closed)` where:
  - `lo` is `Fraction` or `None` (-inf)
  - `hi` is `Fraction` or `None` (+inf)
Provides independent implementation of intersection, subset, subtraction, union-cover,
and brute-force `W+` / `W-_aff` / `W-` reference checks to close C-03 implementation independence.
"""

from __future__ import annotations

import itertools
from fractions import Fraction
from typing import Sequence

RawInterval = tuple[Fraction | None, bool, Fraction | None, bool]


def _lo_cmp(iv: RawInterval) -> tuple[int, Fraction, int]:
    lo, lc, _, _ = iv
    if lo is None:
        return (0, Fraction(0), 0)
    return (1, lo, 0 if lc else 1)


def _hi_cmp(iv: RawInterval) -> tuple[int, Fraction, int]:
    _, _, hi, hc = iv
    if hi is None:
        return (2, Fraction(0), 0)
    return (1, hi, 1 if hc else 0)


def raw_is_nonempty(iv: RawInterval) -> bool:
    lo, lc, hi, hc = iv
    if lo is not None and hi is not None:
        if lo > hi:
            return False
        if lo == hi and not (lc and hc):
            return False
    return True


def raw_intersect(a: RawInterval, b: RawInterval) -> RawInterval | None:
    if _lo_cmp(a) >= _lo_cmp(b):
        lo, lc = a[0], a[1]
    else:
        lo, lc = b[0], b[1]
    if _hi_cmp(a) <= _hi_cmp(b):
        hi, hc = a[2], a[3]
    else:
        hi, hc = b[2], b[3]
    cand = (lo, lc, hi, hc)
    return cand if raw_is_nonempty(cand) else None


def raw_intersect_many(ivs: Sequence[RawInterval]) -> RawInterval | None:
    if not ivs:
        return None
    cur: RawInterval | None = ivs[0]
    for nxt in ivs[1:]:
        assert cur is not None
        cur = raw_intersect(cur, nxt)
        if cur is None:
            return None
    return cur


def raw_subset_of(sub: RawInterval, sup: RawInterval) -> bool:
    return _lo_cmp(sub) >= _lo_cmp(sup) and _hi_cmp(sub) <= _hi_cmp(sup)


def raw_subtract(base: RawInterval, cut: RawInterval) -> list[RawInterval]:
    ov = raw_intersect(base, cut)
    if ov is None:
        return [base]
    out: list[RawInterval] = []
    # Left remainder: base.lo up to ov.lo (inverted closure)
    if ov[0] is not None:
        left: RawInterval = (base[0], base[1], ov[0], not ov[1])
        if raw_is_nonempty(left):
            out.append(left)
    # Right remainder: ov.hi (inverted closure) up to base.hi
    if ov[2] is not None:
        right: RawInterval = (ov[2], not ov[3], base[2], base[3])
        if raw_is_nonempty(right):
            out.append(right)
    return out


def raw_subtract_many(base: RawInterval, cuts: Sequence[RawInterval]) -> list[RawInterval]:
    rem = [base]
    for cut in cuts:
        nxt: list[RawInterval] = []
        for piece in rem:
            nxt.extend(raw_subtract(piece, cut))
        rem = nxt
        if not rem:
            break
    return rem


def independent_brute_pos_and_neg_aff(
    labeled_a: Sequence[tuple[str, RawInterval]],
    query_k: RawInterval,
) -> tuple[bool, bool, tuple[str, ...]]:
    """Completely independent 2^n - 1 oracle using ONLY raw_intersect/raw_subset_of."""
    n = len(labeled_a)
    e_pos = False
    e_neg_aff = False
    for r in range(1, n + 1):
        for comb in itertools.combinations(labeled_a, r):
            inter = raw_intersect_many([iv for _, iv in comb])
            if inter is None:
                continue
            if raw_subset_of(inter, query_k):
                e_pos = True
            if raw_intersect(inter, query_k) is None:
                e_neg_aff = True

    unitary = sorted(cid for cid, iv in labeled_a if raw_subset_of(iv, query_k))
    if unitary:
        return e_pos, e_neg_aff, (unitary[0],)

    best_pair: tuple[str, str] | None = None
    for (c1, iv1), (c2, iv2) in itertools.combinations(labeled_a, 2):
        inter = raw_intersect(iv1, iv2)
        if inter is not None and raw_subset_of(inter, query_k):
            pair = (c1, c2) if c1 < c2 else (c2, c1)
            if best_pair is None or pair < best_pair:
                best_pair = pair
    return e_pos, e_neg_aff, (best_pair if best_pair is not None else ())


def independent_brute_neg_cover(
    labeled_n: Sequence[tuple[str, RawInterval]],
    query_k: RawInterval,
) -> tuple[bool, int | None]:
    """Completely independent C(m, r) cover oracle using ONLY raw_subtract_many."""
    if raw_subtract_many(query_k, [iv for _, iv in labeled_n]):
        return False, None
    for r in range(1, len(labeled_n) + 1):
        for comb in itertools.combinations(labeled_n, r):
            if not raw_subtract_many(query_k, [iv for _, iv in comb]):
                return True, r
    return False, None
