"""Immutable Domain Entities, Query Targets, Snapshot Structures, and Telemetry (M2-B Phase B1).

Private & Proprietary (D-019).
All snapshot entities are frozen/immutable so authorization, evaluation, and replay cannot
mutate persistent projections or in-flight cognitive inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    ConflictStatus,
    ConflictType,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    QuarantineState,
    ReliabilityTier,
    SourceStatus,
    ValueDomainType,
)

from thoth_cognitive.scope import ScopeRecord


def _freeze_json_value(value: Any) -> Any:
    """Deep-freeze JSON-like structures into hashable/immutable equivalents."""
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze_json_value(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_json_value(v) for v in value)
    return value


def unfreeze_json_value(value: Any) -> Any:
    """Convert frozen MappingProxyType/tuple back to plain JSON-serializable dict/list."""
    if isinstance(value, Mapping):
        return {k: unfreeze_json_value(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [unfreeze_json_value(v) for v in value]
    return value


@dataclass(slots=True)
class OperationTelemetry:
    """Opt-in deterministic counter for CPU profiling and complexity accounting (Mission 05 §7)."""

    rational_comparisons: int = 0
    heap_operations: int = 0
    cell_evaluations: int = 0
    greedy_cover_steps: int = 0
    dag_slot_visits: int = 0
    dag_edge_traversals: int = 0
    slice_evaluations: int = 0
    memo_hits: int = 0
    memo_misses: int = 0
    max_rational_bit_length: int = 0

    def record_bits(self, bit_len: int) -> None:
        if bit_len > self.max_rational_bit_length:
            self.max_rational_bit_length = bit_len

    def to_dict(self) -> dict[str, int]:
        return {
            "rational_comparisons": self.rational_comparisons,
            "heap_operations": self.heap_operations,
            "cell_evaluations": self.cell_evaluations,
            "greedy_cover_steps": self.greedy_cover_steps,
            "dag_slot_visits": self.dag_slot_visits,
            "dag_edge_traversals": self.dag_edge_traversals,
            "slice_evaluations": self.slice_evaluations,
            "memo_hits": self.memo_hits,
            "memo_misses": self.memo_misses,
            "max_rational_bit_length": self.max_rational_bit_length,
        }


@dataclass(frozen=True, slots=True)
class SourceRecord:
    source_id: str
    source_type: str
    name: str
    author_or_org: str
    uri_or_location: str
    acquired_at_utc: str
    license_spdx: str
    content_sha256: str
    independence_group_id: str
    reliability_tier: ReliabilityTier
    status: SourceStatus


@dataclass(frozen=True, slots=True)
class PropositionRecord:
    proposition_key: str
    subject_id: str
    predicate_id: str
    value_domain_type: ValueDomainType
    domain: str
    qualifiers: tuple[tuple[str, str], ...]
    domain_config: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class ClaimRecord:
    claim_id: str
    proposition_key: str
    polarity: ClaimPolarity
    object_value: Any
    scope: ScopeRecord
    origin_source_id: str
    origin_type: str
    quarantine_state: QuarantineState
    lifecycle_status: ClaimLifecycleStatus
    event_seq_created: int


@dataclass(frozen=True, slots=True)
class EvidenceRecord:
    evidence_id: str
    source_id: str
    stance: EvidenceStance
    claim_id: str | None
    target_evidence_id: str | None
    target_justification_id: str | None
    evidence_kind: str
    strength_class: str
    scope: ScopeRecord
    method: str
    excerpt_or_payload_hash: str
    rationale: str
    quarantine_state: QuarantineState
    intrinsic_status: IntrinsicEvidenceStatus
    created_at_utc: str
    event_seq_created: int


@dataclass(frozen=True, slots=True)
class PremiseSpec:
    proposition_key: str
    target_query_spec: Mapping[str, Any]
    required_polarity: ClaimPolarity


@dataclass(frozen=True, slots=True)
class JustificationRecord:
    justification_id: str
    target_claim_id: str
    target_proposition_key: str
    inference_id: str
    in_premises: tuple[PremiseSpec, ...]
    scope: ScopeRecord
    evidence_ids: tuple[str, ...]
    rule_id: str
    rule_version: str
    intrinsic_status: IntrinsicJustificationStatus
    event_seq_created: int


@dataclass(frozen=True, slots=True)
class ConflictRecord:
    conflict_id: str
    proposition_key: str
    conflicting_claim_ids: tuple[str, ...]
    conflict_type: ConflictType
    overlap_start_utc: str
    overlap_end_utc: str
    status: ConflictStatus
    opened_at_event_seq: int
    resolved_at_event_seq: int | None


@dataclass(frozen=True, slots=True)
class SnapshotHead:
    head_event_seq: int
    head_event_sha256: str
    epoch_id: int
    updated_at_utc: str


@dataclass(frozen=True, slots=True)
class QueryTargetSpec:
    """Canonical target specification for querying a slot (across all 4 domains)."""

    domain_type: ValueDomainType
    raw_spec: Mapping[str, Any]
    spec_hash: str

    @classmethod
    def for_boolean(cls) -> QueryTargetSpec:
        spec = {"domain_type": "BOOLEAN", "value": True}
        return cls(
            domain_type=ValueDomainType.BOOLEAN,
            raw_spec=_freeze_json_value(spec),
            spec_hash=sha256_jcs(spec),
        )

    @classmethod
    def for_free_text(cls, canonical_text: str) -> QueryTargetSpec:
        spec = {"domain_type": "FREE_TEXT", "canonical_text": canonical_text}
        return cls(
            domain_type=ValueDomainType.FREE_TEXT,
            raw_spec=_freeze_json_value(spec),
            spec_hash=sha256_jcs(spec),
        )

    @classmethod
    def for_enum_value(cls, value: str) -> QueryTargetSpec:
        if not isinstance(value, str) or not value:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                "EXCLUSIVE_ENUM query target requires a non-empty string value.",
            )
        spec = {"domain_type": "EXCLUSIVE_ENUM", "value": value}
        return cls(
            domain_type=ValueDomainType.EXCLUSIVE_ENUM,
            raw_spec=_freeze_json_value(spec),
            spec_hash=sha256_jcs(spec),
        )

    @classmethod
    def for_numeric_interval_wire(cls, interval_wire: dict[str, Any]) -> QueryTargetSpec:
        spec = {"domain_type": "NUMERIC_INTERVAL", "interval": interval_wire}
        return cls(
            domain_type=ValueDomainType.NUMERIC_INTERVAL,
            raw_spec=_freeze_json_value(spec),
            spec_hash=sha256_jcs(spec),
        )


@dataclass(frozen=True, slots=True)
class CognitiveGraphSnapshot:
    """Immutable point-in-time read-only view of ActivePath(head) (M2-B)."""

    head: SnapshotHead
    sources: Mapping[str, SourceRecord]
    propositions: Mapping[str, PropositionRecord]
    claims: Mapping[str, ClaimRecord]
    evidences: Mapping[str, EvidenceRecord]
    justifications: Mapping[str, JustificationRecord]
    conflicts: Mapping[str, ConflictRecord]
    claims_by_prop: Mapping[str, tuple[ClaimRecord, ...]] = field(repr=False)
    evidences_by_claim: Mapping[str, tuple[EvidenceRecord, ...]] = field(repr=False)
    undercutters_by_evidence: Mapping[str, tuple[EvidenceRecord, ...]] = field(repr=False)
    undercutters_by_justification: Mapping[str, tuple[EvidenceRecord, ...]] = field(repr=False)
    justifications_by_target_prop: Mapping[str, tuple[JustificationRecord, ...]] = field(repr=False)

    @classmethod
    def build(
        cls,
        *,
        head: SnapshotHead,
        sources: list[SourceRecord] | tuple[SourceRecord, ...],
        propositions: list[PropositionRecord] | tuple[PropositionRecord, ...],
        claims: list[ClaimRecord] | tuple[ClaimRecord, ...],
        evidences: list[EvidenceRecord] | tuple[EvidenceRecord, ...],
        justifications: list[JustificationRecord] | tuple[JustificationRecord, ...],
        conflicts: list[ConflictRecord] | tuple[ConflictRecord, ...] = (),
    ) -> CognitiveGraphSnapshot:
        """Build canonical, permutation-invariant indexed snapshot."""
        src_map = MappingProxyType({s.source_id: s for s in sorted(sources, key=lambda x: x.source_id)})
        prop_map = MappingProxyType(
            {p.proposition_key: p for p in sorted(propositions, key=lambda x: x.proposition_key)}
        )
        claim_sorted = sorted(claims, key=lambda x: x.claim_id)
        claim_map = MappingProxyType({c.claim_id: c for c in claim_sorted})
        ev_sorted = sorted(evidences, key=lambda x: x.evidence_id)
        ev_map = MappingProxyType({e.evidence_id: e for e in ev_sorted})
        just_sorted = sorted(justifications, key=lambda x: x.justification_id)
        just_map = MappingProxyType({j.justification_id: j for j in just_sorted})
        conf_map = MappingProxyType(
            {c.conflict_id: c for c in sorted(conflicts, key=lambda x: x.conflict_id)}
        )

        c_by_prop: dict[str, list[ClaimRecord]] = {}
        for c in claim_sorted:
            c_by_prop.setdefault(c.proposition_key, []).append(c)

        ev_by_claim: dict[str, list[EvidenceRecord]] = {}
        uc_by_ev: dict[str, list[EvidenceRecord]] = {}
        uc_by_just: dict[str, list[EvidenceRecord]] = {}
        for e in ev_sorted:
            if e.stance == EvidenceStance.UNDERCUTS:
                if e.claim_id is not None:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"UNDERCUTS evidence {e.evidence_id!r} has non-null claim_id={e.claim_id!r}.",
                    )
                if (e.target_evidence_id is None) == (e.target_justification_id is None):
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"UNDERCUTS evidence {e.evidence_id!r} must target exactly one evidence or justification.",
                    )
                if e.target_evidence_id is not None:
                    uc_by_ev.setdefault(e.target_evidence_id, []).append(e)
                else:
                    assert e.target_justification_id is not None
                    uc_by_just.setdefault(e.target_justification_id, []).append(e)
            else:
                if e.claim_id is None:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"Direct evidence {e.evidence_id!r} missing claim_id.",
                    )
                ev_by_claim.setdefault(e.claim_id, []).append(e)

        j_by_prop: dict[str, list[JustificationRecord]] = {}
        for j in just_sorted:
            j_by_prop.setdefault(j.target_proposition_key, []).append(j)

        return cls(
            head=head,
            sources=src_map,
            propositions=prop_map,
            claims=claim_map,
            evidences=ev_map,
            justifications=just_map,
            conflicts=conf_map,
            claims_by_prop=MappingProxyType({k: tuple(v) for k, v in c_by_prop.items()}),
            evidences_by_claim=MappingProxyType({k: tuple(v) for k, v in ev_by_claim.items()}),
            undercutters_by_evidence=MappingProxyType({k: tuple(v) for k, v in uc_by_ev.items()}),
            undercutters_by_justification=MappingProxyType({k: tuple(v) for k, v in uc_by_just.items()}),
            justifications_by_target_prop=MappingProxyType({k: tuple(v) for k, v in j_by_prop.items()}),
        )
