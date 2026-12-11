"""THOTH.ai Pydantic v2 Executable Contract Models (0.7.0-draft, M1-B & M1-F).

Private & Proprietary (D-019).
Enforces both structural validation AND cross-field semantic invariants that
JSON Schema alone cannot express (reduced rationals, valid_from < valid_to,
qualifier normalization anti-collision, UNDERCUTS strict separation, total
decision table alignment, mirrored Ed25519 rollback fields, and reflexive
slot dependency rejection).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator, model_validator

from thoth_memory.thoth_norm_v1 import (
    normalize_qualifiers,
    parse_strict_utc_rfc3339,
    validate_positive_temporal_interval,
    validate_rational_interval_wire,
)
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.schema_registry import negotiate_contract_version


class ValueDomainType(StrEnum):
    BOOLEAN = "BOOLEAN"
    EXCLUSIVE_ENUM = "EXCLUSIVE_ENUM"
    NUMERIC_INTERVAL = "NUMERIC_INTERVAL"
    FREE_TEXT = "FREE_TEXT"


class FdeValue(StrEnum):
    T = "T"
    F = "F"
    B = "B"
    N = "N"


class QuarantineState(StrEnum):
    NONE = "NONE"
    UNVERIFIED_PROPOSAL = "UNVERIFIED_PROPOSAL"


class SlotConsistencyStatus(StrEnum):
    UNASSIGNED = "UNASSIGNED"
    REFUTED_ONLY = "REFUTED_ONLY"
    NEGATIONS_ONLY = "NEGATIONS_ONLY"
    CONSISTENT_UNIQUE = "CONSISTENT_UNIQUE"
    CONSISTENT_FEASIBLE_REGION = "CONSISTENT_FEASIBLE_REGION"
    CONFLICTING_VALUES = "CONFLICTING_VALUES"
    DOMAIN_EXHAUSTED_BY_NEGATIONS = "DOMAIN_EXHAUSTED_BY_NEGATIONS"
    CONFLICTING_AFFIRM_INTERVALS = "CONFLICTING_AFFIRM_INTERVALS"
    CONFLICTING_INTERVAL_NEGATION = "CONFLICTING_INTERVAL_NEGATION"


CONFLICTING_SLOT_STATUSES = frozenset(
    {
        SlotConsistencyStatus.CONFLICTING_VALUES,
        SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS,
        SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS,
        SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION,
    }
)


class DecisionStatus(StrEnum):
    SUSTAINED = "SUSTAINED"
    CONTESTED = "CONTESTED"
    QUARANTINED_PROPOSAL = "QUARANTINED_PROPOSAL"
    ABSTAINED_UNRESOLVED_CONFLICT = "ABSTAINED_UNRESOLVED_CONFLICT"
    ABSTAINED_INSUFFICIENT_EVIDENCE = "ABSTAINED_INSUFFICIENT_EVIDENCE"
    ABSTAINED_UNIDENTIFIABLE = "ABSTAINED_UNIDENTIFIABLE"
    ABSTAINED_IDENTIFIABILITY_UNPROVEN = "ABSTAINED_IDENTIFIABILITY_UNPROVEN"


class OverallDecisionStatus(StrEnum):
    SUSTAINED = "SUSTAINED"
    CONTESTED = "CONTESTED"
    QUARANTINED_PROPOSAL = "QUARANTINED_PROPOSAL"
    ABSTAINED_UNRESOLVED_CONFLICT = "ABSTAINED_UNRESOLVED_CONFLICT"
    ABSTAINED_INSUFFICIENT_EVIDENCE = "ABSTAINED_INSUFFICIENT_EVIDENCE"
    ABSTAINED_UNIDENTIFIABLE = "ABSTAINED_UNIDENTIFIABLE"
    ABSTAINED_IDENTIFIABILITY_UNPROVEN = "ABSTAINED_IDENTIFIABILITY_UNPROVEN"
    TEMPORALLY_SEGMENTED = "TEMPORALLY_SEGMENTED"


class OverallProvenanceStatus(StrEnum):
    PROVENANCE_UNIFORM = "PROVENANCE_UNIFORM"
    PROVENANCE_SEGMENTED = "PROVENANCE_SEGMENTED"


class EffectiveEvidenceStatus(StrEnum):
    EFFECTIVE_ACTIVE = "EFFECTIVE_ACTIVE"
    EFFECTIVE_UNDERCUT = "EFFECTIVE_UNDERCUT"
    RETRACTED = "RETRACTED"
    SOURCE_INVALIDATED = "SOURCE_INVALIDATED"
    NOT_IN_SCOPE = "NOT_IN_SCOPE"


class UndercutterStatus(StrEnum):
    NOT_IN_SCOPE = "NOT_IN_SCOPE"
    QUARANTINED_INELEGIBLE = "QUARANTINED_INELEGIBLE"
    RETRACTED = "RETRACTED"
    SOURCE_INVALIDATED = "SOURCE_INVALIDATED"
    EFFECTIVE_ACTIVE_UNDERCUT = "EFFECTIVE_ACTIVE_UNDERCUT"


class EvidenceStance(StrEnum):
    SUPPORTS = "SUPPORTS"
    CONTESTS = "CONTESTS"
    UNDERCUTS = "UNDERCUTS"


class ClaimPolarity(StrEnum):
    AFFIRM = "AFFIRM"
    NEGATE = "NEGATE"


class ClaimLifecycleStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"
    RETRACTED = "RETRACTED"


class IntrinsicEvidenceStatus(StrEnum):
    ASSERTED_ACTIVE = "ASSERTED_ACTIVE"
    RETRACTED_BY_SOURCE = "RETRACTED_BY_SOURCE"


class IntrinsicJustificationStatus(StrEnum):
    ASSERTED_ACTIVE = "ASSERTED_ACTIVE"
    RETRACTED_BY_RULE_REVOCATION = "RETRACTED_BY_RULE_REVOCATION"


class ConflictType(StrEnum):
    DIRECT_POLARITY = "DIRECT_POLARITY"
    EXCLUSIVE_VALUE_MISMATCH = "EXCLUSIVE_VALUE_MISMATCH"
    EXCLUSIVE_DOMAIN_EXHAUSTED = "EXCLUSIVE_DOMAIN_EXHAUSTED"
    DISJOINT_NUMERIC_INTERVAL = "DISJOINT_NUMERIC_INTERVAL"
    INTERVAL_NEGATION_CONTRADICTION = "INTERVAL_NEGATION_CONTRADICTION"


class ReliabilityTier(StrEnum):
    TIER_1_VERIFIED_PRIMARY = "TIER_1_VERIFIED_PRIMARY"
    TIER_2_CORROBORATED = "TIER_2_CORROBORATED"
    TIER_3_UNVERIFIED_EXTERNAL = "TIER_3_UNVERIFIED_EXTERNAL"
    TIER_0_PROPOSAL_QUARANTINE = "TIER_0_PROPOSAL_QUARANTINE"


class SourceStatus(StrEnum):
    ACTIVE = "ACTIVE"
    COMPROMISED = "COMPROMISED"
    REVOKED = "REVOKED"


class TargetLayer(StrEnum):
    WORKING = "WORKING"
    EPISODIC = "EPISODIC"
    SEMANTIC = "SEMANTIC"
    PROCEDURAL = "PROCEDURAL"


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class RationalIntervalModel(StrictBaseModel):
    low_exact: str
    low_closed: StrictBool
    high_exact: str
    high_closed: StrictBool
    unit_si: str | None = None

    @model_validator(mode="after")
    def _validate_interval(self) -> RationalIntervalModel:
        validate_rational_interval_wire(
            self.low_exact, self.low_closed, self.high_exact, self.high_closed
        )
        return self


class ScopeModel(StrictBaseModel):
    domain: str = Field(min_length=1)
    qualifiers: dict[str, str] = Field(default_factory=dict)
    valid_from: str
    valid_to: str | None = None

    @model_validator(mode="after")
    def _validate_scope(self) -> ScopeModel:
        validate_positive_temporal_interval(self.valid_from, self.valid_to)
        normalize_qualifiers(self.qualifiers)
        return self


class QueryIntervalModel(StrictBaseModel):
    start_utc: str
    end_utc: str

    @model_validator(mode="after")
    def _validate_interval(self) -> QueryIntervalModel:
        validate_positive_temporal_interval(self.start_utc, self.end_utc)
        return self


class EnvelopeModel(StrictBaseModel):
    contract_version: str
    request_id: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)
    source_component: str = Field(min_length=1)
    target_component: str = Field(min_length=1)
    timestamp_utc: str
    timeout_ms: StrictInt = Field(ge=1, le=300000)
    idempotent_replay: StrictBool | None = None

    @field_validator("contract_version")
    @classmethod
    def _check_version(cls, v: str) -> str:
        negotiate_contract_version(v, "0.7.0-draft")
        return v

    @field_validator("timestamp_utc")
    @classmethod
    def _check_ts(cls, v: str) -> str:
        parse_strict_utc_rfc3339(v, "timestamp_utc")
        return v


class EvidenceModel(StrictBaseModel):
    evidence_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    stance: EvidenceStance
    claim_id: str | None = None
    target_evidence_id: str | None = None
    target_justification_id: str | None = None
    evidence_kind: str = Field(min_length=1)
    strength_class: str = Field(min_length=1)
    scope: ScopeModel
    method: str = Field(min_length=1)
    excerpt_or_payload_hash: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    rationale: str = Field(min_length=1)
    quarantine_state: QuarantineState
    intrinsic_status: IntrinsicEvidenceStatus
    created_at_utc: str

    @field_validator("created_at_utc")
    @classmethod
    def _check_created(cls, v: str) -> str:
        parse_strict_utc_rfc3339(v, "created_at_utc")
        return v

    @model_validator(mode="after")
    def _check_stance_invariants(self) -> EvidenceModel:
        if self.stance == EvidenceStance.UNDERCUTS:
            if self.claim_id is not None:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "UNDERCUT_MUST_HAVE_NULL_CLAIM_ID",
                    "Evidence with stance=UNDERCUTS MUST have claim_id=null (ACH-02).",
                )
            has_ev = self.target_evidence_id is not None
            has_just = self.target_justification_id is not None
            if has_ev == has_just:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_UNDERCUT_TARGET_XOR",
                    "UNDERCUTS requires exactly one of target_evidence_id or target_justification_id.",
                )
            if self.target_evidence_id == self.evidence_id:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "SELF_UNDERCUT_FORBIDDEN",
                    "An undercutter cannot target itself.",
                )
        else:
            if not self.claim_id:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "DIRECT_EVIDENCE_REQUIRES_CLAIM_ID",
                    "SUPPORTS/CONTESTS evidence requires non-null claim_id.",
                )
            if self.target_evidence_id is not None or self.target_justification_id is not None:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "DIRECT_EVIDENCE_FORBIDS_UNDERCUT_TARGETS",
                    "SUPPORTS/CONTESTS evidence must have null target_evidence_id and target_justification_id.",
                )
        return self


class JustificationPremiseModel(StrictBaseModel):
    proposition_key: str = Field(pattern=r"^pk1:[0-9a-f]{64}$")
    target_query_spec: dict[str, Any]
    required_polarity: ClaimPolarity


class JustificationModel(StrictBaseModel):
    justification_id: str = Field(min_length=1)
    target_claim_id: str = Field(min_length=1)
    target_proposition_key: str = Field(pattern=r"^pk1:[0-9a-f]{64}$")
    inference_id: str = Field(min_length=1)
    in_premises: list[JustificationPremiseModel] = Field(min_length=1)
    scope: ScopeModel
    evidence_ids: list[str] = Field(default_factory=list)
    rule_id: str = Field(min_length=1)
    rule_version: str = Field(min_length=1)
    intrinsic_status: IntrinsicJustificationStatus

    @model_validator(mode="after")
    def _reject_reflexive_slot_dependency(self) -> JustificationModel:
        for prem in self.in_premises:
            if prem.proposition_key == self.target_proposition_key:
                raise ThothError(
                    ThothErrorCode.CYCLE_422,
                    "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN",
                    f"Justification {self.justification_id!r} references its own target slot "
                    f"{self.target_proposition_key!r} (M1-F Addendum INV-INF-01).",
                )
        return self


class UndercutterRecordModel(StrictBaseModel):
    undercutter_id: str = Field(min_length=1)
    undercutter_status: UndercutterStatus
    target_evidence_id: str | None = None
    target_justification_id: str | None = None
    source_id: str = Field(min_length=1)
    scope: ScopeModel
    quarantine_state: QuarantineState

    @model_validator(mode="after")
    def _check_target_xor(self) -> UndercutterRecordModel:
        if (self.target_evidence_id is not None) == (self.target_justification_id is not None):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_UNDERCUT_TARGET_XOR",
                "UndercutterRecord requires exactly one of target_evidence_id or target_justification_id.",
            )
        return self


class FdeWitnessesModel(StrictBaseModel):
    positive_witness_claim_ids: list[str] = Field(default_factory=list)
    negative_witness_claim_ids: list[str] = Field(default_factory=list)


class ProvenanceTupleModel(StrictBaseModel):
    active_claim_ids: list[str]
    active_evidence_ids: list[str]
    active_justification_ids: list[str]
    active_source_ids: list[str]
    evidence_state: dict[str, EffectiveEvidenceStatus]
    active_undercutter_ids: list[str]
    undercutter_records: list[UndercutterRecordModel]
    fde_witnesses: FdeWitnessesModel

    @model_validator(mode="after")
    def _check_undercutter_separation(self) -> ProvenanceTupleModel:
        uc_ids = set(self.active_undercutter_ids) | {r.undercutter_id for r in self.undercutter_records}
        overlap_ev = uc_ids & set(self.active_evidence_ids)
        overlap_st = uc_ids & set(self.evidence_state.keys())
        if overlap_ev or overlap_st:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "UNDERCUTTER_MIXED_INTO_DIRECT_EVIDENCE",
                "Undercutter IDs MUST remain strictly separated from active_evidence_ids and evidence_state (REV7.1-N2).",
            )
        rec_active = sorted(
            r.undercutter_id
            for r in self.undercutter_records
            if r.undercutter_status == UndercutterStatus.EFFECTIVE_ACTIVE_UNDERCUT
        )
        if sorted(self.active_undercutter_ids) != rec_active:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "UNDERCUTTER_PROVENANCE_MISMATCH",
                "active_undercutter_ids must match undercutter_records with EFFECTIVE_ACTIVE_UNDERCUT.",
            )
        return self


class PropositionSliceModel(StrictBaseModel):
    segment_start_utc: str
    segment_end_utc: str
    raw_fde_value: FdeValue
    quarantine_state: QuarantineState
    slot_consistency_status: SlotConsistencyStatus
    feasible_region_exact: list[RationalIntervalModel] | None = None
    decision_status: DecisionStatus
    open_conflict_ids: list[str]
    provenance_tuple: ProvenanceTupleModel
    preferred_hypothesis: None = None

    @model_validator(mode="after")
    def _check_slice_semantics(self) -> PropositionSliceModel:
        validate_positive_temporal_interval(self.segment_start_utc, self.segment_end_utc)
        # ACH-04: UNASSIGNED slice cannot claim active claims/evidences
        if self.slot_consistency_status == SlotConsistencyStatus.UNASSIGNED:
            if self.provenance_tuple.active_claim_ids or self.provenance_tuple.active_evidence_ids:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "UNASSIGNED_SLICE_HAS_ACTIVE_IDS",
                    "UNASSIGNED slice must not carry active_claim_ids or active_evidence_ids (ACH-04).",
                )
        # ACH-06 / REV7.1-N1: Total decision table alignment (non-identifiability statuses)
        if self.decision_status not in (
            DecisionStatus.ABSTAINED_UNIDENTIFIABLE,
            DecisionStatus.ABSTAINED_IDENTIFIABILITY_UNPROVEN,
        ):
            has_conflict = (
                self.raw_fde_value == FdeValue.B
                or len(self.open_conflict_ids) > 0
                or self.slot_consistency_status in CONFLICTING_SLOT_STATUSES
            )
            if has_conflict:
                expected = DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
            elif self.raw_fde_value == FdeValue.T:
                expected = DecisionStatus.SUSTAINED
            elif self.raw_fde_value == FdeValue.F:
                expected = DecisionStatus.CONTESTED
            elif self.quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL:
                expected = DecisionStatus.QUARANTINED_PROPOSAL
            else:
                expected = DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
            if self.decision_status != expected:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "DECISION_STATUS_TABLE_VIOLATION",
                    f"Slice decision_status={self.decision_status} contradicts §4.4 total table (expected {expected}).",
                )
        return self


class QueryDecisionModel(StrictBaseModel):
    proposition_key: str = Field(pattern=r"^pk1:[0-9a-f]{64}$")
    query_interval: QueryIntervalModel
    overall_decision_status: OverallDecisionStatus
    overall_provenance_status: OverallProvenanceStatus
    slices: list[PropositionSliceModel] = Field(min_length=1)
    extensions: dict[str, Any] = Field(default_factory=dict)


class DecisionAttestationModel(StrictBaseModel):
    alg: Literal["HMAC-SHA256"]
    key_id: str = Field(min_length=1)
    issuer: Literal["thoth.cognitive"]
    audience: Literal["thoth.memory.write_policy"]
    validation_decision_id: str = Field(min_length=1)
    request_id: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)
    nonce: str = Field(min_length=8)
    issued_at_utc: str
    expires_at_utc: str
    target_layer: TargetLayer
    semantic_write_permitted: StrictBool
    observed_head_event_seq: StrictInt = Field(ge=0)
    observed_head_event_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    canonical_payload_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    attestation_mac: str = Field(pattern=r"^[0-9a-fA-F]{64}$")

    @field_validator("issued_at_utc", "expires_at_utc")
    @classmethod
    def _check_ts(cls, v: str) -> str:
        parse_strict_utc_rfc3339(v)
        return v


class ValidationDecisionPayloadModel(StrictBaseModel):
    validation_decision_id: str = Field(min_length=1)
    engine_version: str = Field(min_length=1)
    rule_bundle_version: str = Field(min_length=1)
    decision_attestation: DecisionAttestationModel
    query_decision: QueryDecisionModel


class ValidationDecisionResponseModel(StrictBaseModel):
    envelope: EnvelopeModel
    status: Literal["OK", "ERROR"]
    payload: ValidationDecisionPayloadModel
    extensions: dict[str, Any] = Field(default_factory=dict)


class ObservationModelRefModel(StrictBaseModel):
    model_id: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    admissibility_basis: str = Field(min_length=1)
    enumeration_order_spec: str = Field(min_length=1)
    max_hypotheses: StrictInt = Field(ge=1)
    enumeration_complete: StrictBool
    evaluated_hypothesis_count: StrictInt = Field(ge=0)
    observed_consistent_count: StrictInt = Field(ge=0)
    observed_distinct_answer_count: StrictInt = Field(ge=0)
    total_consistent_hypothesis_count: StrictInt | None = Field(default=None, ge=0)
    total_distinct_query_answer_count: StrictInt | None = Field(default=None, ge=0)
    observation_set_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    observed_output: dict[str, Any]
    divergent_witness_hypotheses: list[dict[str, Any]]
    divergent_query_values: list[Any]
    missing_discriminating_observation: str | None = None

    @model_validator(mode="after")
    def _check_counters(self) -> ObservationModelRefModel:
        if self.evaluated_hypothesis_count > self.max_hypotheses:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "EVALUATED_EXCEEDS_MAX_HYPOTHESES",
                "evaluated_hypothesis_count cannot exceed max_hypotheses.",
            )
        if self.observed_consistent_count > self.evaluated_hypothesis_count:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "OBSERVED_EXCEEDS_EVALUATED",
                "observed_consistent_count cannot exceed evaluated_hypothesis_count.",
            )
        if not self.enumeration_complete:
            if (
                self.total_consistent_hypothesis_count is not None
                or self.total_distinct_query_answer_count is not None
            ):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INCOMPLETE_ENUMERATION_NON_NULL_TOTALS",
                    "total_* counts MUST be null when enumeration_complete is false (ACH-07).",
                )
        else:
            if (
                self.total_consistent_hypothesis_count is None
                or self.total_distinct_query_answer_count is None
            ):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "COMPLETE_ENUMERATION_NULL_TOTALS",
                    "total_* counts MUST be integers when enumeration_complete is true (ACH-07).",
                )
        return self


class IdentifiabilityDecisionModel(StrictBaseModel):
    query_target: str = Field(min_length=1)
    decision_status: DecisionStatus
    observation_model_ref: ObservationModelRefModel
    extensions: dict[str, Any] = Field(default_factory=dict)


class OwnerRollbackAuthorizationModel(StrictBaseModel):
    alg: Literal["Ed25519"]
    owner_key_id: str = Field(min_length=1)
    operation: Literal["ROLLBACK_CHECKPOINT_SWITCH"]
    target_event_seq: StrictInt = Field(ge=0)
    allow_cross_branch_restore: StrictBool
    observed_head_event_seq: StrictInt = Field(ge=1)
    observed_head_event_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    nonce: str = Field(min_length=8)
    issued_at_utc: str
    expires_at_utc: str
    reason: str = Field(min_length=1)
    signature_hex: str = Field(pattern=r"^[0-9a-fA-F]{128}$")

    @field_validator("issued_at_utc", "expires_at_utc")
    @classmethod
    def _check_ts(cls, v: str) -> str:
        parse_strict_utc_rfc3339(v)
        return v

    @model_validator(mode="after")
    def _check_target_bounds(self) -> OwnerRollbackAuthorizationModel:
        if not (0 <= self.target_event_seq < self.observed_head_event_seq):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_ROLLBACK_TARGET",
                f"target_event_seq ({self.target_event_seq}) must satisfy 0 <= target < observed_head ({self.observed_head_event_seq}) (ACH-10).",
            )
        return self


class RollbackRequestModel(StrictBaseModel):
    operation: Literal["ROLLBACK_CHECKPOINT_SWITCH"]
    target_event_seq: StrictInt = Field(ge=0)
    allow_cross_branch_restore: StrictBool
    owner_rollback_authorization: OwnerRollbackAuthorizationModel
    extensions: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_mirrored_fields(self) -> RollbackRequestModel:
        auth = self.owner_rollback_authorization
        if (
            self.operation != auth.operation
            or self.target_event_seq != auth.target_event_seq
            or self.allow_cross_branch_restore != auth.allow_cross_branch_restore
        ):
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "UNSIGNED_FIELD_MISMATCH",
                "Mirrored rollback fields do not match signed owner_rollback_authorization (ACH-05).",
            )
        return self
