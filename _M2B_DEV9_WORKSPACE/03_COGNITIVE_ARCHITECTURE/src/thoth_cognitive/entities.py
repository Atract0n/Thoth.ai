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
    """Recursively copy and deep-freeze JSON-like structures into decoupled immutable equivalents (DEV7-B03)."""
    if value is None or isinstance(value, (bool, int, float, str, bytes)):
        return value
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze_json_value(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json_value(v) for v in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze_json_value(v) for v in value)
    if isinstance(value, bytearray):
        return bytes(value)
    return value


def unfreeze_json_value(value: Any) -> Any:
    """Convert frozen MappingProxyType/tuple/frozenset back to plain JSON-serializable dict/list."""
    if isinstance(value, Mapping):
        return {k: unfreeze_json_value(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [unfreeze_json_value(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return [unfreeze_json_value(v) for v in sorted(value, key=str)]
    return value


@dataclass(slots=True)
class OperationTelemetry:
    """Opt-in deterministic counter for CPU profiling and complexity accounting (Mission 05 §7 / DEV7-B04)."""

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
    distinct_coordinates: int = 0
    s_l_count: int = 0
    s_r_count: int = 0
    has_unitary_witness: bool = False

    def record_bits(self, bit_len: int) -> None:
        if bit_len > self.max_rational_bit_length:
            self.max_rational_bit_length = bit_len

    def to_dict(self) -> dict[str, int | bool]:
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
            "distinct_coordinates": self.distinct_coordinates,
            "s_l_count": self.s_l_count,
            "s_r_count": self.s_r_count,
            "has_unitary_witness": self.has_unitary_witness,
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

    def __post_init__(self) -> None:
        if isinstance(self.qualifiers, Mapping):
            frozen_q = tuple(sorted((str(k), str(v)) for k, v in self.qualifiers.items()))
        else:
            frozen_q = tuple((str(k), str(v)) for k, v in self.qualifiers)
        object.__setattr__(self, "qualifiers", frozen_q)
        if not isinstance(self.domain_config, Mapping):
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Proposition {self.proposition_key!r} domain_config must be a mapping.",
            )
        object.__setattr__(self, "domain_config", _freeze_json_value(self.domain_config))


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

    def __post_init__(self) -> None:
        object.__setattr__(self, "object_value", _freeze_json_value(self.object_value))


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

    def __post_init__(self) -> None:
        if not isinstance(self.target_query_spec, Mapping):
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"PremiseSpec for {self.proposition_key!r} target_query_spec must be a mapping.",
            )
        object.__setattr__(self, "target_query_spec", _freeze_json_value(self.target_query_spec))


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

    def __post_init__(self) -> None:
        object.__setattr__(self, "in_premises", tuple(self.in_premises))
        object.__setattr__(self, "evidence_ids", tuple(str(x) for x in self.evidence_ids))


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

    def __post_init__(self) -> None:
        object.__setattr__(self, "conflicting_claim_ids", tuple(str(x) for x in self.conflicting_claim_ids))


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

    def __post_init__(self) -> None:
        if not isinstance(self.raw_spec, Mapping):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                "QueryTargetSpec.raw_spec must be a mapping.",
            )
        object.__setattr__(self, "raw_spec", _freeze_json_value(self.raw_spec))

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


def _check_unique_sorted_records(
    items: list[Any] | tuple[Any, ...],
    key_fn: Any,
    entity_label: str,
) -> list[Any]:
    """Fail-closed duplicate entity ID detector independent of input order (DEV7-B03)."""
    seen: set[str] = set()
    for item in items:
        eid = key_fn(item)
        if not isinstance(eid, str) or not eid:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INVALID_ENTITY_ID",
                f"{entity_label} has missing or non-string primary ID: {eid!r}.",
            )
        if eid in seen:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "DUPLICATE_ENTITY_ID",
                f"Duplicate {entity_label} primary ID detected in snapshot: {eid!r}.",
            )
        seen.add(eid)
    return sorted(items, key=key_fn)


