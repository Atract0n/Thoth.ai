"""Phase B2 Tests: FDE, 4 Domains (4/4/5/6, union 9), Conflicts, 144-Class §4.4 Table & Structural Validator."""

from __future__ import annotations

import itertools
import pytest

from thoth_cognitive.decision_status_table import (
    ALLOWED_SLOT_STATES_BY_DOMAIN,
    CONFLICTING_SLOT_STATES,
    compute_decision_status,
    validate_slice_structural_invariants,
)
from thoth_cognitive.domain_fde_bridge import (
    EffectiveAssertion,
    evaluate_domain_slot,
    resolve_effective_polarity,
)
from thoth_cognitive.entities import PropositionRecord, QueryTargetSpec
from thoth_cognitive.material_aggregation import build_aggregated_slice
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.scope import QueryIntervalRecord
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimPolarity,
    ConflictType,
    DecisionStatus,
    EvidenceStance,
    FdeValue,
    QuarantineState,
    SlotConsistencyStatus,
    ValueDomainType,
)
from thoth_runtime.schema_registry import ThothSchemaRegistry


SLICE_STD = QueryIntervalRecord.from_utc("2026-01-01T18:00:00Z", "2026-01-01T19:00:00Z")


@pytest.mark.m2b_b2
def test_b2_exact_4_4_5_6_domain_partition_and_union_9():
    """M2B-B02: BOOLEAN=4, FREE_TEXT=4, EXCLUSIVE_ENUM=5, NUMERIC_INTERVAL=6, global union=9."""
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.BOOLEAN]) == 4
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.FREE_TEXT]) == 4
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.EXCLUSIVE_ENUM]) == 5
    assert len(ALLOWED_SLOT_STATES_BY_DOMAIN[ValueDomainType.NUMERIC_INTERVAL]) == 6
    global_union = set().union(*ALLOWED_SLOT_STATES_BY_DOMAIN.values())
    assert global_union == set(SlotConsistencyStatus)
    assert len(global_union) == 9


@pytest.mark.m2b_b2
def test_b2_all_144_normative_classes_of_decision_table_44_and_multiplicity():
    """M2B-B03: Exhaustive 4 (FDE) x 2 (quarantine) x 2 (open_conflict_ids) x 9 (slot_state) = 144 classes + multiplicity."""
    checked = 0
    for fde, q_state, conflict_case, slot_state in itertools.product(
        list(FdeValue),
        list(QuarantineState),
        [[], ["cf1:" + "a" * 64], ["cf1:" + "a" * 64, "cf1:" + "b" * 64]],
        list(SlotConsistencyStatus),
    ):
        result = compute_decision_status(
            raw_fde_value=fde,
            quarantine_state=q_state,
            open_conflict_ids=conflict_case,
            slot_consistency_status=slot_state,
        )
        has_conflict = (
            fde == FdeValue.B or len(conflict_case) > 0 or slot_state in CONFLICTING_SLOT_STATES
        )
        if has_conflict:
            # Precedence 1: Conflict ALWAYS wins even when quarantine_state == UNVERIFIED_PROPOSAL!
            assert result == DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
        elif fde == FdeValue.T:
            assert result == DecisionStatus.SUSTAINED
        elif fde == FdeValue.F:
            assert result == DecisionStatus.CONTESTED
        elif q_state == QuarantineState.UNVERIFIED_PROPOSAL:
            assert result == DecisionStatus.QUARANTINED_PROPOSAL
        else:
            assert result == DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
        if len(conflict_case) <= 1:
            checked += 1

    assert checked == 144


