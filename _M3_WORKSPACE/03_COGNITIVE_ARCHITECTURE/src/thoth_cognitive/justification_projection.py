"""Justification Projection and Explicit AFFIRM/NEGATE Premise Evaluation (M2-B Phase B3 / M2B-B04).

Private & Proprietary (D-019).
Implements verbatim THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md §3.3 Phase 3.2:
  - Premise AFFIRM requires raw_fde_value == T (equivalent to SUSTAINED with NONE quarantine).
  - Premise NEGATE requires raw_fde_value == F (equivalent to CONTESTED with NONE quarantine).
  - BOTH require quarantine_state == NONE, open_conflict_ids == [], non-conflicting
    slot_consistency_status, exact target match, and prior topological consolidation.
  - raw_fde_value == N NEVER satisfies a NEGATE premise (zero negation-by-failure in v0.1).
  - Internal AND across len(in_premises) >= 1; logical OR across alternative justifications.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Callable

from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimPolarity,
    FdeValue,
    IntrinsicJustificationStatus,
    QuarantineState,
    ValueDomainType,
)

from thoth_cognitive.decision_status_table import CONFLICTING_SLOT_STATES
from thoth_cognitive.entities import (
    JustificationRecord,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    unfreeze_json_value,
)
from thoth_cognitive.material_aggregation import AggregatedSlice
from thoth_cognitive.scope import QueryIntervalRecord, covers


class EffectiveJustificationStatus(StrEnum):
    NOT_IN_SCOPE = "NOT_IN_SCOPE"
    RETRACTED = "RETRACTED"
    EFFECTIVE_UNDERCUT = "EFFECTIVE_UNDERCUT"
    PREMISES_UNSATISFIED = "PREMISES_UNSATISFIED"
    EFFECTIVE_VALID = "EFFECTIVE_VALID"


def parse_premise_query_target(
    *,
    premise: PremiseSpec,
    premise_prop: PropositionRecord,
) -> QueryTargetSpec | None:
    """Convert a premise's `target_query_spec` into a canonical typed `QueryTargetSpec`."""
    dt = premise_prop.value_domain_type
    raw = unfreeze_json_value(premise.target_query_spec)
    if not isinstance(raw, dict):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_QUERY_TARGET_SPEC",
            f"Premise target_query_spec must be an object, got {type(raw).__name__}.",
        )

    if dt == ValueDomainType.BOOLEAN:
        return QueryTargetSpec.for_boolean()

    if dt == ValueDomainType.FREE_TEXT:
        txt = raw.get("canonical_text")
        if txt is None:
            return None
        if not isinstance(txt, str) or not txt.strip():
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                "FREE_TEXT premise canonical_text must be a non-empty string when provided.",
            )
        return QueryTargetSpec.for_free_text(txt)

    if dt == ValueDomainType.EXCLUSIVE_ENUM:
        val = raw.get("value")
        if not isinstance(val, str) or not val:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                f"EXCLUSIVE_ENUM premise for {premise.proposition_key!r} requires non-empty 'value'.",
            )
        return QueryTargetSpec.for_enum_value(val)

    if dt == ValueDomainType.NUMERIC_INTERVAL:
        iv_raw = raw.get("interval") if "interval" in raw else raw
        if not isinstance(iv_raw, dict) or not {"low_exact", "low_closed", "high_exact", "high_closed"}.issubset(
            iv_raw.keys()
        ):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_QUERY_TARGET_SPEC",
                f"NUMERIC_INTERVAL premise for {premise.proposition_key!r} requires canonical interval wire bounds.",
            )
        return QueryTargetSpec.for_numeric_interval_wire(dict(iv_raw))

    raise ThothError(
        ThothErrorCode.INTEGRITY_500,
        "UNSUPPORTED_DOMAIN_TYPE",
        f"Unsupported premise domain type: {dt!r}",
    )


def is_premise_satisfied(
    *,
    premise: PremiseSpec,
    consolidated_slice: AggregatedSlice,
) -> bool:
    """Exact Addendum §3.3 Phase 3.2 premise satisfaction predicate (M2B-B04).

    - AFFIRM requires raw_fde_value == T.
    - NEGATE requires raw_fde_value == F (NEVER N!).
    - Both require quarantine_state == NONE, open_conflict_ids == [], and non-conflicting slot state.
    """
    if consolidated_slice.quarantine_state != QuarantineState.NONE:
        return False
    if len(consolidated_slice.open_conflict_ids) > 0:
        return False
    if consolidated_slice.slot_consistency_status in CONFLICTING_SLOT_STATES:
        return False

    if premise.required_polarity == ClaimPolarity.AFFIRM:
        return consolidated_slice.raw_fde_value == FdeValue.T
    if premise.required_polarity == ClaimPolarity.NEGATE:
        return consolidated_slice.raw_fde_value == FdeValue.F
    return False


def classify_justification_pre_premise(
    *,
    justification: JustificationRecord,
    slice_interval: QueryIntervalRecord,
    is_undercut: bool,
) -> EffectiveJustificationStatus | None:
    """Phase 1 pre-premise filter (Addendum §3.3 Phase 1.2). Returns None if candidate for J_cand(S)."""
    if not covers(justification.scope, slice_interval):
        return EffectiveJustificationStatus.NOT_IN_SCOPE
    if justification.intrinsic_status != IntrinsicJustificationStatus.ASSERTED_ACTIVE:
        return EffectiveJustificationStatus.RETRACTED
    if is_undercut:
        return EffectiveJustificationStatus.EFFECTIVE_UNDERCUT
    return None


def evaluate_justification_premises(
    *,
    justification: JustificationRecord,
    resolve_premise_slice: Callable[[PremiseSpec], AggregatedSlice | None],
) -> tuple[EffectiveJustificationStatus, tuple[AggregatedSlice, ...]]:
    """Phase 3.2 AND evaluation over len(in_premises) >= 1 using already-consolidated ancestor slices."""
    if not justification.in_premises:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "EMPTY_JUSTIFICATION_PREMISES",
            f"Justification {justification.justification_id!r} violates len(in_premises) >= 1.",
        )

    matched_slices: list[AggregatedSlice] = []
    for prem in justification.in_premises:
        sl = resolve_premise_slice(prem)
        if sl is None or not is_premise_satisfied(premise=prem, consolidated_slice=sl):
            return EffectiveJustificationStatus.PREMISES_UNSATISFIED, ()
        matched_slices.append(sl)
    return EffectiveJustificationStatus.EFFECTIVE_VALID, tuple(matched_slices)
