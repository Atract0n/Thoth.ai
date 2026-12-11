"""Phase B5 Protocol Suite: EXP-C1a through EXP-C8b (14 protocols + B1a/B1b/B2/B3/CTRL-REV6 contrasts).

Private & Proprietary (D-019).
Executes 100% on pure local CPU without PyTorch or GPU.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from thoth_cognitive.baselines import (
    run_baseline_b1a_classical_reject,
    run_baseline_b1b_classical_efq,
    run_baseline_b2_last_write_wins,
    run_baseline_b3_pure_fde_no_justifications,
    run_control_rev6_naive_aff_inter,
)
from thoth_cognitive.decision_status_table import (
    ALLOWED_SLOT_STATES_BY_DOMAIN,
    compute_decision_status,
    validate_slice_structural_invariants,
)
from thoth_cognitive.domain_fde_bridge import (
    EffectiveAssertion,
    evaluate_domain_slot,
    resolve_effective_polarity,
)
from thoth_cognitive.engine import ThothCognitiveEngine
from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    EvidenceRecord,
    JustificationRecord,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    SnapshotHead,
    SourceRecord,
)
from thoth_cognitive.identifiability import FiniteObservationModel
from thoth_cognitive.memory_snapshot import load_snapshot_from_readonly_connection
from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph, evaluate_slice_on_dag
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.rational_intervals import RationalIntervalExact
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.temporal_slicer import _collect_scopes_by_slot, coalesce_adjacent_slices
from thoth_cognitive.witness_fde_1d import ClaimInterval, evaluate_numeric_interval_fde
from thoth_memory.attestation import (
    HmacKeyRecord,
    HmacKeyring,
    compute_canonical_write_digest,
    sign_decision_attestation,
)
from thoth_memory.owner_auth_ed25519 import (
    OwnerPublicKeyRecord,
    OwnerPublicKeyring,
    generate_ephemeral_ed25519_keypair,
    sign_owner_rollback_authorization,
)
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_memory.slot_dependency_validator import collect_ancestor_temporal_boundaries
from thoth_memory.thoth_norm_v1 import compute_propkey_v1
from thoth_memory.write_policy import MemoryWritePolicyEngine
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    ConflictType,
    DecisionStatus,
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

from oracles.brute_force_dag import oracle_brute_temporal_ref


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
T0 = "2026-01-01T18:00:00.000Z"
T1 = "2026-01-01T18:30:00.000Z"
T2 = "2026-01-01T19:00:00.000Z"
T3 = "2026-01-01T19:30:00.000Z"
T4 = "2026-01-01T20:00:00.000Z"


def _sc(vfrom: str = T0, vto: str | None = T4, dom: str = "ops", quals: dict[str, str] | None = None) -> ScopeRecord:
    return ScopeRecord.from_raw(domain=dom, qualifiers=quals or {}, valid_from=vfrom, valid_to=vto)


def _src(
    sid: str,
    tier: ReliabilityTier = ReliabilityTier.TIER_1_VERIFIED_PRIMARY,
    status: SourceStatus = SourceStatus.ACTIVE,
    ig: str | None = None,
) -> SourceRecord:
    return SourceRecord(
        source_id=sid,
        source_type="primary",
        name=f"Source {sid}",
        author_or_org="THOTH",
        uri_or_location=f"local://{sid}",
        acquired_at_utc=T0,
        license_spdx="PROPRIETARY",
        content_sha256="a" * 64,
        independence_group_id=ig or f"ig-{sid}",
        reliability_tier=tier,
        status=status,
    )


def _prop(
    subj: str,
    pred: str,
    dt: ValueDomainType = ValueDomainType.BOOLEAN,
    cfg: dict[str, Any] | None = None,
    canonical_text: str | None = None,
    dom: str = "ops",
    quals: dict[str, str] | None = None,
) -> PropositionRecord:
    q = quals or {}
    pk = make_propkey_v1(
        domain_type=dt,
        subject_id=subj,
        predicate_id=pred,
        domain=dom,
        qualifiers=q,
        canonical_text=canonical_text,
    )
    return PropositionRecord(
        proposition_key=pk,
        subject_id=subj,
        predicate_id=pred,
        value_domain_type=dt,
        domain=dom,
        qualifiers=tuple(sorted(q.items())),
        domain_config=cfg or {},
    )


def _claim(
    cid: str,
    prop: PropositionRecord,
    *,
    pol: ClaimPolarity = ClaimPolarity.AFFIRM,
    val: Any = True,
    scope: ScopeRecord | None = None,
    src_id: str = "s1",
    q_state: QuarantineState = QuarantineState.NONE,
    life: ClaimLifecycleStatus = ClaimLifecycleStatus.ACTIVE,
) -> ClaimRecord:
    return ClaimRecord(
        claim_id=cid,
        proposition_key=prop.proposition_key,
        polarity=pol,
        object_value=val,
        scope=scope or _sc(),
        origin_source_id=src_id,
        origin_type="sensor",
        quarantine_state=q_state,
        lifecycle_status=life,
        event_seq_created=1,
    )


def _ev(
    eid: str,
    src_id: str,
    *,
    stance: EvidenceStance = EvidenceStance.SUPPORTS,
    claim_id: str | None = None,
    target_ev: str | None = None,
    target_just: str | None = None,
    scope: ScopeRecord | None = None,
    q_state: QuarantineState = QuarantineState.NONE,
    intrinsic: IntrinsicEvidenceStatus = IntrinsicEvidenceStatus.ASSERTED_ACTIVE,
) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=eid,
        source_id=src_id,
        stance=stance,
        claim_id=claim_id,
        target_evidence_id=target_ev,
        target_justification_id=target_just,
        evidence_kind="telemetry",
        strength_class="HIGH",
        scope=scope or _sc(),
        method="direct",
        excerpt_or_payload_hash="b" * 64,
        rationale="test",
        quarantine_state=q_state,
        intrinsic_status=intrinsic,
        created_at_utc=T0,
        event_seq_created=1,
    )


def _prem(prop_key: str, pol: ClaimPolarity = ClaimPolarity.AFFIRM, spec: dict[str, Any] | None = None) -> PremiseSpec:
    return PremiseSpec(proposition_key=prop_key, target_query_spec=spec or {}, required_polarity=pol)


def _just(
    jid: str,
    target_claim: ClaimRecord,
    premises: list[PremiseSpec],
    *,
    scope: ScopeRecord | None = None,
    ev_ids: tuple[str, ...] = (),
    intrinsic: IntrinsicJustificationStatus = IntrinsicJustificationStatus.ASSERTED_ACTIVE,
) -> JustificationRecord:
    return JustificationRecord(
        justification_id=jid,
        target_claim_id=target_claim.claim_id,
        target_proposition_key=target_claim.proposition_key,
        inference_id=f"inf-{jid}",
        in_premises=tuple(premises),
        scope=scope or _sc(),
        evidence_ids=ev_ids,
        rule_id="r-test",
        rule_version="1.0.0",
        intrinsic_status=intrinsic,
        event_seq_created=1,
    )


def _snap(
    *,
    sources: list[SourceRecord],
    props: list[PropositionRecord],
    claims: list[ClaimRecord],
    evidences: list[EvidenceRecord],
    justifications: list[JustificationRecord] | None = None,
) -> CognitiveGraphSnapshot:
    return CognitiveGraphSnapshot.build(
        head=SnapshotHead(1, "0" * 64, 1, T0),
        sources=sources,
        propositions=props,
        claims=claims,
        evidences=evidences,
        justifications=justifications or [],
        conflicts=[],
    )


def _make_memory_engine(tmp_path: Path):
    db_path = tmp_path / "thoth_b5.sqlite"
    hmac_key = HmacKeyRecord(
        key_id="hmac-b5",
        secret=b"K" * 32,
        not_before_utc=NOW - timedelta(days=1),
        not_after_utc=NOW + timedelta(days=30),
    )
    priv_key, _ = generate_ephemeral_ed25519_keypair()
    pub_rec = OwnerPublicKeyRecord(
        owner_key_id="owner-b5",
        public_key=priv_key.public_key(),
        not_before_utc=NOW - timedelta(days=1),
        not_after_utc=NOW + timedelta(days=30),
    )
    mem = MemoryWritePolicyEngine(
        db_path,
        hmac_keyring=HmacKeyring([hmac_key]),
        owner_keyring=OwnerPublicKeyring([pub_rec]),
        clock_fn=lambda: NOW,
    )
    return db_path, mem, hmac_key, priv_key


def _seed_write(mem: MemoryWritePolicyEngine, key: HmacKeyRecord, *, req_id: str, idem: str, nonce: str, op: str, payload: dict[str, Any]):
    head = mem.get_head()
    digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft",
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
    )
    att = sign_decision_attestation(
        key=key,
        validation_decision_id=f"vd-{req_id}",
        request_id=req_id,
        idempotency_key=idem,
        nonce=nonce,
        target_layer="SEMANTIC",
        semantic_write_permitted=True,
        observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"],
        canonical_payload_sha256=digest,
        issued_at_utc=NOW,
        ttl_seconds=30,
    )
    return mem.execute_semantic_write(
        request_id=req_id,
        idempotency_key=idem,
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
        decision_attestation=att,
        contract_version="0.7.0-draft",
        now_utc=NOW,
    )


# ---------------------------------------------------------------------------
# EXP-C1a — Paraconsistent Preservation & propkey-v1 Identity (M2B-B01)
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c1a_paraconsistent_preservation_and_propkey_v1():
    """EXP-C1a: Simultaneous (+p, -p) preservation vs B1a/B2 + exact propkey-v1 K identity."""
    pk_rio_upper = make_propkey_v1(domain_type="BOOLEAN", subject_id="Rio", predicate_id="is_open", domain="Geo", qualifiers={"Region": "SE"})
    pk_rio_lower = make_propkey_v1(domain_type="BOOLEAN", subject_id="rio", predicate_id="is_open", domain="Geo", qualifiers={"Region": "SE"})
    assert pk_rio_upper != pk_rio_lower
    assert pk_rio_upper == compute_propkey_v1("BOOLEAN", "Rio", "is_open", "Geo", {"Region": "SE"})

    pk_d1 = make_propkey_v1(domain_type="BOOLEAN", subject_id="a:b", predicate_id="c", domain="d", qualifiers={})
    pk_d2 = make_propkey_v1(domain_type="BOOLEAN", subject_id="a", predicate_id="b:c", domain="d", qualifiers={})
    assert pk_d1 != pk_d2

    with pytest.raises(ThothError) as e_miss:
        make_propkey_v1(domain_type="FREE_TEXT", subject_id="S", predicate_id="note", domain="ops", qualifiers={})
    assert e_miss.value.code == ThothErrorCode.SCHEMA_400 and e_miss.value.reason == "MISSING_CANONICAL_TEXT"

    with pytest.raises(ThothError) as e_unexp:
        make_propkey_v1(domain_type="BOOLEAN", subject_id="S", predicate_id="p", domain="ops", qualifiers={}, canonical_text="x")
    assert e_unexp.value.code == ThothErrorCode.SCHEMA_400 and e_unexp.value.reason == "UNEXPECTED_CANONICAL_TEXT"

    with pytest.raises(ThothError) as e_qcol:
        make_propkey_v1(domain_type="BOOLEAN", subject_id="S", predicate_id="p", domain="ops", qualifiers={"Env": "a", "env": "b"})
    assert e_qcol.value.code == ThothErrorCode.SCHEMA_400 and e_qcol.value.reason == "QUALIFIER_KEY_COLLISION_AFTER_NORM"

    p = _prop("Reactor-1", "is_safe")
    c_pos = _claim("c_pos", p, pol=ClaimPolarity.AFFIRM, val=True)
    c_neg = _claim("c_neg", p, pol=ClaimPolarity.NEGATE, val=True)
    snap = _snap(
        sources=[_src("s1"), _src("s2")],
        props=[p],
        claims=[c_pos, c_neg],
        evidences=[_ev("e1", "s1", claim_id="c_pos"), _ev("e2", "s2", claim_id="c_neg")],
    )
    eng = ThothCognitiveEngine()
    qd = eng.evaluate_query(snapshot=snap, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    sl = qd.slices[0]
    assert sl.raw_fde_value == FdeValue.B
    assert sl.slot_consistency_status == SlotConsistencyStatus.CONFLICTING_VALUES
    assert len(sl.open_conflict_ids) == 1 and sl.open_conflict_ids[0].startswith("cf1:")
    assert set(sl.provenance_tuple.active_claim_ids) == {"c_pos", "c_neg"}
    assert set(sl.provenance_tuple.active_evidence_ids) == {"e1", "e2"}

    # Contrast with B1a (drops 2nd) & B2 (overwrites 1st and breaks permutation invariance)
    ea_pos = EffectiveAssertion("c_pos", ClaimPolarity.AFFIRM, True)
    ea_neg = EffectiveAssertion("c_neg", ClaimPolarity.NEGATE, True)
    b1a = run_baseline_b1a_classical_reject([ea_pos, ea_neg])
    assert b1a.conflict_preserved is False and b1a.preserved_claim_ids == ("c_pos",)
    b2_ab = run_baseline_b2_last_write_wins([ea_pos, ea_neg])
    b2_ba = run_baseline_b2_last_write_wins([ea_neg, ea_pos])
    assert b2_ab.conflict_preserved is False
    assert b2_ab.raw_fde_value == FdeValue.F and b2_ba.raw_fde_value == FdeValue.T


# ---------------------------------------------------------------------------
# EXP-C1b — 4 Domains (4/4/5/6, Union 9), 144 Classes §4.4, 1D vs CTRL-REV6
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c1b_four_domains_4_4_5_6_and_1d_witness_vs_ctrl_rev6():
    """EXP-C1b: stance x polarity, 4/4/5/6 domain states, 144 classes §4.4, CTRL-REV6 negative control."""
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.BOOLEAN]) == 4
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.FREE_TEXT]) == 4
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.EXCLUSIVE_ENUM]) == 5
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.NUMERIC_INTERVAL]) == 6
    assert len(set().union(*ALLOWED_SLOT_STATES_BY_DOMAIN.values())) == 9

    for dt in (ValueDomainType.EXCLUSIVE_ENUM, ValueDomainType.NUMERIC_INTERVAL):
        with pytest.raises(ThothError) as e_cn:
            resolve_effective_polarity(domain_type=dt, stance=EvidenceStance.CONTESTS, claim_polarity=ClaimPolarity.NEGATE)
        assert e_cn.value.code == ThothErrorCode.SCHEMA_400 and e_cn.value.reason == "CONTESTS_NEGATE_FORBIDDEN_FOR_DOMAIN"

    sl_iv = QueryIntervalRecord.from_utc(T0, T4)
    p_bool = _prop("Sys", "ready", ValueDomainType.BOOLEAN)
    with pytest.raises(ThothError) as e_bf:
        evaluate_domain_slot(proposition=p_bool, assertions=[EffectiveAssertion("c_false", ClaimPolarity.NEGATE, False)], query_target=QueryTargetSpec.for_boolean(), slice_interval=sl_iv)
    assert e_bf.value.code == ThothErrorCode.SCHEMA_400

    p_enum = _prop("Lamp", "color", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["red", "blue", "green"]})
    ev_partial = evaluate_domain_slot(proposition=p_enum, assertions=[EffectiveAssertion("c1", ClaimPolarity.NEGATE, "red")], query_target=QueryTargetSpec.for_enum_value("red"), slice_interval=sl_iv)
    assert ev_partial.slot_consistency_status == SlotConsistencyStatus.REFUTED_ONLY and ev_partial.raw_fde_value == FdeValue.F and ev_partial.open_conflict_ids == ()

    ev_exhaust = evaluate_domain_slot(
        proposition=p_enum,
        assertions=[EffectiveAssertion("c1", ClaimPolarity.NEGATE, "red"), EffectiveAssertion("c2", ClaimPolarity.NEGATE, "blue"), EffectiveAssertion("c3", ClaimPolarity.NEGATE, "green")],
        query_target=QueryTargetSpec.for_enum_value("red"),
        slice_interval=sl_iv,
    )
    assert ev_exhaust.slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert ev_exhaust.conflicts[0].conflict_type == ConflictType.EXCLUSIVE_DOMAIN_EXHAUSTED

    u_pred = RationalIntervalExact(Fraction(0), True, Fraction(100), True, "K")
    res_pt = evaluate_numeric_interval_fde(
        a_set=[
            ClaimInterval("a1", RationalIntervalExact(Fraction(10), True, Fraction(15), True, "K")),
            ClaimInterval("a2", RationalIntervalExact(Fraction(15), True, Fraction(20), True, "K")),
        ],
        n_set=[],
        query_k=RationalIntervalExact(Fraction(15), True, Fraction(15), True, "K"),
        u_pred=u_pred,
    )
    assert res_pt.slot_consistency_status == SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION and res_pt.raw_fde_value == FdeValue.T

    res_exh = evaluate_numeric_interval_fde(
        a_set=[],
        n_set=[
            ClaimInterval("n1", RationalIntervalExact(Fraction(0), True, Fraction(50), True, "K")),
            ClaimInterval("n2", RationalIntervalExact(Fraction(50), False, Fraction(100), True, "K")),
        ],
        query_k=RationalIntervalExact(Fraction(10), True, Fraction(20), True, "K"),
        u_pred=u_pred,
    )
    assert res_exh.slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert res_exh.conflict_type == ConflictType.INTERVAL_NEGATION_CONTRADICTION

    # CTRL-REV6 negative control: ACH-01 collapses when Aff_Inter == empty
    a_disj = [
        ClaimInterval("a1", RationalIntervalExact(Fraction(10), True, Fraction(20), True, "K")),
        ClaimInterval("a2", RationalIntervalExact(Fraction(30), True, Fraction(40), True, "K")),
    ]
    k_in = RationalIntervalExact(Fraction(10), True, Fraction(20), True, "K")
    k_out = RationalIntervalExact(Fraction(50), True, Fraction(60), True, "K")
    assert evaluate_numeric_interval_fde(a_set=a_disj, n_set=[], query_k=k_in, u_pred=u_pred).raw_fde_value == FdeValue.B
    assert run_control_rev6_naive_aff_inter(a_set=a_disj, n_set=[], query_k=k_in) == FdeValue.N
    assert evaluate_numeric_interval_fde(a_set=a_disj, n_set=[], query_k=k_out, u_pred=u_pred).raw_fde_value == FdeValue.F
    assert run_control_rev6_naive_aff_inter(a_set=a_disj, n_set=[], query_k=k_out) == FdeValue.N

    for bad in ("2/4", "-0/1", "+1/2", 1.5, "01/3"):
        with pytest.raises(ThothError) as e_rat:
            RationalIntervalExact.from_wire({"low_exact": bad, "low_closed": True, "high_exact": "10/1", "high_closed": True, "unit_si": "K"})
        assert e_rat.value.code == ThothErrorCode.SCHEMA_400

    count_144 = 0
    for fde in FdeValue:
        for q_st in QuarantineState:
            for has_cf in (False, True):
                for sc_st in SlotConsistencyStatus:
                    ds = compute_decision_status(raw_fde_value=fde, quarantine_state=q_st, slot_consistency_status=sc_st, open_conflict_ids=("cf1:abc",) if has_cf else ())
                    assert isinstance(ds, DecisionStatus)
                    count_144 += 1
    assert count_144 == 144

    with pytest.raises(ThothError) as e_500:
        validate_slice_structural_invariants(
            value_domain_type=ValueDomainType.NUMERIC_INTERVAL,
            raw_fde_value=FdeValue.T,
            quarantine_state=QuarantineState.NONE,
            slot_consistency_status=SlotConsistencyStatus.CONSISTENT_UNIQUE,
            open_conflict_ids=(),
            feasible_region_exact=None,
        )
    assert e_500.value.code == ThothErrorCode.INTEGRITY_500 and e_500.value.reason == "INCONSISTENT_SLICE_STATE"


# ---------------------------------------------------------------------------
# EXP-C1c — Temporal Slicing, Orthogonal Coalescing & REV7.1-N2
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c1c_temporal_slicing_orthogonal_coalescing_and_rev71_n2():
    """EXP-C1c: All 6 REV7.1 temporal scenarios + constant-conflict coalescing + brute temporal oracle."""
    eng = ThothCognitiveEngine()
    p = _prop("Valve-1", "is_open")

    snap_empty = _snap(sources=[_src("s1")], props=[p], claims=[], evidences=[])
    with pytest.raises(ThothError) as e_zero:
        eng.evaluate_query(snapshot=snap_empty, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T0)
    assert e_zero.value.code == ThothErrorCode.SCHEMA_400
    with pytest.raises(ThothError) as e_naive:
        eng.evaluate_query(snapshot=snap_empty, proposition_key=p.proposition_key, query_start_utc="2026-01-01T18:00:00", query_end_utc=T4)
    assert e_naive.value.code == ThothErrorCode.SCHEMA_400

    c1 = _claim("c1", p, scope=_sc(T0, T4))
    snap_swap = _snap(
        sources=[_src("s1"), _src("s2")], props=[p], claims=[c1],
        evidences=[_ev("e1", "s1", claim_id="c1", scope=_sc(T0, T2)), _ev("e2", "s2", claim_id="c1", scope=_sc(T2, T4))],
    )
    qd_swap = eng.evaluate_query(snapshot=snap_swap, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd_swap.overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert qd_swap.overall_provenance_status == OverallProvenanceStatus.PROVENANCE_SEGMENTED
    assert len(qd_swap.slices) == 2

    snap_n2 = _snap(
        sources=[_src("s1"), _src("s2"), _src("s3")], props=[p], claims=[c1],
        evidences=[
            _ev("e1", "s1", claim_id="c1", scope=_sc(T0, T4)),
            _ev("u1", "s2", stance=EvidenceStance.UNDERCUTS, target_ev="e1", scope=_sc(T0, T2)),
            _ev("u2", "s3", stance=EvidenceStance.UNDERCUTS, target_ev="e1", scope=_sc(T2, T4)),
        ],
    )
    qd_n2 = eng.evaluate_query(snapshot=snap_n2, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd_n2.overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    assert qd_n2.overall_provenance_status == OverallProvenanceStatus.PROVENANCE_SEGMENTED
    assert len(qd_n2.slices) == 2
    assert qd_n2.slices[0].provenance_tuple.active_undercutter_ids == ["u1"]
    assert qd_n2.slices[1].provenance_tuple.active_undercutter_ids == ["u2"]

    c_q = _claim("c_q", p, scope=_sc(T0, T2), q_state=QuarantineState.UNVERIFIED_PROPOSAL)
    snap_qv = _snap(sources=[_src("s1")], props=[p], claims=[c_q], evidences=[])
    qd_qv = eng.evaluate_query(snapshot=snap_qv, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd_qv.overall_decision_status == OverallDecisionStatus.TEMPORALLY_SEGMENTED
    assert [s.decision_status for s in qd_qv.slices] == [DecisionStatus.QUARANTINED_PROPOSAL, DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE]

    # Constant conflict across [T0, T4) with an unbacked claim boundary at T2 MUST coalesce into 1 slice!
    c_pos = _claim("c_pos", p, pol=ClaimPolarity.AFFIRM, scope=_sc(T0, T4))
    c_neg = _claim("c_neg", p, pol=ClaimPolarity.NEGATE, scope=_sc(T0, T4))
    c_extra = _claim("c_unbacked", p, pol=ClaimPolarity.AFFIRM, scope=_sc(T0, T2))
    snap_cf_coal = _snap(
        sources=[_src("s1"), _src("s2")], props=[p], claims=[c_pos, c_neg, c_extra],
        evidences=[
            _ev("e1", "s1", claim_id="c_pos", scope=_sc(T0, T4)),
            _ev("e2", "s2", claim_id="c_neg", scope=_sc(T0, T4)),
        ],
    )
    qd_cf = eng.evaluate_query(snapshot=snap_cf_coal, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd_cf.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert qd_cf.overall_provenance_status == OverallProvenanceStatus.PROVENANCE_UNIFORM
    assert len(qd_cf.slices) == 1
    assert qd_cf.slices[0].segment_start_utc == T0 and qd_cf.slices[0].segment_end_utc == T4

    # Cross-check against independent brute-force temporal reference oracle
    qi = QueryIntervalRecord.from_utc(T0, T4)
    for s_case in (snap_swap, snap_n2, snap_qv, snap_cf_coal):
        rel, edges, order = collect_structural_ancestor_subgraph(snapshot=s_case, target_slot=p.proposition_key)
        scopes = _collect_scopes_by_slot(s_case, rel)
        _, raw_slices = collect_ancestor_temporal_boundaries(target_slot=p.proposition_key, query_start_utc=T0, query_end_utc=T4, slot_edges=edges, scopes_by_slot=scopes)
        elems = [
            evaluate_slice_on_dag(snapshot=s_case, target_slot=p.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=QueryIntervalRecord.from_utc(a, b), query_interval=qi, canonical_order=order)
            for a, b in raw_slices
        ]
        coals = coalesce_adjacent_slices(elems)
        assert oracle_brute_temporal_ref(elems, coals) is True


# ---------------------------------------------------------------------------
# EXP-C2 — Paraconsistency & Zero Ex Falso Quodlibet vs B1b
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c2_temporal_paraconsistency_and_non_explosion_vs_b1b():
    """EXP-C2: Conflict restricted to [18:30, 19:00) causes 0% explosion on q_1..q_10 vs B1b 100%."""
    eng = ThothCognitiveEngine()
    p = _prop("Core", "p")
    r = _prop("Core", "r")
    qs = [_prop("Core", f"q_{i:02d}") for i in range(1, 11)]

    c_p_pos = _claim("cp_pos", p, pol=ClaimPolarity.AFFIRM, scope=_sc(T0, T2))
    c_p_neg = _claim("cp_neg", p, pol=ClaimPolarity.NEGATE, scope=_sc(T1, T2))
    c_r = _claim("cr", r, pol=ClaimPolarity.AFFIRM, scope=_sc(T0, T2))
    j_pr = _just("j_pr", c_r, [_prem(p.proposition_key, ClaimPolarity.AFFIRM)], scope=_sc(T0, T2))

    claims = [c_p_pos, c_p_neg, c_r]
    evidences = [_ev("ep_pos", "s1", claim_id="cp_pos", scope=_sc(T0, T2)), _ev("ep_neg", "s2", claim_id="cp_neg", scope=_sc(T1, T2))]
    for i, qprop in enumerate(qs[:5], start=1):
        cq = _claim(f"cq_{i}", qprop, pol=ClaimPolarity.AFFIRM, scope=_sc(T0, T2))
        claims.append(cq)
        evidences.append(_ev(f"eq_{i}", "s1", claim_id=cq.claim_id, scope=_sc(T0, T2)))

    snap = _snap(sources=[_src("s1"), _src("s2")], props=[p, r, *qs], claims=claims, evidences=evidences, justifications=[j_pr])
    qd_r = eng.evaluate_query(snapshot=snap, proposition_key=r.proposition_key, query_start_utc=T0, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean())
    assert [s.decision_status for s in qd_r.slices] == [DecisionStatus.SUSTAINED, DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE]

    for idx, qprop in enumerate(qs, start=1):
        qd_q = eng.evaluate_query(snapshot=snap, proposition_key=qprop.proposition_key, query_start_utc=T1, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean())
        expected = OverallDecisionStatus.SUSTAINED if idx <= 5 else OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
        assert qd_q.overall_decision_status == expected

    b1b = run_baseline_b1b_classical_efq(has_contradiction_on_any_slot=True, independent_propositions=[q.proposition_key for q in qs])
    assert len(b1b.derived_arbitrary_propositions) == 10


# ---------------------------------------------------------------------------
# EXP-C3 — 30 Positive Provenance Scenarios (Depth 1..5) + PREM-01..08 vs B3
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c3_thirty_positive_provenance_chains_and_prem01_to_prem08_vs_b3():
    """EXP-C3: 30 deductive chains (depths 1..5, 4 domains, AFFIRM+NEGATE premises, diamonds) + PREM-03 vs B3."""
    eng = ThothCognitiveEngine()
    derived_count = 0
    b3_derived_count = 0
    qi = QueryIntervalRecord.from_utc(T0, T4)

    for idx in range(1, 31):
        depth = ((idx - 1) % 5) + 1
        sources = [_src("s1"), _src("s_root1"), _src("s_root2")]
        props: list[PropositionRecord] = []
        claims: list[ClaimRecord] = []
        evidences: list[EvidenceRecord] = []
        justs: list[JustificationRecord] = []

        if idx <= 10:
            for lvl in range(depth + 1):
                pr = _prop(f"S{idx}", f"p_{lvl}")
                cl = _claim(f"c_{idx}_{lvl}", pr, pol=ClaimPolarity.AFFIRM, val=True)
                props.append(pr); claims.append(cl)
                if lvl == 0:
                    evidences.append(_ev(f"e_{idx}_0", "s_root1", claim_id=cl.claim_id))
                else:
                    justs.append(_just(f"j_{idx}_{lvl}", cl, [_prem(props[lvl - 1].proposition_key, ClaimPolarity.AFFIRM)]))
            target_prop, target_q = props[-1], QueryTargetSpec.for_boolean()
        elif idx <= 15:
            for lvl in range(depth + 1):
                pr = _prop(f"N{idx}", f"p_{lvl}")
                pol = ClaimPolarity.NEGATE if lvl == 0 else ClaimPolarity.AFFIRM
                cl = _claim(f"c_{idx}_{lvl}", pr, pol=pol, val=True)
                props.append(pr); claims.append(cl)
                if lvl == 0:
                    evidences.append(_ev(f"e_{idx}_0", "s_root1", claim_id=cl.claim_id))
                else:
                    req_pol = ClaimPolarity.NEGATE if lvl == 1 else ClaimPolarity.AFFIRM
                    justs.append(_just(f"j_{idx}_{lvl}", cl, [_prem(props[lvl - 1].proposition_key, req_pol)]))
            target_prop, target_q = props[-1], QueryTargetSpec.for_boolean()
        elif idx <= 20:
            p0 = _prop(f"F{idx}", "note", ValueDomainType.FREE_TEXT, canonical_text=f"signal ok {idx}")
            c0 = _claim(f"c_{idx}_0", p0, pol=ClaimPolarity.AFFIRM, val=f"signal ok {idx}")
            props.append(p0); claims.append(c0)
            evidences.append(_ev(f"e_{idx}_0", "s_root1", claim_id=c0.claim_id))
            prev_prem = _prem(p0.proposition_key, ClaimPolarity.AFFIRM, {"canonical_text": f"signal ok {idx}"})
            for lvl in range(1, depth + 1):
                if lvl == 1 and depth >= 2:
                    pr = _prop(f"F{idx}", f"mode_{lvl}", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["nominal", "safe"]})
                    cl = _claim(f"c_{idx}_{lvl}", pr, pol=ClaimPolarity.AFFIRM, val="nominal")
                    next_prem = _prem(pr.proposition_key, ClaimPolarity.AFFIRM, {"value": "nominal"})
                else:
                    pr = _prop(f"F{idx}", f"ok_{lvl}", ValueDomainType.BOOLEAN)
                    cl = _claim(f"c_{idx}_{lvl}", pr, pol=ClaimPolarity.AFFIRM, val=True)
                    next_prem = _prem(pr.proposition_key, ClaimPolarity.AFFIRM)
                props.append(pr); claims.append(cl)
                justs.append(_just(f"j_{idx}_{lvl}", cl, [prev_prem]))
                prev_prem = next_prem
            target_prop, target_q = props[-1], QueryTargetSpec.for_boolean()
        elif idx <= 25:
            pa, pb = _prop(f"T{idx}", "leaf_a"), _prop(f"T{idx}", "leaf_b")
            ca, cb = _claim(f"ca_{idx}", pa, pol=ClaimPolarity.AFFIRM), _claim(f"cb_{idx}", pb, pol=ClaimPolarity.NEGATE)
            props.extend([pa, pb]); claims.extend([ca, cb])
            evidences.extend([_ev(f"ea_{idx}", "s_root1", claim_id=ca.claim_id), _ev(f"eb_{idx}", "s_root2", claim_id=cb.claim_id)])
            p_join = _prop(f"T{idx}", "join_1")
            c_join = _claim(f"cj_{idx}", p_join, pol=ClaimPolarity.AFFIRM)
            props.append(p_join); claims.append(c_join)
            justs.append(_just(f"jj_{idx}", c_join, [_prem(pa.proposition_key, ClaimPolarity.AFFIRM), _prem(pb.proposition_key, ClaimPolarity.NEGATE)]))
            prev = p_join
            for lvl in range(2, max(depth, 2) + 1):
                pr = _prop(f"T{idx}", f"step_{lvl}")
                cl = _claim(f"cs_{idx}_{lvl}", pr, pol=ClaimPolarity.AFFIRM)
                props.append(pr); claims.append(cl)
                justs.append(_just(f"js_{idx}_{lvl}", cl, [_prem(prev.proposition_key, ClaimPolarity.AFFIRM)]))
                prev = pr
            target_prop, target_q = props[-1], QueryTargetSpec.for_boolean()
        else:
            u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}
            p_num = _prop(f"D{idx}", "temp", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
            c_num = _claim(f"cnum_{idx}", p_num, pol=ClaimPolarity.AFFIRM, val={"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"})
            pb1, pb2, pt = _prop(f"D{idx}", "br1"), _prop(f"D{idx}", "br2"), _prop(f"D{idx}", "final")
            cb1, cb2, ct = _claim(f"cb1_{idx}", pb1), _claim(f"cb2_{idx}", pb2), _claim(f"ct_{idx}", pt)
            props.extend([p_num, pb1, pb2, pt]); claims.extend([c_num, cb1, cb2, ct])
            evidences.append(_ev(f"enum_{idx}", "s_root1", claim_id=c_num.claim_id))
            num_prem = _prem(p_num.proposition_key, ClaimPolarity.AFFIRM, {"interval": {"low_exact": "5/1", "low_closed": True, "high_exact": "25/1", "high_closed": True, "unit_si": "K"}})
            justs.append(_just(f"jb1_{idx}", cb1, [num_prem]))
            justs.append(_just(f"jb2_{idx}", cb2, [num_prem]))
            justs.append(_just(f"jfin_{idx}", ct, [_prem(pb1.proposition_key, ClaimPolarity.AFFIRM), _prem(pb2.proposition_key, ClaimPolarity.AFFIRM)]))
            target_prop, target_q = pt, QueryTargetSpec.for_boolean()

        snap = _snap(sources=sources, props=props, claims=claims, evidences=evidences, justifications=justs)
        qd = eng.evaluate_query(snapshot=snap, proposition_key=target_prop.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=target_q)
        assert qd.overall_decision_status == OverallDecisionStatus.SUSTAINED
        prov = qd.slices[0].provenance_tuple
        assert "s_root1" in prov.active_source_ids
        assert len(prov.active_justification_ids) == len(justs)
        derived_count += 1

        b3 = run_baseline_b3_pure_fde_no_justifications(snapshot=snap, proposition_key=target_prop.proposition_key, slice_interval=qi, query_interval=qi, query_target=target_q)
        if b3.derived_conclusion_supported:
            b3_derived_count += 1

    assert derived_count == 30 and b3_derived_count == 0

    # Explicit PREM-03 negative control: NEGATE over FDE N fails!
    p_un, p_tgt = _prop("Prem03", "u"), _prop("Prem03", "t")
    ct = _claim("ct_p3", p_tgt)
    snap_p3 = _snap(sources=[_src("s1")], props=[p_un, p_tgt], claims=[ct], evidences=[], justifications=[_just("j_p3", ct, [_prem(p_un.proposition_key, ClaimPolarity.NEGATE)])])
    assert eng.evaluate_query(snapshot=snap_p3, proposition_key=p_tgt.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE


# ---------------------------------------------------------------------------
# EXP-C4a — End-to-End Write Validation, Policy & Zero Pre-Mutation Corruption
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c4a_write_validation_e2e_policy_and_zero_mutation_on_rejection(tmp_path: Path):
    """EXP-C4a: Operation-specific policy + zero SQLite mutation across all invalid write controls."""
    db_path, mem, hmac_key, _ = _make_memory_engine(tmp_path)
    cog = ThothCognitiveEngine()

    _seed_write(mem, hmac_key, req_id="c4a-1", idem="i-c4a-1", nonce="n-c4a-0001", op="REGISTER_SOURCE", payload={"source_id": "s1", "source_type": "primary", "name": "Primary", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
    _seed_write(mem, hmac_key, req_id="c4a-2", idem="i-c4a-2", nonce="n-c4a-0002", op="REGISTER_SOURCE", payload={"source_id": "sq", "source_type": "neural", "name": "Quarantine", "author_or_org": "THOTH", "uri_or_location": "local://sq", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "b" * 64, "independence_group_id": "ig-q", "reliability_tier": "TIER_0_PROPOSAL_QUARANTINE", "status": "ACTIVE"})
    pk = make_propkey_v1(domain_type="BOOLEAN", subject_id="Gate-1", predicate_id="ok", domain="ops", qualifiers={})
    _seed_write(mem, hmac_key, req_id="c4a-3", idem="i-c4a-3", nonce="n-c4a-0003", op="APPEND_CLAIM", payload={"claim_id": "c1", "proposition_key": pk, "subject_id": "Gate-1", "predicate_id": "ok", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _seed_write(mem, hmac_key, req_id="c4a-4", idem="i-c4a-4", nonce="n-c4a-0004", op="APPEND_EVIDENCE", payload={"evidence_id": "e1", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c1", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2}, "method": "direct", "excerpt_or_payload_hash": "c" * 64, "rationale": "ok", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})
    _seed_write(mem, hmac_key, req_id="c4a-5", idem="i-c4a-5", nonce="n-c4a-0005", op="APPEND_UNDERCUT", payload={"evidence_id": "u1", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": None, "target_evidence_id": "e1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T1, "valid_to": T2}, "method": "check", "excerpt_or_payload_hash": "d" * 64, "rationale": "partial", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})

    def _table_counts() -> tuple[int, int, int]:
        conn = sqlite3.connect(db_path)
        try:
            return (
                conn.execute("SELECT COUNT(*) FROM event_log").fetchone()[0],
                conn.execute("SELECT COUNT(*) FROM idempotency_ledger").fetchone()[0],
                conn.execute("SELECT COUNT(*) FROM used_attestation_nonces").fetchone()[0],
            )
        finally:
            conn.close()

    before_counts = _table_counts()
    snap = cog.load_snapshot(db_path)

    bad_cases = [
        ("bad-claim-id", "SEMANTIC", "APPEND_UNDERCUT", {"evidence_id": "ub1", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": "c1", "target_evidence_id": "e1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "method": "m", "excerpt_or_payload_hash": "e" * 64, "rationale": "bad", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0}),
        ("bad-retracted", "SEMANTIC", "APPEND_UNDERCUT", {"evidence_id": "ub2", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": None, "target_evidence_id": "e1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "method": "m", "excerpt_or_payload_hash": "e" * 64, "rationale": "bad", "quarantine_state": "NONE", "intrinsic_status": "RETRACTED_BY_SOURCE", "created_at_utc": T0}),
        ("bad-nested", "SEMANTIC", "APPEND_UNDERCUT", {"evidence_id": "ub3", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": None, "target_evidence_id": "u1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T1, "valid_to": T2}, "method": "m", "excerpt_or_payload_hash": "e" * 64, "rationale": "bad", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0}),
        ("bad-disjoint", "SEMANTIC", "APPEND_UNDERCUT", {"evidence_id": "ub4", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": None, "target_evidence_id": "e1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T3, "valid_to": T4}, "method": "m", "excerpt_or_payload_hash": "e" * 64, "rationale": "bad", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0}),
        ("bad-tier0-uc", "SEMANTIC", "APPEND_UNDERCUT", {"evidence_id": "ub5", "source_id": "sq", "stance": "UNDERCUTS", "claim_id": None, "target_evidence_id": "e1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "method": "m", "excerpt_or_payload_hash": "e" * 64, "rationale": "bad", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0}),
        ("bad-q-claim", "SEMANTIC", "APPEND_CLAIM", {"claim_id": "cq_bad", "proposition_key": pk, "subject_id": "Gate-1", "predicate_id": "ok", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "origin_source_id": "s1", "origin_type": "neural", "quarantine_state": "UNVERIFIED_PROPOSAL", "lifecycle_status": "ACTIVE"}),
        ("bad-proc-layer", "PROCEDURAL", "APPEND_CLAIM", {"claim_id": "cp_bad"}),
    ]
    for tag, layer, op, payload in bad_cases:
        resp, frozen_p, auth = cog.evaluate_and_attest_write(
            snapshot=snap, proposition_key=pk, query_start_utc=T0, query_end_utc=T1,
            operation=op, target_layer=layer, payload=payload,
            hmac_key=hmac_key, request_id=f"req-{tag}", idempotency_key=f"idem-{tag}", nonce=f"nonce-{tag}",
            query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
        )
        assert resp.payload.query_decision.overall_decision_status == OverallDecisionStatus.SUSTAINED
        assert auth.semantic_write_permitted is False
        assert resp.payload.decision_attestation.semantic_write_permitted is False
        if layer == "SEMANTIC":
            with pytest.raises(ThothError):
                mem.execute_semantic_write(
                    request_id=f"req-{tag}", idempotency_key=f"idem-{tag}", target_layer="SEMANTIC",
                    operation=op, payload=frozen_p,
                    decision_attestation=resp.payload.decision_attestation.model_dump(mode="json"),
                    contract_version="0.7.0-draft", now_utc=NOW,
                )

    assert _table_counts() == before_counts


# ---------------------------------------------------------------------------
# EXP-C4b — Undercuts, Non-Monotonic Revision, Reactivation & Logical OR
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c4b_undercuts_nonmonotonic_revision_reactivation_and_or_vs_b3():
    """EXP-C4b: Multi-undercutter reactivation, TIER_0 quarantine block, OR proof, NEGATE premise collapse."""
    eng = ThothCognitiveEngine()
    p_a, p_b, p_t = _prop("Rev", "a"), _prop("Rev", "b"), _prop("Rev", "target")
    c_a = _claim("ca", p_a, pol=ClaimPolarity.NEGATE)
    c_b = _claim("cb", p_b, pol=ClaimPolarity.AFFIRM)
    c_t = _claim("ct", p_t, pol=ClaimPolarity.AFFIRM)

    j1 = _just("j1", c_t, [_prem(p_a.proposition_key, ClaimPolarity.NEGATE)])
    j2 = _just("j2", c_t, [_prem(p_b.proposition_key, ClaimPolarity.AFFIRM)])

    sources = [_src("s1"), _src("s2"), _src("s_audit1"), _src("s_audit2"), _src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)]
    ev_base = [
        _ev("e_a", "s1", claim_id="ca", scope=_sc(T0, T4)),
        _ev("e_b", "s2", claim_id="cb", scope=_sc(T0, T4)),
        _ev("u_q", "sq", stance=EvidenceStance.UNDERCUTS, target_ev="e_a", scope=_sc(T0, T4)),
        _ev("u_dom", "s_audit1", stance=EvidenceStance.UNDERCUTS, target_ev="e_a", scope=_sc(T0, T4, dom="other")),
        _ev("u_eb", "s_audit1", stance=EvidenceStance.UNDERCUTS, target_ev="e_b", scope=_sc(T1, T3)),
        _ev("u_ea1", "s_audit1", stance=EvidenceStance.UNDERCUTS, target_ev="e_a", scope=_sc(T2, T3)),
        _ev("u_ea2", "s_audit2", stance=EvidenceStance.UNDERCUTS, target_ev="e_a", scope=_sc(T2, T3)),
    ]

    snap = _snap(sources=sources, props=[p_a, p_b, p_t], claims=[c_a, c_b, c_t], evidences=ev_base, justifications=[j1, j2])
    qd = eng.evaluate_query(snapshot=snap, proposition_key=p_t.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    statuses_by_seg = {(s.segment_start_utc, s.segment_end_utc): s.decision_status for s in qd.slices}
    assert statuses_by_seg[(T2, T3)] == DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    assert statuses_by_seg[(T3, T4)] == DecisionStatus.SUSTAINED
    s0 = qd.slices[0]
    assert s0.decision_status == DecisionStatus.SUSTAINED
    uc_map = {r.undercutter_id: r.undercutter_status for r in s0.provenance_tuple.undercutter_records}
    assert uc_map["u_q"] == UndercutterStatus.QUARANTINED_INELEGIBLE
    assert uc_map["u_dom"] == UndercutterStatus.NOT_IN_SCOPE

    # Retract u_ea1 alone -> u_ea2 still defeats e_a; retract BOTH -> reactivated!
    ev_ret1 = [_ev(e.evidence_id, e.source_id, stance=e.stance, claim_id=e.claim_id, target_ev=e.target_evidence_id, scope=e.scope, intrinsic=IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE if e.evidence_id == "u_ea1" else e.intrinsic_status) for e in ev_base]
    snap_ret1 = _snap(sources=sources, props=[p_a, p_b, p_t], claims=[c_a, c_b, c_t], evidences=ev_ret1, justifications=[j1, j2])
    assert eng.evaluate_query(snapshot=snap_ret1, proposition_key=p_t.proposition_key, query_start_utc=T2, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    ev_ret2 = [_ev(e.evidence_id, e.source_id, stance=e.stance, claim_id=e.claim_id, target_ev=e.target_evidence_id, scope=e.scope, intrinsic=IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE if e.evidence_id in ("u_ea1", "u_ea2") else e.intrinsic_status) for e in ev_base]
    snap_ret2 = _snap(sources=sources, props=[p_a, p_b, p_t], claims=[c_a, c_b, c_t], evidences=ev_ret2, justifications=[j1, j2])
    assert eng.evaluate_query(snapshot=snap_ret2, proposition_key=p_t.proposition_key, query_start_utc=T2, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED


# ---------------------------------------------------------------------------
# EXP-C5 — Conditional Stability Across 50 Orthogonal Propositions
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c5_conditional_stability_fifty_orthogonal_propositions():
    """EXP-C5: 50 orthogonal propositions remain 100% JCS SHA-256 invariant under source invalidation & enum conflict."""
    eng = ThothCognitiveEngine()
    s_orth, s_mut = _src("s_orth"), _src("s_mut")

    orth_props = [_prop(f"Orth-{i:02d}", "alive") for i in range(1, 51)]
    dep_a, dep_b, dep_c = _prop("Dep", "a"), _prop("Dep", "b"), _prop("Dep", "c")
    enum_p = _prop("MutEnum", "mode", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["auto", "manual"]})

    claims: list[ClaimRecord] = []
    evidences: list[EvidenceRecord] = []
    for i, op in enumerate(orth_props, start=1):
        c = _claim(f"co_{i:02d}", op, src_id="s_orth")
        claims.append(c)
        if i <= 35:
            evidences.append(_ev(f"eo_{i:02d}", "s_orth", claim_id=c.claim_id))

    ca, cb, cc = _claim("cda", dep_a, src_id="s_mut"), _claim("cdb", dep_b, src_id="s_mut"), _claim("cdc", dep_c, src_id="s_mut")
    ce1 = _claim("ce1", enum_p, val="auto", src_id="s_orth")
    claims.extend([ca, cb, cc, ce1])
    evidences.extend([_ev("eda", "s_mut", claim_id="cda"), _ev("ee1", "s_orth", claim_id="ce1")])
    justs = [_just("jda_b", cb, [_prem(dep_a.proposition_key)]), _just("jdb_c", cc, [_prem(dep_b.proposition_key)])]

    snap_before = _snap(sources=[s_orth, s_mut], props=[*orth_props, dep_a, dep_b, dep_c, enum_p], claims=claims, evidences=evidences, justifications=justs)
    hashes_before = {
        op.proposition_key: sha256_jcs(eng.evaluate_query(snapshot=snap_before, proposition_key=op.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).model_dump(mode="json"))
        for op in orth_props
    }
    assert eng.evaluate_query(snapshot=snap_before, proposition_key=dep_c.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED

    s_mut_inv = _src("s_mut", status=SourceStatus.REVOKED)
    ce2 = _claim("ce2", enum_p, val="manual", src_id="s_orth")
    snap_after = _snap(sources=[s_orth, s_mut_inv], props=[*orth_props, dep_a, dep_b, dep_c, enum_p], claims=[*claims, ce2], evidences=[*evidences, _ev("ee2", "s_orth", claim_id="ce2")], justifications=justs)

    for op in orth_props:
        h_after = sha256_jcs(eng.evaluate_query(snapshot=snap_after, proposition_key=op.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).model_dump(mode="json"))
        assert h_after == hashes_before[op.proposition_key]

    assert eng.evaluate_query(snapshot=snap_after, proposition_key=dep_c.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    assert eng.evaluate_query(snapshot=snap_after, proposition_key=enum_p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_enum_value("auto")).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT


# ---------------------------------------------------------------------------
# EXP-C6a — 15 Unresolved Conflicts, Sybil 10x1 & Quarantine Non-Hiding
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c6a_fifteen_unresolved_conflicts_sybil_and_quarantine_non_hiding_vs_b1a_b2():
    """EXP-C6a: 15 unresolved conflicts (incl. Sybil 10x1) + quarantine non-hiding control."""
    eng = ThothCognitiveEngine()
    confirmed = 0

    for idx in range(1, 6):
        p = _prop(f"CfBool-{idx}", "p")
        srcs = [_src(f"syb_{k}", ig="ig-sybil-cluster") for k in range(10 if idx == 5 else idx)] + [_src("s_indep", ig="ig-independent")]
        c_pos = _claim("cp", p, pol=ClaimPolarity.AFFIRM, src_id=srcs[0].source_id)
        c_neg = _claim("cn", p, pol=ClaimPolarity.NEGATE, src_id="s_indep")
        evs = [_ev(f"ep_{k}", s.source_id, claim_id="cp") for k, s in enumerate(srcs[:-1])] + [_ev("en", "s_indep", claim_id="cn")]
        snap = _snap(sources=srcs, props=[p], claims=[c_pos, c_neg], evidences=evs)
        qd = eng.evaluate_query(snapshot=snap, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
        assert qd.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT and len(qd.slices[0].open_conflict_ids) >= 1
        confirmed += 1

    for idx in range(6, 9):
        p = _prop(f"CfTxt-{idx}", "statement", ValueDomainType.FREE_TEXT, canonical_text=f"claim {idx}")
        c1, c2 = _claim("c1", p, pol=ClaimPolarity.AFFIRM, val=f"claim {idx}"), _claim("c2", p, pol=ClaimPolarity.NEGATE, val=f"claim {idx}")
        snap = _snap(sources=[_src("s1"), _src("s2")], props=[p], claims=[c1, c2], evidences=[_ev("e1", "s1", claim_id="c1"), _ev("e2", "s2", claim_id="c2")])
        assert eng.evaluate_query(snapshot=snap, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_free_text(f"claim {idx}")).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
        confirmed += 1

    p_e = _prop("CfEnum", "state", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["a", "b"]})
    for cls_list, cids in (
        ([_claim("c1", p_e, val="a"), _claim("c2", p_e, val="b")], ["c1", "c2"]),
        ([_claim("c1", p_e, pol=ClaimPolarity.AFFIRM, val="a"), _claim("c2", p_e, pol=ClaimPolarity.NEGATE, val="a")], ["c1", "c2"]),
        ([_claim("c1", p_e, pol=ClaimPolarity.NEGATE, val="a"), _claim("c2", p_e, pol=ClaimPolarity.NEGATE, val="b")], ["c1", "c2"]),
    ):
        snap = _snap(sources=[_src("s1")], props=[p_e], claims=cls_list, evidences=[_ev(f"e_{cid}", "s1", claim_id=cid) for cid in cids])
        assert eng.evaluate_query(snapshot=snap, proposition_key=p_e.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_enum_value("a")).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
        confirmed += 1

    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "m"}}
    p_n = _prop("CfNum", "dist", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
    iv = lambda lo, hi: {"low_exact": f"{lo}/1", "low_closed": True, "high_exact": f"{hi}/1", "high_closed": True, "unit_si": "m"}
    for cls_list, qk in (
        ([_claim("c1", p_n, val=iv(10, 20)), _claim("c2", p_n, val=iv(30, 40))], iv(10, 20)),
        ([_claim("c1", p_n, val=iv(10, 20)), _claim("c2", p_n, pol=ClaimPolarity.NEGATE, val=iv(0, 50))], iv(10, 20)),
        ([_claim("c1", p_n, pol=ClaimPolarity.NEGATE, val=iv(0, 50)), _claim("c2", p_n, pol=ClaimPolarity.NEGATE, val=iv(50, 100))], iv(10, 20)),
        ([_claim("c1", p_n, val=iv(10, 20)), _claim("c2", p_n, val=iv(30, 40))], iv(60, 70)),
    ):
        snap = _snap(sources=[_src("s1")], props=[p_n], claims=cls_list, evidences=[_ev(f"e_{c.claim_id}", "s1", claim_id=c.claim_id) for c in cls_list])
        assert eng.evaluate_query(snapshot=snap, proposition_key=p_n.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_numeric_interval_wire(qk)).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
        confirmed += 1

    assert confirmed == 15

    # Quarantine non-hiding control
    p_nh = _prop("NonHide", "x")
    snap_nh = _snap(
        sources=[_src("s1"), _src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)], props=[p_nh],
        claims=[_claim("c1", p_nh, pol=ClaimPolarity.AFFIRM), _claim("c2", p_nh, pol=ClaimPolarity.NEGATE), _claim("cq", p_nh, pol=ClaimPolarity.AFFIRM, q_state=QuarantineState.UNVERIFIED_PROPOSAL, src_id="sq")],
        evidences=[_ev("e1", "s1", claim_id="c1"), _ev("e2", "s1", claim_id="c2")],
    )
    assert eng.evaluate_query(snapshot=snap_nh, proposition_key=p_nh.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT


# ---------------------------------------------------------------------------
# EXP-C6b — 10 Insufficient Evidence + 5 Clean Quarantine Controls
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c6b_ten_insufficient_evidence_and_five_clean_quarantine_controls():
    """EXP-C6b: 10 N+NONE -> ABSTAINED_INSUFFICIENT_EVIDENCE and 5 N+UNVERIFIED_PROPOSAL -> QUARANTINED_PROPOSAL."""
    eng = ThothCognitiveEngine()
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}

    n_none_cases: list[tuple[CognitiveGraphSnapshot, str, QueryTargetSpec]] = []
    p1 = _prop("N1", "p"); n_none_cases.append((_snap(sources=[_src("s1")], props=[p1], claims=[], evidences=[]), p1.proposition_key, QueryTargetSpec.for_boolean()))
    p2 = _prop("N2", "p"); n_none_cases.append((_snap(sources=[_src("s1")], props=[p2], claims=[_claim("c", p2)], evidences=[]), p2.proposition_key, QueryTargetSpec.for_boolean()))
    p3 = _prop("N3", "p"); n_none_cases.append((_snap(sources=[_src("s1")], props=[p3], claims=[_claim("c", p3)], evidences=[_ev("e", "s1", claim_id="c", intrinsic=IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE)]), p3.proposition_key, QueryTargetSpec.for_boolean()))
    p4 = _prop("N4", "p"); n_none_cases.append((_snap(sources=[_src("s1", status=SourceStatus.REVOKED)], props=[p4], claims=[_claim("c", p4)], evidences=[_ev("e", "s1", claim_id="c")]), p4.proposition_key, QueryTargetSpec.for_boolean()))
    p5 = _prop("N5", "p"); n_none_cases.append((_snap(sources=[_src("s1"), _src("s2")], props=[p5], claims=[_claim("c", p5)], evidences=[_ev("e", "s1", claim_id="c"), _ev("u", "s2", stance=EvidenceStance.UNDERCUTS, target_ev="e")]), p5.proposition_key, QueryTargetSpec.for_boolean()))
    p6 = _prop("N6", "p"); n_none_cases.append((_snap(sources=[_src("s1")], props=[p6], claims=[_claim("c", p6, scope=_sc(T0, T1))], evidences=[_ev("e", "s1", claim_id="c", scope=_sc(T0, T1))]), p6.proposition_key, QueryTargetSpec.for_boolean()))
    p7a, p7b = _prop("N7", "a"), _prop("N7", "b"); c7b = _claim("c7b", p7b); n_none_cases.append((_snap(sources=[_src("s1")], props=[p7a, p7b], claims=[c7b], evidences=[], justifications=[_just("j7", c7b, [_prem(p7a.proposition_key)])]), p7b.proposition_key, QueryTargetSpec.for_boolean()))
    p8 = _prop("N8", "col", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["r", "g", "b"]}); n_none_cases.append((_snap(sources=[_src("s1")], props=[p8], claims=[_claim("c8", p8, pol=ClaimPolarity.NEGATE, val="g")], evidences=[_ev("e8", "s1", claim_id="c8")]), p8.proposition_key, QueryTargetSpec.for_enum_value("r")))
    p9 = _prop("N9", "temp", ValueDomainType.NUMERIC_INTERVAL, u_cfg); n_none_cases.append((_snap(sources=[_src("s1")], props=[p9], claims=[_claim("c9", p9, val={"low_exact": "10/1", "low_closed": True, "high_exact": "30/1", "high_closed": True, "unit_si": "K"})], evidences=[_ev("e9", "s1", claim_id="c9")]), p9.proposition_key, QueryTargetSpec.for_numeric_interval_wire({"low_exact": "20/1", "low_closed": True, "high_exact": "40/1", "high_closed": True, "unit_si": "K"})))
    p10 = _prop("N10", "txt", ValueDomainType.FREE_TEXT, canonical_text="alpha"); n_none_cases.append((_snap(sources=[_src("s1")], props=[p10], claims=[_claim("c10", p10, val="alpha", life=ClaimLifecycleStatus.SUPERSEDED)], evidences=[_ev("e10", "s1", claim_id="c10")]), p10.proposition_key, QueryTargetSpec.for_free_text("alpha")))

    assert len(n_none_cases) == 10
    for sn, pk, qt in n_none_cases:
        qd = eng.evaluate_query(snapshot=sn, proposition_key=pk, query_start_utc=T2, query_end_utc=T4, query_target=qt)
        assert qd.overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
        assert qd.slices[0].raw_fde_value == FdeValue.N and qd.slices[0].quarantine_state == QuarantineState.NONE

    for idx in range(1, 6):
        pq = _prop(f"Q-{idx}", "prop")
        if idx <= 3:
            sn = _snap(sources=[_src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)], props=[pq], claims=[_claim("cq", pq, q_state=QuarantineState.UNVERIFIED_PROPOSAL, src_id="sq")], evidences=[])
        else:
            sn = _snap(sources=[_src("s1"), _src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)], props=[pq], claims=[_claim("cq", pq)], evidences=[_ev("eq", "sq", claim_id="cq", q_state=QuarantineState.UNVERIFIED_PROPOSAL)])
        qd_q = eng.evaluate_query(snapshot=sn, proposition_key=pq.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
        assert qd_q.overall_decision_status == OverallDecisionStatus.QUARANTINED_PROPOSAL
        assert qd_q.slices[0].raw_fde_value == FdeValue.N and qd_q.slices[0].quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL


# ---------------------------------------------------------------------------
# EXP-C6c — Finite Identifiability (All 3 Models + Schema Validation)
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c6c_finite_identifiability_all_three_models_and_schema_validation():
    """EXP-C6c: Complete check of Model 1 (a/b/c), Model 2 (truncated), Model 3 (unbounded) & max_hypotheses<=0."""
    eng = ThothCognitiveEngine()
    hyps = [{"x": x, "y": y} for x in range(1, 10) for y in range(1, 10)]
    m_x = FiniteObservationModel("sum-grid-v1", "1.0.0", "grid_1_9", "lexicographic_tuple_asc", "x", hyps, lambda h: {"sum": h["x"] + h["y"]}, lambda h: h["x"])
    m_2s = FiniteObservationModel("sum-grid-v1", "1.0.0", "grid_1_9", "lexicographic_tuple_asc", "2*(x+y)", hyps, lambda h: {"sum": h["x"] + h["y"]}, lambda h: 2 * (h["x"] + h["y"]))
    m_inf = FiniteObservationModel("inf-v1", "1.0.0", "reals", "none", "x", None, lambda h: h, lambda h: h, is_bounded=False)

    d1a = eng.evaluate_identifiability(model=m_x, observed_output={"sum": 10}, max_hypotheses=100, validate_json_schema=True)
    assert d1a.decision_status == DecisionStatus.ABSTAINED_UNIDENTIFIABLE and d1a.observation_model_ref.evaluated_hypothesis_count == 17 and d1a.observation_model_ref.total_consistent_hypothesis_count is None

    d1b = eng.evaluate_identifiability(model=m_2s, observed_output={"sum": 10}, max_hypotheses=100, validate_json_schema=True)
    assert d1b.decision_status == DecisionStatus.SUSTAINED and d1b.observation_model_ref.total_consistent_hypothesis_count == 9 and d1b.observation_model_ref.total_distinct_query_answer_count == 1

    d1c = eng.evaluate_identifiability(model=m_x, observed_output={"sum": 25}, max_hypotheses=100, validate_json_schema=True)
    assert d1c.decision_status == DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT and d1c.observation_model_ref.total_consistent_hypothesis_count == 0

    d2 = eng.evaluate_identifiability(model=m_x, observed_output={"sum": 10}, max_hypotheses=10, validate_json_schema=True)
    assert d2.decision_status == DecisionStatus.ABSTAINED_IDENTIFIABILITY_UNPROVEN and d2.observation_model_ref.total_consistent_hypothesis_count is None

    with pytest.raises(ThothError) as e_inf:
        eng.evaluate_identifiability(model=m_inf, observed_output={"sum": 10}, max_hypotheses=10)
    assert e_inf.value.reason == "UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01"

    with pytest.raises(ThothError) as e_zero:
        eng.evaluate_identifiability(model=m_x, observed_output={"sum": 10}, max_hypotheses=0)
    assert e_zero.value.code == ThothErrorCode.SCHEMA_400


# ---------------------------------------------------------------------------
# EXP-C7 — Cycle Classes C7a, C7b Base Revocation & C7c Deferred (D-015)
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c7_cycles_c7a_c7b_base_revocation_and_c7c_deferred():
    """EXP-C7: C7a blocked 422 BLOCKED_CYCLE; C7b leaf revocation collapses chain to N; C7c deferred (D-015)."""
    eng = ThothCognitiveEngine()
    pa, pb, pc = _prop("C7", "a"), _prop("C7", "b"), _prop("C7", "c")
    ca, cb, cc = _claim("ca", pa), _claim("cb", pb), _claim("cc", pc)

    snap_cyc = _snap(
        sources=[_src("s1")], props=[pa, pb], claims=[ca, cb], evidences=[],
        justifications=[_just("jab", cb, [_prem(pa.proposition_key)]), _just("jba", ca, [_prem(pb.proposition_key)])],
    )
    with pytest.raises(ThothError) as e_c7a:
        eng.evaluate_query(snapshot=snap_cyc, proposition_key=pb.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
    assert e_c7a.value.code == ThothErrorCode.CYCLE_422 and e_c7a.value.reason == "BLOCKED_CYCLE"

    justs = [_just("jab", cb, [_prem(pa.proposition_key)]), _just("jbc", cc, [_prem(pb.proposition_key)])]
    snap_ok = _snap(sources=[_src("s1")], props=[pa, pb, pc], claims=[ca, cb, cc], evidences=[_ev("ea", "s1", claim_id="ca")], justifications=justs)
    assert eng.evaluate_query(snapshot=snap_ok, proposition_key=pc.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED

    snap_rev = _snap(sources=[_src("s1")], props=[pa, pb, pc], claims=[ca, cb, cc], evidences=[_ev("ea", "s1", claim_id="ca", intrinsic=IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE)], justifications=justs)
    for pr in (pa, pb, pc):
        assert eng.evaluate_query(snapshot=snap_rev, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE


# ---------------------------------------------------------------------------
# EXP-C8a & EXP-C8b — TX Snapshot Under Concurrency, Rollback & WAL Backup
# ---------------------------------------------------------------------------


@pytest.mark.m2b_b5
def test_exp_c8a_and_c8b_tx_snapshot_concurrency_rollback_and_wal_backup(tmp_path: Path):
    """EXP-C8a & EXP-C8b: Concurrent WAL writer isolation, RO DML block, rollback sync, WAL backup JCS parity."""
    db_path, mem, hmac_key, owner_priv = _make_memory_engine(tmp_path)
    cog = ThothCognitiveEngine()

    _seed_write(mem, hmac_key, req_id="c8-1", idem="i-c8-1", nonce="n-c8-0001", op="REGISTER_SOURCE", payload={"source_id": "s1", "source_type": "primary", "name": "Primary", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
    pk = make_propkey_v1(domain_type="BOOLEAN", subject_id="WAL-1", predicate_id="synced", domain="ops", qualifiers={})
    _seed_write(mem, hmac_key, req_id="c8-2", idem="i-c8-2", nonce="n-c8-0002", op="APPEND_CLAIM", payload={"claim_id": "c1", "proposition_key": pk, "subject_id": "WAL-1", "predicate_id": "synced", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T4}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _seed_write(mem, hmac_key, req_id="c8-3", idem="i-c8-3", nonce="n-c8-0003", op="APPEND_EVIDENCE", payload={"evidence_id": "e1", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c1", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T4}, "method": "direct", "excerpt_or_payload_hash": "b" * 64, "rationale": "ok", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})

    ro = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True, isolation_level=None)
    try:
        ro.execute("PRAGMA query_only = ON;")
        ro.execute("BEGIN DEFERRED;")
        assert ro.execute("SELECT head_event_seq FROM head_pointer WHERE id = 1").fetchone()[0] == 3
        _seed_write(mem, hmac_key, req_id="c8-4", idem="i-c8-4", nonce="n-c8-0004", op="APPEND_UNDERCUT", payload={"evidence_id": "u1", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": None, "target_evidence_id": "e1", "target_justification_id": None, "evidence_kind": "audit", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T4}, "method": "check", "excerpt_or_payload_hash": "c" * 64, "rationale": "defeat", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})
        snap_iso = load_snapshot_from_readonly_connection(ro, start_transaction=False)
        ro.execute("COMMIT;")
        assert snap_iso.head.head_event_seq == 3 and "u1" not in snap_iso.evidences
        with pytest.raises(sqlite3.OperationalError):
            ro.execute("DELETE FROM claims")
    finally:
        ro.close()

    snap_4 = cog.load_snapshot(db_path)
    qd_4 = cog.evaluate_query(snapshot=snap_4, proposition_key=pk, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
    assert qd_4.overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    backup_db = tmp_path / "wal_restored_b5.sqlite"
    src_c, dst_c = sqlite3.connect(db_path), sqlite3.connect(backup_db)
    try:
        src_c.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        src_c.backup(dst_c)
    finally:
        dst_c.close(); src_c.close()
    verify_c = sqlite3.connect(backup_db)
    try:
        assert verify_c.execute("PRAGMA integrity_check;").fetchone()[0] == "ok"
    finally:
        verify_c.close()
    qd_bak = cog.evaluate_query(snapshot=cog.load_snapshot(backup_db), proposition_key=pk, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
    assert sha256_jcs(qd_bak.model_dump(mode="json")) == sha256_jcs(qd_4.model_dump(mode="json"))

    head_4 = mem.get_head()
    rb_auth = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-b5", target_event_seq=3,
        allow_cross_branch_restore=False, observed_head_event_seq=head_4["head_event_seq"],
        observed_head_event_sha256=head_4["head_event_sha256"], nonce="rb-b5-001",
        reason="Revert undercut", issued_at_utc=NOW, ttl_seconds=120,
    )
    rb = mem.execute_owner_rollback(
        rollback_request={
            "envelope": {"contract_version": "0.7.0-draft", "request_id": "rb-b5", "idempotency_key": "rb-b5-idem", "source_component": "thoth.owner", "target_component": "thoth.memory.write_policy", "timestamp_utc": "2026-06-01T12:00:00.000Z", "timeout_ms": 5000},
            "operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 3, "allow_cross_branch_restore": False,
            "owner_rollback_authorization": rb_auth, "extensions": {},
        },
        now_utc=NOW,
    )
    assert rb["status"] == "OK"
    assert cog.evaluate_query(snapshot=cog.load_snapshot(db_path), proposition_key=pk, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED
