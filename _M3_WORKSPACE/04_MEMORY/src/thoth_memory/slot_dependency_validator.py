"""Slot Dependency DAG Validator, Static Rule Bundle Validator, and Ancestor Temporal
Boundary Propagator (M1-F — THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM).

Private & Proprietary (D-019).

NOTE ON M1 SCOPE:
- Implements structural DAG validation, reflexive/cyclic slot rejection (THOTH-ERR-CYCLE-422),
  static rule-bundle validation, rollback/reactivation acyclicity revalidation, and
  ancestor temporal boundary propagation (ATA_M0 §5 / M1-F).
- Does NOT implement the M2-B cognitive FDE inference engine.
"""

from __future__ import annotations

import heapq
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable

from thoth_memory.thoth_norm_v1 import format_utc_rfc3339, validate_positive_temporal_interval
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.schema_registry import ThothSchemaRegistry


@dataclass(frozen=True)
class SlotEdge:
    premise_slot: str
    target_slot: str
    justification_id: str | None = None


@dataclass(frozen=True)
class TopologicalValidationResult:
    canonical_order: tuple[str, ...]
    ranks: dict[str, int]
    node_count: int
    edge_count: int


def validate_slot_dag_acyclic(
    edges: Iterable[SlotEdge],
    extra_nodes: Iterable[str] = (),
    query_mode: bool = False,
) -> TopologicalValidationResult:
    """Verify strict acyclicity of G_slot = (V_slot, E_slot) using Kahn's algorithm with min-heap.

    - Rejects reflexive edges (u == v) with THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN.
    - Rejects direct or indirect cycles with THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN
      (or BLOCKED_CYCLE in query-time defense-in-depth mode).
    - Structural complexity: O(|V_slot| log |V_slot| + |E_slot|) for canonical min-heap order.
      (Explicitly separated from internal domain projection costs in M2-B.)
    """
    nodes: set[str] = set(extra_nodes)
    adj: dict[str, set[str]] = defaultdict(set)
    indeg: dict[str, int] = defaultdict(int)
    edge_count = 0

    for edge in edges:
        u = edge.premise_slot
        v = edge.target_slot
        nodes.add(u)
        nodes.add(v)
        if u == v:
            raise ThothError(
                ThothErrorCode.CYCLE_422,
                "BLOCKED_CYCLE" if query_mode else "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN",
                f"Reflexive slot dependency forbidden: {u!r} -> {v!r} (justification={edge.justification_id!r}).",
                {"slot": u, "justification_id": edge.justification_id},
            )
        if v not in adj[u]:
            adj[u].add(v)
            indeg[v] += 1
            edge_count += 1

    heap: list[str] = [n for n in nodes if indeg.get(n, 0) == 0]
    heapq.heapify(heap)
    order: list[str] = []
    ranks: dict[str, int] = {n: 0 for n in nodes}

    while heap:
        u = heapq.heappop(heap)
        order.append(u)
        u_rank = ranks[u]
        for v in sorted(adj.get(u, ())):
            if u_rank + 1 > ranks[v]:
                ranks[v] = u_rank + 1
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)

    if len(order) < len(nodes):
        cyclic_nodes = sorted(n for n in nodes if n not in set(order))
        raise ThothError(
            ThothErrorCode.CYCLE_422,
            "BLOCKED_CYCLE" if query_mode else "CYCLIC_SLOT_DEPENDENCY_FORBIDDEN",
            f"Directed cycle detected in cognitive slot dependency graph involving {cyclic_nodes}.",
            {"cyclic_slots": cyclic_nodes},
        )

    return TopologicalValidationResult(
        canonical_order=tuple(order),
        ranks=ranks,
        node_count=len(nodes),
        edge_count=edge_count,
    )


def check_incremental_justification_acyclic(
    existing_edges: Iterable[SlotEdge],
    premise_slots: Iterable[str],
    target_slot: str,
    justification_id: str | None = None,
) -> None:
    """O(|V_slot| + |E_slot|) write-time gate for APPEND_JUSTIFICATION (Addendum §3.6 & §4).

    1. Reject empty premise set -> THOTH-ERR-SCHEMA-400:EMPTY_JUSTIFICATION_PREMISES.
    2. Reject reflexive dependency (prem == target) -> THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN.
    3. BFS from target_slot in existing_edges; if any premise_slot is reachable from target_slot,
       adding (premise_slot -> target_slot) would close a cycle -> THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN.
    """
    prems = list(premise_slots)
    if not prems:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "EMPTY_JUSTIFICATION_PREMISES",
            "Justification in v0.1 requires len(in_premises) >= 1.",
        )

    prem_set = set(prems)
    if target_slot in prem_set:
        raise ThothError(
            ThothErrorCode.CYCLE_422,
            "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN",
            f"Justification {justification_id!r} introduces reflexive dependency on slot {target_slot!r}.",
            {"slot": target_slot, "justification_id": justification_id},
        )

    adj: dict[str, set[str]] = defaultdict(set)
    for edge in existing_edges:
        adj[edge.premise_slot].add(edge.target_slot)

    visited: set[str] = {target_slot}
    queue: deque[str] = deque([target_slot])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, ()):
            if nxt in prem_set:
                raise ThothError(
                    ThothErrorCode.CYCLE_422,
                    "CYCLIC_SLOT_DEPENDENCY_FORBIDDEN",
                    f"Adding justification {justification_id!r} ({nxt!r} -> {target_slot!r}) closes a directed cycle.",
                    {"premise_slot": nxt, "target_slot": target_slot, "justification_id": justification_id},
                )
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)


