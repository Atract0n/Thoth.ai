"""Independent Brute-Force 1D Reference Oracles (REV7.1_INDEPENDENT_VALIDATION T1-T5).

These oracles evaluate mathematical definitions directly via exponential subset enumeration
(O(2^n) and O(2^m)) and exact interval subtraction, completely independent of the O(n log n)
cellular sweep-line and O(m log m) greedy cover in `thoth_cognitive.witness_fde_1d`.
"""

from __future__ import annotations

import itertools
from typing import Sequence

from thoth_cognitive.rational_intervals import RationalIntervalExact, intersect_all
from thoth_cognitive.witness_fde_1d import ClaimInterval


def oracle_brute_subsets_1d(
    a_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
) -> tuple[bool, bool, tuple[str, ...]]:
    """Direct 2^n - 1 subset oracle for (E+, E-_aff, lex_min_W+).

    - E+: exists non-empty C subseteq A_set with Inter(C) != empty and Inter(C) subseteq K.
    - E-_aff: exists non-empty C subseteq A_set with Inter(C) != empty and Inter(C) inter K == empty.
    - lex_min_W+: smallest cardinality (1 before 2), then lexicographically smallest sorted tuple of claim_ids.
    """
    n = len(a_set)
    e_pos = False
    e_neg_aff = False

    # Full 2^n - 1 enumeration verifying mathematical definition directly
    for r in range(1, n + 1):
        for comb in itertools.combinations(a_set, r):
            inter = intersect_all(ci.interval for ci in comb)
            if inter is None:
                continue
            if inter.subset_of(query_k):
                e_pos = True
            if inter.intersect(query_k) is None:
                e_neg_aff = True

    # Canonical minimal witness W+: len 1 first, then len 2 lex-min
    unitary = sorted(ci.claim_id for ci in a_set if ci.interval.subset_of(query_k))
    if unitary:
        return e_pos, e_neg_aff, (unitary[0],)

    best_pair: tuple[str, str] | None = None
    for a, b in itertools.combinations(a_set, 2):
        inter = a.interval.intersect(b.interval)
        if inter is not None and inter.subset_of(query_k):
            pair = (a.claim_id, b.claim_id) if a.claim_id < b.claim_id else (b.claim_id, a.claim_id)
            if best_pair is None or pair < best_pair:
                best_pair = pair

    if best_pair is not None:
        return e_pos, e_neg_aff, best_pair
    return e_pos, e_neg_aff, ()


def _exact_subtract_list(
    base: RationalIntervalExact,
    sub_intervals: Sequence[RationalIntervalExact],
) -> list[RationalIntervalExact]:
    rem: list[RationalIntervalExact] = [base]
    for sub in sub_intervals:
        nxt: list[RationalIntervalExact] = []
        for frag in rem:
            nxt.extend(frag.subtract(sub))
        rem = nxt
        if not rem:
            break
    return rem


def oracle_brute_neg_cover_1d(
    n_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
) -> tuple[bool, int | None]:
    """Direct exact subtraction + O(2^m) minimum cardinality cover oracle for K subseteq Union(N_set)."""
    rem_all = _exact_subtract_list(query_k, [ci.interval for ci in n_set])
    if rem_all:
        return False, None

    m = len(n_set)
    for r in range(1, m + 1):
        for comb in itertools.combinations(n_set, r):
            if not _exact_subtract_list(query_k, [ci.interval for ci in comb]):
                return True, r
    return False, None