def _derive_canonical_indices(
    claims_map: Mapping[str, ClaimRecord],
    evidences_map: Mapping[str, EvidenceRecord],
    justifications_map: Mapping[str, JustificationRecord],
) -> tuple[
    Mapping[str, tuple[ClaimRecord, ...]],
    Mapping[str, tuple[EvidenceRecord, ...]],
    Mapping[str, tuple[EvidenceRecord, ...]],
    Mapping[str, tuple[EvidenceRecord, ...]],
    Mapping[str, tuple[JustificationRecord, ...]],
]:
    """Derive exact canonical, deterministically ordered secondary indices from primary maps (DEV8-B03-R).

    Every entity in the primary maps appears exactly once in its corresponding secondary index(es),
    sorted canonically by primary ID (`claim_id`, `evidence_id`, `justification_id`), with no empty keys.
    """
    c_by_prop: dict[str, list[ClaimRecord]] = {}
    for c in sorted(claims_map.values(), key=lambda x: x.claim_id):
        c_by_prop.setdefault(c.proposition_key, []).append(c)

    ev_by_claim: dict[str, list[EvidenceRecord]] = {}
    uc_by_ev: dict[str, list[EvidenceRecord]] = {}
    uc_by_just: dict[str, list[EvidenceRecord]] = {}
    for e in sorted(evidences_map.values(), key=lambda x: x.evidence_id):
        if e.stance == EvidenceStance.UNDERCUTS:
            if e.target_evidence_id is not None:
                uc_by_ev.setdefault(e.target_evidence_id, []).append(e)
            elif e.target_justification_id is not None:
                uc_by_just.setdefault(e.target_justification_id, []).append(e)
        else:
            if e.claim_id is not None:
                ev_by_claim.setdefault(e.claim_id, []).append(e)

    j_by_prop: dict[str, list[JustificationRecord]] = {}
    for j in sorted(justifications_map.values(), key=lambda x: x.justification_id):
        j_by_prop.setdefault(j.target_proposition_key, []).append(j)

    return (
        MappingProxyType({k: tuple(v) for k, v in sorted(c_by_prop.items())}),
        MappingProxyType({k: tuple(v) for k, v in sorted(ev_by_claim.items())}),
        MappingProxyType({k: tuple(v) for k, v in sorted(uc_by_ev.items())}),
        MappingProxyType({k: tuple(v) for k, v in sorted(uc_by_just.items())}),
        MappingProxyType({k: tuple(v) for k, v in sorted(j_by_prop.items())}),
    )


