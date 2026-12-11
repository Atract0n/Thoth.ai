"""Phase B1 Tests: Exact Foundations, propkey-v1 (M2B-B01), Rational Intervals & 1D Oracles (T1-T5)."""

from __future__ import annotations

import random
from fractions import Fraction

import pytest

from thoth_cognitive.entities import OperationTelemetry
from thoth_cognitive.propkey_v1 import compute_propkey_v1, make_propkey_v1
from thoth_cognitive.rational_intervals import (
    RationalIntervalExact,
    is_empty_bounds,
    subtract_union,
    union_canonical,
)
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord, covers, intersects_query_interval
from thoth_cognitive.witness_fde_1d import (
    ClaimInterval,
    canonical_neg_aff_witness,
    canonical_pos_witness_nlogn,
    evaluate_numeric_interval_fde,
    greedy_neg_cover_mlogm,
)
from thoth_memory.thoth_norm_v1 import compute_propkey_v1 as m12_compute_propkey_v1
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import ConflictType, FdeValue, SlotConsistencyStatus

from oracles.brute_force_1d import oracle_brute_neg_cover_1d, oracle_brute_subsets_1d


def _iv(lo, lo_c, hi, hi_c, unit_si=None) -> RationalIntervalExact:
    lo_f = None if lo is None else Fraction(lo)
    hi_f = None if hi is None else Fraction(hi)
    return RationalIntervalExact(lo_f, lo_c, hi_f, hi_c, unit_si=unit_si)


def _sample_interval(rng: random.Random, lo_choices, hi_choices) -> RationalIntervalExact:
    while True:
        lo = rng.choice(lo_choices)
        hi = rng.choice(hi_choices)
        lo_c = False if lo is None else rng.choice([True, False])
        hi_c = False if hi is None else rng.choice([True, False])
        if not is_empty_bounds(lo, lo_c, hi, hi_c):
            return RationalIntervalExact(lo, lo_c, hi, hi_c)


@pytest.mark.m2b_b1
def test_b1_propkey_v1_strict_delegation_to_m12_and_case_preservation():
    """M2B-B01: v=1, domain_type, case-preserving subject_id, canonical_text mandatory in FREE_TEXT."""
    pk_upper = make_propkey_v1(
        domain_type="BOOLEAN",
        subject_id="Rio",
        predicate_id="Is_Capital",
        domain="Geography",
        qualifiers={"Region": "BR"},
    )
    pk_lower = make_propkey_v1(
        domain_type="BOOLEAN",
        subject_id="rio",
        predicate_id="is_capital",
        domain="geography",
        qualifiers={"region": "BR"},
    )
    assert pk_upper == m12_compute_propkey_v1("BOOLEAN", "Rio", "Is_Capital", "Geography", {"Region": "BR"})
    assert pk_upper != pk_lower  # subject_id preserves case!

    pk_ft = make_propkey_v1(
        domain_type="FREE_TEXT",
        subject_id="Doc-1",
        predicate_id="Summary",
        domain="Science",
        qualifiers={},
        canonical_text="  Agua   Ferve a 100C  ",
    )
    pk_ft_norm = compute_propkey_v1("FREE_TEXT", "Doc-1", "summary", "science", {}, canonical_text="agua ferve a 100c")
    assert pk_ft == pk_ft_norm

    with pytest.raises(ThothError) as exc_missing:
        make_propkey_v1(domain_type="FREE_TEXT", subject_id="S", predicate_id="p", domain="d", qualifiers={})
    assert exc_missing.value.code == ThothErrorCode.SCHEMA_400
    assert exc_missing.value.reason == "MISSING_CANONICAL_TEXT"

    with pytest.raises(ThothError) as exc_unexp:
        make_propkey_v1(
            domain_type="BOOLEAN",
            subject_id="S",
            predicate_id="p",
            domain="d",
            qualifiers={},
            canonical_text="forbidden",
        )
    assert exc_unexp.value.code == ThothErrorCode.SCHEMA_400
    assert exc_unexp.value.reason == "UNEXPECTED_CANONICAL_TEXT"

    with pytest.raises(ThothError) as exc_col:
        make_propkey_v1(
            domain_type="BOOLEAN",
            subject_id="S",
            predicate_id="p",
            domain="d",
            qualifiers={"Temp": "1", "temp": "2"},
        )
    assert exc_col.value.code == ThothErrorCode.SCHEMA_400
    assert exc_col.value.reason == "QUALIFIER_KEY_COLLISION_AFTER_NORM"


