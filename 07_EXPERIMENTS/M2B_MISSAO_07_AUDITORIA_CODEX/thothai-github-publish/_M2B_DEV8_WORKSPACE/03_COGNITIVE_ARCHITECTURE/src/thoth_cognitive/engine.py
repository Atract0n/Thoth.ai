"""Public Cognitive Engine Facade & Operation-Specific Write Authorization Policy (M2-B Phase B4 / M2B-B05).

Private & Proprietary (D-019).
Security & Integrity Guarantees (Mission 05 §6 & M2B-B05):
  - Reuses immutable M1.2 APIs directly (`compute_canonical_write_digest`, `sign_decision_attestation`,
    `validate_static_rule_bundle`, `check_incremental_justification_acyclic`, `ThothSchemaRegistry`).
  - NEVER passes `issuer` or `audience` as extra arguments to `sign_decision_attestation` (they are
    internal constants inside M1.2 `thoth_memory.attestation`).
  - Preserves `write_autonomy_enabled = False` (D-020).
  - Deep-freezes payload before policy check, digest, and signing to eliminate TOCTOU mutation races.
  - NEVER executes direct SQL DML; reads solely via consistent transactional snapshot (`memory_snapshot.py`).
  - NEVER issues `semantic_write_permitted = True` indiscriminately just because a query returned SUSTAINED.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from thoth_memory.attestation import (
    HmacKeyRecord,
    compute_canonical_write_digest,
    sign_decision_attestation,
)
from thoth_memory.rfc8785_jcs import canonicalize_jcs, loads_strict_json
from thoth_memory.slot_dependency_validator import (
    SlotEdge,
    check_incremental_justification_acyclic,
    validate_static_rule_bundle,
)
from thoth_memory.thoth_norm_v1 import (
    compute_canonical_conflict_id,
    format_utc_rfc3339,
    scopes_temporally_overlap,
)
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ConflictStatus,
    DecisionAttestationModel,
    DecisionStatus,
    EnvelopeModel,
    EvidenceStance,
    IdentifiabilityDecisionModel,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    MemoryWriteOperation,
    OverallDecisionStatus,
    QuarantineState,
    QueryDecisionModel,
    ReliabilityTier,
    SourceStatus,
    TargetLayer,
    ValidationDecisionPayloadModel,
    ValidationDecisionResponseModel,
)
from thoth_runtime.schema_registry import ThothSchemaRegistry

from thoth_cognitive.domain_fde_bridge import DetectedSliceConflict
from thoth_cognitive.entities import (
    CognitiveGraphSnapshot,
    OperationTelemetry,
    QueryTargetSpec,
)
from thoth_cognitive.identifiability import FiniteObservationModel, evaluate_identifiability
from thoth_cognitive.memory_snapshot import load_transactional_snapshot
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.temporal_slicer import evaluate_temporal_query, evaluate_temporal_query_detailed

ENGINE_VERSION = "0.7.0.dev8"
CONTRACT_VERSION = "0.7.0-draft"


@dataclass(frozen=True, slots=True)
class AuthorizationEvaluation:
    """Outcome of evaluating operation-specific write authorization policy."""

    semantic_write_permitted: bool
    reason: str


def _authorize_append_conflict(
    *,
    frozen_payload: dict[str, Any],
    snapshot: CognitiveGraphSnapshot,
    query_decision: QueryDecisionModel,
    detected_conflicts: Sequence[DetectedSliceConflict] | None,
) -> AuthorizationEvaluation:
    """Fail-closed binding of APPEND_CONFLICT payload to a genuinely detected conflict in the SAME
    query_decision and snapshot (DEV7-B01).

    Never accepts ID equality alone and never trusts externally supplied conflict metadata without
    cross-validating canonical hash, query_decision slices, and snapshot claim state.
    """
    has_query_conflict = (
        query_decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
        or any(
            sl.decision_status == DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
            or len(sl.open_conflict_ids) > 0
            for sl in query_decision.slices
        )
    )
    if not has_query_conflict:
        return AuthorizationEvaluation(False, "NO_CONFLICT_DETECTED_IN_QUERY_DECISION")

    if not detected_conflicts:
        return AuthorizationEvaluation(False, "MISSING_DETECTED_CONFLICT_EVIDENCE")

    # 1. Exact proposition_key match with query_decision and existence in snapshot
    payload_prop_key = frozen_payload.get("proposition_key")
    if not isinstance(payload_prop_key, str) or not payload_prop_key:
        return AuthorizationEvaluation(False, "MISSING_CONFLICT_PROPOSITION_KEY")
    if payload_prop_key != query_decision.proposition_key:
        return AuthorizationEvaluation(False, "CONFLICT_PROPOSITION_MISMATCH")
    if payload_prop_key not in snapshot.propositions:
        return AuthorizationEvaluation(False, "UNKNOWN_CONFLICT_PROPOSITION")

    # 2. Exact conflict_id presence in evaluated query_decision slices and detected_conflicts
    payload_cid = frozen_payload.get("conflict_id")
    if not isinstance(payload_cid, str) or not payload_cid.startswith("cf1:"):
        return AuthorizationEvaluation(False, "INVALID_CONFLICT_ID")

    slices_with_cid = [sl for sl in query_decision.slices if payload_cid in sl.open_conflict_ids]
    if not slices_with_cid:
        return AuthorizationEvaluation(False, "CONFLICT_ID_NOT_IN_QUERY_DECISION")

    det_matches = [
        dc
        for dc in detected_conflicts
        if isinstance(dc, DetectedSliceConflict) and dc.conflict_id == payload_cid
    ]
    if len(det_matches) != 1:
        return AuthorizationEvaluation(False, "CONFLICT_ID_NOT_DETECTED")
    det = det_matches[0]

    # 3. Independently validate `det` against query_decision & snapshot (blocks forged external proof)
    if det.proposition_key != query_decision.proposition_key:
        return AuthorizationEvaluation(False, "DETECTED_CONFLICT_PROPOSITION_MISMATCH")
    if not det.conflicting_claim_ids:
        return AuthorizationEvaluation(False, "EMPTY_DETECTED_CONFLICTING_CLAIMS")

    try:
        q_iv = QueryIntervalRecord.from_utc(
            query_decision.query_interval.start_utc,
            query_decision.query_interval.end_utc,
        )
    except Exception:
        return AuthorizationEvaluation(False, "INVALID_QUERY_DECISION_INTERVAL")

    if det.overlap_interval.start_dt < q_iv.start_dt or det.overlap_interval.end_dt > q_iv.end_dt:
        return AuthorizationEvaluation(False, "DETECTED_CONFLICT_OVERLAP_OUT_OF_QUERY")

    try:
        det_recomputed_id = compute_canonical_conflict_id(
            proposition_key=det.proposition_key,
            conflict_type=det.conflict_type.value,
            conflicting_claim_ids=det.conflicting_claim_ids,
            overlap_start_utc=det.overlap_interval.start_utc,
            overlap_end_utc=det.overlap_interval.end_utc,
        )
    except Exception:
        return AuthorizationEvaluation(False, "DETECTED_CONFLICT_CANONICAL_HASH_ERROR")
    if det_recomputed_id != det.conflict_id:
        return AuthorizationEvaluation(False, "DETECTED_CONFLICT_ID_HASH_MISMATCH")

    # Verify every conflicting claim exists in the SAME snapshot, matches proposition, is ACTIVE,
    # non-quarantined, overlaps the conflict interval, and was active in the conflicting slice(s).
    for cid in det.conflicting_claim_ids:
        c_rec = snapshot.claims.get(cid)
        if c_rec is None:
            return AuthorizationEvaluation(False, "CONFLICTING_CLAIM_NOT_IN_SNAPSHOT")
        if c_rec.proposition_key != query_decision.proposition_key:
            return AuthorizationEvaluation(False, "CONFLICTING_CLAIM_PROPOSITION_MISMATCH")
        if c_rec.lifecycle_status != ClaimLifecycleStatus.ACTIVE:
            return AuthorizationEvaluation(False, "CONFLICTING_CLAIM_NOT_ACTIVE")
        if c_rec.quarantine_state != QuarantineState.NONE:
            return AuthorizationEvaluation(False, "CONFLICTING_CLAIM_QUARANTINED")
        if not scopes_temporally_overlap(
            c_rec.scope.start_dt,
            c_rec.scope.end_dt,
            det.overlap_interval.start_dt,
            det.overlap_interval.end_dt,
        ):
            return AuthorizationEvaluation(False, "CONFLICTING_CLAIM_SCOPE_OUT_OF_OVERLAP")

    det_claim_set = set(det.conflicting_claim_ids)
    if not all(det_claim_set.issubset(set(sl.provenance_tuple.active_claim_ids)) for sl in slices_with_cid):
        return AuthorizationEvaluation(False, "CONFLICTING_CLAIMS_NOT_ACTIVE_IN_EVALUATED_SLICE")

    # 4. Exact conflict_type match
    payload_ctype = frozen_payload.get("conflict_type")
    if not isinstance(payload_ctype, str) or payload_ctype != det.conflict_type.value:
        return AuthorizationEvaluation(False, "CONFLICT_TYPE_MISMATCH")

    # 5. Exact conflicting_claim_ids match (no duplicates, exact set equality)
    raw_cids = frozen_payload.get("conflicting_claim_ids")
    if not isinstance(raw_cids, list) or not raw_cids or not all(isinstance(x, str) and x for x in raw_cids):
        return AuthorizationEvaluation(False, "INVALID_CONFLICTING_CLAIM_IDS")
    if len(set(raw_cids)) != len(raw_cids):
        return AuthorizationEvaluation(False, "DUPLICATE_CONFLICTING_CLAIM_IDS")
    if tuple(sorted(raw_cids)) != det.conflicting_claim_ids:
        return AuthorizationEvaluation(False, "CONFLICTING_CLAIM_IDS_MISMATCH")

    # 6. Exact canonical overlap_interval match
    raw_ov = frozen_payload.get("overlap_interval")
    if not isinstance(raw_ov, dict):
        return AuthorizationEvaluation(False, "MISSING_CONFLICT_OVERLAP_INTERVAL")
    raw_s = raw_ov.get("start_utc")
    raw_e = raw_ov.get("end_utc")
    if not isinstance(raw_s, str) or not isinstance(raw_e, str):
        return AuthorizationEvaluation(False, "INVALID_CONFLICT_OVERLAP_INTERVAL")
    try:
        parsed_ov = QueryIntervalRecord.from_utc(raw_s, raw_e)
    except Exception:
        return AuthorizationEvaluation(False, "INVALID_CONFLICT_OVERLAP_INTERVAL")
    if parsed_ov.start_dt != det.overlap_interval.start_dt or parsed_ov.end_dt != det.overlap_interval.end_dt:
        return AuthorizationEvaluation(False, "CONFLICT_OVERLAP_INTERVAL_MISMATCH")

    # 7. Conflict status compatibility for APPEND_CONFLICT (must be OPEN and unresolved)
    if frozen_payload.get("status") != ConflictStatus.OPEN.value:
        return AuthorizationEvaluation(False, "CONFLICT_STATUS_INCOMPATIBLE")
    if frozen_payload.get("resolved_at_event_seq") is not None:
        return AuthorizationEvaluation(False, "APPEND_CONFLICT_MUST_BE_UNRESOLVED")

    # 8. Final canonical content-hash verification on payload fields directly
    try:
        recomputed_payload_id = compute_canonical_conflict_id(
            proposition_key=payload_prop_key,
            conflict_type=payload_ctype,
            conflicting_claim_ids=tuple(sorted(raw_cids)),
            overlap_start_utc=raw_s,
            overlap_end_utc=raw_e,
        )
    except Exception:
        return AuthorizationEvaluation(False, "CONFLICT_ID_CONTENT_HASH_ERROR")
    if recomputed_payload_id != payload_cid:
        return AuthorizationEvaluation(False, "CONFLICT_ID_CONTENT_HASH_MISMATCH")

    return AuthorizationEvaluation(True, "APPEND_CONFLICT_POLICY_OK")


def evaluate_operation_write_authorization(
    *,
    operation: str,
    target_layer: str,
    frozen_payload: dict[str, Any],
    snapshot: CognitiveGraphSnapshot,
    query_decision: QueryDecisionModel,
    detected_conflicts: Sequence[DetectedSliceConflict] | None = None,
    write_autonomy_enabled: bool = False,
) -> AuthorizationEvaluation:
    """Explicit operation-specific authorization policy (M2B-B05 & Mission 05 §6).

    Never grants permission solely because `query_decision` is SUSTAINED; enforces layer guards,
    quarantine non-promotion, DAG acyclicity, and operation-specific semantic criteria.
    """
    if write_autonomy_enabled:
        raise ThothError(
            ThothErrorCode.POLICY_403,
            "WRITE_AUTONOMY_FORBIDDEN_IN_V01",
            "write_autonomy_enabled must remain False in v0.1 (D-020).",
        )

    if target_layer == TargetLayer.PROCEDURAL.value:
        return AuthorizationEvaluation(False, "PROCEDURAL_READ_ONLY")
    if target_layer == TargetLayer.EPISODIC.value:
        return AuthorizationEvaluation(False, "EPISODIC_BLOCKED_UNTIL_P_EPI_01")
    if target_layer != TargetLayer.SEMANTIC.value:
        return AuthorizationEvaluation(False, "UNSUPPORTED_TARGET_LAYER")

    try:
        op_enum = MemoryWriteOperation(operation)
    except ValueError:
        return AuthorizationEvaluation(False, "UNSUPPORTED_WRITE_OPERATION")

    if op_enum == MemoryWriteOperation.REGISTER_SOURCE:
        if not frozen_payload.get("source_id") or not frozen_payload.get("license_spdx"):
            return AuthorizationEvaluation(False, "INCOMPLETE_SOURCE_METADATA")
        return AuthorizationEvaluation(True, "REGISTER_SOURCE_POLICY_OK")

    if op_enum == MemoryWriteOperation.UPDATE_SOURCE_STATUS:
        sid = frozen_payload.get("source_id")
        if sid not in snapshot.sources:
            return AuthorizationEvaluation(False, "UNKNOWN_SOURCE_ID")
        return AuthorizationEvaluation(True, "UPDATE_SOURCE_STATUS_POLICY_OK")

    if op_enum == MemoryWriteOperation.APPEND_CLAIM:
        if frozen_payload.get("quarantine_state") == QuarantineState.UNVERIFIED_PROPOSAL.value:
            return AuthorizationEvaluation(False, "QUARANTINE_PROPOSAL_PROMOTION_FORBIDDEN")
        origin_sid = frozen_payload.get("origin_source_id")
        src = snapshot.sources.get(origin_sid)
        if src is None or src.status != SourceStatus.ACTIVE:
            return AuthorizationEvaluation(False, "ORIGIN_SOURCE_INACTIVE_OR_MISSING")
        if src.reliability_tier == ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE:
            return AuthorizationEvaluation(False, "TIER_0_SOURCE_CANNOT_PROMOTE_CLAIM")
        return AuthorizationEvaluation(True, "APPEND_CLAIM_POLICY_OK")

    if op_enum == MemoryWriteOperation.APPEND_EVIDENCE:
        if frozen_payload.get("stance") not in (EvidenceStance.SUPPORTS.value, EvidenceStance.CONTESTS.value):
            return AuthorizationEvaluation(False, "INVALID_DIRECT_EVIDENCE_STANCE")
        if frozen_payload.get("intrinsic_status") != IntrinsicEvidenceStatus.ASSERTED_ACTIVE.value:
            return AuthorizationEvaluation(False, "INVALID_INITIAL_INTRINSIC_STATUS")
        if frozen_payload.get("quarantine_state") != QuarantineState.NONE.value:
            return AuthorizationEvaluation(False, "QUARANTINED_EVIDENCE_FORBIDDEN")
        src = snapshot.sources.get(frozen_payload.get("source_id"))
        if src is None or src.status != SourceStatus.ACTIVE or src.reliability_tier == ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE:
            return AuthorizationEvaluation(False, "SOURCE_INELEGIBLE_FOR_DIRECT_EVIDENCE")
        if frozen_payload.get("claim_id") not in snapshot.claims:
            return AuthorizationEvaluation(False, "TARGET_CLAIM_NOT_FOUND")
        return AuthorizationEvaluation(True, "APPEND_EVIDENCE_POLICY_OK")

    if op_enum == MemoryWriteOperation.APPEND_UNDERCUT:
        if frozen_payload.get("stance") != EvidenceStance.UNDERCUTS.value or frozen_payload.get("claim_id") is not None:
            return AuthorizationEvaluation(False, "INVALID_UNDERCUT_CONTRACT")
        if frozen_payload.get("intrinsic_status") != IntrinsicEvidenceStatus.ASSERTED_ACTIVE.value:
            return AuthorizationEvaluation(False, "INVALID_INITIAL_INTRINSIC_STATUS")
        if frozen_payload.get("quarantine_state") != QuarantineState.NONE.value:
            return AuthorizationEvaluation(False, "QUARANTINED_UNDERCUT_FORBIDDEN")
        src = snapshot.sources.get(frozen_payload.get("source_id"))
        if src is None or src.status != SourceStatus.ACTIVE or src.reliability_tier == ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE:
            return AuthorizationEvaluation(False, "SOURCE_INELEGIBLE_FOR_UNDERCUT")
        tev = frozen_payload.get("target_evidence_id")
        tjust = frozen_payload.get("target_justification_id")
        if (tev is None) == (tjust is None):
            return AuthorizationEvaluation(False, "UNDERCUT_TARGET_XOR_VIOLATION")
        raw_sc = frozen_payload.get("scope") or {}
        try:
            u_scope = ScopeRecord.from_raw(
                domain=raw_sc["domain"],
                qualifiers=raw_sc["qualifiers"],
                valid_from=raw_sc["valid_from"],
                valid_to=raw_sc.get("valid_to"),
            )
        except Exception:
            return AuthorizationEvaluation(False, "INVALID_UNDERCUT_SCOPE")
        if tev is not None:
            target_ev = snapshot.evidences.get(tev)
            if target_ev is None or target_ev.stance == EvidenceStance.UNDERCUTS:
                return AuthorizationEvaluation(False, "INVALID_OR_NESTED_UNDERCUT_TARGET")
            target_scope = target_ev.scope
        else:
            target_j = snapshot.justifications.get(tjust)
            if target_j is None:
                return AuthorizationEvaluation(False, "TARGET_JUSTIFICATION_NOT_FOUND")
            target_scope = target_j.scope
        if not u_scope.same_domain_and_qualifiers(target_scope):
            return AuthorizationEvaluation(False, "UNDERCUT_SCOPE_DOMAIN_MISMATCH")
        if not scopes_temporally_overlap(u_scope.start_dt, u_scope.end_dt, target_scope.start_dt, target_scope.end_dt):
            return AuthorizationEvaluation(False, "UNDERCUT_OUT_OF_TARGET_SCOPE")
        return AuthorizationEvaluation(True, "APPEND_UNDERCUT_POLICY_OK")

    if op_enum == MemoryWriteOperation.APPEND_JUSTIFICATION:
        if frozen_payload.get("intrinsic_status") != IntrinsicJustificationStatus.ASSERTED_ACTIVE.value:
            return AuthorizationEvaluation(False, "INVALID_INITIAL_INTRINSIC_STATUS")
        tc = snapshot.claims.get(frozen_payload.get("target_claim_id"))
        if tc is None or tc.quarantine_state != QuarantineState.NONE:
            return AuthorizationEvaluation(False, "TARGET_CLAIM_MISSING_OR_QUARANTINED")
        prems = frozen_payload.get("in_premises") or []
        if not prems:
            return AuthorizationEvaluation(False, "EMPTY_JUSTIFICATION_PREMISES")
        existing_edges = [
            SlotEdge(p.proposition_key, j.target_proposition_key, j.justification_id)
            for j in snapshot.justifications.values()
            if j.intrinsic_status == IntrinsicJustificationStatus.ASSERTED_ACTIVE
            for p in j.in_premises
        ]
        try:
            check_incremental_justification_acyclic(
                existing_edges=existing_edges,
                premise_slots=[p["proposition_key"] for p in prems],
                target_slot=frozen_payload["target_proposition_key"],
                justification_id=frozen_payload.get("justification_id"),
            )
        except ThothError:
            return AuthorizationEvaluation(False, "SLOT_DAG_CYCLE_OR_REFLEXIVE_FORBIDDEN")
        return AuthorizationEvaluation(True, "APPEND_JUSTIFICATION_POLICY_OK")

    if op_enum == MemoryWriteOperation.APPEND_CONFLICT:
        return _authorize_append_conflict(
            frozen_payload=frozen_payload,
            snapshot=snapshot,
            query_decision=query_decision,
            detected_conflicts=detected_conflicts,
        )

    if op_enum == MemoryWriteOperation.APPEND_RETRACTION:
        tkind = frozen_payload.get("target_kind")
        tid = frozen_payload.get("target_id")
        if tkind == "EVIDENCE" and tid in snapshot.evidences:
            return AuthorizationEvaluation(True, "APPEND_RETRACTION_POLICY_OK")
        if tkind == "JUSTIFICATION" and tid in snapshot.justifications:
            return AuthorizationEvaluation(True, "APPEND_RETRACTION_POLICY_OK")
        return AuthorizationEvaluation(False, "RETRACTION_TARGET_NOT_FOUND")

    if op_enum == MemoryWriteOperation.REACTIVATE_JUSTIFICATION:
        jid = frozen_payload.get("justification_id")
        j_rec = snapshot.justifications.get(jid)
        if j_rec is None:
            return AuthorizationEvaluation(False, "JUSTIFICATION_NOT_FOUND")
        existing_edges = [
            SlotEdge(p.proposition_key, j.target_proposition_key, j.justification_id)
            for j in snapshot.justifications.values()
            if j.intrinsic_status == IntrinsicJustificationStatus.ASSERTED_ACTIVE and j.justification_id != jid
            for p in j.in_premises
        ]
        try:
            check_incremental_justification_acyclic(
                existing_edges=existing_edges,
                premise_slots=[p.proposition_key for p in j_rec.in_premises],
                target_slot=j_rec.target_proposition_key,
                justification_id=jid,
            )
        except ThothError:
            return AuthorizationEvaluation(False, "REACTIVATION_WOULD_CLOSE_SLOT_CYCLE")
        return AuthorizationEvaluation(True, "REACTIVATE_JUSTIFICATION_POLICY_OK")

    return AuthorizationEvaluation(False, "UNSUPPORTED_WRITE_OPERATION")


class ThothCognitiveEngine:
    """Pure-CPU, read-only, deterministic facade for THOTH.ai M2-B Cognitive Architecture."""

    def __init__(
        self,
        *,
        positive_rules_bundle: dict[str, Any] | None = None,
        schema_registry: ThothSchemaRegistry | None = None,
        write_autonomy_enabled: bool = False,
        engine_version: str = ENGINE_VERSION,
        contract_version: str = CONTRACT_VERSION,
    ) -> None:
        if write_autonomy_enabled:
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "WRITE_AUTONOMY_FORBIDDEN_IN_V01",
                "THOTH Cognitive Engine enforces write_autonomy_enabled == False in v0.1 (D-020).",
            )
        self.write_autonomy_enabled = False
        self.engine_version = engine_version
        self.contract_version = contract_version
        self.schema_registry = schema_registry or ThothSchemaRegistry()

        # INF-T10 static boot validation of declarative rule bundle via M1.2 validator
        if positive_rules_bundle is None:
            self.rule_bundle: dict[str, Any] = {
                "bundle_version": "positive-rules-v0.1.0-draft",
                "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
                "forbid_out_premises": True,
                "acyclic_slot_dag_required": True,
                "forbid_reflexive_slot_edges": True,
                "rules": [],
            }
        else:
            # Deep-copy via JCS round-trip so external mutation cannot corrupt validated bundle
            self.rule_bundle = loads_strict_json(canonicalize_jcs(positive_rules_bundle))
        validate_static_rule_bundle(self.rule_bundle, registry=self.schema_registry)
        self.rule_bundle_version = str(self.rule_bundle["bundle_version"])

    def load_snapshot(self, db_path: Path | str, *, busy_timeout_ms: int = 5000) -> CognitiveGraphSnapshot:
        """Load a consistent transactional read-only snapshot from M1.2 SQLite memory."""
        return load_transactional_snapshot(db_path, busy_timeout_ms=busy_timeout_ms)

    def evaluate_query(
        self,
        *,
        snapshot: CognitiveGraphSnapshot,
        proposition_key: str,
        query_start_utc: str,
        query_end_utc: str,
        query_target: QueryTargetSpec | None = None,
        use_memoization: bool = True,
        timeout_ms: int | None = None,
        telemetry: OperationTelemetry | None = None,
        validate_json_schema: bool = False,
    ) -> QueryDecisionModel:
        """Evaluate a proposition over [query_start_utc, query_end_utc) on an immutable snapshot."""
        deadline = self._make_deadline(timeout_ms)
        qi = QueryIntervalRecord.from_utc(query_start_utc, query_end_utc)
        decision = evaluate_temporal_query(
            snapshot=snapshot,
            proposition_key=proposition_key,
            query_interval=qi,
            query_target=query_target,
            use_memoization=use_memoization,
            telemetry=telemetry,
            deadline_monotonic=deadline,
        )
        if validate_json_schema:
            self.schema_registry.validate(
                "query_decision.schema.json",
                decision.model_dump(mode="json"),
                "QueryDecision",
            )
        return decision

    def evaluate_identifiability(
        self,
        *,
        model: FiniteObservationModel,
        observed_output: dict[str, Any],
        max_hypotheses: int,
        timeout_ms: int | None = None,
        validate_json_schema: bool = False,
    ) -> IdentifiabilityDecisionModel:
        """Evaluate finite canonical identifiability (REV7.1 §5)."""
        deadline = self._make_deadline(timeout_ms)
        decision = evaluate_identifiability(
            model=model,
            observed_output=observed_output,
            max_hypotheses=max_hypotheses,
            deadline_monotonic=deadline,
        )
        if validate_json_schema:
            self.schema_registry.validate(
                "query_decision.schema.json",
                decision.model_dump(mode="json"),
                "IdentifiabilityDecision",
            )
        return decision

    def evaluate_and_attest_write(
        self,
        *,
        snapshot: CognitiveGraphSnapshot,
        proposition_key: str,
        query_start_utc: str,
        query_end_utc: str,
        operation: str,
        target_layer: str,
        payload: dict[str, Any],
        hmac_key: HmacKeyRecord,
        request_id: str,
        idempotency_key: str,
        nonce: str,
        query_target: QueryTargetSpec | None = None,
        validation_decision_id: str | None = None,
        now_utc: datetime | None = None,
        ttl_seconds: int = 30,
        timeout_ms: int = 5000,
        validate_json_schema: bool = True,
    ) -> tuple[ValidationDecisionResponseModel, dict[str, Any], AuthorizationEvaluation]:
        """Evaluate query + operation-specific write authorization policy and emit HMAC-SHA256 attestation.

        Returns `(ValidationDecisionResponseModel, immutable_payload_copy, AuthorizationEvaluation)`:
          - Deep-copies `payload` via canonical JCS round-trip BEFORE policy/digest/signing (Mission 05 §6).
          - Calls exact M1.2 `compute_canonical_write_digest(contract_version=..., target_layer=..., operation=..., payload=...)`.
          - Calls exact M1.2 `sign_decision_attestation(...)` WITHOUT passing `issuer`/`audience`.
        """
        # 1. Freeze payload immediately via strict JCS round-trip to prevent concurrent TOCTOU mutation
        frozen_payload: dict[str, Any] = loads_strict_json(canonicalize_jcs(payload))
        if not isinstance(frozen_payload, dict):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_WRITE_PAYLOAD",
                "Write payload must be a JSON object.",
            )

        # 2. Evaluate QueryDecision + internal canonical DetectedSliceConflict records on SAME snapshot (DEV7-B01)
        deadline = self._make_deadline(timeout_ms)
        qi = QueryIntervalRecord.from_utc(query_start_utc, query_end_utc)
        query_decision, detected_conflicts = evaluate_temporal_query_detailed(
            snapshot=snapshot,
            proposition_key=proposition_key,
            query_interval=qi,
            query_target=query_target,
            deadline_monotonic=deadline,
        )
        if validate_json_schema:
            self.schema_registry.validate(
                "query_decision.schema.json",
                query_decision.model_dump(mode="json"),
                "QueryDecision",
            )

        # 3. Evaluate operation-specific authorization policy (NEVER blind SUSTAINED -> permit!)
        auth_eval = evaluate_operation_write_authorization(
            operation=operation,
            target_layer=target_layer,
            frozen_payload=frozen_payload,
            snapshot=snapshot,
            query_decision=query_decision,
            detected_conflicts=detected_conflicts,
            write_autonomy_enabled=self.write_autonomy_enabled,
        )

        # 4. Compute exact operation-bound digest using immutable M1.2 API (M2B-B05)
        canonical_payload_sha256 = compute_canonical_write_digest(
            contract_version=self.contract_version,
            target_layer=target_layer,
            operation=operation,
            payload=frozen_payload,
        )

        vd_id = validation_decision_id or f"vd-{uuid.uuid4().hex[:16]}"
        issued_dt = now_utc or datetime.now(timezone.utc)

        # 5. Sign decision_attestation using exact M1.2 API (issuer & audience are internal constants — §6!)
        att_dict = sign_decision_attestation(
            key=hmac_key,
            validation_decision_id=vd_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            nonce=nonce,
            target_layer=target_layer,
            semantic_write_permitted=auth_eval.semantic_write_permitted,
            observed_head_event_seq=snapshot.head.head_event_seq,
            observed_head_event_sha256=snapshot.head.head_event_sha256,
            canonical_payload_sha256=canonical_payload_sha256,
            issued_at_utc=issued_dt,
            ttl_seconds=ttl_seconds,
        )

        envelope = EnvelopeModel(
            contract_version=self.contract_version,
            request_id=request_id,
            idempotency_key=idempotency_key,
            source_component="thoth.cognitive",
            target_component="thoth.memory.write_policy",
            timestamp_utc=format_utc_rfc3339(issued_dt),
            timeout_ms=timeout_ms,
            idempotent_replay=False,
        )

        response = ValidationDecisionResponseModel(
            envelope=envelope,
            status="OK",
            payload=ValidationDecisionPayloadModel(
                validation_decision_id=vd_id,
                engine_version=self.engine_version,
                rule_bundle_version=self.rule_bundle_version,
                decision_attestation=DecisionAttestationModel.model_validate(att_dict),
                query_decision=query_decision,
            ),
            extensions={},
        )

        if validate_json_schema:
            self.schema_registry.validate(
                "query_decision.schema.json",
                response.model_dump(mode="json"),
                "ValidationDecisionResponse",
            )

        return response, frozen_payload, auth_eval

    @staticmethod
    def _make_deadline(timeout_ms: int | None) -> float | None:
        if timeout_ms is None:
            return None
        if type(timeout_ms) is not int or timeout_ms < 1 or timeout_ms > 300000:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_TIMEOUT_MS",
                f"timeout_ms must be in 1..300000, got {timeout_ms!r}.",
            )
        return time.monotonic() + (timeout_ms / 1000.0)
