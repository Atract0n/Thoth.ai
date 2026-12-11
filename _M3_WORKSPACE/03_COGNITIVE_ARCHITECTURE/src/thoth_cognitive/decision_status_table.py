"""Normative Total Decision Table (§4.4) and Separate Structural Slice Validator (M2-B Phase B2 / M2B-B03).

Private & Proprietary (D-019).
Strictly separates:
  1. `compute_decision_status(...)`: Pure, total deterministic function implementing REV7.1 §4.4
     exact precedence over all 4 x 2 x 2 x 9 = 144 input classes (and arbitrary conflict counts):
       (1) conflict (FDE B, open_conflict_ids non-empty, or conflicting slot state) -> ABSTAINED_UNRESOLVED_CONFLICT
       (2) FDE T -> SUSTAINED
       (3) FDE F -> CONTESTED
       (4) FDE N with quarantine UNVERIFIED_PROPOSAL -> QUARANTINED_PROPOSAL
       (5) FDE N with quarantine NONE -> ABSTAINED_INSUFFICIENT_EVIDENCE
     Quarantine NEVER hides a conflict among eligible evidence.
  2. `validate_slice_structural_invariants(...)`: Separate fail-closed integrity validator raising
     THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE on structurally impossible slice states.
"""

from __future__ import annotations

from typing import Any, Sequence

from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    DecisionStatus,
    FdeValue,
    QuarantineState,
    SlotConsistencyStatus,
    ValueDomainType,
)

CONFLICTING_SLOT_STATES: frozenset[SlotConsistencyStatus] = frozenset(
    {
        SlotConsistencyStatus.CONFLICTING_VALUES,
        SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS,
        SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS,
        SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION,
    }
)

# Exact REV7.1 §4.2.1 domain partition (4 / 4 / 5 / 6; global union == 9) — M2B-B02
ALLOWED_SLOT_STATES_BY_DOMAIN: dict[ValueDomainType, frozenset[SlotConsistencyStatus]] = {
    ValueDomainType.BOOLEAN: frozenset(
        {
            SlotConsistencyStatus.UNASSIGNED,
            SlotConsistencyStatus.CONSISTENT_UNIQUE,
            SlotConsistencyStatus.REFUTED_ONLY,
            SlotConsistencyStatus.CONFLICTING_VALUES,
        }
    ),
    ValueDomainType.FREE_TEXT: frozenset(
        {
            SlotConsistencyStatus.UNASSIGNED,
            SlotConsistencyStatus.CONSISTENT_UNIQUE,
            SlotConsistencyStatus.REFUTED_ONLY,
            SlotConsistencyStatus.CONFLICTING_VALUES,
        }
    ),
    ValueDomainType.EXCLUSIVE_ENUM: frozenset(
        {
            SlotConsistencyStatus.UNASSIGNED,
            SlotConsistencyStatus.REFUTED_ONLY,
            SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS,
            SlotConsistencyStatus.CONSISTENT_UNIQUE,
            SlotConsistencyStatus.CONFLICTING_VALUES,
        }
    ),
    ValueDomainType.NUMERIC_INTERVAL: frozenset(
        {
            SlotConsistencyStatus.UNASSIGNED,
            SlotConsistencyStatus.NEGATIONS_ONLY,
            SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS,
            SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS,
            SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION,
            SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION,
        }
    ),
}