@pytest.mark.m2b_b2
def test_b2_separate_structural_validator_rejects_impossible_states():
    """M2B-B03: Structural validator is strictly separate and raises THOTH-ERR-INTEGRITY-500."""
    # Forbidden state per domain: CONSISTENT_UNIQUE in NUMERIC_INTERVAL
    with pytest.raises(ThothError) as e1:
        validate_slice_structural_invariants(
            value_domain_type=ValueDomainType.NUMERIC_INTERVAL,
            raw_fde_value=FdeValue.T,
            quarantine_state=QuarantineState.NONE,
            open_conflict_ids=[],
            slot_consistency_status=SlotConsistencyStatus.CONSISTENT_UNIQUE,
            feasible_region_exact=[],
        )
    assert e1.value.code == ThothErrorCode.INTEGRITY_500
    assert e1.value.reason == "INCONSISTENT_SLICE_STATE"

    # Forbidden NEGATIONS_ONLY in EXCLUSIVE_ENUM
    with pytest.raises(ThothError) as e2:
        validate_slice_structural_invariants(
            value_domain_type=ValueDomainType.EXCLUSIVE_ENUM,
            raw_fde_value=FdeValue.F,
            quarantine_state=QuarantineState.NONE,
            open_conflict_ids=[],
            slot_consistency_status=SlotConsistencyStatus.NEGATIONS_ONLY,
            feasible_region_exact=None,
        )
    assert e2.value.code == ThothErrorCode.INTEGRITY_500

    # Forbidden T with UNASSIGNED
    with pytest.raises(ThothError) as e3:
        validate_slice_structural_invariants(
            value_domain_type=ValueDomainType.BOOLEAN,
            raw_fde_value=FdeValue.T,
            quarantine_state=QuarantineState.NONE,
            open_conflict_ids=[],
            slot_consistency_status=SlotConsistencyStatus.UNASSIGNED,
            feasible_region_exact=None,
        )
    assert e3.value.code == ThothErrorCode.INTEGRITY_500

    # Forbidden conflicting slot without open_conflict_ids
    with pytest.raises(ThothError) as e4:
        validate_slice_structural_invariants(
            value_domain_type=ValueDomainType.BOOLEAN,
            raw_fde_value=FdeValue.B,
            quarantine_state=QuarantineState.NONE,
            open_conflict_ids=[],
            slot_consistency_status=SlotConsistencyStatus.CONFLICTING_VALUES,
            feasible_region_exact=None,
        )
    assert e4.value.code == ThothErrorCode.INTEGRITY_500


@pytest.mark.m2b_b2
def test_b2_stance_x_polarity_all_cells():
    """REV7.1 §4.1: All 16 cells of stance x polarity across domains + UNDERCUTS guard."""
    for dt in ValueDomainType:
        assert resolve_effective_polarity(domain_type=dt, stance=EvidenceStance.SUPPORTS, claim_polarity=ClaimPolarity.AFFIRM) == ClaimPolarity.AFFIRM
        assert resolve_effective_polarity(domain_type=dt, stance=EvidenceStance.SUPPORTS, claim_polarity=ClaimPolarity.NEGATE) == ClaimPolarity.NEGATE
        assert resolve_effective_polarity(domain_type=dt, stance=EvidenceStance.CONTESTS, claim_polarity=ClaimPolarity.AFFIRM) == ClaimPolarity.NEGATE

    for dt in (ValueDomainType.BOOLEAN, ValueDomainType.FREE_TEXT):
        assert resolve_effective_polarity(domain_type=dt, stance=EvidenceStance.CONTESTS, claim_polarity=ClaimPolarity.NEGATE) == ClaimPolarity.AFFIRM

    for dt in (ValueDomainType.EXCLUSIVE_ENUM, ValueDomainType.NUMERIC_INTERVAL):
        with pytest.raises(ThothError) as exc:
            resolve_effective_polarity(domain_type=dt, stance=EvidenceStance.CONTESTS, claim_polarity=ClaimPolarity.NEGATE)
        assert exc.value.code == ThothErrorCode.SCHEMA_400

    with pytest.raises(ThothError) as exc_u:
        resolve_effective_polarity(domain_type=ValueDomainType.BOOLEAN, stance=EvidenceStance.UNDERCUTS, claim_polarity=ClaimPolarity.AFFIRM)
    assert exc_u.value.code == ThothErrorCode.INTEGRITY_500