@pytest.mark.m2b_b1
def test_b1_scope_and_query_interval_strict_validation():
    q = QueryIntervalRecord.from_utc("2026-01-01T18:00:00Z", "2026-01-01T20:00:00Z")
    s_wide = ScopeRecord.from_raw(
        domain="Physics",
        qualifiers={"Lab": "A"},
        valid_from="2026-01-01T17:00:00Z",
        valid_to="2026-01-01T21:00:00Z",
    )
    s_half = ScopeRecord.from_raw(
        domain="physics",
        qualifiers={"lab": "A"},
        valid_from="2026-01-01T18:00:00Z",
        valid_to="2026-01-01T19:00:00Z",
    )
    assert covers(s_wide, q) is True
    assert covers(s_half, q) is False
    assert intersects_query_interval(s_half, q) is True
    assert s_wide.same_domain_and_qualifiers(s_half) is True

    # InstantQuery / zero duration and inverted intervals rejected
    for bad_s, bad_e in [
        ("2026-01-01T18:00:00Z", "2026-01-01T18:00:00Z"),
        ("2026-01-01T19:00:00Z", "2026-01-01T18:00:00Z"),
        ("2026-01-01T18:00:00", "2026-01-01T19:00:00Z"),
    ]:
        with pytest.raises(ThothError) as exc:
            QueryIntervalRecord.from_utc(bad_s, bad_e)
        assert exc.value.code == ThothErrorCode.SCHEMA_400


@pytest.mark.m2b_b1
def test_b1_rational_interval_wire_and_algebra():
    # Canonical round-trip including point [15, 15] and infinities
    pt = RationalIntervalExact.from_wire(
        {"low_exact": "15/1", "low_closed": True, "high_exact": "15/1", "high_closed": True, "unit_si": "K"}
    )
    assert pt.is_point()
    assert pt.to_wire()["low_exact"] == "15/1"

    inf_iv = RationalIntervalExact.from_wire(
        {"low_exact": "-inf", "low_closed": False, "high_exact": "1/3", "high_closed": False}
    )
    assert inf_iv.to_wire() == {"low_exact": "-inf", "low_closed": False, "high_exact": "1/3", "high_closed": False}

    # Non-canonical wire rejected fail-closed
    for bad_low in ["2/4", "-0/1", "01/2", "+1/2", 0.5, "1.5", "1/0"]:
        with pytest.raises(ThothError) as exc:
            RationalIntervalExact.from_wire(
                {"low_exact": bad_low, "low_closed": True, "high_exact": "5/1", "high_closed": True}
            )
        assert exc.value.code == ThothErrorCode.SCHEMA_400

    # Touching semi-open union coalesces cleanly: [10, 15) U [15, 20] == [10, 20]
    u = union_canonical([_iv(10, True, 15, False), _iv(15, True, 20, True)])
    assert u == (_iv(10, True, 20, True),)

    # Open touch stays disjoint: [10, 15) U (15, 20]
    u2 = union_canonical([_iv(10, True, 15, False), _iv(15, False, 20, True)])
    assert u2 == (_iv(10, True, 15, False), _iv(15, False, 20, True))

    # Exact subtraction [10, 20] \ [15, 15] == [10, 15) U (15, 20]
    diff = subtract_union(_iv(10, True, 20, True), [_iv(15, True, 15, True)])
    assert diff == (_iv(10, True, 15, False), _iv(15, False, 20, True))