def _validate_snapshot_integrity(snap: CognitiveGraphSnapshot) -> None:
    """Validate mandatory referential integrity across all 6 entity classes without restricting
    valid REV7.1 historical states (e.g. REVOKED/COMPROMISED sources, RETRACTED evidences/justifications,
    RESOLVED_BY_INVALIDATION conflicts) (DEV7-B03).
    """
    for k, s in snap.sources.items():
        if k != s.source_id:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Snapshot sources map key {k!r} mismatches SourceRecord.source_id {s.source_id!r}.",
            )

    for k, p in snap.propositions.items():
        if k != p.proposition_key:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Snapshot propositions map key {k!r} mismatches PropositionRecord.proposition_key {p.proposition_key!r}.",
            )

    for k, c in snap.claims.items():
        if k != c.claim_id:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Snapshot claims map key {k!r} mismatches ClaimRecord.claim_id {c.claim_id!r}.",
            )
        if c.proposition_key not in snap.propositions:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_REFERENCED_PROPOSITION",
                f"Claim {c.claim_id!r} references missing proposition {c.proposition_key!r}.",
            )
        if c.origin_source_id not in snap.sources:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_REFERENCED_SOURCE",
                f"Claim {c.claim_id!r} references missing origin_source_id {c.origin_source_id!r}.",
            )

    for k, e in snap.evidences.items():
        if k != e.evidence_id:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Snapshot evidences map key {k!r} mismatches EvidenceRecord.evidence_id {e.evidence_id!r}.",
            )
        if e.source_id not in snap.sources:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_REFERENCED_SOURCE",
                f"Evidence {e.evidence_id!r} references missing source_id {e.source_id!r}.",
            )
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
                if e.target_evidence_id == e.evidence_id:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"UNDERCUTS evidence {e.evidence_id!r} cannot target itself.",
                    )
                target_ev = snap.evidences.get(e.target_evidence_id)
                if target_ev is None:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "MISSING_REFERENCED_EVIDENCE",
                        f"UNDERCUTS evidence {e.evidence_id!r} references missing target_evidence_id {e.target_evidence_id!r}.",
                    )
                if target_ev.stance == EvidenceStance.UNDERCUTS:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"Nested UNDERCUTS evidence {e.evidence_id!r} -> {e.target_evidence_id!r} is forbidden.",
                    )
            else:
                assert e.target_justification_id is not None
                if e.target_justification_id not in snap.justifications:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "MISSING_REFERENCED_JUSTIFICATION",
                        f"UNDERCUTS evidence {e.evidence_id!r} references missing target_justification_id {e.target_justification_id!r}.",
                    )
        else:
            if e.claim_id is None or e.target_evidence_id is not None or e.target_justification_id is not None:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "CORRUPT_PROJECTION_STATE",
                    f"Direct evidence {e.evidence_id!r} violates claim_id/target_* XOR contract.",
                )
            if e.claim_id not in snap.claims:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "MISSING_REFERENCED_CLAIM",
                    f"Direct evidence {e.evidence_id!r} references missing claim_id {e.claim_id!r}.",
                )

    for k, j in snap.justifications.items():
        if k != j.justification_id:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Snapshot justifications map key {k!r} mismatches JustificationRecord.justification_id {j.justification_id!r}.",
            )
        if j.target_proposition_key not in snap.propositions:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_REFERENCED_PROPOSITION",
                f"Justification {j.justification_id!r} references missing target_proposition_key {j.target_proposition_key!r}.",
            )
        target_claim = snap.claims.get(j.target_claim_id)
        if target_claim is None:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_REFERENCED_CLAIM",
                f"Justification {j.justification_id!r} references missing target_claim_id {j.target_claim_id!r}.",
            )
        if target_claim.proposition_key != j.target_proposition_key:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "JUSTIFICATION_TARGET_PROPOSITION_MISMATCH",
                f"Justification {j.justification_id!r} targets claim {j.target_claim_id!r} of proposition "
                f"{target_claim.proposition_key!r}, not {j.target_proposition_key!r}.",
            )
        if not j.in_premises:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Justification {j.justification_id!r} has empty in_premises.",
            )
        for prem in j.in_premises:
            if prem.proposition_key not in snap.propositions:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "MISSING_REFERENCED_PROPOSITION",
                    f"Justification {j.justification_id!r} premise references missing proposition {prem.proposition_key!r}.",
                )
        for ev_id in j.evidence_ids:
            if ev_id not in snap.evidences:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "MISSING_REFERENCED_EVIDENCE",
                    f"Justification {j.justification_id!r} references missing evidence_id {ev_id!r}.",
                )

    for k, cf in snap.conflicts.items():
        if k != cf.conflict_id:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Snapshot conflicts map key {k!r} mismatches ConflictRecord.conflict_id {cf.conflict_id!r}.",
            )
        if cf.proposition_key not in snap.propositions:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_REFERENCED_PROPOSITION",
                f"Conflict {cf.conflict_id!r} references missing proposition_key {cf.proposition_key!r}.",
            )
        if not cf.conflicting_claim_ids:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"Conflict {cf.conflict_id!r} has empty conflicting_claim_ids.",
            )
        for cid in cf.conflicting_claim_ids:
            c_rec = snap.claims.get(cid)
            if c_rec is None:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "MISSING_REFERENCED_CLAIM",
                    f"Conflict {cf.conflict_id!r} references missing claim_id {cid!r}.",
                )
            if c_rec.proposition_key != cf.proposition_key:
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "CONFLICT_CLAIM_PROPOSITION_MISMATCH",
                    f"Conflict {cf.conflict_id!r} references claim {cid!r} belonging to {c_rec.proposition_key!r}, "
                    f"not {cf.proposition_key!r}.",
                )

    # Verify exact completeness, uniqueness, canonical ordering, and object identity across all 5 secondary indices
    # by comparing against an independent canonical reconstruction from the primary maps (DEV8-B03-R).
    (
        exp_c_by_prop,
        exp_ev_by_claim,
        exp_uc_by_ev,
        exp_uc_by_just,
        exp_j_by_prop,
    ) = _derive_canonical_indices(snap.claims, snap.evidences, snap.justifications)

    index_checks: tuple[tuple[str, Mapping[str, tuple[Any, ...]], Mapping[str, tuple[Any, ...]]], ...] = (
        ("claims_by_prop", snap.claims_by_prop, exp_c_by_prop),
        ("evidences_by_claim", snap.evidences_by_claim, exp_ev_by_claim),
        ("undercutters_by_evidence", snap.undercutters_by_evidence, exp_uc_by_ev),
        ("undercutters_by_justification", snap.undercutters_by_justification, exp_uc_by_just),
        ("justifications_by_target_prop", snap.justifications_by_target_prop, exp_j_by_prop),
    )
    for index_name, actual_map, expected_map in index_checks:
        actual_keys = set(actual_map.keys())
        expected_keys = set(expected_map.keys())
        if actual_keys != expected_keys:
            missing = sorted(expected_keys - actual_keys)
            extra = sorted(actual_keys - expected_keys)
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_SNAPSHOT_INDEX",
                f"Secondary index {index_name} key set diverges from primary maps "
                f"(missing_keys={missing[:5]}, extra_keys={extra[:5]}).",
            )
        for key, exp_tup in expected_map.items():
            act_tup = actual_map[key]
            if len(act_tup) != len(exp_tup) or any(a is not e for a, e in zip(act_tup, exp_tup)):
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "CORRUPT_SNAPSHOT_INDEX",
                    f"Secondary index {index_name}[{key!r}] does not match exact canonical primary entities "
                    f"(actual_len={len(act_tup)}, expected_len={len(exp_tup)}).",
                )