def validate_static_rule_bundle(
    bundle: dict[str, Any],
    registry: ThothSchemaRegistry | None = None,
) -> TopologicalValidationResult:
    """Validate declarative positive_rules_v0.1.yaml at boot/load (Addendum §3.6 Control Point 1).

    Rejects:
      - out_premises or non-v0.1 fragments -> THOTH-ERR-SCHEMA-400:UNSUPPORTED_RULE_FRAGMENT_IN_V01
      - empty in_premises -> THOTH-ERR-SCHEMA-400:UNSUPPORTED_RULE_FRAGMENT_IN_V01
      - reflexive or cyclic predicate-slot rule schemas -> THOTH-ERR-CYCLE-422:CYCLIC_RULE_SCHEMA_FORBIDDEN
    """
    if not isinstance(bundle, dict):
        raise ThothError(ThothErrorCode.SCHEMA_400, "UNSUPPORTED_RULE_FRAGMENT_IN_V01", "Rule bundle must be a mapping.")

    if bundle.get("fragment") != "POSITIVE_ACYCLIC_SLOT_DAG_V01" or bundle.get("forbid_out_premises") is not True:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "UNSUPPORTED_RULE_FRAGMENT_IN_V01",
            "Only POSITIVE_ACYCLIC_SLOT_DAG_V01 with forbid_out_premises=true is allowed in v0.1.",
        )

    rules = bundle.get("rules", [])
    if not isinstance(rules, list):
        raise ThothError(ThothErrorCode.SCHEMA_400, "UNSUPPORTED_RULE_FRAGMENT_IN_V01", "rules must be a list.")

    for rule in rules:
        if not isinstance(rule, dict):
            raise ThothError(ThothErrorCode.SCHEMA_400, "UNSUPPORTED_RULE_FRAGMENT_IN_V01", "Rule entry must be an object.")
        if "out_premises" in rule:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "UNSUPPORTED_RULE_FRAGMENT_IN_V01",
                f"Rule {rule.get('rule_id')!r} contains out_premises, forbidden in v0.1 (D-015 / Addendum).",
            )
        if not rule.get("in_premises"):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "UNSUPPORTED_RULE_FRAGMENT_IN_V01",
                f"Rule {rule.get('rule_id')!r} must have len(in_premises) >= 1.",
            )

    reg = registry or ThothSchemaRegistry()
    reg.validate("slot_dependency_rule.schema.json", bundle)

    edges: list[SlotEdge] = []
    for rule in rules:
        target_slot = rule["target_predicate_slot"]
        for prem in rule["in_premises"]:
            edges.append(SlotEdge(prem["predicate_slot"], target_slot, rule["rule_id"]))

    try:
        return validate_slot_dag_acyclic(edges)
    except ThothError as exc:
        if exc.code == ThothErrorCode.CYCLE_422:
            raise ThothError(
                ThothErrorCode.CYCLE_422,
                "CYCLIC_RULE_SCHEMA_FORBIDDEN",
                f"Static rule bundle contains reflexive/cyclic predicate dependency: {exc}",
                exc.details,
            ) from exc
        raise


def collect_ancestor_temporal_boundaries(
    *,
    target_slot: str,
    query_start_utc: str,
    query_end_utc: str,
    slot_edges: Iterable[SlotEdge],
    scopes_by_slot: dict[str, list[tuple[str, str | None]]],
) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    """Collect temporal partition boundaries propagating ALL ancestor slots in G_slot (ATA_M0 §5 / M1-F).

    Given query_interval = [q_start, q_end) (q_start < q_end):
    1. Validate G_slot acyclicity (fail-closed THOTH-ERR-CYCLE-422 on cycle).
    2. Traverse reverse edges from target_slot to gather {target_slot} U ancestors(target_slot).
    3. Collect {q_start, q_end} union every valid_from / valid_to strictly inside (q_start, q_end)
       from all scopes (claims, direct evidences, undercutters, justifications) attached to those slots.
    4. Return (sorted_unique_boundaries_utc, elementary_slices) with guaranteed m >= 1 non-empty slices.
    """
    q_start_dt, q_end_dt = validate_positive_temporal_interval(query_start_utc, query_end_utc)
    assert q_end_dt is not None

    edge_list = list(slot_edges)
    validate_slot_dag_acyclic(edge_list, extra_nodes=[target_slot], query_mode=True)

    rev_adj: dict[str, set[str]] = defaultdict(set)
    for edge in edge_list:
        rev_adj[edge.target_slot].add(edge.premise_slot)

    relevant_slots: set[str] = {target_slot}
    queue: deque[str] = deque([target_slot])
    while queue:
        cur = queue.popleft()
        for parent in rev_adj.get(cur, ()):
            if parent not in relevant_slots:
                relevant_slots.add(parent)
                queue.append(parent)

    boundaries_dt: set[datetime] = {q_start_dt, q_end_dt}
    for slot in sorted(relevant_slots):
        for v_from, v_to in scopes_by_slot.get(slot, []):
            s_dt, e_dt = validate_positive_temporal_interval(v_from, v_to)
            if q_start_dt < s_dt < q_end_dt:
                boundaries_dt.add(s_dt)
            if e_dt is not None and q_start_dt < e_dt < q_end_dt:
                boundaries_dt.add(e_dt)

    ordered_dt = sorted(boundaries_dt)
    ordered_str = tuple(format_utc_rfc3339(dt) for dt in ordered_dt)
    slices = tuple((ordered_str[i], ordered_str[i + 1]) for i in range(len(ordered_str) - 1))
    return ordered_str, slices
