"""Phase B3 Tests: Slot DAG, UNDERCUTS, Explicit AFFIRM/NEGATE Premises (PREM-01..08), Temporal Slicing & INF-T01..T09."""

from __future__ import annotations

import random

import pytest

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
from thoth_cognitive.positive_graph import evaluate_slice_on_dag
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.temporal_slicer import coalesce_adjacent_slices, evaluate_temporal_query
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    DecisionStatus,
    EffectiveEvidenceStatus,
    EvidenceStance,
    FdeValue,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    OverallDecisionStatus,
    OverallProvenanceStatus,
    QuarantineState,
    ReliabilityTier,
    SlotConsistencyStatus,
    SourceStatus,
    UndercutterStatus,
    ValueDomainType,
)
from thoth_runtime.schema_registry import ThothSchemaRegistry

from oracles.brute_force_dag import oracle_brute_fixed_point_dag, oracle_brute_temporal_ref


HEAD_STD = SnapshotHead(0, "0" * 64, 0, "2026-01-01T00:00:00Z")
T0 = "2026-01-01T18:00:00.000Z"
T1 = "2026-01-01T18:30:00.000Z"
T2 = "2026-01-01T19:00:00.000Z"
T3 = "2026-01-01T20:00:00.000Z"


def _src(sid: str, tier=ReliabilityTier.TIER_1_VERIFIED_PRIMARY, status=SourceStatus.ACTIVE, ig="grp-1") -> SourceRecord:
    return SourceRecord(sid, "primary", sid, "THOTH", f"mem://{sid}", T0, "PROPRIETARY", "a" * 64, ig, tier, status)


def _sc(v_from=T0, v_to=T3, domain="sci", quals=None) -> ScopeRecord:
    return ScopeRecord.from_raw(domain=domain, qualifiers=quals or {}, valid_from=v_from, valid_to=v_to)


def _bool_prop(subj: str, pred="flag", domain="sci") -> PropositionRecord:
    pk = make_propkey_v1(domain_type="BOOLEAN", subject_id=subj, predicate_id=pred, domain=domain, qualifiers={})
    return PropositionRecord(pk, subj, pred, ValueDomainType.BOOLEAN, domain, (), {})


def _enum_prop(subj: str, allowed=("vermelho", "azul"), pred="color", domain="sci") -> PropositionRecord:
    pk = make_propkey_v1(domain_type="EXCLUSIVE_ENUM", subject_id=subj, predicate_id=pred, domain=domain, qualifiers={})
    return PropositionRecord(pk, subj, pred, ValueDomainType.EXCLUSIVE_ENUM, domain, (), {"allowed_values": list(allowed)})


def _num_prop(subj: str, pred="temp", domain="sci") -> PropositionRecord:
    pk = make_propkey_v1(domain_type="NUMERIC_INTERVAL", subject_id=subj, predicate_id=pred, domain=domain, qualifiers={})
    u_pred = {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}
    return PropositionRecord(pk, subj, pred, ValueDomainType.NUMERIC_INTERVAL, domain, (), {"u_pred": u_pred})


def _claim(cid: str, prop: PropositionRecord, pol=ClaimPolarity.AFFIRM, val=True, scope=None, src_id="s1", q=QuarantineState.NONE, life=ClaimLifecycleStatus.ACTIVE) -> ClaimRecord:
    return ClaimRecord(cid, prop.proposition_key, pol, val, scope or _sc(), src_id, "direct", q, life, 1)


def _ev(eid: str, cid: str, src_id="s1", stance=EvidenceStance.SUPPORTS, scope=None, q=QuarantineState.NONE, intrinsic=IntrinsicEvidenceStatus.ASSERTED_ACTIVE) -> EvidenceRecord:
    return EvidenceRecord(eid, src_id, stance, cid, None, None, "obs", "high", scope or _sc(), "m", "b" * 64, "ok", q, intrinsic, T0, 1)


