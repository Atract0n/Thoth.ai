"""Finite Canonical Identifiability and Justified Abstention (M2-B Phase B4).

Private & Proprietary (D-019).
Implements verbatim REV7.1 §5 (`B5-R5`, `ACH-07`, `ACH-12`):
  - Strictly finite enumerable `H_admissible` in deterministic `enumeration_order_spec`.
  - Unbounded/infinite hypothesis spaces rejected fail-closed with
    THOTH-ERR-SCHEMA-400:UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01.
  - Existential early stop upon observing 2 distinct query answers (`observed_distinct_answer_count >= 2`).
  - Strict separation of observed_* vs total_* counters (`total_* == None` whenever `enumeration_complete == False`).
  - 4 exhaustive outputs: ABSTAINED_UNIDENTIFIABLE, ABSTAINED_UNRESOLVED_CONFLICT,
    SUSTAINED, ABSTAINED_IDENTIFIABILITY_UNPROVEN.
"""

from __future__ import annotations

import copy
import time
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from thoth_memory.rfc8785_jcs import canonicalize_jcs, sha256_jcs
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    DecisionStatus,
    IdentifiabilityDecisionModel,
    ObservationModelRefModel,
)


@dataclass(frozen=True, slots=True)
class FiniteObservationModel:
    """Explicit finite enumerable observational model M = (H_admissible, f_obs, g_query)."""

    model_id: str
    model_version: str
    admissibility_basis: str
    enumeration_order_spec: str
    query_target: str
    hypotheses: Sequence[dict[str, Any]] | None
    f_obs: Callable[[dict[str, Any]], dict[str, Any]]
    g_query: Callable[[dict[str, Any]], Any]
    is_bounded: bool = True
    missing_discriminating_observation_hint: str | None = None


def evaluate_identifiability(
    *,
    model: FiniteObservationModel,
    observed_output: dict[str, Any],
    max_hypotheses: int,
    deadline_monotonic: float | None = None,
) -> IdentifiabilityDecisionModel:
    """Evaluate finite canonical identifiability over M with deterministic witnesses (REV7.1 §5)."""
    if not model.is_bounded or model.hypotheses is None or not isinstance(model.hypotheses, (list, tuple)):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01",
            f"Model {model.model_id!r} specifies an unbounded or non-enumerable hypothesis domain.",
        )
    if type(max_hypotheses) is not int or max_hypotheses < 1:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_MAX_HYPOTHESES",
            f"max_hypotheses must be an integer >= 1, got {max_hypotheses!r}.",
        )
    if not isinstance(observed_output, dict):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_OBSERVED_OUTPUT",
            "observed_output must be a JSON object.",
        )

    obs_copy = copy.deepcopy(observed_output)
    obs_jcs = canonicalize_jcs(obs_copy)
    obs_sha = sha256_jcs(obs_copy)

    total_space = len(model.hypotheses)
    evaluated = 0
    observed_consistent = 0
    distinct_by_jcs: dict[bytes, tuple[dict[str, Any], Any]] = {}
    witness_hypotheses: list[dict[str, Any]] = []
    witness_values: list[Any] = []
    stopped_early_unidentifiable = False

    for hyp in model.hypotheses:
        if deadline_monotonic is not None and time.monotonic() > deadline_monotonic:
            raise ThothError(
                ThothErrorCode.TIMEOUT_408,
                "COGNITIVE_EVALUATION_TIMEOUT",
                "Identifiability enumeration exceeded cooperative timeout_ms budget.",
            )
        if evaluated >= max_hypotheses:
            break

        evaluated += 1
        pred_obs = model.f_obs(hyp)
        if canonicalize_jcs(pred_obs) != obs_jcs:
            continue

        observed_consistent += 1
        q_val = model.g_query(hyp)
        q_jcs = canonicalize_jcs(q_val)
        if q_jcs not in distinct_by_jcs:
            h_copy = copy.deepcopy(hyp)
            v_copy = copy.deepcopy(q_val)
            distinct_by_jcs[q_jcs] = (h_copy, v_copy)
            witness_hypotheses.append(h_copy)
            witness_values.append(v_copy)
            if len(distinct_by_jcs) >= 2:
                stopped_early_unidentifiable = True
                break

    enumeration_complete = (evaluated == total_space) and (not stopped_early_unidentifiable or evaluated == total_space)
    if stopped_early_unidentifiable and evaluated < total_space:
        enumeration_complete = False

    observed_distinct = len(distinct_by_jcs)
    total_consistent: int | None = observed_consistent if enumeration_complete else None
    total_distinct: int | None = observed_distinct if enumeration_complete else None

    if observed_distinct >= 2:
        decision_status = DecisionStatus.ABSTAINED_UNIDENTIFIABLE
        missing_obs = (
            model.missing_discriminating_observation_hint
            or f"Additional observation required to distinguish {model.query_target} among consistent hypotheses."
        )
        out_witness_h = witness_hypotheses[:2]
        out_witness_v = witness_values[:2]
    elif enumeration_complete and observed_consistent == 0:
        decision_status = DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
        missing_obs = None
        out_witness_h = []
        out_witness_v = []
    elif enumeration_complete and observed_distinct == 1:
        decision_status = DecisionStatus.SUSTAINED
        missing_obs = None
        out_witness_h = []
        out_witness_v = []
    else:
        decision_status = DecisionStatus.ABSTAINED_IDENTIFIABILITY_UNPROVEN
        missing_obs = (
            model.missing_discriminating_observation_hint
            or f"Hypothesis budget max_hypotheses={max_hypotheses} exhausted before proving uniqueness."
        )
        out_witness_h = []
        out_witness_v = []

    obs_ref = ObservationModelRefModel(
        model_id=model.model_id,
        model_version=model.model_version,
        admissibility_basis=model.admissibility_basis,
        enumeration_order_spec=model.enumeration_order_spec,
        max_hypotheses=max_hypotheses,
        enumeration_complete=enumeration_complete,
        evaluated_hypothesis_count=evaluated,
        observed_consistent_count=observed_consistent,
        observed_distinct_answer_count=observed_distinct,
        total_consistent_hypothesis_count=total_consistent,
        total_distinct_query_answer_count=total_distinct,
        observation_set_sha256=obs_sha,
        observed_output=obs_copy,
        divergent_witness_hypotheses=out_witness_h,
        divergent_query_values=out_witness_v,
        missing_discriminating_observation=missing_obs,
    )

    return IdentifiabilityDecisionModel(
        query_target=model.query_target,
        decision_status=decision_status,
        observation_model_ref=obs_ref,
    )
