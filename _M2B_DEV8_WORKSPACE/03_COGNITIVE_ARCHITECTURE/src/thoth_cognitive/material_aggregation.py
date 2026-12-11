"""Orthogonal DecisionMaterialTuple & ProvenanceTuple Aggregation (M2-B Phase B2).

Private & Proprietary (D-019).
Builds canonical, permutation-invariant `PropositionSlice` payloads validated against M1.2
`0.7.0-draft` Pydantic contracts and JSON Schemas (`query_decision.schema.json`), enforcing:
  - Strict separation of DecisionMaterialTuple vs. ProvenanceTuple (REV7.1 §4.3).
  - Strict segregation of UNDERCUTS (`active_undercutter_ids[]`, `undercutter_records[]`) from
    direct evidence (`active_evidence_ids[]`, `evidence_state`) (`REV7.1-N2`).
  - Separation of structural slice validation (`validate_slice_structural_invariants`) from
    normative decision computation (`compute_decision_status`) (`M2B-B03`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from thoth_memory.rfc8785_jcs import canonicalize_jcs
from thoth_runtime.models_pydantic import (
    DecisionStatus,
    EffectiveEvidenceStatus,
    FdeValue,
    FdeWitnessesModel,
    PropositionSliceModel,
    ProvenanceTupleModel,
    QuarantineState,
    RationalIntervalModel,
    SlotConsistencyStatus,
    UndercutterRecordModel,
    ValueDomainType,
)

from thoth_cognitive.decision_status_table import (
    compute_decision_status,
    validate_slice_structural_invariants,
)
from thoth_cognitive.domain_fde_bridge import DetectedSliceConflict, DomainSlotEvaluation
from thoth_cognitive.scope import QueryIntervalRecord


@dataclass(frozen=True, slots=True)
class AggregatedSlice:
    """Canonical slice holding Pydantic model + precomputed orthogonal comparison keys.

    `detected_conflicts` is strictly internal engine metadata used for fail-closed APPEND_CONFLICT
    authorization binding (DEV7-B01); it is NEVER serialized into `0.7.0-draft` contract payloads.
    """

    model: PropositionSliceModel
    decision_material_key: bytes
    provenance_key: bytes
    detected_conflicts: tuple[DetectedSliceConflict, ...] = ()

    @property
    def decision_status(self) -> DecisionStatus:
        return self.model.decision_status

    @property
    def raw_fde_value(self) -> FdeValue:
        return self.model.raw_fde_value

    @property
    def quarantine_state(self) -> QuarantineState:
        return self.model.quarantine_state

    @property
    def slot_consistency_status(self) -> SlotConsistencyStatus:
        return self.model.slot_consistency_status

    @property
    def open_conflict_ids(self) -> list[str]:
        return self.model.open_conflict_ids


def build_aggregated_slice(
    *,
    value_domain_type: ValueDomainType,
    slice_interval: QueryIntervalRecord,
    domain_eval: DomainSlotEvaluation,
    quarantine_state: QuarantineState,
    active_claim_ids: Sequence[str],
    active_evidence_ids: Sequence[str],
    active_justification_ids: Sequence[str],
    active_source_ids: Sequence[str],
    evidence_state: Mapping[str, EffectiveEvidenceStatus],
    active_undercutter_ids: Sequence[str],
    undercutter_records: Sequence[UndercutterRecordModel],
) -> AggregatedSlice:
    """Validate structural coherence, compute §4.4 decision_status, and assemble orthogonal tuples."""
    sorted_conflicts = sorted(set(domain_eval.open_conflict_ids))
    feasible_wire: list[dict[str, Any]] | None = None
    feasible_models: list[RationalIntervalModel] | None = None
    if domain_eval.feasible_region_exact is not None:
        feasible_wire = [iv.to_wire() for iv in domain_eval.feasible_region_exact]
        feasible_models = [RationalIntervalModel.model_validate(w) for w in feasible_wire]

    # 1. Separate structural invariant validation (M2B-B03 -> THOTH-ERR-INTEGRITY-500 on corruption)
    validate_slice_structural_invariants(
        value_domain_type=value_domain_type,
        raw_fde_value=domain_eval.raw_fde_value,
        quarantine_state=quarantine_state,
        open_conflict_ids=sorted_conflicts,
        slot_consistency_status=domain_eval.slot_consistency_status,
        feasible_region_exact=feasible_wire,
    )

    # 2. Pure total §4.4 decision table (M2B-B03)
    decision_status = compute_decision_status(
        raw_fde_value=domain_eval.raw_fde_value,
        quarantine_state=quarantine_state,
        open_conflict_ids=sorted_conflicts,
        slot_consistency_status=domain_eval.slot_consistency_status,
    )

    # 3. Canonical ordering of ProvenanceTuple (permutation-invariant)
    sorted_claims = sorted(set(active_claim_ids))
    sorted_ev = sorted(set(active_evidence_ids))
    sorted_just = sorted(set(active_justification_ids))
    sorted_src = sorted(set(active_source_ids))
    sorted_ev_state = {k: evidence_state[k] for k in sorted(evidence_state.keys())}
    sorted_uc_ids = sorted(set(active_undercutter_ids))
    sorted_uc_recs = sorted(undercutter_records, key=lambda r: r.undercutter_id)
    witnesses = FdeWitnessesModel(
        positive_witness_claim_ids=sorted(set(domain_eval.positive_witness_claim_ids)),
        negative_witness_claim_ids=sorted(set(domain_eval.negative_witness_claim_ids)),
    )

    prov_model = ProvenanceTupleModel(
        active_claim_ids=sorted_claims,
        active_evidence_ids=sorted_ev,
        active_justification_ids=sorted_just,
        active_source_ids=sorted_src,
        evidence_state=sorted_ev_state,
        active_undercutter_ids=sorted_uc_ids,
        undercutter_records=sorted_uc_recs,
        fde_witnesses=witnesses,
    )

    slice_model = PropositionSliceModel(
        segment_start_utc=slice_interval.start_utc,
        segment_end_utc=slice_interval.end_utc,
        raw_fde_value=domain_eval.raw_fde_value,
        quarantine_state=quarantine_state,
        slot_consistency_status=domain_eval.slot_consistency_status,
        feasible_region_exact=feasible_models,
        decision_status=decision_status,
        open_conflict_ids=sorted_conflicts,
        provenance_tuple=prov_model,
        preferred_hypothesis=None,
    )

    # 4. Canonical RFC 8785 JCS keys for orthogonal coalescing (REV7.1 §4.3)
    decision_material_obj = {
        "raw_fde_value": slice_model.raw_fde_value.value,
        "decision_status": slice_model.decision_status.value,
        "quarantine_state": slice_model.quarantine_state.value,
        "slot_consistency_status": slice_model.slot_consistency_status.value,
        "open_conflict_ids": slice_model.open_conflict_ids,
        "feasible_region_exact": feasible_wire,
    }
    provenance_obj = prov_model.model_dump(mode="json")

    return AggregatedSlice(
        model=slice_model,
        decision_material_key=canonicalize_jcs(decision_material_obj),
        provenance_key=canonicalize_jcs(provenance_obj),
        detected_conflicts=domain_eval.conflicts,
    )