# Exact REV7.1 §4.2.1 reachable FDE values per (ValueDomainType, SlotConsistencyStatus) (DEV7-B02).
# Derived directly from REV7.1 §4.2.1, §4.4, Formal Inference Addendum, and Mathematical Foundations v0.1.1:
#   - Does NOT artificially restrict conflicting slots to FDE == B when F, T, or N is legitimately reachable.
#   - Rejects every structurally impossible combination (STR-01..STR-10 and full finite matrix).
ALLOWED_FDE_BY_DOMAIN_AND_STATUS: dict[
    tuple[ValueDomainType, SlotConsistencyStatus], frozenset[FdeValue]
] = {
    # BOOLEAN (4 states)
    (ValueDomainType.BOOLEAN, SlotConsistencyStatus.UNASSIGNED): frozenset({FdeValue.N}),
    (ValueDomainType.BOOLEAN, SlotConsistencyStatus.CONSISTENT_UNIQUE): frozenset({FdeValue.T}),
    (ValueDomainType.BOOLEAN, SlotConsistencyStatus.REFUTED_ONLY): frozenset({FdeValue.F}),
    (ValueDomainType.BOOLEAN, SlotConsistencyStatus.CONFLICTING_VALUES): frozenset({FdeValue.B}),
    # FREE_TEXT (4 states)
    (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.UNASSIGNED): frozenset({FdeValue.N}),
    (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.CONSISTENT_UNIQUE): frozenset({FdeValue.T}),
    (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.REFUTED_ONLY): frozenset({FdeValue.F}),
    (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.CONFLICTING_VALUES): frozenset({FdeValue.B}),
    # EXCLUSIVE_ENUM (5 states)
    (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.UNASSIGNED): frozenset({FdeValue.N}),
    (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.CONSISTENT_UNIQUE): frozenset({FdeValue.T, FdeValue.F}),
    (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.REFUTED_ONLY): frozenset({FdeValue.F, FdeValue.N}),
    (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS): frozenset({FdeValue.F}),
    (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.CONFLICTING_VALUES): frozenset({FdeValue.F, FdeValue.B}),
    # NUMERIC_INTERVAL (6 states)
    (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.UNASSIGNED): frozenset({FdeValue.N}),
    (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.NEGATIONS_ONLY): frozenset({FdeValue.F, FdeValue.N}),
    (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION): frozenset(
        {FdeValue.T, FdeValue.F, FdeValue.N}
    ),
    (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS): frozenset({FdeValue.F}),
    (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS): frozenset(
        {FdeValue.T, FdeValue.F, FdeValue.B, FdeValue.N}
    ),
    (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION): frozenset(
        {FdeValue.T, FdeValue.F, FdeValue.B, FdeValue.N}
    ),
}


def compute_decision_status(
    *,
    raw_fde_value: FdeValue,
    quarantine_state: QuarantineState,
    open_conflict_ids: Sequence[str],
    slot_consistency_status: SlotConsistencyStatus,
) -> DecisionStatus:
    """REV7.1 §4.4 exact normative total decision function (M2B-B03).

    Precedence:
      1. Propositional or slot conflict -> ABSTAINED_UNRESOLVED_CONFLICT
      2. FDE T -> SUSTAINED
      3. FDE F -> CONTESTED
      4. FDE N + UNVERIFIED_PROPOSAL -> QUARANTINED_PROPOSAL
      5. FDE N + NONE -> ABSTAINED_INSUFFICIENT_EVIDENCE
    """
    if (
        raw_fde_value == FdeValue.B
        or len(open_conflict_ids) > 0
        or slot_consistency_status in CONFLICTING_SLOT_STATES
    ):
        return DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT

    if raw_fde_value == FdeValue.T:
        return DecisionStatus.SUSTAINED

    if raw_fde_value == FdeValue.F:
        return DecisionStatus.CONTESTED

    # raw_fde_value == FdeValue.N
    if quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL:
        return DecisionStatus.QUARANTINED_PROPOSAL

    return DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE


def validate_slice_structural_invariants(
    *,
    value_domain_type: ValueDomainType,
    raw_fde_value: FdeValue,
    quarantine_state: QuarantineState,
    open_conflict_ids: Sequence[str],
    slot_consistency_status: SlotConsistencyStatus,
    feasible_region_exact: Sequence[Any] | None,
) -> None:
    """Fail-closed structural coherence validator separated from `compute_decision_status` (M2B-B03 / DEV7-B02).

    Raises THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE if the upstream domain bridge
    emits a structurally impossible slice combination across domain, slot consistency status,
    raw FDE value, quarantine state, open conflict IDs, and feasible region class.
    """
    if not isinstance(value_domain_type, ValueDomainType):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Invalid value_domain_type: {value_domain_type!r}.",
        )
    if not isinstance(slot_consistency_status, SlotConsistencyStatus):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Invalid slot_consistency_status: {slot_consistency_status!r}.",
        )
    if not isinstance(raw_fde_value, FdeValue):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Invalid raw_fde_value: {raw_fde_value!r}.",
        )
    if not isinstance(quarantine_state, QuarantineState):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Invalid quarantine_state: {quarantine_state!r}.",
        )

    # 1. Domain <-> SlotConsistencyStatus partition (REV7.1 §4.2.1: 4/4/5/6, global union == 9)
    allowed = ALLOWED_SLOT_STATES_BY_DOMAIN.get(value_domain_type)
    if allowed is None or slot_consistency_status not in allowed:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"slot_consistency_status={slot_consistency_status.value!r} is forbidden for domain {value_domain_type.value!r}.",
        )

    is_conflicting_slot = slot_consistency_status in CONFLICTING_SLOT_STATES

    # 2. Feasible region presence & emptiness invariants (STR-01, STR-02, STR-06, STR-10)
    if value_domain_type == ValueDomainType.NUMERIC_INTERVAL:
        if feasible_region_exact is None or isinstance(feasible_region_exact, (str, bytes)):
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                "NUMERIC_INTERVAL slice requires a non-null sequence for feasible_region_exact.",
            )
        if is_conflicting_slot and len(feasible_region_exact) != 0:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"Conflicting NUMERIC_INTERVAL state {slot_consistency_status.value!r} must have empty feasible_region_exact, got {len(feasible_region_exact)} interval(s).",
            )
        if not is_conflicting_slot and len(feasible_region_exact) == 0:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"Viable NUMERIC_INTERVAL state {slot_consistency_status.value!r} must have non-empty feasible_region_exact.",
            )
    else:
        if feasible_region_exact is not None:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"Non-numeric domain {value_domain_type.value!r} must have feasible_region_exact == None.",
            )

    # 3. Conflict ID format & bidirectional conflict-state coherence (STR-04, STR-08, STR-09)
    if isinstance(open_conflict_ids, (str, bytes)):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            "open_conflict_ids must be a sequence of conflict ID strings.",
        )
    for cf_id in open_conflict_ids:
        if not isinstance(cf_id, str) or not cf_id.startswith("cf1:") or len(cf_id) <= 4:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"Invalid canonical conflict_id in open_conflict_ids: {cf_id!r}.",
            )

    has_conflicts = len(open_conflict_ids) > 0
    if raw_fde_value == FdeValue.B and not is_conflicting_slot:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"raw_fde_value == B cannot coexist with non-conflicting slot_consistency_status={slot_consistency_status.value!r}.",
        )
    if is_conflicting_slot and not has_conflicts:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Conflicting slot state (raw_fde={raw_fde_value.value}, slot={slot_consistency_status.value}) missing open_conflict_ids.",
        )
    if has_conflicts and not is_conflicting_slot:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"open_conflict_ids={list(open_conflict_ids)!r} present on non-conflicting slot ({raw_fde_value.value}, {slot_consistency_status.value}).",
        )

    # 4. Exact reachable FDE matrix per (domain, slot_consistency_status) (STR-03, STR-04, STR-05, full matrix)
    allowed_fde = ALLOWED_FDE_BY_DOMAIN_AND_STATUS.get((value_domain_type, slot_consistency_status))
    if allowed_fde is None or raw_fde_value not in allowed_fde:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"raw_fde_value={raw_fde_value.value!r} is structurally impossible for "
            f"({value_domain_type.value}, {slot_consistency_status.value}); "
            f"allowed={sorted(v.value for v in (allowed_fde or ()))}.",
        )
