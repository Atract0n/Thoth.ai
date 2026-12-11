"""Unified Evidence -> FDE Bridge Across the 4 Domains (M2-B Phase B2 / M2B-B02).

Private & Proprietary (D-019).
Implements verbatim REV7.1 §4.1 (`stance x polarity`) and §4.2.1 (4/4/5/6 domain states,
global union == 9) with canonical conflict IDs `cf1:` via immutable M1.2 `compute_canonical_conflict_id`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from thoth_memory.thoth_norm_v1 import (
    compute_canonical_conflict_id,
    format_utc_rfc3339,
    normalize_free_text,
    normalize_str_nfc,
)
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimPolarity,
    ConflictType,
    EvidenceStance,
    FdeValue,
    SlotConsistencyStatus,
    ValueDomainType,
)

from thoth_cognitive.entities import (
    OperationTelemetry,
    PropositionRecord,
    QueryTargetSpec,
)
from thoth_cognitive.rational_intervals import RationalIntervalExact
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.witness_fde_1d import ClaimInterval, evaluate_numeric_interval_fde


@dataclass(frozen=True, slots=True)
class EffectiveAssertion:
    """Single effective assertion entering the domain FDE bridge for a slice S."""

    claim_id: str
    effective_polarity: ClaimPolarity
    object_value: Any


@dataclass(frozen=True, slots=True)
class DetectedSliceConflict:
    """Canonical conflict detected on a slice S with deterministic `cf1:` ID (DEV7-B01)."""

    conflict_id: str
    proposition_key: str
    conflict_type: ConflictType
    conflicting_claim_ids: tuple[str, ...]
    overlap_interval: QueryIntervalRecord


@dataclass(frozen=True, slots=True)
class DomainSlotEvaluation:
    """Exact domain-level output for one proposition slot on slice S and target query."""

    raw_fde_value: FdeValue
    slot_consistency_status: SlotConsistencyStatus
    feasible_region_exact: tuple[RationalIntervalExact, ...] | None
    positive_witness_claim_ids: tuple[str, ...]
    negative_witness_claim_ids: tuple[str, ...]
    conflicts: tuple[DetectedSliceConflict, ...]
    open_conflict_ids: tuple[str, ...]


def resolve_effective_polarity(
    *,
    domain_type: ValueDomainType,
    stance: EvidenceStance,
    claim_polarity: ClaimPolarity,
) -> ClaimPolarity:
    """REV7.1 §4.1 normative `Evidence.stance x Claim.polarity` mapping."""
    if stance == EvidenceStance.UNDERCUTS:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "UNDERCUTS_FORBIDDEN_IN_FDE_BRIDGE",
            "UNDERCUTS evidence must never enter E+/E-; it acts strictly via U_ev/U_just.",
        )
    if stance == EvidenceStance.SUPPORTS:
        return claim_polarity
    # stance == EvidenceStance.CONTESTS
    if claim_polarity == ClaimPolarity.AFFIRM:
        return ClaimPolarity.NEGATE
    # CONTESTS + NEGATE
    if domain_type in (ValueDomainType.BOOLEAN, ValueDomainType.FREE_TEXT):
        return ClaimPolarity.AFFIRM
    raise ThothError(
        ThothErrorCode.SCHEMA_400,
        "CONTESTS_NEGATE_FORBIDDEN_FOR_DOMAIN",
        f"CONTESTS on NEGATE claim is forbidden for {domain_type.value} (cannot generate implicit AFFIRM).",
    )


def _resolve_conflict_overlap(
    claim_ids: Sequence[str],
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None,
    query_interval: QueryIntervalRecord | None,
) -> QueryIntervalRecord:
    """Compute canonical conflict overlap interval across conflicting claims clipped to query_interval.

    Invariant to spurious elementary slice boundaries (so constant-conflict adjacent slices
    coalesce identically under REV7.1 §4.3).
    """
    if claim_scopes is None or query_interval is None:
        return slice_interval
    start_dt = query_interval.start_dt
    end_dt = query_interval.end_dt
    for cid in claim_ids:
        sc = claim_scopes.get(cid)
        if sc is not None:
            if sc.start_dt > start_dt:
                start_dt = sc.start_dt
            if sc.end_dt is not None and sc.end_dt < end_dt:
                end_dt = sc.end_dt
    if start_dt < end_dt:
        return QueryIntervalRecord(
            start_utc=format_utc_rfc3339(start_dt),
            end_utc=format_utc_rfc3339(end_dt),
            start_dt=start_dt,
            end_dt=end_dt,
        )
    return slice_interval


def _make_conflict(
    proposition_key: str,
    conflict_type: ConflictType,
    claim_ids: Sequence[str],
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None = None,
    query_interval: QueryIntervalRecord | None = None,
) -> DetectedSliceConflict:
    cids = tuple(sorted(set(claim_ids)))
    ov = _resolve_conflict_overlap(cids, slice_interval, claim_scopes, query_interval)
    cid_hash = compute_canonical_conflict_id(
        proposition_key=proposition_key,
        conflict_type=conflict_type.value,
        conflicting_claim_ids=cids,
        overlap_start_utc=ov.start_utc,
        overlap_end_utc=ov.end_utc,
    )
    return DetectedSliceConflict(
        conflict_id=cid_hash,
        proposition_key=proposition_key,
        conflict_type=conflict_type,
        conflicting_claim_ids=cids,
        overlap_interval=ov,
    )


def _fde_from_flags(e_pos: bool, e_neg: bool) -> FdeValue:
    if e_pos and e_neg:
        return FdeValue.B
    if e_pos:
        return FdeValue.T
    if e_neg:
        return FdeValue.F
    return FdeValue.N


def evaluate_domain_slot(
    *,
    proposition: PropositionRecord,
    assertions: Sequence[EffectiveAssertion],
    query_target: QueryTargetSpec | None,
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None = None,
    query_interval: QueryIntervalRecord | None = None,
    telemetry: OperationTelemetry | None = None,
) -> DomainSlotEvaluation:
    """Evaluate raw_fde_value, slot_consistency_status, witnesses, and canonical conflicts (REV7.1 §4.2)."""
    dt = proposition.value_domain_type
    if query_target is not None and query_target.domain_type != dt:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_QUERY_TARGET_SPEC",
            f"Query target domain {query_target.domain_type.value!r} does not match proposition domain {dt.value!r}.",
        )

    if dt == ValueDomainType.BOOLEAN:
        return _eval_boolean(proposition, assertions, slice_interval, claim_scopes, query_interval)
    if dt == ValueDomainType.FREE_TEXT:
        return _eval_free_text(proposition, assertions, query_target, slice_interval, claim_scopes, query_interval)
    if dt == ValueDomainType.EXCLUSIVE_ENUM:
        return _eval_exclusive_enum(proposition, assertions, query_target, slice_interval, claim_scopes, query_interval)
    if dt == ValueDomainType.NUMERIC_INTERVAL:
        return _eval_numeric_interval(
            proposition, assertions, query_target, slice_interval, claim_scopes, query_interval, telemetry=telemetry
        )

    raise ThothError(
        ThothErrorCode.INTEGRITY_500,
        "UNSUPPORTED_DOMAIN_TYPE",
        f"Unsupported value_domain_type: {dt!r}",
    )


def _eval_boolean(
    proposition: PropositionRecord,
    assertions: Sequence[EffectiveAssertion],
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None = None,
    query_interval: QueryIntervalRecord | None = None,
) -> DomainSlotEvaluation:
    """REV7.1 §4.2.1 BOOLEAN: canonical object_value == true with explicit AFFIRM/NEGATE (4 states)."""
    pos_ids: set[str] = set()
    neg_ids: set[str] = set()

    for a in assertions:
        if type(a.object_value) is not bool or a.object_value is not True:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_BOOLEAN_OBJECT_VALUE",
                f"BOOLEAN claim {a.claim_id!r} must use canonical object_value == true with explicit polarity; got {a.object_value!r}.",
            )
        if a.effective_polarity == ClaimPolarity.AFFIRM:
            pos_ids.add(a.claim_id)
        else:
            neg_ids.add(a.claim_id)

    e_pos = bool(pos_ids)
    e_neg = bool(neg_ids)
    fde = _fde_from_flags(e_pos, e_neg)
    w_pos = (min(pos_ids),) if pos_ids else ()
    w_neg = (min(neg_ids),) if neg_ids else ()

    conflicts: list[DetectedSliceConflict] = []
    if not e_pos and not e_neg:
        status = SlotConsistencyStatus.UNASSIGNED
    elif e_pos and not e_neg:
        status = SlotConsistencyStatus.CONSISTENT_UNIQUE
    elif not e_pos and e_neg:
        status = SlotConsistencyStatus.REFUTED_ONLY
    else:
        status = SlotConsistencyStatus.CONFLICTING_VALUES
        conflicts.append(
            _make_conflict(
                proposition.proposition_key,
                ConflictType.DIRECT_POLARITY,
                sorted(pos_ids | neg_ids),
                slice_interval,
                claim_scopes,
                query_interval,
            )
        )

    conflicts.sort(key=lambda c: c.conflict_id)
    return DomainSlotEvaluation(
        raw_fde_value=fde,
        slot_consistency_status=status,
        feasible_region_exact=None,
        positive_witness_claim_ids=w_pos,
        negative_witness_claim_ids=w_neg,
        conflicts=tuple(conflicts),
        open_conflict_ids=tuple(c.conflict_id for c in conflicts),
    )


def _eval_free_text(
    proposition: PropositionRecord,
    assertions: Sequence[EffectiveAssertion],
    query_target: QueryTargetSpec | None,
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None = None,
    query_interval: QueryIntervalRecord | None = None,
) -> DomainSlotEvaluation:
    """REV7.1 §4.2.1 FREE_TEXT: single canonical textual proposition (4 states, DIRECT_POLARITY only)."""
    expected_text: str | None = None
    if query_target is not None:
        raw_qt = query_target.raw_spec.get("canonical_text")
        if not isinstance(raw_qt, str) or not raw_qt.strip():
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                "FREE_TEXT query target requires non-empty canonical_text.",
            )
        expected_text = normalize_free_text(raw_qt)

    pos_ids: set[str] = set()
    neg_ids: set[str] = set()
    observed_text: str | None = None

    for a in assertions:
        if not isinstance(a.object_value, str) or not a.object_value.strip():
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_FREE_TEXT_OBJECT_VALUE",
                f"FREE_TEXT claim {a.claim_id!r} requires non-empty string object_value.",
            )
        norm_txt = normalize_free_text(a.object_value)
        if observed_text is None:
            observed_text = norm_txt
        elif observed_text != norm_txt:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "CORRUPT_PROJECTION_STATE",
                f"FREE_TEXT slot {proposition.proposition_key!r} mixes distinct canonical texts {observed_text!r} and {norm_txt!r}.",
            )
        if expected_text is not None and norm_txt != expected_text:
            continue
        if a.effective_polarity == ClaimPolarity.AFFIRM:
            pos_ids.add(a.claim_id)
        else:
            neg_ids.add(a.claim_id)

    e_pos = bool(pos_ids)
    e_neg = bool(neg_ids)
    fde = _fde_from_flags(e_pos, e_neg)
    w_pos = (min(pos_ids),) if pos_ids else ()
    w_neg = (min(neg_ids),) if neg_ids else ()

    conflicts: list[DetectedSliceConflict] = []
    if not e_pos and not e_neg:
        status = SlotConsistencyStatus.UNASSIGNED
    elif e_pos and not e_neg:
        status = SlotConsistencyStatus.CONSISTENT_UNIQUE
    elif not e_pos and e_neg:
        status = SlotConsistencyStatus.REFUTED_ONLY
    else:
        status = SlotConsistencyStatus.CONFLICTING_VALUES
        conflicts.append(
            _make_conflict(
                proposition.proposition_key,
                ConflictType.DIRECT_POLARITY,
                sorted(pos_ids | neg_ids),
                slice_interval,
                claim_scopes,
                query_interval,
            )
        )

    conflicts.sort(key=lambda c: c.conflict_id)
    return DomainSlotEvaluation(
        raw_fde_value=fde,
        slot_consistency_status=status,
        feasible_region_exact=None,
        positive_witness_claim_ids=w_pos,
        negative_witness_claim_ids=w_neg,
        conflicts=tuple(conflicts),
        open_conflict_ids=tuple(c.conflict_id for c in conflicts),
    )


def _eval_exclusive_enum(
    proposition: PropositionRecord,
    assertions: Sequence[EffectiveAssertion],
    query_target: QueryTargetSpec | None,
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None = None,
    query_interval: QueryIntervalRecord | None = None,
) -> DomainSlotEvaluation:
    """REV7.1 §4.2.1 EXCLUSIVE_ENUM: exact 5 states (preserves REFUTED_ONLY & EXCLUSIVE_DOMAIN_EXHAUSTED)."""
    raw_allowed = proposition.domain_config.get("allowed_values")
    if not isinstance(raw_allowed, (list, tuple)) or not raw_allowed:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            f"EXCLUSIVE_ENUM proposition {proposition.proposition_key!r} missing non-empty allowed_values.",
        )
    d_pred: frozenset[str] = frozenset(normalize_str_nfc(v, "allowed_values[]") for v in raw_allowed)

    if query_target is None or "value" not in query_target.raw_spec:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_QUERY_TARGET_SPEC",
            "EXCLUSIVE_ENUM query requires explicit target value in allowed_values.",
        )
    v_target = normalize_str_nfc(str(query_target.raw_spec["value"]), "query_target.value")
    if v_target not in d_pred:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_QUERY_TARGET_SPEC",
            f"Query target value {v_target!r} is not in allowed_values {sorted(d_pred)!r}.",
        )

    aff_by_val: dict[str, set[str]] = {}
    neg_by_val: dict[str, set[str]] = {}
    for a in assertions:
        if not isinstance(a.object_value, str):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_ENUM_OBJECT_VALUE",
                f"EXCLUSIVE_ENUM claim {a.claim_id!r} requires string object_value.",
            )
        val = normalize_str_nfc(a.object_value, "object_value")
        if val not in d_pred:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "ENUM_VALUE_OUT_OF_DOMAIN",
                f"EXCLUSIVE_ENUM claim {a.claim_id!r} value {val!r} not in D_pred {sorted(d_pred)!r}.",
            )
        if a.effective_polarity == ClaimPolarity.AFFIRM:
            aff_by_val.setdefault(val, set()).add(a.claim_id)
        else:
            neg_by_val.setdefault(val, set()).add(a.claim_id)

    a_enum = set(aff_by_val.keys())
    n_enum = set(neg_by_val.keys())

    # Query-specific FDE mapping (REV7.1 §4.2.1):
    # E+: AFFIRM(v_target); E-: NEGATE(v_target) OR AFFIRM(v_other != v_target); NEGATE(v_other) -> neither.
    pos_cids = set(aff_by_val.get(v_target, set()))
    neg_cids = set(neg_by_val.get(v_target, set()))
    for v_other, cids in aff_by_val.items():
        if v_other != v_target:
            neg_cids |= cids

    e_pos = bool(pos_cids)
    e_neg = bool(neg_cids)
    fde = _fde_from_flags(e_pos, e_neg)
    w_pos = (min(pos_cids),) if pos_cids else ()
    w_neg = (min(neg_cids),) if neg_cids else ()

    # Exact 5 EXCLUSIVE_ENUM slot states (M2B-B02)
    conflicts: list[DetectedSliceConflict] = []
    if not a_enum and not n_enum:
        status = SlotConsistencyStatus.UNASSIGNED
    elif not a_enum and n_enum != d_pred:
        # M2B-B02: preserves REFUTED_ONLY when negations do not exhaust D_pred
        status = SlotConsistencyStatus.REFUTED_ONLY
    elif not a_enum and n_enum == d_pred:
        status = SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
        all_neg_cids = sorted({cid for cset in neg_by_val.values() for cid in cset})
        conflicts.append(
            _make_conflict(
                proposition.proposition_key,
                ConflictType.EXCLUSIVE_DOMAIN_EXHAUSTED,
                all_neg_cids,
                slice_interval,
                claim_scopes,
                query_interval,
            )
        )
    elif len(a_enum) == 1 and not (a_enum & n_enum):
        status = SlotConsistencyStatus.CONSISTENT_UNIQUE
    else:
        status = SlotConsistencyStatus.CONFLICTING_VALUES
        if len(a_enum) >= 2:
            all_aff_cids = sorted({cid for cset in aff_by_val.values() for cid in cset})
            conflicts.append(
                _make_conflict(
                    proposition.proposition_key,
                    ConflictType.EXCLUSIVE_VALUE_MISMATCH,
                    all_aff_cids,
                    slice_interval,
                    claim_scopes,
                    query_interval,
                )
            )
        for v_both in sorted(a_enum & n_enum):
            both_cids = sorted(aff_by_val[v_both] | neg_by_val[v_both])
            conflicts.append(
                _make_conflict(
                    proposition.proposition_key,
                    ConflictType.DIRECT_POLARITY,
                    both_cids,
                    slice_interval,
                    claim_scopes,
                    query_interval,
                )
            )

    conflicts.sort(key=lambda c: c.conflict_id)
    return DomainSlotEvaluation(
        raw_fde_value=fde,
        slot_consistency_status=status,
        feasible_region_exact=None,
        positive_witness_claim_ids=w_pos,
        negative_witness_claim_ids=w_neg,
        conflicts=tuple(conflicts),
        open_conflict_ids=tuple(c.conflict_id for c in conflicts),
    )


def _eval_numeric_interval(
    proposition: PropositionRecord,
    assertions: Sequence[EffectiveAssertion],
    query_target: QueryTargetSpec | None,
    slice_interval: QueryIntervalRecord,
    claim_scopes: Mapping[str, ScopeRecord] | None = None,
    query_interval: QueryIntervalRecord | None = None,
    telemetry: OperationTelemetry | None = None,
) -> DomainSlotEvaluation:
    """REV7.1 §4.2.1 & §4.2.2 NUMERIC_INTERVAL: exact 6 states via epsilon-free 1D witness engine."""
    raw_u = proposition.domain_config.get("u_pred")
    if not isinstance(raw_u, dict) and not hasattr(raw_u, "keys"):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            f"NUMERIC_INTERVAL proposition {proposition.proposition_key!r} missing domain_config.u_pred.",
        )
    u_pred = RationalIntervalExact.from_wire(dict(raw_u))
    if not u_pred.unit_si:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            f"NUMERIC_INTERVAL proposition {proposition.proposition_key!r} missing u_pred.unit_si.",
        )

    if query_target is None or "interval" not in query_target.raw_spec:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_QUERY_TARGET_SPEC",
            "NUMERIC_INTERVAL query requires explicit non-empty rational interval K.",
        )
    q_iv_raw = dict(query_target.raw_spec["interval"])
    if "unit_si" not in q_iv_raw or q_iv_raw["unit_si"] is None:
        q_iv_raw["unit_si"] = u_pred.unit_si
    query_k = RationalIntervalExact.from_wire(q_iv_raw)

    a_set: list[ClaimInterval] = []
    n_set: list[ClaimInterval] = []
    for a in assertions:
        if not isinstance(a.object_value, dict) and not hasattr(a.object_value, "keys"):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_NUMERIC_INTERVAL",
                f"NUMERIC_INTERVAL claim {a.claim_id!r} requires interval wire object.",
            )
        iv_dict = dict(a.object_value)
        if "unit_si" not in iv_dict or iv_dict["unit_si"] is None:
            iv_dict["unit_si"] = u_pred.unit_si
        iv = RationalIntervalExact.from_wire(iv_dict)
        ci = ClaimInterval(claim_id=a.claim_id, interval=iv)
        if a.effective_polarity == ClaimPolarity.AFFIRM:
            a_set.append(ci)
        else:
            n_set.append(ci)

    res = evaluate_numeric_interval_fde(
        a_set=a_set,
        n_set=n_set,
        query_k=query_k,
        u_pred=u_pred,
        telemetry=telemetry,
    )

    conflicts: list[DetectedSliceConflict] = []
    if res.conflict_type is not None:
        conflicts.append(
            _make_conflict(
                proposition.proposition_key,
                res.conflict_type,
                res.conflicting_claim_ids,
                slice_interval,
                claim_scopes,
                query_interval,
            )
        )
    conflicts.sort(key=lambda c: c.conflict_id)

    return DomainSlotEvaluation(
        raw_fde_value=res.raw_fde_value,
        slot_consistency_status=res.slot_consistency_status,
        feasible_region_exact=res.feasible_region_exact,
        positive_witness_claim_ids=res.positive_witness_claim_ids,
        negative_witness_claim_ids=res.negative_witness_claim_ids,
        conflicts=tuple(conflicts),
        open_conflict_ids=tuple(c.conflict_id for c in conflicts),
    )
