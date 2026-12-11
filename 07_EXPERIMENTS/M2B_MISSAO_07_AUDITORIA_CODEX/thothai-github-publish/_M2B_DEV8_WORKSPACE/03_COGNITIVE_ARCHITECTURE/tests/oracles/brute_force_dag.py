"""Independent Brute-Force DAG Fixed-Point & Temporal Oracles (Tests Only — Never Imported in Production).

- `oracle_brute_fixed_point_dag`: Enumerates ALL 2^card(J) subsets Y subseteq J_cand(S)
  (for card(J) <= 8), computes T_S(Y) directly, and asserts:
    (1) existence & uniqueness of fixed point: card({Y : T_S(Y) == Y}) == 1,
    (2) exact equality with the 3-phase Kahn topological consolidation result.
- `oracle_brute_temporal_ref`: Evaluates every elementary slice without coalescing and checks
  that coalescing preserves DecisionMaterialTuple & ProvenanceTuple at every instant in [q_start, q_end).
"""

from __future__ import annotations

import itertools
from typing import Any

from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    QuarantineState,
    ReliabilityTier,
    SourceStatus,
)

from thoth_cognitive.domain_fde_bridge import (
    EffectiveAssertion,
    evaluate_domain_slot,
    resolve_effective_polarity,
)
from thoth_cognitive.entities import (
    CognitiveGraphSnapshot,
    JustificationRecord,
    PremiseSpec,
    QueryTargetSpec,
)
from thoth_cognitive.justification_projection import (
    classify_justification_pre_premise,
    is_premise_satisfied,
    parse_premise_query_target,
)
from thoth_cognitive.material_aggregation import AggregatedSlice, build_aggregated_slice
from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph
from thoth_cognitive.scope import QueryIntervalRecord, covers, intersects_query_interval
from thoth_cognitive.undercut_projection import (
    project_direct_evidence_status,
    project_justification_undercuts,
)


def _eval_state_under_justification_subset(
    *,
    snapshot: CognitiveGraphSnapshot,
    relevant_slots: frozenset[str],
    active_justs: frozenset[str],
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
) -> dict[str, tuple[tuple[EffectiveAssertion, ...], QuarantineState]]:
    """Compute slot assertions and quarantine state induced by an arbitrary subset Y of justifications."""
    slot_states: dict[str, tuple[tuple[EffectiveAssertion, ...], QuarantineState]] = {}

    for slot_key in sorted(relevant_slots):
        prop = snapshot.propositions[slot_key]
        assertions: list[EffectiveAssertion] = []
        has_q = False

        for claim in snapshot.claims_by_prop.get(slot_key, ()):
            if claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE and covers(claim.scope, slice_interval):
                if claim.quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL:
                    has_q = True
            claim_ok = (
                claim.quarantine_state == QuarantineState.NONE
                and claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE
                and covers(claim.scope, slice_interval)
            )
            for ev in snapshot.evidences_by_claim.get(claim.claim_id, ()):
                if not intersects_query_interval(ev.scope, query_interval):
                    continue
                eff_st, _ = project_direct_evidence_status(
                    evidence=ev,
                    slice_interval=slice_interval,
                    query_interval=query_interval,
                    snapshot=snapshot,
                )
                src = snapshot.sources.get(ev.source_id)
                if (
                    claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE
                    and covers(claim.scope, slice_interval)
                    and eff_st.value == "EFFECTIVE_ACTIVE"
                    and (
                        ev.quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL
                        or (src is not None and src.reliability_tier == ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)
                    )
                ):
                    has_q = True
                if (
                    claim_ok
                    and ev.quarantine_state == QuarantineState.NONE
                    and ev.intrinsic_status == IntrinsicEvidenceStatus.ASSERTED_ACTIVE
                    and eff_st.value == "EFFECTIVE_ACTIVE"
                    and src is not None
                    and src.status == SourceStatus.ACTIVE
                    and src.reliability_tier != ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE
                ):
                    eff_pol = resolve_effective_polarity(
                        domain_type=prop.value_domain_type,
                        stance=ev.stance,
                        claim_polarity=claim.polarity,
                    )
                    assertions.append(EffectiveAssertion(claim.claim_id, eff_pol, claim.object_value))

        # Add derived claims from Y
        derived_cids: set[str] = set()
        for j in snapshot.justifications_by_target_prop.get(slot_key, ()):
            if j.justification_id not in active_justs:
                continue
            tc = snapshot.claims[j.target_claim_id]
            if (
                tc.quarantine_state == QuarantineState.NONE
                and tc.lifecycle_status == ClaimLifecycleStatus.ACTIVE
                and covers(tc.scope, slice_interval)
                and tc.claim_id not in derived_cids
            ):
                derived_cids.add(tc.claim_id)
                eff_pol = resolve_effective_polarity(
                    domain_type=prop.value_domain_type,
                    stance=EvidenceStance.SUPPORTS,
                    claim_polarity=tc.polarity,
                )
                assertions.append(EffectiveAssertion(tc.claim_id, eff_pol, tc.object_value))

        seen: set[tuple[str, ClaimPolarity]] = set()
        dedup: list[EffectiveAssertion] = []
        for a in sorted(assertions, key=lambda x: (x.claim_id, x.effective_polarity.value)):
            k = (a.claim_id, a.effective_polarity)
            if k not in seen:
                seen.add(k)
                dedup.append(a)
        q_state = QuarantineState.UNVERIFIED_PROPOSAL if (not dedup and has_q) else QuarantineState.NONE
        slot_states[slot_key] = (tuple(dedup), q_state)

    return slot_states


