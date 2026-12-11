"""Phase 1 Pre-DAG UNDERCUTS Projection (U_ev, U_just, undercutter_records) (M2-B Phase B3).

Private & Proprietary (D-019).
Implements verbatim REV7.1 §2.2 (L61-71), §3.2 (`eligible_undercutter` clauses (a)-(g)),
and §3.3 (`effective_status(e, S)`), strictly segregating UNDERCUTS from direct evidences.
"""

from __future__ import annotations

from dataclasses import dataclass

from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    EffectiveEvidenceStatus,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    QuarantineState,
    ReliabilityTier,
    ScopeModel,
    SourceStatus,
    UndercutterRecordModel,
    UndercutterStatus,
)

from thoth_cognitive.entities import (
    CognitiveGraphSnapshot,
    EvidenceRecord,
    JustificationRecord,
)
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord, covers, intersects_query_interval


@dataclass(frozen=True, slots=True)
class UndercutProjectionResult:
    """Result of projecting UNDERCUTS on a single target (direct evidence or justification)."""

    is_effectively_undercut: bool
    active_undercutter_ids: tuple[str, ...]
    undercutter_records: tuple[UndercutterRecordModel, ...]


def classify_undercutter_status(
    *,
    undercutter: EvidenceRecord,
    slice_interval: QueryIntervalRecord,
    target_scope: ScopeRecord,
    target_is_undercut: bool,
    snapshot: CognitiveGraphSnapshot,
) -> UndercutterStatus:
    """Evaluate REV7.1 §2.2 & §3.2 closed 5-state precedence for an UNDERCUTS meta-evidence."""
    if undercutter.stance != EvidenceStance.UNDERCUTS or undercutter.claim_id is not None:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            f"Invalid UNDERCUTS record {undercutter.evidence_id!r}: stance={undercutter.stance}, claim_id={undercutter.claim_id!r}.",
        )
    if target_is_undercut:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            f"Nested undercut forbidden in v0.1: {undercutter.evidence_id!r} targets another UNDERCUTS record.",
        )

    # Precedence 1: NOT_IN_SCOPE (temporal coverage OR domain/qualifiers mismatch — clauses (e)-(f))
    if not covers(undercutter.scope, slice_interval) or not undercutter.scope.same_domain_and_qualifiers(target_scope):
        return UndercutterStatus.NOT_IN_SCOPE

    src = snapshot.sources.get(undercutter.source_id)

    # Precedence 2: QUARANTINED_INELEGIBLE (clause (b) or TIER_0 source — clause (d))
    if (
        undercutter.quarantine_state != QuarantineState.NONE
        or src is None
        or src.reliability_tier == ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE
    ):
        return UndercutterStatus.QUARANTINED_INELEGIBLE

    # Precedence 3: RETRACTED (clause (c))
    if undercutter.intrinsic_status == IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE:
        return UndercutterStatus.RETRACTED

    # Precedence 4: SOURCE_INVALIDATED (clause (d))
    if src.status != SourceStatus.ACTIVE:
        return UndercutterStatus.SOURCE_INVALIDATED

    # Precedence 5: All 7 clauses (a)-(g) satisfied -> EFFECTIVE_ACTIVE_UNDERCUT
    return UndercutterStatus.EFFECTIVE_ACTIVE_UNDERCUT


def _to_undercutter_record_model(
    u: EvidenceRecord,
    status: UndercutterStatus,
) -> UndercutterRecordModel:
    return UndercutterRecordModel(
        undercutter_id=u.evidence_id,
        undercutter_status=status,
        target_evidence_id=u.target_evidence_id,
        target_justification_id=u.target_justification_id,
        source_id=u.source_id,
        scope=ScopeModel.model_validate(u.scope.to_wire_dict()),
        quarantine_state=u.quarantine_state,
    )


def project_evidence_undercuts(
    *,
    evidence: EvidenceRecord,
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
    snapshot: CognitiveGraphSnapshot,
) -> UndercutProjectionResult:
    """Compute U_ev(e, S) and undercutter_records for a direct evidence `e`."""
    if evidence.stance == EvidenceStance.UNDERCUTS:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            f"Direct evidence expected, got UNDERCUTS {evidence.evidence_id!r}.",
        )
    attached = snapshot.undercutters_by_evidence.get(evidence.evidence_id, ())
    records: list[UndercutterRecordModel] = []
    active_ids: list[str] = []

    for u in attached:
        if not intersects_query_interval(u.scope, query_interval):
            continue
        status = classify_undercutter_status(
            undercutter=u,
            slice_interval=slice_interval,
            target_scope=evidence.scope,
            target_is_undercut=False,
            snapshot=snapshot,
        )
        records.append(_to_undercutter_record_model(u, status))
        if status == UndercutterStatus.EFFECTIVE_ACTIVE_UNDERCUT:
            active_ids.append(u.evidence_id)

    records.sort(key=lambda r: r.undercutter_id)
    active_ids.sort()
    return UndercutProjectionResult(
        is_effectively_undercut=bool(active_ids),
        active_undercutter_ids=tuple(active_ids),
        undercutter_records=tuple(records),
    )


def project_justification_undercuts(
    *,
    justification: JustificationRecord,
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
    snapshot: CognitiveGraphSnapshot,
) -> UndercutProjectionResult:
    """Compute U_just(j, S) and undercutter_records for a justification `j`."""
    attached = snapshot.undercutters_by_justification.get(justification.justification_id, ())
    records: list[UndercutterRecordModel] = []
    active_ids: list[str] = []

    for u in attached:
        if not intersects_query_interval(u.scope, query_interval):
            continue
        status = classify_undercutter_status(
            undercutter=u,
            slice_interval=slice_interval,
            target_scope=justification.scope,
            target_is_undercut=False,
            snapshot=snapshot,
        )
        records.append(_to_undercutter_record_model(u, status))
        if status == UndercutterStatus.EFFECTIVE_ACTIVE_UNDERCUT:
            active_ids.append(u.evidence_id)

    records.sort(key=lambda r: r.undercutter_id)
    active_ids.sort()
    return UndercutProjectionResult(
        is_effectively_undercut=bool(active_ids),
        active_undercutter_ids=tuple(active_ids),
        undercutter_records=tuple(records),
    )


def project_direct_evidence_status(
    *,
    evidence: EvidenceRecord,
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
    snapshot: CognitiveGraphSnapshot,
) -> tuple[EffectiveEvidenceStatus, UndercutProjectionResult]:
    """REV7.1 §3.3 `effective_status(e, S)` for direct SUPPORTS/CONTESTS evidence."""
    uc_proj = project_evidence_undercuts(
        evidence=evidence,
        slice_interval=slice_interval,
        query_interval=query_interval,
        snapshot=snapshot,
    )
    if not covers(evidence.scope, slice_interval):
        return EffectiveEvidenceStatus.NOT_IN_SCOPE, uc_proj
    if evidence.intrinsic_status == IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE:
        return EffectiveEvidenceStatus.RETRACTED, uc_proj
    src = snapshot.sources.get(evidence.source_id)
    if src is None or src.status != SourceStatus.ACTIVE:
        return EffectiveEvidenceStatus.SOURCE_INVALIDATED, uc_proj
    if uc_proj.is_effectively_undercut:
        return EffectiveEvidenceStatus.EFFECTIVE_UNDERCUT, uc_proj
    return EffectiveEvidenceStatus.EFFECTIVE_ACTIVE, uc_proj
