"""Formal Comparative Baselines (B1a, B1b, B2, B3) & Regression Control CTRL-REV6 (M2-B Phase B4/B5).

Private & Proprietary (D-019).
Matches THOTH_EXPERIMENT_PLAN_v0.7.md §3 verbatim:
  - B1a: Classical logic with explicit contradiction rejection (drops/rejects conflicting claims).
  - B1b: Unrestricted classical logic with Ex Falso Quodlibet (derives arbitrary q_i under B).
  - B2:  Last-Write-Wins (silently overwrites prior claims, losing conflicts & permutation invariance).
  - B3:  Pure Belnap-Dunn FDE without justification DAG (local direct evidence only).
  - CTRL-REV6: Naive Aff_Inter interval rule from REV6 demonstrating ACH-01 B->N / B->F / F->N failures.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from thoth_runtime.models_pydantic import ClaimPolarity, FdeValue

from thoth_cognitive.domain_fde_bridge import EffectiveAssertion, evaluate_domain_slot
from thoth_cognitive.entities import CognitiveGraphSnapshot, QueryTargetSpec
from thoth_cognitive.positive_graph import evaluate_slice_on_dag
from thoth_cognitive.rational_intervals import RationalIntervalExact, intersect_all
from thoth_cognitive.scope import QueryIntervalRecord
from thoth_cognitive.witness_fde_1d import ClaimInterval, greedy_neg_cover_mlogm


@dataclass(frozen=True, slots=True)
class BaselineOutcome:
    baseline_id: str
    preserved_claim_ids: tuple[str, ...]
    conflict_preserved: bool
    derived_arbitrary_propositions: tuple[str, ...]
    raw_fde_value: FdeValue
    derived_conclusion_supported: bool


def run_baseline_b1a_classical_reject(
    assertions: Sequence[EffectiveAssertion],
) -> BaselineOutcome:
    """B1a: Classical logic with explicit rejection — rejects any conflicting subsequent claim."""
    accepted: list[EffectiveAssertion] = []
    for a in assertions:
        conflict = any(
            (prev.effective_polarity != a.effective_polarity) or (prev.object_value != a.object_value)
            for prev in accepted
        )
        if conflict:
            # Explicit classical rejection: drops conflicting assertion, never preserves B
            continue
        accepted.append(a)
    if not accepted:
        fde = FdeValue.N
    elif accepted[0].effective_polarity == ClaimPolarity.AFFIRM:
        fde = FdeValue.T
    else:
        fde = FdeValue.F
    return BaselineOutcome(
        baseline_id="B1a",
        preserved_claim_ids=tuple(a.claim_id for a in accepted),
        conflict_preserved=False,
        derived_arbitrary_propositions=(),
        raw_fde_value=fde,
        derived_conclusion_supported=False,
    )


def run_baseline_b1b_classical_efq(
    *,
    has_contradiction_on_any_slot: bool,
    independent_propositions: Sequence[str],
) -> BaselineOutcome:
    """B1b: Unrestricted classical logic (Ex Falso Quodlibet) — explodes all independent q_i under contradiction."""
    exploded = tuple(independent_propositions) if has_contradiction_on_any_slot else ()
    return BaselineOutcome(
        baseline_id="B1b",
        preserved_claim_ids=(),
        conflict_preserved=False,
        derived_arbitrary_propositions=exploded,
        raw_fde_value=FdeValue.T if has_contradiction_on_any_slot else FdeValue.N,
        derived_conclusion_supported=has_contradiction_on_any_slot,
    )


def run_baseline_b2_last_write_wins(
    assertions_in_arrival_order: Sequence[EffectiveAssertion],
) -> BaselineOutcome:
    """B2: Last-Write-Wins — silently overwrites previous claims; breaks conflict preservation & permutation invariance."""
    if not assertions_in_arrival_order:
        return BaselineOutcome("B2", (), False, (), FdeValue.N, False)
    winner = assertions_in_arrival_order[-1]
    fde = FdeValue.T if winner.effective_polarity == ClaimPolarity.AFFIRM else FdeValue.F
    return BaselineOutcome(
        baseline_id="B2",
        preserved_claim_ids=(winner.claim_id,),
        conflict_preserved=False,
        derived_arbitrary_propositions=(),
        raw_fde_value=fde,
        derived_conclusion_supported=False,
    )


def run_baseline_b3_pure_fde_no_justifications(
    *,
    snapshot: CognitiveGraphSnapshot,
    proposition_key: str,
    slice_interval: QueryIntervalRecord,
    query_interval: QueryIntervalRecord,
    query_target: QueryTargetSpec | None = None,
) -> BaselineOutcome:
    """B3: Pure Belnap-Dunn FDE on direct evidence only (strips justification DAG completely)."""
    stripped = CognitiveGraphSnapshot.build(
        head=snapshot.head,
        sources=list(snapshot.sources.values()),
        propositions=list(snapshot.propositions.values()),
        claims=list(snapshot.claims.values()),
        evidences=list(snapshot.evidences.values()),
        justifications=[],
        conflicts=list(snapshot.conflicts.values()),
    )
    sl = evaluate_slice_on_dag(
        snapshot=stripped,
        target_slot=proposition_key,
        target_query=query_target,
        slice_interval=slice_interval,
        query_interval=query_interval,
    )
    return BaselineOutcome(
        baseline_id="B3",
        preserved_claim_ids=tuple(sl.model.provenance_tuple.active_claim_ids),
        conflict_preserved=bool(sl.open_conflict_ids),
        derived_arbitrary_propositions=(),
        raw_fde_value=sl.raw_fde_value,
        derived_conclusion_supported=(sl.raw_fde_value == FdeValue.T),
    )


def run_control_rev6_naive_aff_inter(
    *,
    a_set: Sequence[ClaimInterval],
    n_set: Sequence[ClaimInterval],
    query_k: RationalIntervalExact,
) -> FdeValue:
    """CTRL-REV6: Naive REV6 Aff_Inter rule reproducing ACH-01 regressions (B->N, B->F, F->N)."""
    aff_inter = intersect_all(ci.interval for ci in a_set) if a_set else None
    e_pos = (aff_inter is not None) and aff_inter.subset_of(query_k)
    covered, _ = greedy_neg_cover_mlogm(n_set, query_k)
    e_neg = ((aff_inter is not None) and (aff_inter.intersect(query_k) is None)) or covered
    if e_pos and e_neg:
        return FdeValue.B
    if e_pos:
        return FdeValue.T
    if e_neg:
        return FdeValue.F
    return FdeValue.N
