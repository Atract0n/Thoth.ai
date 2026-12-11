"""Phase B5 Formal Inference Addendum Suite: INF-T01 through INF-T10 (10/10 end-to-end protocols).

Private & Proprietary (D-019).
Covers M1.2 write-gate + cognitive defensive query-gate + PREM-01..08 + brute-force fixed-point oracle.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from thoth_cognitive.baselines import run_baseline_b3_pure_fde_no_justifications
from thoth_cognitive.engine import ThothCognitiveEngine
from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    EvidenceRecord,
    JustificationRecord,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    SnapshotHead,
    SourceRecord,
)
from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph, evaluate_slice_on_dag
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_memory.attestation import (
    HmacKeyRecord,
    HmacKeyring,
    compute_canonical_write_digest,
    sign_decision_attestation,
)
from thoth_memory.owner_auth_ed25519 import (
    OwnerPublicKeyRecord,
    OwnerPublicKeyring,
    generate_ephemeral_ed25519_keypair,
)
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_memory.write_policy import MemoryWritePolicyEngine
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    DecisionStatus,
    EvidenceStance,
    FdeValue,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    OverallDecisionStatus,
    QuarantineState,
    ReliabilityTier,
    SlotConsistencyStatus,
    SourceStatus,
    ValueDomainType,
)

from oracles.brute_force_dag import (
    oracle_brute_fixed_point_dag,
    oracle_evaluate_full_dag_state_at_fixed_point,
)


def _enumerate_distinct_topological_orders(
    nodes: list[str],
    edges: list[tuple[str, str]],
    *,
    limit: int = 5,
) -> list[tuple[str, ...]]:
    """Deterministic backtracking Kahn enumeration of up to `limit` genuinely distinct valid topological orders (C-02)."""
    unique_nodes = sorted(set(nodes))
    adj: dict[str, set[str]] = {n: set() for n in unique_nodes}
    indeg: dict[str, int] = {n: 0 for n in unique_nodes}
    for u, v in set(edges):
        if u in adj and v in adj and v not in adj[u]:
            adj[u].add(v)
            indeg[v] += 1

    results: list[tuple[str, ...]] = []
    chosen: list[str] = []
    remaining: set[str] = set(unique_nodes)

    def _backtrack() -> None:
        if len(results) >= limit:
            return
        if not remaining:
            results.append(tuple(chosen))
            return
        ready = sorted(n for n in remaining if indeg[n] == 0)
        for node in ready:
            if len(results) >= limit:
                return
            remaining.remove(node)
            chosen.append(node)
            for nxt in adj[node]:
                indeg[nxt] -= 1
            _backtrack()
            for nxt in adj[node]:
                indeg[nxt] += 1
            chosen.pop()
            remaining.add(node)

    _backtrack()
    return results


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
T0 = "2026-01-01T18:00:00.000Z"
T1 = "2026-01-01T18:30:00.000Z"
T2 = "2026-01-01T19:00:00.000Z"
T3 = "2026-01-01T20:00:00.000Z"


def _sc(vfrom: str = T0, vto: str | None = T3) -> ScopeRecord:
    return ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=vfrom, valid_to=vto)


def _src(sid: str = "s1") -> SourceRecord:
    return SourceRecord(
        source_id=sid, source_type="primary", name=sid, author_or_org="THOTH",
        uri_or_location=f"local://{sid}", acquired_at_utc=T0, license_spdx="PROPRIETARY",
        content_sha256="a" * 64, independence_group_id=f"ig-{sid}",
        reliability_tier=ReliabilityTier.TIER_1_VERIFIED_PRIMARY, status=SourceStatus.ACTIVE,
    )


def _prop(subj: str, pred: str, dt: ValueDomainType = ValueDomainType.BOOLEAN, cfg: dict[str, Any] | None = None, canonical_text: str | None = None) -> PropositionRecord:
    pk = make_propkey_v1(domain_type=dt, subject_id=subj, predicate_id=pred, domain="ops", qualifiers={}, canonical_text=canonical_text)
    return PropositionRecord(proposition_key=pk, subject_id=subj, predicate_id=pred, value_domain_type=dt, domain="ops", qualifiers=(), domain_config=cfg or {})


def _claim(cid: str, prop: PropositionRecord, *, pol: ClaimPolarity = ClaimPolarity.AFFIRM, val: Any = True, scope: ScopeRecord | None = None) -> ClaimRecord:
    return ClaimRecord(
        claim_id=cid, proposition_key=prop.proposition_key, polarity=pol, object_value=val,
        scope=scope or _sc(), origin_source_id="s1", origin_type="sensor",
        quarantine_state=QuarantineState.NONE, lifecycle_status=ClaimLifecycleStatus.ACTIVE, event_seq_created=1,
    )


def _ev(eid: str, src_id: str = "s1", *, stance: EvidenceStance = EvidenceStance.SUPPORTS, claim_id: str | None = None, target_ev: str | None = None, target_just: str | None = None, scope: ScopeRecord | None = None, intrinsic: IntrinsicEvidenceStatus = IntrinsicEvidenceStatus.ASSERTED_ACTIVE) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=eid, source_id=src_id, stance=stance, claim_id=claim_id, target_evidence_id=target_ev, target_justification_id=target_just,
        evidence_kind="telemetry", strength_class="HIGH", scope=scope or _sc(), method="direct",
        excerpt_or_payload_hash="b" * 64, rationale="inf", quarantine_state=QuarantineState.NONE,
        intrinsic_status=intrinsic, created_at_utc=T0, event_seq_created=1,
    )


def _prem(pk: str, pol: ClaimPolarity = ClaimPolarity.AFFIRM, spec: dict[str, Any] | None = None) -> PremiseSpec:
    return PremiseSpec(proposition_key=pk, target_query_spec=spec or {}, required_polarity=pol)


def _just(jid: str, tc: ClaimRecord, prems: list[PremiseSpec], *, scope: ScopeRecord | None = None) -> JustificationRecord:
    return JustificationRecord(
        justification_id=jid, target_claim_id=tc.claim_id, target_proposition_key=tc.proposition_key,
        inference_id=f"inf-{jid}", in_premises=tuple(prems), scope=scope or _sc(), evidence_ids=(),
        rule_id="r-inf", rule_version="1.0.0", intrinsic_status=IntrinsicJustificationStatus.ASSERTED_ACTIVE, event_seq_created=1,
    )


def _snap(*, props: list[PropositionRecord], claims: list[ClaimRecord], evidences: list[EvidenceRecord], justs: list[JustificationRecord], sources: list[SourceRecord] | None = None) -> CognitiveGraphSnapshot:
    return CognitiveGraphSnapshot.build(
        head=SnapshotHead(1, "0" * 64, 1, T0),
        sources=sources or [_src("s1"), _src("s2")],
        propositions=props, claims=claims, evidences=evidences, justifications=justs, conflicts=[],
    )


def _make_mem(tmp_path: Path, *, rules: list[dict[str, Any]] | None = None):
    db_path = tmp_path / "inf_test.sqlite"
    hmac_key = HmacKeyRecord("hk1", b"M" * 32, NOW - timedelta(days=1), NOW + timedelta(days=30))
    priv, _ = generate_ephemeral_ed25519_keypair()
    owner_kr = OwnerPublicKeyring([OwnerPublicKeyRecord("ok1", priv.public_key(), NOW - timedelta(days=1), NOW + timedelta(days=30))])
    bundle = None
    if rules is not None:
        bundle = {
            "bundle_version": "inf-test-v0.1.0",
            "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
            "forbid_out_premises": True,
            "acyclic_slot_dag_required": True,
            "forbid_reflexive_slot_edges": True,
            "rules": rules,
        }
    mem = MemoryWritePolicyEngine(
        db_path,
        hmac_keyring=HmacKeyring([hmac_key]),
        owner_keyring=owner_kr,
        positive_rules_bundle=bundle,
        clock_fn=lambda: NOW,
    )
    return db_path, mem, hmac_key


def _write(mem: MemoryWritePolicyEngine, key: HmacKeyRecord, idx: int, op: str, payload: dict[str, Any]):
    head = mem.get_head()
    digest = compute_canonical_write_digest(contract_version="0.7.0-draft", target_layer="SEMANTIC", operation=op, payload=payload)
    att = sign_decision_attestation(
        key=key, validation_decision_id=f"vd-{idx}", request_id=f"req-{idx}", idempotency_key=f"idem-{idx}",
        nonce=f"nonce-inf-{idx:04d}", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=head["head_event_seq"], observed_head_event_sha256=head["head_event_sha256"],
        canonical_payload_sha256=digest, issued_at_utc=NOW, ttl_seconds=30,
    )
    return mem.execute_semantic_write(
        request_id=f"req-{idx}", idempotency_key=f"idem-{idx}", target_layer="SEMANTIC",
        operation=op, payload=payload, decision_attestation=att, contract_version="0.7.0-draft", now_utc=NOW,
    )


@pytest.mark.m2b_b5
def test_inf_t01_reflexive_enum(tmp_path: Path):
    """INF-T01: Reflexive p_cor(red => blue) rejected 422 on write & query; valid q -> p_cor accepted."""
    db_path, mem, hk = _make_mem(
        tmp_path,
        rules=[{"rule_id": "r-valid", "rule_version": "1.0.0", "target_predicate_slot": "color", "in_premises": [{"predicate_slot": "trigger", "required_polarity": "AFFIRM"}]}],
    )
    cog = ThothCognitiveEngine()

    _write(mem, hk, 1, "REGISTER_SOURCE", {"source_id": "s1", "source_type": "primary", "name": "S1", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
    pk_cor = make_propkey_v1(domain_type="EXCLUSIVE_ENUM", subject_id="Obj-1", predicate_id="color", domain="ops", qualifiers={})
    pk_q = make_propkey_v1(domain_type="BOOLEAN", subject_id="Obj-1", predicate_id="trigger", domain="ops", qualifiers={})
    d_cfg = {"allowed_values": ["red", "blue"]}

    _write(mem, hk, 2, "APPEND_CLAIM", {"claim_id": "c_red", "proposition_key": pk_cor, "subject_id": "Obj-1", "predicate_id": "color", "value_domain_type": "EXCLUSIVE_ENUM", "domain_config": d_cfg, "polarity": "AFFIRM", "object_value": "red", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 3, "APPEND_CLAIM", {"claim_id": "c_blue", "proposition_key": pk_cor, "subject_id": "Obj-1", "predicate_id": "color", "value_domain_type": "EXCLUSIVE_ENUM", "domain_config": d_cfg, "polarity": "AFFIRM", "object_value": "blue", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 4, "APPEND_EVIDENCE", {"evidence_id": "e_red", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c_red", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "method": "direct", "excerpt_or_payload_hash": "b" * 64, "rationale": "red", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})

    seq_before = mem.get_head()["head_event_seq"]
    with pytest.raises(ThothError) as exc_422:
        _write(mem, hk, 5, "APPEND_JUSTIFICATION", {"justification_id": "j_self", "target_claim_id": "c_blue", "target_proposition_key": pk_cor, "inference_id": "inf-self", "rule_id": "r-self", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pk_cor, "required_polarity": "AFFIRM", "target_query_spec": {"value": "red"}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
    assert exc_422.value.code == ThothErrorCode.CYCLE_422
    assert mem.get_head()["head_event_seq"] == seq_before

    assert cog.evaluate_query(snapshot=cog.load_snapshot(db_path), proposition_key=pk_cor, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_enum_value("red")).overall_decision_status == OverallDecisionStatus.SUSTAINED

    p_cor_rec = _prop("Obj-1", "color", ValueDomainType.EXCLUSIVE_ENUM, d_cfg)
    c_blue_rec = _claim("c_blue", p_cor_rec, val="blue")
    snap_corrupt = _snap(props=[p_cor_rec], claims=[c_blue_rec], evidences=[], justs=[_just("j_self", c_blue_rec, [_prem(p_cor_rec.proposition_key, ClaimPolarity.AFFIRM, {"value": "red"})])])
    with pytest.raises(ThothError) as exc_q:
        cog.evaluate_query(snapshot=snap_corrupt, proposition_key=p_cor_rec.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_enum_value("red"))
    assert exc_q.value.code == ThothErrorCode.CYCLE_422 and exc_q.value.reason == "BLOCKED_CYCLE"

    _write(mem, hk, 6, "APPEND_CLAIM", {"claim_id": "c_q", "proposition_key": pk_q, "subject_id": "Obj-1", "predicate_id": "trigger", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 7, "APPEND_EVIDENCE", {"evidence_id": "e_q", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c_q", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "method": "direct", "excerpt_or_payload_hash": "c" * 64, "rationale": "q", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})
    _write(mem, hk, 8, "APPEND_JUSTIFICATION", {"justification_id": "j_q_blue", "target_claim_id": "c_blue", "target_proposition_key": pk_cor, "inference_id": "inf-valid", "rule_id": "r-valid", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pk_q, "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
    assert cog.evaluate_query(snapshot=cog.load_snapshot(db_path), proposition_key=pk_cor, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_enum_value("red")).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT


@pytest.mark.m2b_b5
def test_inf_t02_reflexive_all_three_other_domains(tmp_path: Path):
    """INF-T02: Reflexive p -> p rejected 422 in BOOLEAN, FREE_TEXT and NUMERIC_INTERVAL."""
    db_path, mem, hk = _make_mem(tmp_path)
    cog = ThothCognitiveEngine()
    _write(mem, hk, 1, "REGISTER_SOURCE", {"source_id": "s1", "source_type": "primary", "name": "S1", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})

    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}
    cases = [
        ("BOOLEAN", {}, True, None, QueryTargetSpec.for_boolean(), {}),
        ("FREE_TEXT", {}, "alpha note", "alpha note", QueryTargetSpec.for_free_text("alpha note"), {"canonical_text": "alpha note"}),
        ("NUMERIC_INTERVAL", u_cfg, {"low_exact": "30/1", "low_closed": True, "high_exact": "40/1", "high_closed": True, "unit_si": "K"}, None, QueryTargetSpec.for_numeric_interval_wire({"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}), {"interval": {"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}}),
    ]
    idx = 2
    for dt_s, cfg, obj_val, c_txt, qt, prem_ts in cases:
        pk = make_propkey_v1(domain_type=dt_s, subject_id=f"Self-{dt_s}", predicate_id="p", domain="ops", qualifiers={}, canonical_text=c_txt)
        cid = f"c_{dt_s}"
        _write(mem, hk, idx, "APPEND_CLAIM", {"claim_id": cid, "proposition_key": pk, "subject_id": f"Self-{dt_s}", "predicate_id": "p", "value_domain_type": dt_s, "domain_config": cfg, "polarity": "NEGATE", "object_value": obj_val, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
        idx += 1
        seq_b = mem.get_head()["head_event_seq"]
        with pytest.raises(ThothError) as e_ref:
            _write(mem, hk, idx, "APPEND_JUSTIFICATION", {"justification_id": f"j_{dt_s}", "target_claim_id": cid, "target_proposition_key": pk, "inference_id": f"inf-{dt_s}", "rule_id": "r-self", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pk, "required_polarity": "AFFIRM", "target_query_spec": prem_ts}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
        assert e_ref.value.code == ThothErrorCode.CYCLE_422 and e_ref.value.reason == "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN"
        assert mem.get_head()["head_event_seq"] == seq_b
        idx += 1

        p_rec = _prop(f"Self-{dt_s}", "p", ValueDomainType(dt_s), cfg, c_txt)
        c_rec = _claim(cid, p_rec, pol=ClaimPolarity.NEGATE, val=obj_val)
        sn_bad = _snap(props=[p_rec], claims=[c_rec], evidences=[], justs=[_just(f"j_bad_{dt_s}", c_rec, [_prem(p_rec.proposition_key, ClaimPolarity.AFFIRM, prem_ts)])])
        with pytest.raises(ThothError) as e_q:
            cog.evaluate_query(snapshot=sn_bad, proposition_key=p_rec.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=qt)
        assert e_q.value.code == ThothErrorCode.CYCLE_422 and e_q.value.reason == "BLOCKED_CYCLE"


@pytest.mark.m2b_b5
def test_inf_t03_direct_and_indirect_cycles_k2_oscillatory_k4(tmp_path: Path):
    """INF-T03: Closing edge of k=2 and k=4 rejected 422; acyclic path accepted and evaluates cleanly to N."""
    db_path, mem, hk = _make_mem(
        tmp_path,
        rules=[
            {"rule_id": "r-chain-1", "rule_version": "1.0.0", "target_predicate_slot": "p2", "in_premises": [{"predicate_slot": "p1", "required_polarity": "AFFIRM"}]},
            {"rule_id": "r-chain-2", "rule_version": "1.0.0", "target_predicate_slot": "p3", "in_premises": [{"predicate_slot": "p2", "required_polarity": "AFFIRM"}]},
            {"rule_id": "r-chain-3", "rule_version": "1.0.0", "target_predicate_slot": "p4", "in_premises": [{"predicate_slot": "p3", "required_polarity": "AFFIRM"}]},
        ],
    )
    cog = ThothCognitiveEngine()
    _write(mem, hk, 1, "REGISTER_SOURCE", {"source_id": "s1", "source_type": "primary", "name": "S1", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})

    pks = [make_propkey_v1(domain_type="BOOLEAN", subject_id="Ring", predicate_id=f"p{i}", domain="ops", qualifiers={}) for i in range(1, 5)]
    idx = 2
    for i, pk in enumerate(pks, start=1):
        _write(mem, hk, idx, "APPEND_CLAIM", {"claim_id": f"c{i}", "proposition_key": pk, "subject_id": "Ring", "predicate_id": f"p{i}", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
        idx += 1
    for i in range(1, 4):
        _write(mem, hk, idx, "APPEND_JUSTIFICATION", {"justification_id": f"j_{i}_{i+1}", "target_claim_id": f"c{i+1}", "target_proposition_key": pks[i], "inference_id": f"inf-{i}", "rule_id": f"r-chain-{i}", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pks[i - 1], "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
        idx += 1

    for label, src_i in (("k2", 1), ("k4", 3)):
        seq_b = mem.get_head()["head_event_seq"]
        with pytest.raises(ThothError) as e_cyc:
            _write(mem, hk, idx, "APPEND_JUSTIFICATION", {"justification_id": f"j_close_{label}", "target_claim_id": "c1", "target_proposition_key": pks[0], "inference_id": f"inf-{label}", "rule_id": "r-cyc", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pks[src_i], "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
        assert e_cyc.value.code == ThothErrorCode.CYCLE_422 and e_cyc.value.reason == "CYCLIC_SLOT_DEPENDENCY_FORBIDDEN"
        assert mem.get_head()["head_event_seq"] == seq_b
        idx += 1

    snap = cog.load_snapshot(db_path)
    for pk in pks:
        assert cog.evaluate_query(snapshot=snap, proposition_key=pk, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE


@pytest.mark.m2b_b5
def test_inf_t04_mutual_defeat_blocked_and_unique_fixed_point_oracle(tmp_path: Path):
    """INF-T04: j1(p => NEGATE(q)) accepted, j2(q => NEGATE(p)) rejected 422; oracle proves 1 unique fixed point."""
    db_path, mem, hk = _make_mem(
        tmp_path,
        rules=[{"rule_id": "r-md", "rule_version": "1.0.0", "target_predicate_slot": "q", "in_premises": [{"predicate_slot": "p", "required_polarity": "AFFIRM"}]}],
    )
    cog = ThothCognitiveEngine()
    _write(mem, hk, 1, "REGISTER_SOURCE", {"source_id": "s1", "source_type": "primary", "name": "S1", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
    pk_p = make_propkey_v1(domain_type="BOOLEAN", subject_id="MD", predicate_id="p", domain="ops", qualifiers={})
    pk_q = make_propkey_v1(domain_type="BOOLEAN", subject_id="MD", predicate_id="q", domain="ops", qualifiers={})
    _write(mem, hk, 2, "APPEND_CLAIM", {"claim_id": "cp_aff", "proposition_key": pk_p, "subject_id": "MD", "predicate_id": "p", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 3, "APPEND_CLAIM", {"claim_id": "cp_neg", "proposition_key": pk_p, "subject_id": "MD", "predicate_id": "p", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "NEGATE", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 4, "APPEND_CLAIM", {"claim_id": "cq_aff", "proposition_key": pk_q, "subject_id": "MD", "predicate_id": "q", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 5, "APPEND_CLAIM", {"claim_id": "cq_neg", "proposition_key": pk_q, "subject_id": "MD", "predicate_id": "q", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "NEGATE", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _write(mem, hk, 6, "APPEND_EVIDENCE", {"evidence_id": "ep", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "cp_aff", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "method": "direct", "excerpt_or_payload_hash": "b" * 64, "rationale": "p", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})
    _write(mem, hk, 7, "APPEND_EVIDENCE", {"evidence_id": "eq", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "cq_aff", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "method": "direct", "excerpt_or_payload_hash": "c" * 64, "rationale": "q", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})

    _write(mem, hk, 8, "APPEND_JUSTIFICATION", {"justification_id": "j1", "target_claim_id": "cq_neg", "target_proposition_key": pk_q, "inference_id": "inf-j1", "rule_id": "r-md", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pk_p, "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
    with pytest.raises(ThothError) as e_md:
        _write(mem, hk, 9, "APPEND_JUSTIFICATION", {"justification_id": "j2", "target_claim_id": "cp_neg", "target_proposition_key": pk_p, "inference_id": "inf-j2", "rule_id": "r-md", "rule_version": "1.0.0", "in_premises": [{"proposition_key": pk_q, "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T3}, "intrinsic_status": "ASSERTED_ACTIVE"})
    assert e_md.value.code == ThothErrorCode.CYCLE_422

    snap = cog.load_snapshot(db_path)
    assert cog.evaluate_query(snapshot=snap, proposition_key=pk_p, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert cog.evaluate_query(snapshot=snap, proposition_key=pk_q, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT

    fps, info = oracle_brute_fixed_point_dag(snapshot=snap, target_slot=pk_q, slice_interval=QueryIntervalRecord.from_utc(T0, T3), query_interval=QueryIntervalRecord.from_utc(T0, T3))
    assert info["fixed_point_count"] == 1 and fps == [frozenset({"j1"})]


@pytest.mark.m2b_b5
def test_inf_t05_derived_conflict_blocking_and_prem01_to_prem04():
    """INF-T05: q -> p -> r blocks both AFFIRM and NEGATE premises when p has derived conflict."""
    eng = ThothCognitiveEngine()
    pq, pp, pr_aff, pr_neg = _prop("T05", "q"), _prop("T05", "p"), _prop("T05", "r_aff"), _prop("T05", "r_neg")
    cq, cp_pos, cp_neg, cr_aff, cr_neg = _claim("cq", pq), _claim("cp_pos", pp), _claim("cp_neg", pp, pol=ClaimPolarity.NEGATE), _claim("cr_aff", pr_aff), _claim("cr_neg", pr_neg)

    snap = _snap(
        props=[pq, pp, pr_aff, pr_neg], claims=[cq, cp_pos, cp_neg, cr_aff, cr_neg],
        evidences=[_ev("eq", claim_id="cq"), _ev("ep", claim_id="cp_pos")],
        justs=[_just("j1", cp_neg, [_prem(pq.proposition_key)]), _just("j2_aff", cr_aff, [_prem(pp.proposition_key, ClaimPolarity.AFFIRM)]), _just("j2_neg", cr_neg, [_prem(pp.proposition_key, ClaimPolarity.NEGATE)])],
    )
    assert eng.evaluate_query(snapshot=snap, proposition_key=pq.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert eng.evaluate_query(snapshot=snap, proposition_key=pp.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert eng.evaluate_query(snapshot=snap, proposition_key=pr_aff.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    assert eng.evaluate_query(snapshot=snap, proposition_key=pr_neg.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    snap_clean = _snap(
        props=[pq, pp, pr_neg], claims=[cq, cp_neg, cr_neg], evidences=[_ev("eq", claim_id="cq")],
        justs=[_just("j1", cp_neg, [_prem(pq.proposition_key)]), _just("j2_neg", cr_neg, [_prem(pp.proposition_key, ClaimPolarity.NEGATE)])],
    )
    assert eng.evaluate_query(snapshot=snap_clean, proposition_key=pp.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.CONTESTED
    assert eng.evaluate_query(snapshot=snap_clean, proposition_key=pr_neg.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED
    qi = QueryIntervalRecord.from_utc(T0, T3)
    assert run_baseline_b3_pure_fde_no_justifications(snapshot=snap_clean, proposition_key=pr_neg.proposition_key, slice_interval=qi, query_interval=qi, query_target=QueryTargetSpec.for_boolean()).derived_conclusion_supported is False


@pytest.mark.m2b_b5
def test_inf_t06_diamond_conflict_and_derived_exhaustion_enum_and_numeric():
    """INF-T06: (a) Diamond enum mismatch; (b) derived EXCLUSIVE_DOMAIN_EXHAUSTED; (c) derived INTERVAL_NEGATION_CONTRADICTION; (d) concordant diamond."""
    eng = ThothCognitiveEngine()
    ps, pq1, pq2, pr = _prop("T06", "s"), _prop("T06", "q1"), _prop("T06", "q2"), _prop("T06", "r")
    cs, cq1, cq2, cr = _claim("cs", ps), _claim("cq1", pq1), _claim("cq2", pq2), _claim("cr", pr)
    j_s_q1, j_s_q2 = _just("jsq1", cq1, [_prem(ps.proposition_key)]), _just("jsq2", cq2, [_prem(ps.proposition_key)])

    pe = _prop("T06", "color", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["red", "blue"]})
    c_red, c_blue = _claim("c_red", pe, val="red"), _claim("c_blue", pe, val="blue")
    snap_a = _snap(props=[ps, pq1, pq2, pe, pr], claims=[cs, cq1, cq2, c_red, c_blue, cr], evidences=[_ev("es", claim_id="cs")], justs=[j_s_q1, j_s_q2, _just("j1", c_red, [_prem(pq1.proposition_key)]), _just("j2", c_blue, [_prem(pq2.proposition_key)]), _just("jr", cr, [_prem(pe.proposition_key, ClaimPolarity.AFFIRM, {"value": "red"})])])
    assert eng.evaluate_query(snapshot=snap_a, proposition_key=pe.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_enum_value("red")).overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert eng.evaluate_query(snapshot=snap_a, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    c_nred, c_nblue = _claim("c_nred", pe, pol=ClaimPolarity.NEGATE, val="red"), _claim("c_nblue", pe, pol=ClaimPolarity.NEGATE, val="blue")
    snap_b = _snap(props=[ps, pq1, pq2, pe, pr], claims=[cs, cq1, cq2, c_nred, c_nblue, cr], evidences=[_ev("es", claim_id="cs")], justs=[j_s_q1, j_s_q2, _just("jn1", c_nred, [_prem(pq1.proposition_key)]), _just("jn2", c_nblue, [_prem(pq2.proposition_key)]), _just("jr", cr, [_prem(pe.proposition_key, ClaimPolarity.NEGATE, {"value": "red"})])])
    qd_b = eng.evaluate_query(snapshot=snap_b, proposition_key=pe.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_enum_value("red"))
    assert qd_b.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT and qd_b.slices[0].slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert eng.evaluate_query(snapshot=snap_b, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}
    pn = _prop("T06", "temp", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
    cn1 = _claim("cn1", pn, pol=ClaimPolarity.NEGATE, val={"low_exact": "0/1", "low_closed": True, "high_exact": "50/1", "high_closed": True, "unit_si": "K"})
    cn2 = _claim("cn2", pn, pol=ClaimPolarity.NEGATE, val={"low_exact": "50/1", "low_closed": False, "high_exact": "100/1", "high_closed": True, "unit_si": "K"})
    snap_c = _snap(props=[ps, pq1, pq2, pn, pr], claims=[cs, cq1, cq2, cn1, cn2, cr], evidences=[_ev("es", claim_id="cs")], justs=[j_s_q1, j_s_q2, _just("jnum1", cn1, [_prem(pq1.proposition_key)]), _just("jnum2", cn2, [_prem(pq2.proposition_key)]), _just("jr", cr, [_prem(pn.proposition_key, ClaimPolarity.NEGATE, {"interval": {"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}})])])
    qd_c = eng.evaluate_query(snapshot=snap_c, proposition_key=pn.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_numeric_interval_wire({"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}))
    assert qd_c.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT and qd_c.slices[0].slot_consistency_status == SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS
    assert eng.evaluate_query(snapshot=snap_c, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    snap_ok = _snap(props=[ps, pq1, pq2, pe, pr], claims=[cs, cq1, cq2, c_red, cr], evidences=[_ev("es", claim_id="cs")], justs=[j_s_q1, j_s_q2, _just("j1", c_red, [_prem(pq1.proposition_key)]), _just("j2", c_red, [_prem(pq2.proposition_key)]), _just("jr", cr, [_prem(pe.proposition_key, ClaimPolarity.AFFIRM, {"value": "red"})])])
    assert eng.evaluate_query(snapshot=snap_ok, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED


@pytest.mark.m2b_b5
def test_inf_t07_derived_numeric_audit1b_guard_and_clean_negate_control():
    """INF-T07: Derived CONFLICTING_AFFIRM_INTERVALS blocks NEGATE([50,60]) despite raw_fde==F; clean control sustains r."""
    eng = ThothCognitiveEngine()
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}
    iv = lambda a, b: {"low_exact": f"{a}/1", "low_closed": True, "high_exact": f"{b}/1", "high_closed": True, "unit_si": "K"}

    pq, pp, pr = _prop("T07", "q"), _prop("T07", "temp", ValueDomainType.NUMERIC_INTERVAL, u_cfg), _prop("T07", "r")
    cq, cp1, cp2, cr = _claim("cq", pq), _claim("cp1", pp, val=iv(10, 20)), _claim("cp2", pp, val=iv(30, 40)), _claim("cr", pr)
    j1 = _just("j1", cp2, [_prem(pq.proposition_key)])
    j2 = _just("j2", cr, [_prem(pp.proposition_key, ClaimPolarity.NEGATE, {"interval": iv(50, 60)})])

    snap_cf = _snap(props=[pq, pp, pr], claims=[cq, cp1, cp2, cr], evidences=[_ev("eq", claim_id="cq"), _ev("ep1", claim_id="cp1")], justs=[j1, j2])
    qd_p = eng.evaluate_query(snapshot=snap_cf, proposition_key=pp.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_numeric_interval_wire(iv(50, 60)))
    assert qd_p.slices[0].raw_fde_value == FdeValue.F and qd_p.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert eng.evaluate_query(snapshot=snap_cf, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE

    snap_clean = _snap(props=[pq, pp, pr], claims=[cp1, cr], evidences=[_ev("ep1", claim_id="cp1")], justs=[j2])
    assert eng.evaluate_query(snapshot=snap_clean, proposition_key=pp.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_numeric_interval_wire(iv(50, 60))).overall_decision_status == OverallDecisionStatus.CONTESTED
    assert eng.evaluate_query(snapshot=snap_clean, proposition_key=pr.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.SUSTAINED


@pytest.mark.m2b_b5
def test_inf_t08_topological_orders_permutations_and_brute_force_dag_oracle():
    """INF-T08: Random multi-domain DAGs (AFFIRM+NEGATE+UNDERCUTS): 5 topo orders x 10 perms + 2^|J| oracle."""
    rng = random.Random(20261208)
    sl_iv = QueryIntervalRecord.from_utc(T0, T3)
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}

    for trial in range(25):
        p0 = _prop(f"G{trial}", "b0", ValueDomainType.BOOLEAN)
        p1 = _prop(f"G{trial}", "e1", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["x", "y"]})
        p2 = _prop(f"G{trial}", "f2", ValueDomainType.FREE_TEXT, canonical_text=f"txt {trial}")
        p3 = _prop(f"G{trial}", "n3", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
        p4 = _prop(f"G{trial}", "b4", ValueDomainType.BOOLEAN)
        p5 = _prop(f"G{trial}", "b5", ValueDomainType.BOOLEAN)
        props = [p0, p1, p2, p3, p4, p5]

        claims = [
            _claim("c0_a", p0, pol=ClaimPolarity.AFFIRM), _claim("c0_n", p0, pol=ClaimPolarity.NEGATE),
            _claim("c1_x", p1, pol=ClaimPolarity.AFFIRM, val="x"), _claim("c1_ny", p1, pol=ClaimPolarity.NEGATE, val="y"),
            _claim("c2_a", p2, pol=ClaimPolarity.AFFIRM, val=f"txt {trial}"),
            _claim("c3_iv", p3, pol=ClaimPolarity.AFFIRM, val={"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}),
            _claim("c4_a", p4, pol=ClaimPolarity.AFFIRM), _claim("c4_n", p4, pol=ClaimPolarity.NEGATE),
            _claim("c5_a", p5, pol=ClaimPolarity.AFFIRM),
        ]
        evs: list[EvidenceRecord] = []
        if rng.random() < 0.7:
            evs.append(_ev("ev0a", claim_id="c0_a"))
        if rng.random() < 0.4:
            evs.append(_ev("ev0n", claim_id="c0_n"))
        if rng.random() < 0.5:
            evs.append(_ev("ev1ny", claim_id="c1_ny"))
        if rng.random() < 0.5:
            evs.append(_ev("ev2a", claim_id="c2_a"))

        justs = [
            _just("j1", claims[2], [_prem(p0.proposition_key, rng.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _just("j2", claims[5], [_prem(p1.proposition_key, rng.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]), {"value": "x"}), _prem(p2.proposition_key, ClaimPolarity.AFFIRM, {"canonical_text": f"txt {trial}"})]),
            _just("j3", claims[6], [_prem(p3.proposition_key, ClaimPolarity.AFFIRM, {"interval": {"low_exact": "0/1", "low_closed": True, "high_exact": "30/1", "high_closed": True, "unit_si": "K"}})]),
            _just("j4", claims[7], [_prem(p0.proposition_key, ClaimPolarity.NEGATE)]),
            _just("j5", claims[8], [_prem(p4.proposition_key, rng.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _just("j6", claims[8], [_prem(p1.proposition_key, ClaimPolarity.NEGATE, {"value": "y"})]),
        ]
        if rng.random() < 0.4 and evs:
            evs.append(_ev("u_rand", "s2", stance=EvidenceStance.UNDERCUTS, target_ev=evs[0].evidence_id))
        if rng.random() < 0.3:
            evs.append(_ev("u_j1", "s2", stance=EvidenceStance.UNDERCUTS, target_just="j1"))

        base_snap = _snap(props=props, claims=claims, evidences=evs, justs=justs)
        fps, info = oracle_brute_fixed_point_dag(snapshot=base_snap, target_slot=p5.proposition_key, slice_interval=sl_iv, query_interval=sl_iv)
        assert info["fixed_point_count"] == 1
        fp = fps[0]

        # C-02: Evaluate ALL 6 slots (not only target p5!) and compare full DAG state against brute-force oracle:
        #   - full active justification set across the ENTIRE DAG (== fp),
        #   - consolidated slot_consistency_status, raw_fde_value, decision_status, quarantine_state,
        #   - open_conflict_ids, positive/negative witnesses, and active_claim_ids per slot!
        slot_queries = {
            p0.proposition_key: QueryTargetSpec.for_boolean(),
            p1.proposition_key: QueryTargetSpec.for_enum_value("x"),
            p2.proposition_key: QueryTargetSpec.for_free_text(f"txt {trial}"),
            p3.proposition_key: QueryTargetSpec.for_numeric_interval_wire({"low_exact": "0/1", "low_closed": True, "high_exact": "30/1", "high_closed": True, "unit_si": "K"}),
            p4.proposition_key: QueryTargetSpec.for_boolean(),
            p5.proposition_key: QueryTargetSpec.for_boolean(),
        }
        oracle_full = oracle_evaluate_full_dag_state_at_fixed_point(
            snapshot=base_snap, slot_queries=slot_queries, active_justs=fp,
            slice_interval=sl_iv, query_interval=sl_iv,
        )

        ref_agg = evaluate_slice_on_dag(snapshot=base_snap, target_slot=p5.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv)
        ref_hash = sha256_jcs(ref_agg.model.model_dump(mode="json"))

        # Collect FULL-DAG active justifications & per-slot canonical hashes from production engine
        prod_all_active_justs: set[str] = set()
        ref_slot_hashes: dict[str, str] = {}
        for sk, qt in slot_queries.items():
            agg_k = evaluate_slice_on_dag(snapshot=base_snap, target_slot=sk, target_query=qt, slice_interval=sl_iv, query_interval=sl_iv)
            ref_slot_hashes[sk] = sha256_jcs(agg_k.model.model_dump(mode="json"))
            prod_all_active_justs.update(agg_k.model.provenance_tuple.active_justification_ids)
            o_k = oracle_full[sk]
            assert agg_k.model.raw_fde_value.value == o_k["raw_fde_value"]
            assert agg_k.model.slot_consistency_status.value == o_k["slot_consistency_status"]
            assert agg_k.model.decision_status.value == o_k["decision_status"]
            assert agg_k.model.quarantine_state.value == o_k["quarantine_state"]
            assert list(agg_k.model.open_conflict_ids) == o_k["open_conflict_ids"]
            assert list(agg_k.model.provenance_tuple.fde_witnesses.positive_witness_claim_ids) == o_k["positive_witness_claim_ids"]
            assert list(agg_k.model.provenance_tuple.fde_witnesses.negative_witness_claim_ids) == o_k["negative_witness_claim_ids"]
            assert list(agg_k.model.provenance_tuple.active_claim_ids) == o_k["active_claim_ids"]
        assert frozenset(prod_all_active_justs) == fp

        # C-02: Enumerate ALL genuinely distinct valid topological orders (up to 5; here this 6-node DAG has exactly 3)
        dag_edges = [
            (prem.proposition_key, j.target_proposition_key)
            for j in justs
            for prem in j.in_premises
        ]
        valid_orders = _enumerate_distinct_topological_orders(
            [pr.proposition_key for pr in props], dag_edges, limit=5
        )
        assert len(valid_orders) == 3  # Exact real count of valid topological orders for this 6-node DAG
        assert len(set(valid_orders)) == len(valid_orders)  # Strictly distinct (ZERO duplicates!)
        for topo_ord in valid_orders:
            pos_map = {node: idx for idx, node in enumerate(topo_ord)}
            assert all(pos_map[u] < pos_map[v] for u, v in dag_edges)
            agg_o = evaluate_slice_on_dag(snapshot=base_snap, target_slot=p5.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv, canonical_order=topo_ord)
            assert sha256_jcs(agg_o.model.model_dump(mode="json")) == ref_hash
            # Also confirm EVERY slot's full provenance/decision/conflict/witness hash matches across all distinct orders
            for sk, qt in slot_queries.items():
                rel_sk = collect_structural_ancestor_subgraph(snapshot=base_snap, target_slot=sk)[0]
                sub_ord = tuple(node for node in topo_ord if node in rel_sk)
                agg_sk = evaluate_slice_on_dag(snapshot=base_snap, target_slot=sk, target_query=qt, slice_interval=sl_iv, query_interval=sl_iv, canonical_order=sub_ord)
                assert sha256_jcs(agg_sk.model.model_dump(mode="json")) == ref_slot_hashes[sk]

        for _ in range(10):
            p_shuf, c_shuf, e_shuf, j_shuf = list(props), list(claims), list(evs), list(justs)
            rng.shuffle(p_shuf); rng.shuffle(c_shuf); rng.shuffle(e_shuf); rng.shuffle(j_shuf)
            sn_shuf = _snap(props=p_shuf, claims=c_shuf, evidences=e_shuf, justs=j_shuf)
            agg_s = evaluate_slice_on_dag(snapshot=sn_shuf, target_slot=p5.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv)
            assert sha256_jcs(agg_s.model.model_dump(mode="json")) == ref_hash


@pytest.mark.m2b_b5
def test_inf_t09_ancestor_temporal_collapse_retraction_and_stability():
    """INF-T09: Partial undercut on A in [18:30, 19:00) splits C into 3 slices; retraction collapses globally; D->E invariant."""
    eng = ThothCognitiveEngine()
    pa, pb, pc = _prop("Chain", "A"), _prop("Chain", "B"), _prop("Chain", "C")
    pd, pe = _prop("Iso", "D"), _prop("Iso", "E")
    ca, cb, cc, cd, ce = _claim("ca", pa), _claim("cb", pb), _claim("cc", pc), _claim("cd", pd), _claim("ce", pe)
    justs = [_just("jab", cb, [_prem(pa.proposition_key)]), _just("jbc", cc, [_prem(pb.proposition_key)]), _just("jde", ce, [_prem(pd.proposition_key)])]
    evs_base = [_ev("ea", claim_id="ca"), _ev("ed", claim_id="cd")]

    snap_base = _snap(props=[pa, pb, pc, pd, pe], claims=[ca, cb, cc, cd, ce], evidences=evs_base, justs=justs)
    hash_e_base = sha256_jcs(eng.evaluate_query(snapshot=snap_base, proposition_key=pe.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).model_dump(mode="json"))

    snap_uc = _snap(props=[pa, pb, pc, pd, pe], claims=[ca, cb, cc, cd, ce], evidences=[*evs_base, _ev("u_a", "s2", stance=EvidenceStance.UNDERCUTS, target_ev="ea", scope=_sc(T1, T2))], justs=justs)
    qd_c = eng.evaluate_query(snapshot=snap_uc, proposition_key=pc.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd_c.overall_decision_status == OverallDecisionStatus.TEMPORALLY_SEGMENTED
    assert [(s.segment_start_utc, s.segment_end_utc, s.decision_status) for s in qd_c.slices] == [
        (T0, T1, DecisionStatus.SUSTAINED), (T1, T2, DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE), (T2, T3, DecisionStatus.SUSTAINED),
    ]
    assert sha256_jcs(eng.evaluate_query(snapshot=snap_uc, proposition_key=pe.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).model_dump(mode="json")) == hash_e_base

    snap_ret = _snap(props=[pa, pb, pc, pd, pe], claims=[ca, cb, cc, cd, ce], evidences=[_ev("ea", claim_id="ca", intrinsic=IntrinsicEvidenceStatus.RETRACTED_BY_SOURCE), _ev("ed", claim_id="cd")], justs=justs)
    assert eng.evaluate_query(snapshot=snap_ret, proposition_key=pc.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).overall_decision_status == OverallDecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE
    assert sha256_jcs(eng.evaluate_query(snapshot=snap_ret, proposition_key=pe.proposition_key, query_start_utc=T0, query_end_utc=T3, query_target=QueryTargetSpec.for_boolean()).model_dump(mode="json")) == hash_e_base


@pytest.mark.m2b_b5
def test_inf_t10_static_rule_bundle_boot_rejection_and_valid_control():
    """INF-T10: Reject out_premises, empty in_premises, cyclic rule schemas fail-closed; accept valid acyclic bundle."""
    with pytest.raises(ThothError) as e1:
        ThothCognitiveEngine(positive_rules_bundle={
            "bundle_version": "bad-out", "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
            "forbid_out_premises": True, "acyclic_slot_dag_required": True, "forbid_reflexive_slot_edges": True,
            "rules": [{"rule_id": "r1", "rule_version": "1.0.0", "target_predicate_slot": "b", "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}], "out_premises": ["c"]}],
        })
    assert e1.value.code == ThothErrorCode.SCHEMA_400

    with pytest.raises(ThothError) as e2:
        ThothCognitiveEngine(positive_rules_bundle={
            "bundle_version": "bad-empty", "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
            "forbid_out_premises": True, "acyclic_slot_dag_required": True, "forbid_reflexive_slot_edges": True,
            "rules": [{"rule_id": "r1", "rule_version": "1.0.0", "target_predicate_slot": "b", "in_premises": []}],
        })
    assert e2.value.code == ThothErrorCode.SCHEMA_400

    with pytest.raises(ThothError) as e3:
        ThothCognitiveEngine(positive_rules_bundle={
            "bundle_version": "bad-cyc", "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
            "forbid_out_premises": True, "acyclic_slot_dag_required": True, "forbid_reflexive_slot_edges": True,
            "rules": [
                {"rule_id": "r1", "rule_version": "1.0.0", "target_predicate_slot": "b", "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}]},
                {"rule_id": "r2", "rule_version": "1.0.0", "target_predicate_slot": "a", "in_premises": [{"predicate_slot": "b", "required_polarity": "AFFIRM"}]},
            ],
        })
    assert e3.value.code == ThothErrorCode.CYCLE_422 and e3.value.reason == "CYCLIC_RULE_SCHEMA_FORBIDDEN"

    eng = ThothCognitiveEngine(positive_rules_bundle={
        "bundle_version": "valid-v0.1.0", "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
        "forbid_out_premises": True, "acyclic_slot_dag_required": True, "forbid_reflexive_slot_edges": True,
        "rules": [
            {"rule_id": "r1", "rule_version": "1.0.0", "target_predicate_slot": "b", "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}]},
            {"rule_id": "r2", "rule_version": "1.0.0", "target_predicate_slot": "c", "in_premises": [{"predicate_slot": "b", "required_polarity": "NEGATE"}]},
        ],
    })
    assert eng.rule_bundle_version == "valid-v0.1.0"