@dataclass(frozen=True, slots=True)
class CognitiveGraphSnapshot:
    """Immutable point-in-time read-only view of ActivePath(head) (M2-B / DEV7-B03)."""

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

    def __post_init__(self) -> None:
        # Enforce decoupled MappingProxyType on all maps even under direct constructor calls (DEV7-B03)
        object.__setattr__(self, "sources", MappingProxyType(dict(self.sources)))
        object.__setattr__(self, "propositions", MappingProxyType(dict(self.propositions)))
        object.__setattr__(self, "claims", MappingProxyType(dict(self.claims)))
        object.__setattr__(self, "evidences", MappingProxyType(dict(self.evidences)))
        object.__setattr__(self, "justifications", MappingProxyType(dict(self.justifications)))
        object.__setattr__(self, "conflicts", MappingProxyType(dict(self.conflicts)))
        object.__setattr__(
            self,
            "claims_by_prop",
            MappingProxyType({k: tuple(v) for k, v in self.claims_by_prop.items()}),
        )
        object.__setattr__(
            self,
            "evidences_by_claim",
            MappingProxyType({k: tuple(v) for k, v in self.evidences_by_claim.items()}),
        )
        object.__setattr__(
            self,
            "undercutters_by_evidence",
            MappingProxyType({k: tuple(v) for k, v in self.undercutters_by_evidence.items()}),
        )
        object.__setattr__(
            self,
            "undercutters_by_justification",
            MappingProxyType({k: tuple(v) for k, v in self.undercutters_by_justification.items()}),
        )
        object.__setattr__(
            self,
            "justifications_by_target_prop",
            MappingProxyType({k: tuple(v) for k, v in self.justifications_by_target_prop.items()}),
        )
        _validate_snapshot_integrity(self)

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
        """Build canonical, permutation-invariant, deeply immutable & referentially validated snapshot."""
        src_sorted = _check_unique_sorted_records(sources, lambda x: x.source_id, "SourceRecord")
        prop_sorted = _check_unique_sorted_records(propositions, lambda x: x.proposition_key, "PropositionRecord")
        claim_sorted = _check_unique_sorted_records(claims, lambda x: x.claim_id, "ClaimRecord")
        ev_sorted = _check_unique_sorted_records(evidences, lambda x: x.evidence_id, "EvidenceRecord")
        just_sorted = _check_unique_sorted_records(justifications, lambda x: x.justification_id, "JustificationRecord")
        conf_sorted = _check_unique_sorted_records(conflicts, lambda x: x.conflict_id, "ConflictRecord")

        src_map = MappingProxyType({s.source_id: s for s in src_sorted})
        prop_map = MappingProxyType({p.proposition_key: p for p in prop_sorted})
        claim_map = MappingProxyType({c.claim_id: c for c in claim_sorted})
        ev_map = MappingProxyType({e.evidence_id: e for e in ev_sorted})
        just_map = MappingProxyType({j.justification_id: j for j in just_sorted})
        conf_map = MappingProxyType({c.conflict_id: c for c in conf_sorted})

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
            else:
                if e.claim_id is None or e.target_evidence_id is not None or e.target_justification_id is not None:
                    raise ThothError(
                        ThothErrorCode.INTEGRITY_500,
                        "CORRUPT_PROJECTION_STATE",
                        f"Direct evidence {e.evidence_id!r} missing claim_id or has non-null undercutter target.",
                    )

        (
            c_by_prop,
            ev_by_claim,
            uc_by_ev,
            uc_by_just,
            j_by_prop,
        ) = _derive_canonical_indices(claim_map, ev_map, just_map)

        return cls(
            head=head,
            sources=src_map,
            propositions=prop_map,
            claims=claim_map,
            evidences=ev_map,
            justifications=just_map,
            conflicts=conf_map,
            claims_by_prop=c_by_prop,
            evidences_by_claim=ev_by_claim,
            undercutters_by_evidence=uc_by_ev,
            undercutters_by_justification=uc_by_just,
            justifications_by_target_prop=j_by_prop,
        )