@pytest.mark.m2b_b1
def test_b1_t3_ten_deterministic_audit_counterexamples_and_6_numeric_states():
    """REV7.1_INDEPENDENT_VALIDATION T3 (all 10 audit counterexamples) + M2B-B02 exact 6 numeric states."""
    u_all = _iv(None, False, None, False)

    cases = [
        ("REV5-Pos", [_iv(10, True, 20, True), _iv(15, True, 25, True)], [], _iv(15, True, 20, True), True, False, FdeValue.T),
        ("REV5-Neg", [], [_iv(10, True, 15, False), _iv(15, True, 20, True)], _iv(10, True, 20, True), False, True, FdeValue.F),
        ("Direct-Conflict", [_iv(10, True, 20, True)], [_iv(10, True, 20, True)], _iv(10, True, 20, True), True, True, FdeValue.B),
        ("Audit-1A", [_iv(10, True, 20, True), _iv(30, True, 40, True)], [], _iv(10, True, 20, True), True, True, FdeValue.B),
        ("Audit-1B", [_iv(10, True, 20, True), _iv(30, True, 40, True)], [], _iv(50, True, 60, True), False, True, FdeValue.F),
        ("Audit-1C", [_iv(10, True, 20, True), _iv(30, True, 40, True)], [_iv(10, True, 20, True)], _iv(10, True, 20, True), True, True, FdeValue.B),
        ("3-interval+conflict", [_iv(10, True, 20, True), _iv(15, True, 25, True), _iv(30, True, 40, True)], [], _iv(15, True, 20, True), True, True, FdeValue.B),
        ("Empty-no-vacuous", [], [], _iv(0, True, None, False), False, False, FdeValue.N),
        ("Point-intersection", [_iv(10, True, 15, True), _iv(15, True, 20, True)], [], _iv(15, True, 15, True), True, False, FdeValue.T),
        ("Open-touch-disjoint", [_iv(10, True, 15, False), _iv(15, False, 20, True)], [], _iv(15, True, 15, True), False, True, FdeValue.F),
    ]

    for label, a_ivs, n_ivs, qk, exp_ep, exp_em, exp_fde in cases:
        a_set = [ClaimInterval(f"c-{i:02d}", iv) for i, iv in enumerate(a_ivs)]
        n_set = [ClaimInterval(f"n-{i:02d}", iv) for i, iv in enumerate(n_ivs)]
        res = evaluate_numeric_interval_fde(a_set=a_set, n_set=n_set, query_k=qk, u_pred=u_all)
        bf_ep, bf_em_aff, bf_wp = oracle_brute_subsets_1d(a_set, qk)
        bf_cov, _ = oracle_brute_neg_cover_1d(n_set, qk)
        assert res.e_pos == exp_ep == bf_ep, f"{label}: e_pos mismatch"
        assert res.e_neg == exp_em == (bf_em_aff or bf_cov), f"{label}: e_neg mismatch"
        assert res.raw_fde_value == exp_fde, f"{label}: FDE mismatch"
        assert res.positive_witness_claim_ids == bf_wp, f"{label}: W+ mismatch"

    # M2B-B02 explicit check 1: point feasible region [15, 15] with A_set != empty -> CONSISTENT_FEASIBLE_REGION!
    res_pt = evaluate_numeric_interval_fde(
        a_set=[ClaimInterval("c-0", _iv(10, True, 15, True)), ClaimInterval("c-1", _iv(15, True, 20, True))],
        n_set=[],
        query_k=_iv(15, True, 15, True),
        u_pred=u_all,
    )
    assert res_pt.slot_consistency_status == SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION
    assert res_pt.feasible_region_exact == (_iv(15, True, 15, True),)
    assert res_pt.conflict_type is None

    # M2B-B02 explicit check 2: numeric domain exhausted by negations -> INTERVAL_NEGATION_CONTRADICTION (NOT EXCLUSIVE_DOMAIN_EXHAUSTED!)
    u_bound = _iv(0, True, 100, True)
    res_exh = evaluate_numeric_interval_fde(
        a_set=[],
        n_set=[ClaimInterval("n-0", _iv(0, True, 50, False)), ClaimInterval("n-1", _iv(50, True, 100, True))],
        query_k=_iv(10, True, 20, True),
        u_pred=u_bound,
    )
    assert res_exh.slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert res_exh.conflict_type == ConflictType.INTERVAL_NEGATION_CONTRADICTION
    assert res_exh.feasible_region_exact == ()


