"""Phase B5 EXP-C9 Property-Based Testing (Hypothesis + Seeded Exhaustive Oracles + Memoization Parity).

Private & Proprietary (D-019).
Runs 100% on local CPU without PyTorch. Uses Hypothesis when installed (dev-cognitive extra)
and always runs full seeded brute-force oracle batteries (5,000 W+, 3,000 W-, 500 DAGs, 200 temporal).
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from typing import Any

import pytest

try:
    from hypothesis import given, settings
    from hypothesis import strategies as st
    HAS_HYPOTHESIS = True
except ImportError:  # pragma: no cover - optional dev-only dependency
    HAS_HYPOTHESIS = False

from thoth_cognitive.engine import ThothCognitiveEngine
from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    EvidenceRecord,
    JustificationRecord,
    OperationTelemetry,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    SnapshotHead,
    SourceRecord,
)
from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph, evaluate_slice_on_dag
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.rational_intervals import RationalIntervalExact
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.temporal_slicer import _collect_scopes_by_slot, coalesce_adjacent_slices
from thoth_cognitive.witness_fde_1d import (
    ClaimInterval,
    canonical_neg_aff_witness,
    canonical_pos_witness_nlogn,
    evaluate_numeric_interval_fde,
    greedy_neg_cover_mlogm,
)
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_memory.slot_dependency_validator import collect_ancestor_temporal_boundaries
from thoth_memory.thoth_norm_v1 import format_utc_rfc3339
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    QuarantineState,
    ReliabilityTier,
    SourceStatus,
    ValueDomainType,
)

from oracles.brute_force_1d import oracle_brute_neg_cover_1d, oracle_brute_subsets_1d
from oracles.brute_force_dag import oracle_brute_fixed_point_dag, oracle_brute_temporal_ref


T0 = "2026-01-01T18:00:00.000Z"
T_END = "2026-01-01T20:00:00.000Z"
BASE_DT = datetime(2026, 1, 1, 18, 0, 0, tzinfo=timezone.utc)


def _rand_iv(rng: random.Random, *, allow_inf: bool = False) -> RationalIntervalExact:
    vals = [Fraction(k, 2) for k in range(-6, 15)]
    if allow_inf and rng.random() < 0.08:
        lo: Fraction | None = None
        lc = False
    else:
        lo = rng.choice(vals)
        lc = rng.choice([True, False])
    if allow_inf and rng.random() < 0.08:
        hi: Fraction | None = None
        hc = False
    else:
        hi_cands = [v for v in vals if lo is None or v >= lo]
        hi = rng.choice(hi_cands)
        if lo is not None and hi == lo:
            lc, hc = True, True
        else:
            hc = rng.choice([True, False])
    return RationalIntervalExact(lo, lc, hi, hc, "u")


def _src(sid: str) -> SourceRecord:
    return SourceRecord(
        source_id=sid, source_type="primary", name=sid, author_or_org="THOTH",
        uri_or_location=f"local://{sid}", acquired_at_utc=T0, license_spdx="PROPRIETARY",
        content_sha256="a" * 64, independence_group_id=f"ig-{sid}",
        reliability_tier=ReliabilityTier.TIER_1_VERIFIED_PRIMARY, status=SourceStatus.ACTIVE,
    )


def _prop(subj: str, pred: str, dt: ValueDomainType = ValueDomainType.BOOLEAN, cfg: dict[str, Any] | None = None, c_txt: str | None = None) -> PropositionRecord:
    pk = make_propkey_v1(domain_type=dt, subject_id=subj, predicate_id=pred, domain="ops", qualifiers={}, canonical_text=c_txt)
    return PropositionRecord(proposition_key=pk, subject_id=subj, predicate_id=pred, value_domain_type=dt, domain="ops", qualifiers=(), domain_config=cfg or {})


def _claim(cid: str, prop: PropositionRecord, *, pol: ClaimPolarity = ClaimPolarity.AFFIRM, val: Any = True, scope: ScopeRecord | None = None) -> ClaimRecord:
    return ClaimRecord(
        claim_id=cid, proposition_key=prop.proposition_key, polarity=pol, object_value=val,
        scope=scope or ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=T0, valid_to=T_END),
        origin_source_id="s1", origin_type="sensor", quarantine_state=QuarantineState.NONE, lifecycle_status=ClaimLifecycleStatus.ACTIVE, event_seq_created=1,
    )


def _ev(eid: str, src_id: str = "s1", *, stance: EvidenceStance = EvidenceStance.SUPPORTS, claim_id: str | None = None, target_ev: str | None = None, target_just: str | None = None, scope: ScopeRecord | None = None) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=eid, source_id=src_id, stance=stance, claim_id=claim_id, target_evidence_id=target_ev, target_justification_id=target_just,
        evidence_kind="telemetry", strength_class="HIGH",
        scope=scope or ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=T0, valid_to=T_END),
        method="direct", excerpt_or_payload_hash="b" * 64, rationale="c9",
        quarantine_state=QuarantineState.NONE, intrinsic_status=IntrinsicEvidenceStatus.ASSERTED_ACTIVE, created_at_utc=T0, event_seq_created=1,
    )


def _prem(pk: str, pol: ClaimPolarity = ClaimPolarity.AFFIRM, spec: dict[str, Any] | None = None) -> PremiseSpec:
    return PremiseSpec(proposition_key=pk, target_query_spec=spec or {}, required_polarity=pol)


def _just(jid: str, tc: ClaimRecord, prems: list[PremiseSpec]) -> JustificationRecord:
    return JustificationRecord(
        justification_id=jid, target_claim_id=tc.claim_id, target_proposition_key=tc.proposition_key,
        inference_id=f"inf-{jid}", in_premises=tuple(prems),
        scope=ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=T0, valid_to=T_END),
        evidence_ids=(), rule_id="r-c9", rule_version="1.0.0",
        intrinsic_status=IntrinsicJustificationStatus.ASSERTED_ACTIVE, event_seq_created=1,
    )


@pytest.mark.m2b_b5
def test_exp_c9_seeded_brute_force_1d_witness_and_cover_zero_divergences():
    """EXP-C9: 5,000 W+ trials (n<=7) + 3,000 W- trials (m<=6) vs independent brute-force oracles -> 0 divergences."""
    rng = random.Random(20260707)

    for _ in range(5000):
        n = rng.randint(0, 7)
        a_set = [ClaimInterval(f"c{i}", _rand_iv(rng, allow_inf=True)) for i in range(n)]
        k_iv = _rand_iv(rng, allow_inf=False)
        e_pos, w_pos = canonical_pos_witness_nlogn(a_set, k_iv)
        w_neg_aff = canonical_neg_aff_witness(a_set, k_iv)
        bf_pos, bf_neg_aff, bf_w_pos = oracle_brute_subsets_1d(a_set, k_iv)
        assert e_pos == bf_pos
        assert w_pos == bf_w_pos
        assert bool(w_neg_aff) == bf_neg_aff

    for _ in range(3000):
        m = rng.randint(0, 6)
        n_set = [ClaimInterval(f"n{i}", _rand_iv(rng, allow_inf=True)) for i in range(m)]
        k_iv = _rand_iv(rng, allow_inf=False)
        covered, w_neg = greedy_neg_cover_mlogm(n_set, k_iv)
        bf_cov, bf_min_card = oracle_brute_neg_cover_1d(n_set, k_iv)
        assert covered == bf_cov
        if bf_cov:
            assert len(w_neg) == bf_min_card
        else:
            assert w_neg == ()


@pytest.mark.m2b_b5
def test_exp_c9_five_hundred_random_multidomain_dags_vs_brute_force_fixed_point_oracle():
    """EXP-C9: 500 random multi-domain DAGs (card(J) <= 8) vs 2^card(J) exhaustive fixed-point oracle -> 0 divergences."""
    rng = random.Random(20260909)
    sl_iv = QueryIntervalRecord.from_utc(T0, T_END)
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}

    for t in range(500):
        p0 = _prop(f"D{t}", "p0", ValueDomainType.BOOLEAN)
        p1 = _prop(f"D{t}", "p1", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["a", "b"]})
        p2 = _prop(f"D{t}", "p2", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
        p3 = _prop(f"D{t}", "p3", ValueDomainType.BOOLEAN)
        p4 = _prop(f"D{t}", "p4", ValueDomainType.BOOLEAN)
        props = [p0, p1, p2, p3, p4]

        c0a, c0n = _claim("c0a", p0), _claim("c0n", p0, pol=ClaimPolarity.NEGATE)
        c1a, c1b = _claim("c1a", p1, val="a"), _claim("c1b", p1, pol=ClaimPolarity.NEGATE, val="b")
        c2a = _claim("c2a", p2, val={"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"})
        c2b = _claim("c2b", p2, val={"low_exact": "30/1", "low_closed": True, "high_exact": "40/1", "high_closed": True, "unit_si": "K"})
        c3a, c3n, c4a = _claim("c3a", p3), _claim("c3n", p3, pol=ClaimPolarity.NEGATE), _claim("c4a", p4)
        claims = [c0a, c0n, c1a, c1b, c2a, c2b, c3a, c3n, c4a]

        evs: list[EvidenceRecord] = []
        for idx_c, c_leaf in enumerate((c0a, c0n, c1b, c2a)):
            if rng.random() < 0.45:
                evs.append(_ev(f"ev_{idx_c}", claim_id=c_leaf.claim_id))

        cand_justs = [
            _just("j1", c1a, [_prem(p0.proposition_key, rng.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _just("j2", c2b, [_prem(p1.proposition_key, rng.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]), {"value": "a"})]),
            _just("j3", c3a, [_prem(p2.proposition_key, ClaimPolarity.AFFIRM, {"interval": {"low_exact": "0/1", "low_closed": True, "high_exact": "25/1", "high_closed": True, "unit_si": "K"}})]),
            _just("j4", c3n, [_prem(p0.proposition_key, ClaimPolarity.NEGATE)]),
            _just("j5", c4a, [_prem(p3.proposition_key, rng.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _just("j6", c4a, [_prem(p1.proposition_key, ClaimPolarity.NEGATE, {"value": "b"})]),
            _just("j7", c3a, [_prem(p2.proposition_key, ClaimPolarity.NEGATE, {"interval": {"low_exact": "50/1", "low_closed": True, "high_exact": "60/1", "high_closed": True, "unit_si": "K"}})]),
        ]
        justs = rng.sample(cand_justs, rng.randint(1, len(cand_justs)))
        if evs and rng.random() < 0.3:
            evs.append(_ev("u_ev", "s2", stance=EvidenceStance.UNDERCUTS, target_ev=evs[0].evidence_id))
        if justs and rng.random() < 0.25:
            evs.append(_ev("u_j", "s2", stance=EvidenceStance.UNDERCUTS, target_just=justs[0].justification_id))

        snap = CognitiveGraphSnapshot.build(
            head=SnapshotHead(1, "0" * 64, 1, T0),
            sources=[_src("s1"), _src("s2")],
            propositions=props, claims=claims, evidences=evs, justifications=justs, conflicts=[],
        )
        fps, info = oracle_brute_fixed_point_dag(snapshot=snap, target_slot=p4.proposition_key, slice_interval=sl_iv, query_interval=sl_iv)
        assert info["fixed_point_count"] == 1
        fp = fps[0]

        agg = evaluate_slice_on_dag(snapshot=snap, target_slot=p4.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv)
        p4_jids = {j.justification_id for j in justs if j.target_proposition_key == p4.proposition_key}
        assert (set(agg.model.provenance_tuple.active_justification_ids) & p4_jids) == (set(fp) & p4_jids)


@pytest.mark.m2b_b5
def test_exp_c9_two_hundred_temporal_queries_vs_oracle_and_memoization_parity():
    """EXP-C9: 200 multi-interval temporal queries vs oracle_brute_temporal_ref + memoization bit-for-bit parity."""
    rng = random.Random(20261010)
    eng = ThothCognitiveEngine()
    q_iv = QueryIntervalRecord.from_utc(T0, T_END)

    for t in range(200):
        pa, pb, pc = _prop(f"Tmp{t}", "a"), _prop(f"Tmp{t}", "b"), _prop(f"Tmp{t}", "c")
        ca_pos, ca_neg = _claim("ca_p", pa, pol=ClaimPolarity.AFFIRM), _claim("ca_n", pa, pol=ClaimPolarity.NEGATE)
        cb, cc = _claim("cb", pb), _claim("cc", pc)

        evs: list[EvidenceRecord] = []
        for i in range(rng.randint(1, 8)):
            m1 = rng.randint(0, 100)
            m2 = rng.randint(m1 + 5, 120)
            sc = ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=format_utc_rfc3339(BASE_DT + timedelta(minutes=m1)), valid_to=format_utc_rfc3339(BASE_DT + timedelta(minutes=m2)))
            if i % 3 == 2 and evs and evs[0].stance != EvidenceStance.UNDERCUTS:
                evs.append(_ev(f"u_{i}", "s2", stance=EvidenceStance.UNDERCUTS, target_ev=evs[0].evidence_id, scope=sc))
            else:
                evs.append(_ev(f"e_{i}", "s1" if i % 2 == 0 else "s2", claim_id=rng.choice(["ca_p", "ca_n"]), scope=sc))

        justs = [_just("j_ab", cb, [_prem(pa.proposition_key)]), _just("j_bc1", cc, [_prem(pb.proposition_key)]), _just("j_bc2", cc, [_prem(pa.proposition_key)])]
        snap = CognitiveGraphSnapshot.build(
            head=SnapshotHead(1, "0" * 64, 1, T0),
            sources=[_src("s1"), _src("s2")],
            propositions=[pa, pb, pc], claims=[ca_pos, ca_neg, cb, cc], evidences=evs, justifications=justs, conflicts=[],
        )

        tel_on, tel_off = OperationTelemetry(), OperationTelemetry()
        qd_on = eng.evaluate_query(snapshot=snap, proposition_key=pc.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean(), use_memoization=True, telemetry=tel_on)
        qd_off = eng.evaluate_query(snapshot=snap, proposition_key=pc.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean(), use_memoization=False, telemetry=tel_off)
        assert sha256_jcs(qd_on.model_dump(mode="json")) == sha256_jcs(qd_off.model_dump(mode="json"))

        rel, edges, order = collect_structural_ancestor_subgraph(snapshot=snap, target_slot=pc.proposition_key)
        scopes = _collect_scopes_by_slot(snap, rel)
        _, raw_slices = collect_ancestor_temporal_boundaries(target_slot=pc.proposition_key, query_start_utc=T0, query_end_utc=T_END, slot_edges=edges, scopes_by_slot=scopes)
        elems = [
            evaluate_slice_on_dag(snapshot=snap, target_slot=pc.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=QueryIntervalRecord.from_utc(a, b), query_interval=q_iv, canonical_order=order)
            for a, b in raw_slices
        ]
        coals = coalesce_adjacent_slices(elems)
        assert oracle_brute_temporal_ref(elems, coals) is True


if HAS_HYPOTHESIS:
    @st.composite
    def _st_interval(draw: Any) -> RationalIntervalExact:
        a = draw(st.integers(min_value=-10, max_value=10))
        b = draw(st.integers(min_value=a, max_value=10))
        d1 = draw(st.sampled_from([1, 2, 3, 4]))
        d2 = draw(st.sampled_from([1, 2, 3, 4]))
        lo, hi = Fraction(a, d1), Fraction(b, d2)
        if lo > hi:
            lo, hi = hi, lo
        if lo == hi:
            lc, hc = True, True
        else:
            lc, hc = draw(st.booleans()), draw(st.booleans())
        return RationalIntervalExact(lo, lc, hi, hc, "u")

    @pytest.mark.m2b_b5
    @settings(max_examples=250, deadline=None)
    @given(
        a_ivs=st.lists(_st_interval(), min_size=0, max_size=6),
        n_ivs=st.lists(_st_interval(), min_size=0, max_size=5),
        k_iv=_st_interval(),
    )
    def test_exp_c9_hypothesis_1d_witness_cover_and_permutation_invariance(
        a_ivs: list[RationalIntervalExact],
        n_ivs: list[RationalIntervalExact],
        k_iv: RationalIntervalExact,
    ):
        """EXP-C9 Hypothesis: Shrinking property test against 1D brute-force oracles + reverse-order invariance."""
        a_set = [ClaimInterval(f"a{i}", iv) for i, iv in enumerate(a_ivs)]
        n_set = [ClaimInterval(f"n{i}", iv) for i, iv in enumerate(n_ivs)]
        u_pred = RationalIntervalExact(None, False, None, False, "u")

        bf_pos, bf_neg_aff, bf_w_pos = oracle_brute_subsets_1d(a_set, k_iv)
        e_pos, w_pos = canonical_pos_witness_nlogn(a_set, k_iv)
        assert e_pos == bf_pos and w_pos == bf_w_pos
        assert bool(canonical_neg_aff_witness(a_set, k_iv)) == bf_neg_aff

        bf_cov, bf_min_card = oracle_brute_neg_cover_1d(n_set, k_iv)
        cov, w_neg = greedy_neg_cover_mlogm(n_set, k_iv)
        assert cov == bf_cov
        if bf_cov:
            assert len(w_neg) == bf_min_card

        res_fwd = evaluate_numeric_interval_fde(a_set=a_set, n_set=n_set, query_k=k_iv, u_pred=u_pred)
        res_rev = evaluate_numeric_interval_fde(a_set=list(reversed(a_set)), n_set=list(reversed(n_set)), query_k=k_iv, u_pred=u_pred)
        assert res_fwd == res_rev
