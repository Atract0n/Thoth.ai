"""Canonical Epsilon-Free 1D Witness FDE Algorithms for NUMERIC_INTERVAL (M2-B Phase B1).

Private & Proprietary (D-019).
Implements verbatim REV7.1 §4.2.1 & §4.2.2 (`ACH-01`, `REV7.1-N4`, `M2B-B02`):
  - Positive witnesses W+ (1 <= len(W+) <= 2): O(n) unitary check + O(n log n) exact 1D cellular
    decomposition with lazy min-heaps H_L / H_R returning globally lex-min pair (id_a, id_b).
  - Negative witnesses W- = sorted(set(W_neg_aff U W_neg_cov)): O(n) disjoint affirmative scan +
    O(m log m) canonical greedy minimum cover for K subseteq N_union without epsilon.
  - Exact 6 NUMERIC_INTERVAL states of REV7.1 §4.2.1:
      UNASSIGNED, NEGATIONS_ONLY, DOMAIN_EXHAUSTED_BY_NEGATIONS (INTERVAL_NEGATION_CONTRADICTION),
      CONFLICTING_AFFIRM_INTERVALS (DISJOINT_NUMERIC_INTERVAL),
      CONFLICTING_INTERVAL_NEGATION (INTERVAL_NEGATION_CONTRADICTION),
      CONSISTENT_FEASIBLE_REGION (including degenerate point [c, c]).
"""

from __future__ import annotations

import heapq
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Sequence

from thoth_runtime.models_pydantic import ConflictType, FdeValue, SlotConsistencyStatus

from thoth_cognitive.entities import OperationTelemetry
from thoth_cognitive.rational_intervals import (
    BoundKey,
    RationalIntervalExact,
    intersect_all,
    subtract_union,
    validate_within_universe,
)


@dataclass(frozen=True, slots=True)
class ClaimInterval:
    """Associates a canonical claim_id with an exact non-empty 1D rational interval."""

    claim_id: str
    interval: RationalIntervalExact


@dataclass(frozen=True, slots=True)
class NumericSlotEvaluation:
    """Complete exact evaluation of a NUMERIC_INTERVAL slot on slice S and query K."""

    raw_fde_value: FdeValue
    e_pos: bool
    e_neg: bool
    positive_witness_claim_ids: tuple[str, ...]
    negative_witness_claim_ids: tuple[str, ...]
    slot_consistency_status: SlotConsistencyStatus
    feasible_region_exact: tuple[RationalIntervalExact, ...]
    conflict_type: ConflictType | None
    conflicting_claim_ids: tuple[str, ...]


class _CountingSortKey:
    """Exact comparison-counting key wrapper for Timsort (DEV7-B04 — zero estimated/fabricated counters)."""

    __slots__ = ("value", "telemetry")

    def __init__(self, value: Any, telemetry: OperationTelemetry) -> None:
        self.value = value
        self.telemetry = telemetry

    def __lt__(self, other: _CountingSortKey) -> bool:
        self.telemetry.rational_comparisons += 1
        return bool(self.value < other.value)


def _peek_min_active(
    heap: list[str],
    active: set[str],
    telemetry: OperationTelemetry | None,
) -> str | None:
    while heap:
        top = heap[0]
        if top in active:
            return top
        heapq.heappop(heap)
        if telemetry is not None:
            telemetry.heap_operations += 1
    return None