@pytest.mark.m2b_b1
def test_b1_t1_t2_t4_t5_exhaustive_brute_force_oracles_and_permutations():
    """Exact parity with REV7.1_INDEPENDENT_VALIDATION T1, T2, T4 (5,000 + permutations) & T5 (3,000 + permutations)."""
    # T1 & T4: 5,000 trials + 5,000 permutations comparing O(n log n) cellular algorithm vs O(2^n) brute force
    rng = random.Random(202612071)
    lo_coords = [None, Fraction(-1), Fraction(0), Fraction(1, 3), Fraction(1), Fraction(2), Fraction(3), Fraction(4)]
    hi_coords = [Fraction(-1), Fraction(0), Fraction(1, 3), Fraction(1), Fraction(2), Fraction(3), Fraction(4), None]

    tel = OperationTelemetry()
    for _ in range(5000):
        n = rng.randint(0, 7)
        a_set = [ClaimInterval(f"c-{i:02d}", _sample_interval(rng, lo_coords, hi_coords)) for i in range(n)]
        qk = _sample_interval(rng, lo_coords, hi_coords)

        bf_ep, bf_em_aff, bf_wp = oracle_brute_subsets_1d(a_set, qk)
        fast_ep, fast_wp = canonical_pos_witness_nlogn(a_set, qk, telemetry=tel)
        fast_wn_aff = canonical_neg_aff_witness(a_set, qk, telemetry=tel)

        assert fast_ep == bf_ep
        assert fast_wp == bf_wp
        assert bool(fast_wn_aff) == bf_em_aff

        shuffled = list(a_set)
        rng.shuffle(shuffled)
        shuf_ep, shuf_wp = canonical_pos_witness_nlogn(shuffled, qk)
        shuf_wn_aff = canonical_neg_aff_witness(shuffled, qk)
        assert (shuf_ep, shuf_wp, shuf_wn_aff) == (fast_ep, fast_wp, fast_wn_aff)

    # T2: 2,000 monotonicity trials for raw E+ and E-_aff under adding an eligible affirmative interval
    rng_m = random.Random(20261207)
    for _ in range(2000):
        n = rng_m.randint(0, 6)
        a_set = [ClaimInterval(f"c-{i:02d}", _sample_interval(rng_m, lo_coords, hi_coords)) for i in range(n)]
        extra = ClaimInterval(f"c-{n:02d}", _sample_interval(rng_m, lo_coords, hi_coords))
        qk = _sample_interval(rng_m, lo_coords, hi_coords)
        ep1, _ = canonical_pos_witness_nlogn(a_set, qk)
        em1 = bool(canonical_neg_aff_witness(a_set, qk))
        ep2, _ = canonical_pos_witness_nlogn(a_set + [extra], qk)
        em2 = bool(canonical_neg_aff_witness(a_set + [extra], qk))
        assert (not ep1 or ep2) and (not em1 or em2)

    # T5: 3,000 trials + 3,000 permutations comparing O(m log m) greedy cover vs O(2^m) brute force min cardinality
    for _ in range(3000):
        m = rng.randint(0, 6)
        n_set = [ClaimInterval(f"n-{i:02d}", _sample_interval(rng, lo_coords, hi_coords)) for i in range(m)]
        qk = _sample_interval(rng, lo_coords, hi_coords)

        ok_bf, min_r = oracle_brute_neg_cover_1d(n_set, qk)
        ok_g, w_g = greedy_neg_cover_mlogm(n_set, qk, telemetry=tel)

        assert ok_g == ok_bf
        if ok_bf:
            assert len(w_g) == min_r
        else:
            assert w_g == ()

        shuffled_n = list(n_set)
        rng.shuffle(shuffled_n)
        ok_s, w_s = greedy_neg_cover_mlogm(shuffled_n, qk)
        assert (ok_s, w_s) == (ok_g, w_g)

    assert tel.rational_comparisons > 0
    assert tel.cell_evaluations > 0
    assert tel.max_rational_bit_length >= 2
