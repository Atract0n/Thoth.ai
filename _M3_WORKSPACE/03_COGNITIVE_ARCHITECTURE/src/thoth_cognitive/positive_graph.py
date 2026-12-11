"""Slot Dependency DAG Inference Engine — 3-Phase Topological Consolidation (M2-B Phase B3).

Private & Proprietary (D-019).
Implements verbatim THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md §3.1–§3.4:
  - Strict slot acyclicity INV-INF-01 validated defensively on every query (`BLOCKED_CYCLE`).
  - Phase 1: Pre-DAG UNDERCUTS projection (U_ev, U_just, undercutter_records) + J_cand(S).
  - Phase 2: Ancestor subgraph extraction G_slot(S) + canonical Kahn min-heap ordering.
  - Phase 3: Single-pass consolidation and irreversible freeze per slot in topological order
    with explicit AFFIRM->T / NEGATE->F premises (M2B-B04) and logical OR across proofs.
  - Toggleable intra-query memoization (`use_memoization: bool = True`) guaranteed bit-for-bit
    identical to `use_memoization=False`.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass

from thoth_memory.slot_dependency_validator import SlotEdge, validate_slot_dag_acyclic
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    EffectiveEvidenceStatus,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    QuarantineState,
    ReliabilityTier,
    SourceStatus,
    UndercutterRecordModel,
)

from thoth_cognitive.domain_fde_bridge import (
    EffectiveAssertion,
    evaluate_domain_slot,
    resolve_effective_polarity,
)
from thoth_cognitive.entities import (
    CognitiveGraphSnapshot,
    JustificationRecord,
    OperationTelemetry,
    PremiseSpec,
    QueryTargetSpec,
)
from thoth_cognitive.justification_projection import (
    EffectiveJustificationStatus,
    classify_justification_pre_premise,
    evaluate_justification_premises,
    parse_premise_query_target,
)
from thoth_cognitive.material_aggregation import AggregatedSlice, build_aggregated_slice
from thoth_cognitive.scope import QueryIntervalRecord, covers, intersects_query_interval
from thoth_cognitive.undercut_projection import (
    project_direct_evidence_status,
    project_justification_undercuts,
)


@dataclass(frozen=True, slots=True)
class _SlotBaseData:
    """Consolidated non-query-dependent state of a slot `p` on slice `S` (frozen after Phase 3)."""

    assertions: tuple[EffectiveAssertion, ...]
    quarantine_state: QuarantineState
    active_claim_ids: tuple[str, ...]
    active_evidence_ids: tuple[str, ...]
    active_justification_ids: tuple[str, ...]
    active_source_ids: tuple[str, ...]
    evidence_state: dict[str, EffectiveEvidenceStatus]
    active_undercutter_ids: tuple[str, ...]
    undercutter_records: tuple[UndercutterRecordModel, ...]


def collect_structural_ancestor_subgraph(
    *,
    snapshot: CognitiveGraphSnapshot,
    target_slot: str,
    telemetry: OperationTelemetry | None = None,
) -> tuple[frozenset[str], tuple[SlotEdge, ...], tuple[str, ...]]:
    """Extract {target_slot} U Anc(target_slot) across ASSERTED_ACTIVE justifications and validate DAG.

    Defensively rejects reflexive edges and cycles with THOTH-ERR-CYCLE-422:BLOCKED_CYCLE.
    Returns (relevant_slots, structural_edges, canonical_kahn_order).
    """
    relevant: set[str] = {target_slot}
    queue: deque[str] = deque([target_slot])
    edges: list[SlotEdge] = []

    while queue:
        cur = queue.popleft()
        for j in snapshot.justifications_by_target_prop.get(cur, ()):
            if j.intrinsic_status != IntrinsicJustificationStatus.ASSERTED_ACTIVE:
                continue
            for prem in j.in_premises:
                edges.append(SlotEdge(prem.proposition_key, j.target_proposition_key, j.justification_id))
                if telemetry is not None:
                    telemetry.dag_edge_traversals += 1
                if prem.proposition_key not in relevant:
                    relevant.add(prem.proposition_key)
                    queue.append(prem.proposition_key)

    topo = validate_slot_dag_acyclic(edges, extra_nodes=sorted(relevant), query_mode=True)
    return frozenset(relevant), tuple(edges), topo.canonical_order


def _check_timeout(deadline_monotonic: float | None) -> None:
    if deadline_monotonic is not None and time.monotonic() > deadline_monotonic:
        raise ThothError(
            ThothErrorCode.TIMEOUT_408,
            "COGNITIVE_EVALUATION_TIMEOUT",
            "Cognitive evaluation exceeded cooperative timeout_ms budget.",
        )


def evaluate_slice_on_dag(
    *,
    snapshot: CognitiveGraphSnapshot,
    target_slot: str,
    target_query: QueryTargetSpec | None,
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
    canonical_order: tuple[str, ...] | None = None,
    use_memoization: bool = True,
    memo_cache: dict[tuple[str, str, str, str], AggregatedSlice] | None = None,
    telemetry: OperationTelemetry | None = None,
    deadline_monotonic: float | None = None,
) -> AggregatedSlice:
    """Execute Addendum §3.3 3-phase topological consolidation on elementary slice S."""
    _check_timeout(deadline_monotonic)
    if telemetry is not None:
        telemetry.slice_evaluations += 1

    if target_slot not in snapshot.propositions:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "UNKNOWN_PROPOSITION_KEY",
            f"Proposition {target_slot!r} does not exist in ActivePath snapshot.",
        )

    # Phase 2 defensive validation & canonical topological order (or reuse pre-validated order)
    if canonical_order is None:
        _, _, topo_order = collect_structural_ancestor_subgraph(
            snapshot=snapshot,
            target_slot=target_slot,
            telemetry=telemetry,
        )
    else:
        topo_order = canonical_order

    cache = memo_cache if (use_memoization and memo_cache is not None) else {}

    # Track frozen consolidated slot bases along topological order
    frozen_bases: dict[str, _SlotBaseData] = {}
    # Subgraph undercutter records accumulated deterministically
    subgraph_uc_records: dict[str, UndercutterRecordModel] = {}
    subgraph_active_uc_ids: set[str] = set()

    def _eval_slot_for_query(slot_key: str, q_spec: QueryTargetSpec | None) -> AggregatedSlice:
        q_hash = q_spec.spec_hash if q_spec is not None else "DEFAULT_SLOT_QUERY"
        mkey = (slot_key, q_hash, slice_interval.start_utc, slice_interval.end_utc)
        if use_memoization and mkey in cache:
            if telemetry is not None:
                telemetry.memo_hits += 1
            return cache[mkey]
        if telemetry is not None:
            telemetry.memo_misses += 1

        prop = snapshot.propositions[slot_key]
        base = frozen_bases[slot_key]
        claim_scopes = {
            cid: snapshot.claims[cid].scope
            for cid in base.active_claim_ids
            if cid in snapshot.claims
        }
        domain_eval = evaluate_domain_slot(
            proposition=prop,
            assertions=base.assertions,
            query_target=q_spec,
            slice_interval=slice_interval,
            claim_scopes=claim_scopes,
            query_interval=query_interval,
            telemetry=telemetry,
        )
        # For the target slot, expose all subgraph undercutter records; for intermediate slots,
        # expose their own accumulated records.
        uc_recs = (
            tuple(sorted(subgraph_uc_records.values(), key=lambda r: r.undercutter_id))
            if slot_key == target_slot
            else base.undercutter_records
        )
        active_uc = (
            tuple(sorted(subgraph_active_uc_ids))
            if slot_key == target_slot
            else base.active_undercutter_ids
        )
        agg = build_aggregated_slice(
            value_domain_type=prop.value_domain_type,
            slice_interval=slice_interval,
            domain_eval=domain_eval,
            quarantine_state=base.quarantine_state,
            active_claim_ids=base.active_claim_ids,
            active_evidence_ids=base.active_evidence_ids,
            active_justification_ids=base.active_justification_ids,
            active_source_ids=base.active_source_ids,
            evidence_state=base.evidence_state,
            active_undercutter_ids=active_uc,
            undercutter_records=uc_recs,
        )
        if use_memoization:
            cache[mkey] = agg
        return agg

    # Phase 3: Single-pass consolidation in canonical Kahn topological order
    for slot_key in topo_order:
        _check_timeout(deadline_monotonic)
        if telemetry is not None:
            telemetry.dag_slot_visits += 1
        prop = snapshot.propositions.get(slot_key)
        if prop is None:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Ancestor proposition {slot_key!r} referenced by justification is missing from propositions table.",
            )

        assertions: list[EffectiveAssertion] = []
        active_claim_ids: set[str] = set()
        active_evidence_ids: set[str] = set()
        active_justification_ids: set[str] = set()
        active_source_ids: set[str] = set()
        evidence_state: dict[str, EffectiveEvidenceStatus] = {}
        slot_uc_records: dict[str, UndercutterRecordModel] = {}
        slot_active_uc_ids: set[str] = set()
        has_active_quarantined_proposal = False

        # --- Phase 1 & Base Direct Evidences on `slot_key` ---
        claims_on_slot = snapshot.claims_by_prop.get(slot_key, ())
        for claim in claims_on_slot:
            direct_evs = snapshot.evidences_by_claim.get(claim.claim_id, ())

            # Track active in-scope quarantined proposal presence on this slot (INV-09)
            if claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE and covers(claim.scope, slice_interval):
                if claim.quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL:
                    has_active_quarantined_proposal = True

            claim_eligible = (
                claim.quarantine_state == QuarantineState.NONE
                and claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE
                and covers(claim.scope, slice_interval)
            )

            for ev in direct_evs:
                if ev.stance == EvidenceStance.UNDERCUTS:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"UNDERCUTS evidence {ev.evidence_id!r} erroneously attached to claim {claim.claim_id!r}.",
                    )
                if not intersects_query_interval(ev.scope, query_interval):
                    continue

                eff_status, uc_proj = project_direct_evidence_status(
                    evidence=ev,
                    slice_interval=slice_interval,
                    query_interval=query_interval,
                    snapshot=snapshot,
                )
                evidence_state[ev.evidence_id] = eff_status
                for rec in uc_proj.undercutter_records:
                    slot_uc_records[rec.undercutter_id] = rec
                    subgraph_uc_records[rec.undercutter_id] = rec
                for ucid in uc_proj.active_undercutter_ids:
                    slot_active_uc_ids.add(ucid)
                    subgraph_active_uc_ids.add(ucid)

                src = snapshot.sources.get(ev.source_id)
                # Detect quarantined proposal via quarantined/TIER_0 direct evidence covering slice
                if (
                    claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE
                    and covers(claim.scope, slice_interval)
                    and eff_status == EffectiveEvidenceStatus.EFFECTIVE_ACTIVE
                    and (
                        ev.quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL
                        or (src is not None and src.reliability_tier == ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)
                    )
                ):
                    has_active_quarantined_proposal = True

                # REV7.1 §4.1 strict pre-filter for entering E+/E-
                if (
                    claim_eligible
                    and ev.quarantine_state == QuarantineState.NONE
                    and ev.intrinsic_status == IntrinsicEvidenceStatus.ASSERTED_ACTIVE
                    and eff_status == EffectiveEvidenceStatus.EFFECTIVE_ACTIVE
                    and src is not None
                    and src.status == SourceStatus.ACTIVE
                    and src.reliability_tier != ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE
                ):
                    eff_pol = resolve_effective_polarity(
                        domain_type=prop.value_domain_type,
                        stance=ev.stance,
                        claim_polarity=claim.polarity,
                    )
                    assertions.append(
                        EffectiveAssertion(
                            claim_id=claim.claim_id,
                            effective_polarity=eff_pol,
                            object_value=claim.object_value,
                        )
                    )
                    active_claim_ids.add(claim.claim_id)
                    active_evidence_ids.add(ev.evidence_id)
                    active_source_ids.add(ev.source_id)

        # --- Phase 3.2 & 3.3 Justifications targeting `slot_key` (AND premises + OR alternatives) ---
        derived_claim_ids: set[str] = set()
        justs_on_slot: tuple[JustificationRecord, ...] = snapshot.justifications_by_target_prop.get(slot_key, ())

        for just in justs_on_slot:
            if not intersects_query_interval(just.scope, query_interval):
                continue

            uc_j = project_justification_undercuts(
                justification=just,
                slice_interval=slice_interval,
                query_interval=query_interval,
                snapshot=snapshot,
            )
            for rec in uc_j.undercutter_records:
                slot_uc_records[rec.undercutter_id] = rec
                subgraph_uc_records[rec.undercutter_id] = rec
            for ucid in uc_j.active_undercutter_ids:
                slot_active_uc_ids.add(ucid)
                subgraph_active_uc_ids.add(ucid)

            pre_status = classify_justification_pre_premise(
                justification=just,
                slice_interval=slice_interval,
                is_undercut=uc_j.is_effectively_undercut,
            )
            if pre_status is not None:
                continue

            def _resolve_premise(prem: PremiseSpec) -> AggregatedSlice | None:
                p_prop = snapshot.propositions.get(prem.proposition_key)
                if p_prop is None or prem.proposition_key not in frozen_bases:
                    return None
                q_t = parse_premise_query_target(premise=prem, premise_prop=p_prop)
                return _eval_slot_for_query(prem.proposition_key, q_t)

            j_status, matched_premise_slices = evaluate_justification_premises(
                justification=just,
                resolve_premise_slice=_resolve_premise,
            )
            if j_status != EffectiveJustificationStatus.EFFECTIVE_VALID:
                continue

            target_claim = snapshot.claims.get(just.target_claim_id)
            if target_claim is None:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "CORRUPT_PROJECTION_STATE",
                    f"Justification {just.justification_id!r} targets missing claim {just.target_claim_id!r}.",
                )
            if (
                target_claim.quarantine_state == QuarantineState.NONE
                and target_claim.lifecycle_status == ClaimLifecycleStatus.ACTIVE
                and covers(target_claim.scope, slice_interval)
            ):
                active_justification_ids.add(just.justification_id)
                active_claim_ids.add(target_claim.claim_id)
                # Trace provenance back to root sources & ancestor active justifications (EXP-C3)
                for ps in matched_premise_slices:
                    active_source_ids.update(ps.model.provenance_tuple.active_source_ids)
                    active_justification_ids.update(ps.model.provenance_tuple.active_justification_ids)
                for ev_id in just.evidence_ids:
                    ev_ref = snapshot.evidences.get(ev_id)
                    if ev_ref is not None:
                        active_source_ids.add(ev_ref.source_id)

                # Logical OR across alternative justifications for target_claim: add effective assertion once per claim
                if target_claim.claim_id not in derived_claim_ids:
                    derived_claim_ids.add(target_claim.claim_id)
                    eff_pol = resolve_effective_polarity(
                        domain_type=prop.value_domain_type,
                        stance=EvidenceStance.SUPPORTS,
                        claim_polarity=target_claim.polarity,
                    )
                    assertions.append(
                        EffectiveAssertion(
                            claim_id=target_claim.claim_id,
                            effective_polarity=eff_pol,
                            object_value=target_claim.object_value,
                        )
                    )

        # Deduplicate assertions deterministically by (claim_id, effective_polarity)
        seen_assert_keys: set[tuple[str, ClaimPolarity]] = set()
        dedup_assertions: list[EffectiveAssertion] = []
        for a in sorted(assertions, key=lambda x: (x.claim_id, x.effective_polarity.value)):
            ak = (a.claim_id, a.effective_polarity)
            if ak not in seen_assert_keys:
                seen_assert_keys.add(ak)
                dedup_assertions.append(a)

        # Quarantine state for this slot on S (INV-09: quarantined proposals never poison accepted assertions)
        slot_q_state = (
            QuarantineState.UNVERIFIED_PROPOSAL
            if (not dedup_assertions and has_active_quarantined_proposal)
            else QuarantineState.NONE
        )

        # Freeze slot base irreversibly on slice S
        frozen_bases[slot_key] = _SlotBaseData(
            assertions=tuple(dedup_assertions),
            quarantine_state=slot_q_state,
            active_claim_ids=tuple(sorted(active_claim_ids)),
            active_evidence_ids=tuple(sorted(active_evidence_ids)),
            active_justification_ids=tuple(sorted(active_justification_ids)),
            active_source_ids=tuple(sorted(active_source_ids)),
            evidence_state=evidence_state,
            active_undercutter_ids=tuple(sorted(slot_active_uc_ids)),
            undercutter_records=tuple(sorted(slot_uc_records.values(), key=lambda r: r.undercutter_id)),
        )

    return _eval_slot_for_query(target_slot, target_query)