def canonical_pos_witness_nlogn(
    a_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
    telemetry: OperationTelemetry | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Exact epsilon-free O(n log n) algorithm for E+(K) and globally lex-min W+ (REV7.1 §4.2.2)."""
    if not a_set:
        return False, ()

    k_lo = query_k.lo_key()
    k_hi = query_k.hi_key()
    if telemetry is not None:
        telemetry.record_bits(query_k.max_bit_length())

    s_l: list[ClaimInterval] = []
    s_r: list[ClaimInterval] = []
    unitary_ids: list[str] = []

    for ci in a_set:
        if telemetry is not None:
            telemetry.rational_comparisons += 2
            telemetry.record_bits(ci.interval.max_bit_length())
        in_l = ci.interval.lo_key() >= k_lo
        in_r = ci.interval.hi_key() <= k_hi
        if in_l and in_r:
            unitary_ids.append(ci.claim_id)
        elif in_l:
            s_l.append(ci)
        elif in_r:
            s_r.append(ci)

    if telemetry is not None:
        telemetry.s_l_count = len(s_l)
        telemetry.s_r_count = len(s_r)
        telemetry.has_unitary_witness = bool(unitary_ids)

    # Step 1 (O(n)): unitary witness (len == 1) always beats pair (len == 2)
    if unitary_ids:
        return True, (min(unitary_ids),)

    if not s_l or not s_r:
        return False, ()

    # Step 2 (O(n log n)): S_L and S_R are guaranteed disjoint (claim_ids distinct per side unless
    # duplicate claim_ids are passed; guard by side tag).
    # Deduplicate by (side, claim_id) while preserving exact intervals.
    coords_set: set[Fraction] = set()
    open_end_l: dict[Fraction, list[str]] = defaultdict(list)
    closed_start_l: dict[Fraction, list[str]] = defaultdict(list)
    closed_end_l: dict[Fraction, list[str]] = defaultdict(list)
    open_start_l: dict[Fraction, list[str]] = defaultdict(list)

    open_end_r: dict[Fraction, list[str]] = defaultdict(list)
    closed_start_r: dict[Fraction, list[str]] = defaultdict(list)
    closed_end_r: dict[Fraction, list[str]] = defaultdict(list)
    open_start_r: dict[Fraction, list[str]] = defaultdict(list)

    active_l: set[str] = set()
    active_r: set[str] = set()
    heap_l: list[str] = []
    heap_r: list[str] = []

    def _register(
        items: list[ClaimInterval],
        active_side: set[str],
        heap_side: list[str],
        oe: dict[Fraction, list[str]],
        cs: dict[Fraction, list[str]],
        ce: dict[Fraction, list[str]],
        os_: dict[Fraction, list[str]],
    ) -> None:
        for ci in items:
            iv = ci.interval
            cid = ci.claim_id
            if iv.low is None:
                active_side.add(cid)
                heapq.heappush(heap_side, cid)
                if telemetry is not None:
                    telemetry.heap_operations += 1
            else:
                coords_set.add(iv.low)
                if iv.low_closed:
                    cs[iv.low].append(cid)
                else:
                    os_[iv.low].append(cid)
            if iv.high is not None:
                coords_set.add(iv.high)
                if iv.high_closed:
                    ce[iv.high].append(cid)
                else:
                    oe[iv.high].append(cid)

    _register(s_l, active_l, heap_l, open_end_l, closed_start_l, closed_end_l, open_start_l)
    _register(s_r, active_r, heap_r, open_end_r, closed_start_r, closed_end_r, open_start_r)

    if telemetry is not None:
        telemetry.distinct_coordinates = len(coords_set)
        coords = sorted(coords_set, key=lambda x: _CountingSortKey(x, telemetry))
    else:
        coords = sorted(coords_set)

    best_pair: tuple[str, str] | None = None

    def _evaluate_cell() -> None:
        nonlocal best_pair
        if telemetry is not None:
            telemetry.cell_evaluations += 1
        if not active_l or not active_r:
            return
        u = _peek_min_active(heap_l, active_l, telemetry)
        v = _peek_min_active(heap_r, active_r, telemetry)
        if u is None or v is None:
            return
        cand = (u, v) if u < v else (v, u)
        if best_pair is None or cand < best_pair:
            best_pair = cand

    # Cell (-inf, c_0) (or (-inf, +inf) when coords is empty)
    _evaluate_cell()

    for c in coords:
        # 1. Remove open-ends c)
        for cid in open_end_l.get(c, ()):
            active_l.discard(cid)
        for cid in open_end_r.get(c, ()):
            active_r.discard(cid)
        # 2. Insert closed-starts [c (captures degenerate [c, c] in {c})
        for cid in closed_start_l.get(c, ()):
            active_l.add(cid)
            heapq.heappush(heap_l, cid)
            if telemetry is not None:
                telemetry.heap_operations += 1
        for cid in closed_start_r.get(c, ()):
            active_r.add(cid)
            heapq.heappush(heap_r, cid)
            if telemetry is not None:
                telemetry.heap_operations += 1
        # 3. Evaluate point cell {c}
        _evaluate_cell()
        # 4. Remove closed-ends c] (including degenerate [c, c])
        for cid in closed_end_l.get(c, ()):
            active_l.discard(cid)
        for cid in closed_end_r.get(c, ()):
            active_r.discard(cid)
        # 5. Insert open-starts (c
        for cid in open_start_l.get(c, ()):
            active_l.add(cid)
            heapq.heappush(heap_l, cid)
            if telemetry is not None:
                telemetry.heap_operations += 1
        for cid in open_start_r.get(c, ()):
            active_r.add(cid)
            heapq.heappush(heap_r, cid)
            if telemetry is not None:
                telemetry.heap_operations += 1
        # 6. Evaluate open cell (c, next_c) or (c, +inf)
        _evaluate_cell()

    if best_pair is None:
        return False, ()
    return True, best_pair


def canonical_neg_aff_witness(
    a_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
    telemetry: OperationTelemetry | None = None,
) -> tuple[str, ...]:
    """O(n) affirmative refutation branch: exists I in A_set with I inter K == empty."""
    disjoint_ids = [
        ci.claim_id
        for ci in a_set
        if ci.interval.intersect(query_k, telemetry=telemetry) is None
    ]
    if not disjoint_ids:
        return ()
    return (min(disjoint_ids),)


def greedy_neg_cover_mlogm(
    n_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
    telemetry: OperationTelemetry | None = None,
) -> tuple[bool, tuple[str, ...]]:
    """Exact epsilon-free O(m log m) canonical minimum cover for K subseteq Union(N_set) (REV7.1 §4.2.2)."""
    if not n_set:
        return False, ()

    clipped: list[tuple[BoundKey, str, RationalIntervalExact]] = []
    for ci in n_set:
        inter = ci.interval.intersect(query_k, telemetry=telemetry)
        if inter is not None:
            clipped.append((inter.lo_key(), ci.claim_id, inter))
    if not clipped:
        return False, ()

    if telemetry is not None:
        clipped.sort(key=lambda x: _CountingSortKey((x[0], x[1]), telemetry))
    else:
        clipped.sort(key=lambda x: (x[0], x[1]))

    cur: BoundKey = query_k.lo_key()
    target: BoundKey = query_k.hi_key()
    idx = 0
    total = len(clipped)
    selected: list[str] = []

    while True:
        best_hi: BoundKey | None = None
        best_cid: str | None = None
        best_iv: RationalIntervalExact | None = None

        while idx < total and clipped[idx][0] <= cur:
            if telemetry is not None:
                telemetry.rational_comparisons += 2
                telemetry.greedy_cover_steps += 1
            _, cid, iv = clipped[idx]
            hk = iv.hi_key()
            if best_hi is None or hk > best_hi or (hk == best_hi and best_cid is not None and cid < best_cid):
                best_hi = hk
                best_cid = cid
                best_iv = iv
            idx += 1

        if best_iv is None or best_hi is None or best_cid is None:
            return False, ()

        selected.append(best_cid)
        if telemetry is not None:
            telemetry.rational_comparisons += 1
        if best_hi >= target:
            return True, tuple(sorted(set(selected)))

        # Advance cur without epsilon:
        # If best covers best.high (hi_closed=True), next uncovered starts open (best.high, ... -> flag=1.
        # If best excludes best.high (hi_closed=False), next uncovered starts closed [best.high, ... -> flag=0.
        assert best_iv.high is not None
        next_cur: BoundKey = (1, best_iv.high, 1 if best_iv.high_closed else 0)
        if telemetry is not None:
            telemetry.rational_comparisons += 1
        if next_cur <= cur:
            return False, ()
        cur = next_cur


def evaluate_numeric_interval_fde(
    *,
    a_set: Sequence[ClaimInterval],
    n_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
    u_pred: RationalIntervalExact,
    telemetry: OperationTelemetry | None = None,
) -> NumericSlotEvaluation:
    """Complete exact evaluation of a NUMERIC_INTERVAL slot (REV7.1 §4.2.1 & §4.2.2, M2B-B02)."""
    validate_within_universe(query_k, u_pred)
    for ci in a_set:
        validate_within_universe(ci.interval, u_pred)
    for ci in n_set:
        validate_within_universe(ci.interval, u_pred)

    # 1. Witness-based FDE evaluation (ACH-01 + REV7.1-N4)
    e_pos, w_pos = canonical_pos_witness_nlogn(a_set, query_k, telemetry=telemetry)
    w_neg_aff = canonical_neg_aff_witness(a_set, query_k, telemetry=telemetry)
    covered, w_neg_cov = greedy_neg_cover_mlogm(n_set, query_k, telemetry=telemetry)
    e_neg = bool(w_neg_aff) or covered
    w_neg = tuple(sorted(set(w_neg_aff) | set(w_neg_cov)))

    if e_pos and e_neg:
        fde = FdeValue.B
    elif e_pos:
        fde = FdeValue.T
    elif e_neg:
        fde = FdeValue.F
    else:
        fde = FdeValue.N

    # 2. Exact 6-state slot_consistency_status & Feasible(S) (REV7.1 §4.2.1 — M2B-B02)
    if not a_set and not n_set:
        return NumericSlotEvaluation(
            raw_fde_value=fde,
            e_pos=e_pos,
            e_neg=e_neg,
            positive_witness_claim_ids=w_pos,
            negative_witness_claim_ids=w_neg,
            slot_consistency_status=SlotConsistencyStatus.UNASSIGNED,
            feasible_region_exact=(u_pred,),
            conflict_type=None,
            conflicting_claim_ids=(),
        )

    neg_intervals = [ci.interval for ci in n_set]

    if not a_set:
        feasible = subtract_union(u_pred, neg_intervals, telemetry=telemetry)
        if feasible:
            return NumericSlotEvaluation(
                raw_fde_value=fde,
                e_pos=e_pos,
                e_neg=e_neg,
                positive_witness_claim_ids=w_pos,
                negative_witness_claim_ids=w_neg,
                slot_consistency_status=SlotConsistencyStatus.NEGATIONS_ONLY,
                feasible_region_exact=feasible,
                conflict_type=None,
                conflicting_claim_ids=(),
            )
        # Domain exhausted by negations in NUMERIC_INTERVAL -> INTERVAL_NEGATION_CONTRADICTION (M2B-B02!)
        return NumericSlotEvaluation(
            raw_fde_value=fde,
            e_pos=e_pos,
            e_neg=e_neg,
            positive_witness_claim_ids=w_pos,
            negative_witness_claim_ids=w_neg,
            slot_consistency_status=SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS,
            feasible_region_exact=(),
            conflict_type=ConflictType.INTERVAL_NEGATION_CONTRADICTION,
            conflicting_claim_ids=tuple(sorted({ci.claim_id for ci in n_set})),
        )

    # a_set is non-empty
    aff_inter = intersect_all((ci.interval for ci in a_set), telemetry=telemetry)
    if aff_inter is None:
        return NumericSlotEvaluation(
            raw_fde_value=fde,
            e_pos=e_pos,
            e_neg=e_neg,
            positive_witness_claim_ids=w_pos,
            negative_witness_claim_ids=w_neg,
            slot_consistency_status=SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS,
            feasible_region_exact=(),
            conflict_type=ConflictType.DISJOINT_NUMERIC_INTERVAL,
            conflicting_claim_ids=tuple(sorted({ci.claim_id for ci in a_set})),
        )

    feasible = subtract_union(aff_inter, neg_intervals, telemetry=telemetry)
    if not feasible:
        all_cids = tuple(sorted({ci.claim_id for ci in a_set} | {ci.claim_id for ci in n_set}))
        return NumericSlotEvaluation(
            raw_fde_value=fde,
            e_pos=e_pos,
            e_neg=e_neg,
            positive_witness_claim_ids=w_pos,
            negative_witness_claim_ids=w_neg,
            slot_consistency_status=SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION,
            feasible_region_exact=(),
            conflict_type=ConflictType.INTERVAL_NEGATION_CONTRADICTION,
            conflicting_claim_ids=all_cids,
        )

    # M2B-B02: ALWAYS CONSISTENT_FEASIBLE_REGION when a_set != empty and feasible != empty (including point [c, c])
    return NumericSlotEvaluation(
        raw_fde_value=fde,
        e_pos=e_pos,
        e_neg=e_neg,
        positive_witness_claim_ids=w_pos,
        negative_witness_claim_ids=w_neg,
        slot_consistency_status=SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION,
        feasible_region_exact=feasible,
        conflict_type=None,
        conflicting_claim_ids=(),
    )