@pytest.mark.m2b_b2
def test_b2_all_four_domains_end_to_end_and_schema_validation():
    """M2B-B02: Tests every state of BOOLEAN (4), FREE_TEXT (4), EXCLUSIVE_ENUM (5), NUMERIC_INTERVAL (6) against Draft 2020-12 schema."""
    reg = ThothSchemaRegistry()

    # 1. BOOLEAN (4 states + reject object_value == False)
    pk_b = make_propkey_v1(domain_type="BOOLEAN", subject_id="Earth", predicate_id="is_round", domain="geo", qualifiers={})
    prop_b = PropositionRecord(pk_b, "Earth", "is_round", ValueDomainType.BOOLEAN, "geo", (), {})
    for assertions, exp_fde, exp_slot, exp_dec in [
        ([], FdeValue.N, SlotConsistencyStatus.UNASSIGNED, DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE),
        ([EffectiveAssertion("c1", ClaimPolarity.AFFIRM, True)], FdeValue.T, SlotConsistencyStatus.CONSISTENT_UNIQUE, DecisionStatus.SUSTAINED),
        ([EffectiveAssertion("c1", ClaimPolarity.NEGATE, True)], FdeValue.F, SlotConsistencyStatus.REFUTED_ONLY, DecisionStatus.CONTESTED),
        ([EffectiveAssertion("c1", ClaimPolarity.AFFIRM, True), EffectiveAssertion("c2", ClaimPolarity.NEGATE, True)], FdeValue.B, SlotConsistencyStatus.CONFLICTING_VALUES, DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT),
    ]:
        ev = evaluate_domain_slot(proposition=prop_b, assertions=assertions, query_target=QueryTargetSpec.for_boolean(), slice_interval=SLICE_STD)
        assert (ev.raw_fde_value, ev.slot_consistency_status) == (exp_fde, exp_slot)
        sl = build_aggregated_slice(
            value_domain_type=ValueDomainType.BOOLEAN,
            slice_interval=SLICE_STD,
            domain_eval=ev,
            quarantine_state=QuarantineState.NONE,
            active_claim_ids=[a.claim_id for a in assertions],
            active_evidence_ids=[],
            active_justification_ids=[],
            active_source_ids=[],
            evidence_state={},
            active_undercutter_ids=[],
            undercutter_records=[],
        )
        assert sl.decision_status == exp_dec
        reg.validate("query_decision.schema.json", sl.model.model_dump(mode="json"), "PropositionSlice")

    with pytest.raises(ThothError) as exc_false:
        evaluate_domain_slot(
            proposition=prop_b,
            assertions=[EffectiveAssertion("c-bad", ClaimPolarity.NEGATE, False)],
            query_target=QueryTargetSpec.for_boolean(),
            slice_interval=SLICE_STD,
        )
    assert exc_false.value.code == ThothErrorCode.SCHEMA_400

    # 2. FREE_TEXT (4 states)
    pk_ft = make_propkey_v1(domain_type="FREE_TEXT", subject_id="Doc1", predicate_id="note", domain="sci", qualifiers={}, canonical_text="water boils at 100c")
    prop_ft = PropositionRecord(pk_ft, "Doc1", "note", ValueDomainType.FREE_TEXT, "sci", (), {})
    qt_ft = QueryTargetSpec.for_free_text("Water  Boils At 100C")
    for assertions, exp_fde, exp_slot in [
        ([], FdeValue.N, SlotConsistencyStatus.UNASSIGNED),
        ([EffectiveAssertion("c1", ClaimPolarity.AFFIRM, "water boils at 100c")], FdeValue.T, SlotConsistencyStatus.CONSISTENT_UNIQUE),
        ([EffectiveAssertion("c1", ClaimPolarity.NEGATE, "water boils at 100c")], FdeValue.F, SlotConsistencyStatus.REFUTED_ONLY),
        ([EffectiveAssertion("c1", ClaimPolarity.AFFIRM, "water boils at 100c"), EffectiveAssertion("c2", ClaimPolarity.NEGATE, "WATER  BOILS AT 100C")], FdeValue.B, SlotConsistencyStatus.CONFLICTING_VALUES),
    ]:
        ev = evaluate_domain_slot(proposition=prop_ft, assertions=assertions, query_target=qt_ft, slice_interval=SLICE_STD)
        assert (ev.raw_fde_value, ev.slot_consistency_status) == (exp_fde, exp_slot)

    # 3. EXCLUSIVE_ENUM (exact 5 states: UNASSIGNED, REFUTED_ONLY, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONSISTENT_UNIQUE, CONFLICTING_VALUES)
    pk_en = make_propkey_v1(domain_type="EXCLUSIVE_ENUM", subject_id="Obj1", predicate_id="color", domain="vis", qualifiers={})
    prop_en = PropositionRecord(pk_en, "Obj1", "color", ValueDomainType.EXCLUSIVE_ENUM, "vis", (), {"allowed_values": ["azul", "verde", "vermelho"]})
    qt_red = QueryTargetSpec.for_enum_value("vermelho")

    ev_en_un = evaluate_domain_slot(proposition=prop_en, assertions=[], query_target=qt_red, slice_interval=SLICE_STD)
    assert ev_en_un.slot_consistency_status == SlotConsistencyStatus.UNASSIGNED

    # Partial negation preserves REFUTED_ONLY (M2B-B02)
    ev_en_ref = evaluate_domain_slot(
        proposition=prop_en,
        assertions=[EffectiveAssertion("c1", ClaimPolarity.NEGATE, "vermelho")],
        query_target=qt_red,
        slice_interval=SLICE_STD,
    )
    assert ev_en_ref.slot_consistency_status == SlotConsistencyStatus.REFUTED_ONLY
    assert ev_en_ref.raw_fde_value == FdeValue.F

    # Full domain exhaustion -> DOMAIN_EXHAUSTED_BY_NEGATIONS + EXCLUSIVE_DOMAIN_EXHAUSTED
    ev_en_exh = evaluate_domain_slot(
        proposition=prop_en,
        assertions=[
            EffectiveAssertion("c1", ClaimPolarity.NEGATE, "azul"),
            EffectiveAssertion("c2", ClaimPolarity.NEGATE, "verde"),
            EffectiveAssertion("c3", ClaimPolarity.NEGATE, "vermelho"),
        ],
        query_target=qt_red,
        slice_interval=SLICE_STD,
    )
    assert ev_en_exh.slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert ev_en_exh.conflicts[0].conflict_type == ConflictType.EXCLUSIVE_DOMAIN_EXHAUSTED

    # Unique
    ev_en_u = evaluate_domain_slot(
        proposition=prop_en,
        assertions=[EffectiveAssertion("c1", ClaimPolarity.AFFIRM, "vermelho")],
        query_target=qt_red,
        slice_interval=SLICE_STD,
    )
    assert ev_en_u.slot_consistency_status == SlotConsistencyStatus.CONSISTENT_UNIQUE
    assert ev_en_u.raw_fde_value == FdeValue.T

    # Conflicting values (mismatch)
    ev_en_cf = evaluate_domain_slot(
        proposition=prop_en,
        assertions=[
            EffectiveAssertion("c1", ClaimPolarity.AFFIRM, "vermelho"),
            EffectiveAssertion("c2", ClaimPolarity.AFFIRM, "azul"),
        ],
        query_target=qt_red,
        slice_interval=SLICE_STD,
    )
    assert ev_en_cf.slot_consistency_status == SlotConsistencyStatus.CONFLICTING_VALUES
    assert ev_en_cf.raw_fde_value == FdeValue.B
    assert ev_en_cf.conflicts[0].conflict_type == ConflictType.EXCLUSIVE_VALUE_MISMATCH

    # 4. NUMERIC_INTERVAL (exact 6 states including point [15,15] -> CONSISTENT_FEASIBLE_REGION & exhaustion -> INTERVAL_NEGATION_CONTRADICTION)
    pk_num = make_propkey_v1(domain_type="NUMERIC_INTERVAL", subject_id="Sensor1", predicate_id="temp", domain="phy", qualifiers={})
    u_pred_wire = {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}
    prop_num = PropositionRecord(pk_num, "Sensor1", "temp", ValueDomainType.NUMERIC_INTERVAL, "phy", (), {"u_pred": u_pred_wire})
    qt_num = QueryTargetSpec.for_numeric_interval_wire({"low_exact": "15/1", "low_closed": True, "high_exact": "15/1", "high_closed": True, "unit_si": "K"})

    def ivw(a, ac, b, bc):
        return {"low_exact": f"{a}/1", "low_closed": ac, "high_exact": f"{b}/1", "high_closed": bc, "unit_si": "K"}

    # (1) UNASSIGNED
    assert evaluate_domain_slot(proposition=prop_num, assertions=[], query_target=qt_num, slice_interval=SLICE_STD).slot_consistency_status == SlotConsistencyStatus.UNASSIGNED
    # (2) NEGATIONS_ONLY
    assert evaluate_domain_slot(proposition=prop_num, assertions=[EffectiveAssertion("n1", ClaimPolarity.NEGATE, ivw(0, True, 50, True))], query_target=qt_num, slice_interval=SLICE_STD).slot_consistency_status == SlotConsistencyStatus.NEGATIONS_ONLY
    # (3) DOMAIN_EXHAUSTED_BY_NEGATIONS -> INTERVAL_NEGATION_CONTRADICTION
    ev_num_exh = evaluate_domain_slot(proposition=prop_num, assertions=[EffectiveAssertion("n1", ClaimPolarity.NEGATE, ivw(0, True, 100, True))], query_target=qt_num, slice_interval=SLICE_STD)
    assert ev_num_exh.slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert ev_num_exh.conflicts[0].conflict_type == ConflictType.INTERVAL_NEGATION_CONTRADICTION
    # (4) CONFLICTING_AFFIRM_INTERVALS -> DISJOINT_NUMERIC_INTERVAL
    ev_num_disj = evaluate_domain_slot(proposition=prop_num, assertions=[EffectiveAssertion("a1", ClaimPolarity.AFFIRM, ivw(10, True, 20, True)), EffectiveAssertion("a2", ClaimPolarity.AFFIRM, ivw(30, True, 40, True))], query_target=qt_num, slice_interval=SLICE_STD)
    assert ev_num_disj.slot_consistency_status == SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS
    assert ev_num_disj.conflicts[0].conflict_type == ConflictType.DISJOINT_NUMERIC_INTERVAL
    # (5) CONFLICTING_INTERVAL_NEGATION -> INTERVAL_NEGATION_CONTRADICTION
    ev_num_in = evaluate_domain_slot(proposition=prop_num, assertions=[EffectiveAssertion("a1", ClaimPolarity.AFFIRM, ivw(10, True, 20, True)), EffectiveAssertion("n1", ClaimPolarity.NEGATE, ivw(10, True, 20, True))], query_target=qt_num, slice_interval=SLICE_STD)
    assert ev_num_in.slot_consistency_status == SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION
    assert ev_num_in.conflicts[0].conflict_type == ConflictType.INTERVAL_NEGATION_CONTRADICTION
    # (6) CONSISTENT_FEASIBLE_REGION (even when degenerate point [15, 15]!)
    ev_num_pt = evaluate_domain_slot(proposition=prop_num, assertions=[EffectiveAssertion("a1", ClaimPolarity.AFFIRM, ivw(10, True, 15, True)), EffectiveAssertion("a2", ClaimPolarity.AFFIRM, ivw(15, True, 20, True))], query_target=qt_num, slice_interval=SLICE_STD)
    assert ev_num_pt.slot_consistency_status == SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION
    assert ev_num_pt.raw_fde_value == FdeValue.T
    sl_pt = build_aggregated_slice(
        value_domain_type=ValueDomainType.NUMERIC_INTERVAL,
        slice_interval=SLICE_STD,
        domain_eval=ev_num_pt,
        quarantine_state=QuarantineState.NONE,
        active_claim_ids=["a1", "a2"],
        active_evidence_ids=[],
        active_justification_ids=[],
        active_source_ids=[],
        evidence_state={},
        active_undercutter_ids=[],
        undercutter_records=[],
    )
    reg.validate("query_decision.schema.json", sl_pt.model.model_dump(mode="json"), "PropositionSlice")
