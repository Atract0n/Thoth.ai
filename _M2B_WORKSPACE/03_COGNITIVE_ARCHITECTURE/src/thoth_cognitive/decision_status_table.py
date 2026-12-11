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
    """Fail-closed structural coherence validator separated from `compute_decision_status` (M2B-B03).

    Raises THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE if the upstream domain bridge
    emits a structurally impossible slice combination.
    """
    allowed = ALLOWED_SLOT_STATES_BY_DOMAIN.get(value_domain_type)
    if allowed is None or slot_consistency_status not in allowed:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"slot_consistency_status={slot_consistency_status.value!r} is forbidden for domain {value_domain_type.value!r}.",
        )

    if value_domain_type == ValueDomainType.NUMERIC_INTERVAL:
        if feasible_region_exact is None:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                "NUMERIC_INTERVAL slice requires non-null feasible_region_exact list.",
            )
    else:
        if feasible_region_exact is not None:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"Non-numeric domain {value_domain_type.value!r} must have feasible_region_exact == None.",
            )

    # Conflict consistency checks
    is_conflicting_slot = slot_consistency_status in CONFLICTING_SLOT_STATES
    has_conflicts = len(open_conflict_ids) > 0
    if (raw_fde_value == FdeValue.B or is_conflicting_slot) and not has_conflicts:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Conflicting state (raw_fde={raw_fde_value.value}, slot={slot_consistency_status.value}) missing open_conflict_ids.",
        )
    if has_conflicts and not (raw_fde_value == FdeValue.B or is_conflicting_slot):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"open_conflict_ids={list(open_conflict_ids)!r} present on non-conflicting slice ({raw_fde_value.value}, {slot_consistency_status.value}).",
        )

    # Impossible FDE vs non-conflicting slot combinations
    if raw_fde_value == FdeValue.T and slot_consistency_status in {
        SlotConsistencyStatus.UNASSIGNED,
        SlotConsistencyStatus.REFUTED_ONLY,
        SlotConsistencyStatus.NEGATIONS_ONLY,
    }:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"raw_fde_value == T cannot coexist with slot_consistency_status == {slot_consistency_status.value!r}.",
        )

    if raw_fde_value == FdeValue.F and slot_consistency_status == SlotConsistencyStatus.UNASSIGNED:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            "raw_fde_value == F cannot coexist with slot_consistency_status == UNASSIGNED.",
        )

    # Non-conflicting BOOLEAN/FREE_TEXT: CONSISTENT_UNIQUE implies T, REFUTED_ONLY implies F, UNASSIGNED implies N
    if value_domain_type in (ValueDomainType.BOOLEAN, ValueDomainType.FREE_TEXT):
        if slot_consistency_status == SlotConsistencyStatus.UNASSIGNED and raw_fde_value != FdeValue.N:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"{value_domain_type.value} UNASSIGNED must have raw_fde_value == N.",
            )
        if slot_consistency_status == SlotConsistencyStatus.CONSISTENT_UNIQUE and raw_fde_value != FdeValue.T:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"{value_domain_type.value} CONSISTENT_UNIQUE must have raw_fde_value == T.",
            )
        if slot_consistency_status == SlotConsistencyStatus.REFUTED_ONLY and raw_fde_value != FdeValue.F:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCONSISTENT_SLICE_STATE",
                f"{value_domain_type.value} REFUTED_ONLY must have raw_fde_value == F.",
            )

    # Valid QuarantineState check
    if not isinstance(quarantine_state, QuarantineState):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "INCONSISTENT_SLICE_STATE",
            f"Invalid quarantine_state: {quarantine_state!r}.",
        )