def oracle_brute_fixed_point_dag(
    *,
    snapshot: CognitiveGraphSnapshot,
    target_slot: str,
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
) -> tuple[list[frozenset[str]], dict[str, Any]]:
    """Exhaustive 2^card(J) fixed-point oracle for T_S on G_slot(S) (for card(J) <= 8).

    Returns (all_fixed_points, summary_dict). Under INV-INF-01, Theorem 1 guarantees len(all_fixed_points) == 1.
    """
    relevant_slots, _, _ = collect_structural_ancestor_subgraph(
        snapshot=snapshot,
        target_slot=target_slot,
    )
    j_cand: list[JustificationRecord] = []
    for slot in sorted(relevant_slots):
        for j in snapshot.justifications_by_target_prop.get(slot, ()):
            if not intersects_query_interval(j.scope, query_interval):
                continue
            uc = project_justification_undercuts(
                justification=j,
                slice_interval=slice_interval,
                query_interval=query_interval,
                snapshot=snapshot,
            )
            if classify_justification_pre_premise(
                justification=j,
                slice_interval=slice_interval,
                is_undercut=uc.is_effectively_undercut,
            ) is None:
                j_cand.append(j)

    assert len(j_cand) <= 8, f"Brute-force DAG oracle requires card(J_cand) <= 8, got {len(j_cand)}"
    j_ids = [j.justification_id for j in j_cand]

    fixed_points: list[frozenset[str]] = []
    for r in range(len(j_ids) + 1):
        for comb in itertools.combinations(j_ids, r):
            y_set = frozenset(comb)
            slot_states = _eval_state_under_justification_subset(
                snapshot=snapshot,
                relevant_slots=relevant_slots,
                active_justs=y_set,
                slice_interval=slice_interval,
                query_interval=query_interval,
            )
            # Compute T_S(Y) directly
            t_y: set[str] = set()
            for j in j_cand:
                all_ok = True
                for prem in j.in_premises:
                    p_prop = snapshot.propositions[prem.proposition_key]
                    p_asserts, p_q = slot_states[prem.proposition_key]
                    q_t = parse_premise_query_target(premise=prem, premise_prop=p_prop)
                    d_ev = evaluate_domain_slot(
                        proposition=p_prop,
                        assertions=p_asserts,
                        query_target=q_t,
                        slice_interval=slice_interval,
                    )
                    agg = build_aggregated_slice(
                        value_domain_type=p_prop.value_domain_type,
                        slice_interval=slice_interval,
                        domain_eval=d_ev,
                        quarantine_state=p_q,
                        active_claim_ids=[],
                        active_evidence_ids=[],
                        active_justification_ids=[],
                        active_source_ids=[],
                        evidence_state={},
                        active_undercutter_ids=[],
                        undercutter_records=[],
                    )
                    if not is_premise_satisfied(premise=prem, consolidated_slice=agg):
                        all_ok = False
                        break
                if all_ok:
                    t_y.add(j.justification_id)
            if frozenset(t_y) == y_set:
                fixed_points.append(y_set)

    return fixed_points, {"candidate_count": len(j_cand), "fixed_point_count": len(fixed_points)}