def _uc(eid: str, *, target_ev: str | None = None, target_just: str | None = None, src_id="s2", scope=None, q=QuarantineState.NONE, intrinsic=IntrinsicEvidenceStatus.ASSERTED_ACTIVE) -> EvidenceRecord:
    return EvidenceRecord(eid, src_id, EvidenceStance.UNDERCUTS, None, target_ev, target_just, "audit", "high", scope or _sc(), "m", "c" * 64, "uc", q, intrinsic, T0, 1)


def _just(jid: str, target_claim: ClaimRecord, premises: list[PremiseSpec], scope=None, intrinsic=IntrinsicJustificationStatus.ASSERTED_ACTIVE) -> JustificationRecord:
    return JustificationRecord(jid, target_claim.claim_id, target_claim.proposition_key, f"inf-{jid}", tuple(premises), scope or _sc(), (), "rule-v1", "0.1.0", intrinsic, 1)


@pytest.mark.m2b_b3
def test_b3_all_8_premise_controls_prem01_to_prem08():
    """M2B-B04: Exhaustive verification of PREM-01 through PREM-08 (AFFIRM->T, NEGATE->F, NEVER N, conflict, quarantine, target mismatch, AND+OR)."""
    s1 = _src("s1")
    s_q = _src("s_q", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)

    p_aff = _bool_prop("P_AFF")       # T (SUSTAINED)
    p_neg = _bool_prop("P_NEG")       # F (CONTESTED / REFUTED_ONLY)
    p_none = _bool_prop("P_NONE")     # N (UNASSIGNED)
    p_conf = _bool_prop("P_CONF")     # B (CONFLICTING_VALUES)
    p_quar = _bool_prop("P_QUAR")     # N + UNVERIFIED_PROPOSAL
    p_en = _enum_prop("P_ENUM", ("vermelho", "azul"))  # AFFIRM("vermelho")

    targets = [_bool_prop(f"OUT_{i}") for i in range(1, 9)]
    props = [p_aff, p_neg, p_none, p_conf, p_quar, p_en, *targets]

    claims = [
        _claim("c_aff", p_aff, ClaimPolarity.AFFIRM, True),
        _claim("c_neg", p_neg, ClaimPolarity.NEGATE, True),
        _claim("c_cf1", p_conf, ClaimPolarity.AFFIRM, True),
        _claim("c_cf2", p_conf, ClaimPolarity.NEGATE, True),
        _claim("c_q", p_quar, ClaimPolarity.AFFIRM, True, q=QuarantineState.UNVERIFIED_PROPOSAL, src_id="s_q"),
        _claim("c_en_red", p_en, ClaimPolarity.AFFIRM, "vermelho"),
        *[_claim(f"c_out_{i}", targets[i - 1], ClaimPolarity.AFFIRM, True) for i in range(1, 9)],
    ]
    evs = [
        _ev("e_aff", "c_aff"),
        _ev("e_neg", "c_neg"),
        _ev("e_cf1", "c_cf1"),
        _ev("e_cf2", "c_cf2"),
        _ev("e_q", "c_q", src_id="s_q", q=QuarantineState.UNVERIFIED_PROPOSAL),
        _ev("e_en_red", "c_en_red"),
    ]
    justs = [
        # PREM-01: AFFIRM satisfied by T -> EFFECTIVE_VALID
        _just("j1", claims[6], [PremiseSpec(p_aff.proposition_key, {}, ClaimPolarity.AFFIRM)]),
        # PREM-02: NEGATE satisfied by F -> EFFECTIVE_VALID
        _just("j2", claims[7], [PremiseSpec(p_neg.proposition_key, {}, ClaimPolarity.NEGATE)]),
        # PREM-03: NEGATE on FDE N -> MUST BE PREMISES_UNSATISFIED (NEVER satisfied by absence!)
        _just("j3", claims[8], [PremiseSpec(p_none.proposition_key, {}, ClaimPolarity.NEGATE)]),
        # PREM-04: AFFIRM or NEGATE on FDE B -> PREMISES_UNSATISFIED
        _just("j4", claims[9], [PremiseSpec(p_conf.proposition_key, {}, ClaimPolarity.NEGATE)]),
        # PREM-05 covered in INF-T07 (conflict with F on numeric); here also check AFFIRM on B
        _just("j5", claims[10], [PremiseSpec(p_conf.proposition_key, {}, ClaimPolarity.AFFIRM)]),
        # PREM-06: Quarantine blocks premise
        _just("j6", claims[11], [PremiseSpec(p_quar.proposition_key, {}, ClaimPolarity.AFFIRM)]),
        # PREM-07: Target mismatch (P_ENUM has "vermelho", premise asks AFFIRM("azul"))
        _just("j7", claims[12], [PremiseSpec(p_en.proposition_key, {"value": "azul"}, ClaimPolarity.AFFIRM)]),
        # PREM-08: AND fails on j8a (AFFIRM=T, NEGATE=N), while alternative j8b (AFFIRM=T, NEGATE=F) activates via OR!
        _just("j8a", claims[13], [PremiseSpec(p_aff.proposition_key, {}, ClaimPolarity.AFFIRM), PremiseSpec(p_none.proposition_key, {}, ClaimPolarity.NEGATE)]),
        _just("j8b", claims[13], [PremiseSpec(p_aff.proposition_key, {}, ClaimPolarity.AFFIRM), PremiseSpec(p_neg.proposition_key, {}, ClaimPolarity.NEGATE)]),
    ]

    snap = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[s1, s_q], propositions=props, claims=claims, evidences=evs, justifications=justs)
    qi = QueryIntervalRecord.from_utc(T0, T3)

    expected = [
        (targets[0], DecisionStatus.SUSTAINED),                        # PREM-01
        (targets[1], DecisionStatus.SUSTAINED),                        # PREM-02
        (targets[2], DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),  # PREM-03 (N != F)
        (targets[3], DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),  # PREM-04 (B blocks NEGATE)
        (targets[4], DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),  # PREM-05/B blocks AFFIRM
        (targets[5], DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),  # PREM-06 (quarantine)
        (targets[6], DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),  # PREM-07 (target mismatch)
        (targets[7], DecisionStatus.SUSTAINED),                        # PREM-08 (AND + OR)
    ]
    for prop, exp_dec in expected:
        qd = evaluate_temporal_query(snapshot=snap, proposition_key=prop.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
        assert qd.overall_decision_status.value == exp_dec.value
    # Verify j8b active and j8a NOT active in PREM-08
    qd8 = evaluate_temporal_query(snapshot=snap, proposition_key=targets[7].proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
    assert qd8.slices[0].provenance_tuple.active_justification_ids == ["j8b"]


@pytest.mark.m2b_b3
def test_b3_exp_c1c_orthogonal_coalescing_and_rev71_n2_undercutter_provenance():
    """EXP-C1c + REV7.1-N2: DecisionMaterialTuple vs ProvenanceTuple + u1->u2 undercutter segmentation."""
    reg = ThothSchemaRegistry()
    sa, sb, sx, sy = _src("sA"), _src("sB"), _src("sX"), _src("sY")
    p = _bool_prop("P_TEMP")
    qi = QueryIntervalRecord.from_utc(T0, T2)

    # Case 4: Source A in [T0, T1), Source B in [T1, T2) -> SUSTAINED + PROVENANCE_SEGMENTED
    c1 = _claim("c1", p, scope=_sc(T0, T2), src_id="sA")
    e1 = _ev("e1", "c1", src_id="sA", scope=_sc(T0, T1))
    e2 = _ev("e2", "c1", src_id="sB", scope=_sc(T1, T2))
    snap_src = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[sa, sb], propositions=[p], claims=[c1], evidences=[e1, e2], justifications=[])
    qd_src = evaluate_temporal_query(snapshot=snap_src, proposition_key=p.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
    assert qd_src.overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert qd_src.overall_provenance_status == OverallProvenanceStatus.PROVENANCE_SEGMENTED
    assert len(qd_src.slices) == 2
    reg.validate("query_decision.schema.json", qd_src.model_dump(mode="json"), "QueryDecision")

    # Case 5 (REV7.1-N2): u1 (Source X) in [T0, T1) and u2 (Source Y) in [T1, T2) attack ev-1 -> decision constant N,
    # slices DO NOT coalesce (PROVENANCE_SEGMENTED), and undercutter_records strictly segregated from evidence_state!
    e_full = _ev("ev-1", "c1", src_id="sA", scope=_sc(T0, T2))
    u1 = _uc("u1", target_ev="ev-1", src_id="sX", scope=_sc(T0, T1))
    u2 = _uc("u2", target_ev="ev-1", src_id="sY", scope=_sc(T1, T2))
    snap_uc = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[sa, sx, sy], propositions=[p], claims=[c1], evidences=[e_full, u1, u2], justifications=[])
    qd_uc = evaluate_temporal_query(snapshot=snap_uc, proposition_key=p.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
    assert qd_uc.overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    assert qd_uc.overall_provenance_status == OverallProvenanceStatus.PROVENANCE_SEGMENTED
    assert len(qd_uc.slices) == 2
    assert qd_uc.slices[0].provenance_tuple.active_undercutter_ids == ["u1"]
    assert qd_uc.slices[1].provenance_tuple.active_undercutter_ids == ["u2"]
    assert set(qd_uc.slices[0].provenance_tuple.evidence_state.keys()) == {"ev-1"}
    assert qd_uc.slices[0].provenance_tuple.evidence_state["ev-1"] == EffectiveEvidenceStatus.EFFECTIVE_UNDERCUT
    assert "u1" not in qd_uc.slices[0].provenance_tuple.active_evidence_ids
    assert [r.undercutter_status for r in qd_uc.slices[0].provenance_tuple.undercutter_records] == [
        UndercutterStatus.EFFECTIVE_ACTIVE_UNDERCUT,
        UndercutterStatus.NOT_IN_SCOPE,
    ]
    reg.validate("query_decision.schema.json", qd_uc.model_dump(mode="json"), "QueryDecision")

    # Case 3: Quarantine varies under constant raw_fde_value == N -> TEMPORALLY_SEGMENTED + PROVENANCE_UNIFORM
    sq = _src("sQ", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)
    cq = _claim("cq", p, scope=_sc(T1, T2), src_id="sQ", q=QuarantineState.UNVERIFIED_PROPOSAL)
    snap_q = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[sq], propositions=[p], claims=[cq], evidences=[], justifications=[])
    qd_q = evaluate_temporal_query(snapshot=snap_q, proposition_key=p.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
    assert qd_q.overall_decision_status == OverallDecisionStatus.TEMPORALLY_SEGMENTED
    assert qd_q.overall_provenance_status == OverallProvenanceStatus.PROVENANCE_UNIFORM
    assert [s.decision_status for s in qd_q.slices] == [
        DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE,
        DecisionStatus.QUARANTINED_PROPOSAL,
    ]


@pytest.mark.m2b_b3
def test_b3_inf_t01_to_t09_and_brute_force_dag_fixed_point_oracle():
    """INF-T01..T09 end-to-end cognitive evaluation + brute-force 2^card(J) fixed-point oracle + permutation/memo parity."""
    s1, s2 = _src("s1"), _src("s2")

    # INF-T01 defensive query-time reflexive cycle check -> 422 BLOCKED_CYCLE
    p_cor = _enum_prop("P_COR", ("vermelho", "azul"))
    c_red = _claim("c_red", p_cor, ClaimPolarity.AFFIRM, "vermelho")
    c_blue = _claim("c_blue", p_cor, ClaimPolarity.AFFIRM, "azul")
    j_ref = _just("j_ref", c_blue, [PremiseSpec(p_cor.proposition_key, {"value": "vermelho"}, ClaimPolarity.AFFIRM)])
    snap_cyc = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[s1], propositions=[p_cor], claims=[c_red, c_blue], evidences=[_ev("e1", "c_red")], justifications=[j_ref])
    with pytest.raises(ThothError) as exc_cyc:
        evaluate_temporal_query(snapshot=snap_cyc, proposition_key=p_cor.proposition_key, query_interval=QueryIntervalRecord.from_utc(T0, T3), query_target=QueryTargetSpec.for_enum_value("vermelho"))
    assert exc_cyc.value.code == ThothErrorCode.CYCLE_422
    assert exc_cyc.value.reason == "BLOCKED_CYCLE"

    # INF-T05 (base + derived conflict in valid DAG q -> p -> r)
    q = _bool_prop("Q")
    p = _enum_prop("P", ("vermelho", "azul"))
    r = _bool_prop("R")
    cq = _claim("cq", q)
    cp_red = _claim("cp_red", p, ClaimPolarity.AFFIRM, "vermelho")
    cp_blue = _claim("cp_blue", p, ClaimPolarity.AFFIRM, "azul")
    cr = _claim("cr", r)
    j_qp = _just("j_qp", cp_blue, [PremiseSpec(q.proposition_key, {}, ClaimPolarity.AFFIRM)])
    j_pr = _just("j_pr", cr, [PremiseSpec(p.proposition_key, {"value": "vermelho"}, ClaimPolarity.AFFIRM)])
    snap_t05 = CognitiveGraphSnapshot.build(
        head=HEAD_STD, sources=[s1], propositions=[q, p, r],
        claims=[cq, cp_red, cp_blue, cr], evidences=[_ev("eq", "cq"), _ev("ep", "cp_red")], justifications=[j_qp, j_pr]
    )
    qi = QueryIntervalRecord.from_utc(T0, T3)
    assert evaluate_temporal_query(snapshot=snap_t05, proposition_key=q.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED
    qd_p = evaluate_temporal_query(snapshot=snap_t05, proposition_key=p.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_enum_value("vermelho"))
    assert qd_p.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert qd_p.slices[0].slot_consistency_status == SlotConsistencyStatus.CONFLICTING_VALUES
    assert evaluate_temporal_query(snapshot=snap_t05, proposition_key=r.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    # Verify brute-force 2^card(J) fixed-point oracle uniqueness on INF-T05!
    fps, _ = oracle_brute_fixed_point_dag(snapshot=snap_t05, target_slot=r.proposition_key, slice_interval=qi, query_interval=qi)
    assert fps == [frozenset({"j_qp"})]

    # INF-T07 (derived numeric conflict Audit-1B blocks NEGATE premise, while clean control satisfies NEGATE!)
    pn = _num_prop("P_NUM")
    iv_10_20 = {"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}
    iv_30_40 = {"low_exact": "30/1", "low_closed": True, "high_exact": "40/1", "high_closed": True, "unit_si": "K"}
    iv_50_60 = {"low_exact": "50/1", "low_closed": True, "high_exact": "60/1", "high_closed": True, "unit_si": "K"}
    cn1 = _claim("cn1", pn, ClaimPolarity.AFFIRM, iv_10_20)
    cn2 = _claim("cn2", pn, ClaimPolarity.AFFIRM, iv_30_40)
    j_qpn = _just("j_qpn", cn2, [PremiseSpec(q.proposition_key, {}, ClaimPolarity.AFFIRM)])
    j_pnr = _just("j_pnr", cr, [PremiseSpec(pn.proposition_key, iv_50_60, ClaimPolarity.NEGATE)])
    snap_t07_conflict = CognitiveGraphSnapshot.build(
        head=HEAD_STD, sources=[s1], propositions=[q, pn, r],
        claims=[cq, cn1, cn2, cr], evidences=[_ev("eq", "cq"), _ev("en1", "cn1")], justifications=[j_qpn, j_pnr]
    )
    assert evaluate_temporal_query(snapshot=snap_t07_conflict, proposition_key=r.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    # Clean control (without j_qpn): pn has no conflict, raw_fde([50,60]) == F -> NEGATE premise satisfied -> r SUSTAINED!
    snap_t07_clean = CognitiveGraphSnapshot.build(
        head=HEAD_STD, sources=[s1], propositions=[q, pn, r],
        claims=[cq, cn1, cr], evidences=[_ev("eq", "cq"), _ev("en1", "cn1")], justifications=[j_pnr]
    )
    assert evaluate_temporal_query(snapshot=snap_t07_clean, proposition_key=r.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED

    # INF-T09: Ancestor temporal undercut on A in [T1, T2) propagates to C in [T0, T3) (3 slices!), D->E invariant!
    pa, pb, pc, pd, pe = _bool_prop("A"), _bool_prop("B"), _bool_prop("C"), _bool_prop("D"), _bool_prop("E")
    ca, cb, cc, cd, ce = _claim("ca", pa), _claim("cb", pb), _claim("cc", pc), _claim("cd", pd), _claim("ce", pe)
    ea, ed = _ev("ea", "ca"), _ev("ed", "cd")
    u_a = _uc("u_a", target_ev="ea", src_id="s2", scope=_sc(T1, T2))
    jab = _just("jab", cb, [PremiseSpec(pa.proposition_key, {}, ClaimPolarity.AFFIRM)])
    jbc = _just("jbc", cc, [PremiseSpec(pb.proposition_key, {}, ClaimPolarity.AFFIRM)])
    jde = _just("jde", ce, [PremiseSpec(pd.proposition_key, {}, ClaimPolarity.AFFIRM)])
    snap_t09 = CognitiveGraphSnapshot.build(
        head=HEAD_STD, sources=[s1, s2], propositions=[pa, pb, pc, pd, pe],
        claims=[ca, cb, cc, cd, ce], evidences=[ea, ed, u_a], justifications=[jab, jbc, jde]
    )
    qd_c = evaluate_temporal_query(snapshot=snap_t09, proposition_key=pc.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
    assert qd_c.overall_decision_status == OverallDecisionStatus.TEMPORALLY_SEGMENTED
    assert [(s.segment_start_utc, s.segment_end_utc, s.decision_status) for s in qd_c.slices] == [
        (T0, T1, DecisionStatus.SUSTAINED),
        (T1, T2, DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),
        (T2, T3, DecisionStatus.SUSTAINED),
    ]
    qd_e = evaluate_temporal_query(snapshot=snap_t09, proposition_key=pe.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
    assert qd_e.overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert len(qd_e.slices) == 1

    # INF-T08: Permutation invariance + memoization bit-for-bit parity on diamond DAG!
    tel_memo = OperationTelemetry()
    tel_nomemo = OperationTelemetry()
    rng = random.Random(20260712)
    base_claims = [ca, cb, cc, cd, ce]
    base_evs = [ea, ed, u_a]
    base_justs = [jab, jbc, jde]
    qd_ref = evaluate_temporal_query(snapshot=snap_t09, proposition_key=pc.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean(), use_memoization=True, telemetry=tel_memo)
    qd_nomemo = evaluate_temporal_query(snapshot=snap_t09, proposition_key=pc.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean(), use_memoization=False, telemetry=tel_nomemo)
    ref_hash = sha256_jcs(qd_ref.model_dump(mode="json"))
    assert sha256_jcs(qd_nomemo.model_dump(mode="json")) == ref_hash
    for _ in range(10):
        c_shuf, e_shuf, j_shuf = list(base_claims), list(base_evs), list(base_justs)
        rng.shuffle(c_shuf)
        rng.shuffle(e_shuf)
        rng.shuffle(j_shuf)
        shuf_snap = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[s2, s1], propositions=[pe, pd, pc, pb, pa], claims=c_shuf, evidences=e_shuf, justifications=j_shuf)
        qd_s = evaluate_temporal_query(snapshot=shuf_snap, proposition_key=pc.proposition_key, query_interval=qi, query_target=QueryTargetSpec.for_boolean())
        assert sha256_jcs(qd_s.model_dump(mode="json")) == ref_hash
