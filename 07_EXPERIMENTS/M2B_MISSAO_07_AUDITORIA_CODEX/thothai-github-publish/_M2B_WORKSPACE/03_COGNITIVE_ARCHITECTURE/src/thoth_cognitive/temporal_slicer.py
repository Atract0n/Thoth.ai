"""Temporal Partitioning with Ancestor Boundary Propagation & Orthogonal Coalescing (M2-B Phase B3).

Private & Proprietary (D-019).
Delegates ancestor temporal boundary collection directly to immutable M1.2
`thoth_memory.slot_dependency_validator.collect_ancestor_temporal_boundaries` (ATA_M0 §5)
and implements REV7.1 §4.3 orthogonal coalescing (`DecisionMaterialTuple` AND `ProvenanceTuple`).
"""

from __future__ import annotations

from collections import defaultdict

from thoth_memory.slot_dependency_validator import collect_ancestor_temporal_boundaries
from thoth_runtime.models_pydantic import (
    OverallDecisionStatus,
    OverallProvenanceStatus,
    PropositionSliceModel,
    QueryDecisionModel,
    QueryIntervalModel,
)

from thoth_cognitive.entities import (
    CognitiveGraphSnapshot,
    OperationTelemetry,
    QueryTargetSpec,
)
from thoth_cognitive.material_aggregation import AggregatedSlice
from thoth_cognitive.positive_graph import (
    collect_structural_ancestor_subgraph,
    evaluate_slice_on_dag,
)
from thoth_cognitive.scope import QueryIntervalRecord


def _collect_scopes_by_slot(
    snapshot: CognitiveGraphSnapshot,
    relevant_slots: frozenset[str],
) -> dict[str, list[tuple[str, str | None]]]:
    """Gather temporal bounds of ALL claims, direct evidences, undercutters & justifications per slot."""
    scopes_by_slot: dict[str, list[tuple[str, str | None]]] = defaultdict(list)

    for slot in sorted(relevant_slots):
        for claim in snapshot.claims_by_prop.get(slot, ()):
            scopes_by_slot[slot].append((claim.scope.valid_from, claim.scope.valid_to))
            for ev in snapshot.evidences_by_claim.get(claim.claim_id, ()):
                scopes_by_slot[slot].append((ev.scope.valid_from, ev.scope.valid_to))
                for uc in snapshot.undercutters_by_evidence.get(ev.evidence_id, ()):
                    scopes_by_slot[slot].append((uc.scope.valid_from, uc.scope.valid_to))
        for just in snapshot.justifications_by_target_prop.get(slot, ()):
            scopes_by_slot[slot].append((just.scope.valid_from, just.scope.valid_to))
            for uc in snapshot.undercutters_by_justification.get(just.justification_id, ()):
                scopes_by_slot[slot].append((uc.scope.valid_from, uc.scope.valid_to))

    return scopes_by_slot


def coalesce_adjacent_slices(
    elementary_slices: list[AggregatedSlice],
) -> list[AggregatedSlice]:
    """REV7.1 §4.3: Coalesce adjacent slices ONLY when BOTH DecisionMaterialTuple AND ProvenanceTuple match."""
    if not elementary_slices:
        return []
    coalesced: list[AggregatedSlice] = [elementary_slices[0]]
    for nxt in elementary_slices[1:]:
        prev = coalesced[-1]
        if (
            prev.decision_material_key == nxt.decision_material_key
            and prev.provenance_key == nxt.provenance_key
            and prev.model.segment_end_utc == nxt.model.segment_start_utc
        ):
            merged_model = PropositionSliceModel(
                segment_start_utc=prev.model.segment_start_utc,
                segment_end_utc=nxt.model.segment_end_utc,
                raw_fde_value=prev.model.raw_fde_value,
                quarantine_state=prev.model.quarantine_state,
                slot_consistency_status=prev.model.slot_consistency_status,
                feasible_region_exact=prev.model.feasible_region_exact,
                decision_status=prev.model.decision_status,
                open_conflict_ids=prev.model.open_conflict_ids,
                provenance_tuple=prev.model.provenance_tuple,
                preferred_hypothesis=None,
            )
            coalesced[-1] = AggregatedSlice(
                model=merged_model,
                decision_material_key=prev.decision_material_key,
                provenance_key=prev.provenance_key,
            )
        else:
            coalesced.append(nxt)
    return coalesced


def evaluate_temporal_query(
    *,
    snapshot: CognitiveGraphSnapshot,
    proposition_key: str,
    query_interval: QueryIntervalRecord,
    query_target: QueryTargetSpec | None = None,
    use_memoization: bool = True,
    telemetry: OperationTelemetry | None = None,
    deadline_monotonic: float | None = None,
) -> QueryDecisionModel:
    """Partition [q_start, q_end) across ancestor DAG boundaries, evaluate, and coalesce orthogonally."""
    relevant_slots, structural_edges, canonical_order = collect_structural_ancestor_subgraph(
        snapshot=snapshot,
        target_slot=proposition_key,
        telemetry=telemetry,
    )
    scopes_by_slot = _collect_scopes_by_slot(snapshot, relevant_slots)

    _, raw_slices = collect_ancestor_temporal_boundaries(
        target_slot=proposition_key,
        query_start_utc=query_interval.start_utc,
        query_end_utc=query_interval.end_utc,
        slot_edges=structural_edges,
        scopes_by_slot=scopes_by_slot,
    )

    memo_cache: dict[tuple[str, str, str, str], AggregatedSlice] = {}
    elementary_results: list[AggregatedSlice] = []
    for s_start, s_end in raw_slices:
        sl_iv = QueryIntervalRecord.from_utc(s_start, s_end)
        agg = evaluate_slice_on_dag(
            snapshot=snapshot,
            target_slot=proposition_key,
            target_query=query_target,
            slice_interval=sl_iv,
            query_interval=query_interval,
            canonical_order=canonical_order,
            use_memoization=use_memoization,
            memo_cache=memo_cache,
            telemetry=telemetry,
            deadline_monotonic=deadline_monotonic,
        )
        elementary_results.append(agg)

    coalesced = coalesce_adjacent_slices(elementary_results)

    # REV7.1 §4.3 orthogonal global statuses
    decision_keys = {sl.decision_material_key for sl in coalesced}
    provenance_keys = {sl.provenance_key for sl in coalesced}

    if len(decision_keys) == 1:
        overall_decision = OverallDecisionStatus(coalesced[0].decision_status.value)
    else:
        overall_decision = OverallDecisionStatus.TEMPORALLY_SEGMENTED

    if len(provenance_keys) == 1:
        overall_provenance = OverallProvenanceStatus.PROVENANCE_UNIFORM
    else:
        overall_provenance = OverallProvenanceStatus.PROVENANCE_SEGMENTED

    return QueryDecisionModel(
        proposition_key=proposition_key,
        query_interval=QueryIntervalModel(
            start_utc=query_interval.start_utc,
            end_utc=query_interval.end_utc,
        ),
        overall_decision_status=overall_decision,
        overall_provenance_status=overall_provenance,
        slices=[sl.model for sl in coalesced],
    )