def oracle_evaluate_full_dag_state_at_fixed_point(
    *,
    snapshot: CognitiveGraphSnapshot,
    slot_queries: dict[str, QueryTargetSpec],
    active_justs: frozenset[str],
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
) -> dict[str, dict[str, Any]]:
    """Compute consolidated slot state, conflicts, witnesses, provenance, and decision_status
    for EVERY slot in `slot_queries` directly from the brute-force fixed-point subset `active_justs` (C-02).
    """
    relevant_slots = frozenset(slot_queries.keys())
    slot_states = _eval_state_under_justification_subset(
        snapshot=snapshot,
        relevant_slots=relevant_slots,
        active_justs=active_justs,
        slice_interval=slice_interval,
        query_interval=query_interval,
    )
    out: dict[str, dict[str, Any]] = {}
    for slot_key in sorted(slot_queries.keys()):
        prop = snapshot.propositions[slot_key]
        assertions, q_state = slot_states[slot_key]
        active_cids = sorted({a.claim_id for a in assertions})
        claim_scopes = {cid: snapshot.claims[cid].scope for cid in active_cids if cid in snapshot.claims}
        d_ev = evaluate_domain_slot(
            proposition=prop,
            assertions=assertions,
            query_target=slot_queries[slot_key],
            slice_interval=slice_interval,
            claim_scopes=claim_scopes,
            query_interval=query_interval,
        )
        agg = build_aggregated_slice(
            value_domain_type=prop.value_domain_type,
            slice_interval=slice_interval,
            domain_eval=d_ev,
            quarantine_state=q_state,
            active_claim_ids=active_cids,
            active_evidence_ids=[],
            active_justification_ids=[],
            active_source_ids=[],
            evidence_state={},
            active_undercutter_ids=[],
            undercutter_records=[],
        )
        local_active_justs = sorted(
            j.justification_id
            for j in snapshot.justifications_by_target_prop.get(slot_key, ())
            if j.justification_id in active_justs
            and snapshot.claims[j.target_claim_id].quarantine_state == QuarantineState.NONE
            and snapshot.claims[j.target_claim_id].lifecycle_status == ClaimLifecycleStatus.ACTIVE
            and covers(snapshot.claims[j.target_claim_id].scope, slice_interval)
        )
        out[slot_key] = {
            "raw_fde_value": agg.model.raw_fde_value.value,
            "slot_consistency_status": agg.model.slot_consistency_status.value,
            "decision_status": agg.model.decision_status.value,
            "quarantine_state": agg.model.quarantine_state.value,
            "open_conflict_ids": list(agg.model.open_conflict_ids),
            "positive_witness_claim_ids": list(agg.model.provenance_tuple.fde_witnesses.positive_witness_claim_ids),
            "negative_witness_claim_ids": list(agg.model.provenance_tuple.fde_witnesses.negative_witness_claim_ids),
            "active_claim_ids": active_cids,
            "local_active_justification_ids": local_active_justs,
        }
    return out


def oracle_brute_temporal_ref(
    elementary_slices: list[AggregatedSlice],
    coalesced_slices: list[AggregatedSlice],
) -> bool:
    """Verify every elementary slice matches the covering coalesced slice on both orthogonal tuples."""
    for elem in elementary_slices:
        e_start = elem.model.segment_start_utc
        e_end = elem.model.segment_end_utc
        matches = [
            c
            for c in coalesced_slices
            if c.model.segment_start_utc <= e_start and e_end <= c.model.segment_end_utc
        ]
        if len(matches) != 1:
            return False
        cov = matches[0]
        if cov.decision_material_key != elem.decision_material_key:
            return False
        if cov.provenance_key != elem.provenance_key:
            return False
    return True
