"""Phase B4 Tests: Identifiability (EXP-C6c), Transactional Snapshot (M2B-B05), Policy-Gated Attestation, INF-T10 & WAL Parity."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from thoth_cognitive.engine import ThothCognitiveEngine
from thoth_cognitive.entities import QueryTargetSpec
from thoth_cognitive.identifiability import FiniteObservationModel
from thoth_cognitive.memory_snapshot import load_snapshot_from_readonly_connection, load_transactional_snapshot
from thoth_cognitive.propkey_v1 import compute_canonical_conflict_id, make_propkey_v1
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
    sign_owner_rollback_authorization,
)
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_memory.write_policy import MemoryWritePolicyEngine
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import DecisionStatus, OverallDecisionStatus
from thoth_runtime.schema_registry import ThothSchemaRegistry


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
T0 = "2026-01-01T18:00:00.000Z"
T1 = "2026-01-01T19:00:00.000Z"
T2 = "2026-01-01T20:00:00.000Z"


def _make_memory_engine(tmp_path: Path):
    db_path = tmp_path / "thoth_m2b_test.sqlite"
    hmac_key = HmacKeyRecord(
        key_id="hmac-k1",
        secret=b"S" * 32,
        not_before_utc=NOW - timedelta(days=1),
        not_after_utc=NOW + timedelta(days=30),
    )
    hmac_kr = HmacKeyring([hmac_key])
    priv_key, _pub_hex = generate_ephemeral_ed25519_keypair()
    pub_rec = OwnerPublicKeyRecord(
        owner_key_id="owner-k1",
        public_key=priv_key.public_key(),
        not_before_utc=NOW - timedelta(days=1),
        not_after_utc=NOW + timedelta(days=30),
    )
    owner_kr = OwnerPublicKeyring([pub_rec])
    mem = MemoryWritePolicyEngine(
        db_path,
        hmac_keyring=hmac_kr,
        owner_keyring=owner_kr,
        clock_fn=lambda: NOW,
    )
    return db_path, mem, hmac_key, priv_key


def _seed_write(mem: MemoryWritePolicyEngine, key: HmacKeyRecord, *, req_id: str, idem: str, nonce: str, op: str, payload: dict):
    head = mem.get_head()
    digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft",
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
    )
    att = sign_decision_attestation(
        key=key,
        validation_decision_id=f"vd-{req_id}",
        request_id=req_id,
        idempotency_key=idem,
        nonce=nonce,
        target_layer="SEMANTIC",
        semantic_write_permitted=True,
        observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"],
        canonical_payload_sha256=digest,
        issued_at_utc=NOW,
        ttl_seconds=30,
    )
    return mem.execute_semantic_write(
        request_id=req_id,
        idempotency_key=idem,
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
        decision_attestation=att,
        contract_version="0.7.0-draft",
        now_utc=NOW,
    )


@pytest.mark.m2b_b4
def test_b4_exp_c6c_finite_identifiability_exact_counters_and_unbounded_rejection():
    """EXP-C6c: Exact Model 1 (x->evaluated=17, observed=2/2, total=null; 2*(x+y)->SUSTAINED 9/1; x+y=25->CONFLICT), Model 2 truncated, Model 3 unbounded."""
    eng = ThothCognitiveEngine()
    hyps = [{"x": x, "y": y} for x in range(1, 10) for y in range(1, 10)]  # 81 hypotheses in lexicographic_tuple_asc

    # Model 1a: query x under x + y = 10 -> ABSTAINED_UNIDENTIFIABLE, evaluated=17, observed=2/2, total_*=None
    m1_x = FiniteObservationModel(
        model_id="sum-grid-v1",
        model_version="1.0.0",
        admissibility_basis="finite_integer_grid_1_to_9",
        enumeration_order_spec="lexicographic_tuple_asc",
        query_target="x",
        hypotheses=hyps,
        f_obs=lambda h: {"sum": h["x"] + h["y"]},
        g_query=lambda h: h["x"],
    )
    d_x = eng.evaluate_identifiability(model=m1_x, observed_output={"sum": 10}, max_hypotheses=100, validate_json_schema=True)
    assert d_x.decision_status == DecisionStatus.ABSTAINED_UNIDENTIFIABLE
    ref = d_x.observation_model_ref
    assert ref.enumeration_complete is False
    assert ref.evaluated_hypothesis_count == 17
    assert ref.observed_consistent_count == 2
    assert ref.observed_distinct_answer_count == 2
    assert ref.total_consistent_hypothesis_count is None
    assert ref.total_distinct_query_answer_count is None
    assert ref.divergent_witness_hypotheses == [{"x": 1, "y": 9}, {"x": 2, "y": 8}]
    assert ref.divergent_query_values == [1, 2]

    # Model 1b: query 2*(x+y) under x+y=10 -> SUSTAINED, enumeration_complete=True, total=9/1
    m1_2s = FiniteObservationModel(
        model_id="sum-grid-v1",
        model_version="1.0.0",
        admissibility_basis="finite_integer_grid_1_to_9",
        enumeration_order_spec="lexicographic_tuple_asc",
        query_target="2*(x+y)",
        hypotheses=hyps,
        f_obs=lambda h: {"sum": h["x"] + h["y"]},
        g_query=lambda h: 2 * (h["x"] + h["y"]),
    )
    d_2s = eng.evaluate_identifiability(model=m1_2s, observed_output={"sum": 10}, max_hypotheses=100, validate_json_schema=True)
    assert d_2s.decision_status == DecisionStatus.SUSTAINED
    assert d_2s.observation_model_ref.enumeration_complete is True
    assert d_2s.observation_model_ref.total_consistent_hypothesis_count == 9
    assert d_2s.observation_model_ref.total_distinct_query_answer_count == 1

    # Model 1c: x+y=25 impossible -> ABSTAINED_UNRESOLVED_CONFLICT, total=0/0
    d_cf = eng.evaluate_identifiability(model=m1_x, observed_output={"sum": 25}, max_hypotheses=100, validate_json_schema=True)
    assert d_cf.decision_status == DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert d_cf.observation_model_ref.enumeration_complete is True
    assert d_cf.observation_model_ref.total_consistent_hypothesis_count == 0
    assert d_cf.observation_model_ref.total_distinct_query_answer_count == 0

    # Model 2: budget truncated before 2nd answer -> ABSTAINED_IDENTIFIABILITY_UNPROVEN, total_*=None
    d_trunc = eng.evaluate_identifiability(model=m1_x, observed_output={"sum": 10}, max_hypotheses=10, validate_json_schema=True)
    assert d_trunc.decision_status == DecisionStatus.ABSTAINED_IDENTIFIABILITY_UNPROVEN
    assert d_trunc.observation_model_ref.enumeration_complete is False
    assert d_trunc.observation_model_ref.total_consistent_hypothesis_count is None
    assert d_trunc.observation_model_ref.total_distinct_query_answer_count is None

    # Model 3: unbounded domain -> 400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01
    m3_inf = FiniteObservationModel(
        model_id="unbounded-reals",
        model_version="1.0.0",
        admissibility_basis="reals",
        enumeration_order_spec="none",
        query_target="x",
        hypotheses=None,
        f_obs=lambda h: h,
        g_query=lambda h: h,
        is_bounded=False,
    )
    with pytest.raises(ThothError) as exc_inf:
        eng.evaluate_identifiability(model=m3_inf, observed_output={"sum": 10}, max_hypotheses=10)
    assert exc_inf.value.code == ThothErrorCode.SCHEMA_400
    assert exc_inf.value.reason == "UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01"


@pytest.mark.m2b_b4
def test_b4_inf_t10_static_rule_bundle_boot_rejection_and_write_autonomy_guard():
    """INF-T10 & §6: Static rule bundle validation on engine boot + write_autonomy_enabled=False guard."""
    with pytest.raises(ThothError) as e_aut:
        ThothCognitiveEngine(write_autonomy_enabled=True)
    assert e_aut.value.code == ThothErrorCode.POLICY_403

    bad_out = {
        "bundle_version": "bad-v0.1",
        "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
        "forbid_out_premises": True,
        "acyclic_slot_dag_required": True,
        "forbid_reflexive_slot_edges": True,
        "rules": [{"rule_id": "r1", "target_predicate_slot": "pB", "in_premises": [{"predicate_slot": "pA", "required_polarity": "AFFIRM"}], "out_premises": ["pC"]}],
    }
    with pytest.raises(ThothError) as e_out:
        ThothCognitiveEngine(positive_rules_bundle=bad_out)
    assert e_out.value.code == ThothErrorCode.SCHEMA_400
    assert e_out.value.reason == "UNSUPPORTED_RULE_FRAGMENT_IN_V01"

    bad_cyc = {
        "bundle_version": "bad-cyc-v0.1",
        "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
        "forbid_out_premises": True,
        "acyclic_slot_dag_required": True,
        "forbid_reflexive_slot_edges": True,
        "rules": [
            {"rule_id": "r1", "rule_version": "0.1.0", "target_predicate_slot": "pB", "in_premises": [{"predicate_slot": "pA", "required_polarity": "AFFIRM"}]},
            {"rule_id": "r2", "rule_version": "0.1.0", "target_predicate_slot": "pA", "in_premises": [{"predicate_slot": "pB", "required_polarity": "AFFIRM"}]},
        ],
    }
    with pytest.raises(ThothError) as e_cyc:
        ThothCognitiveEngine(positive_rules_bundle=bad_cyc)
    assert e_cyc.value.code == ThothErrorCode.CYCLE_422
    assert e_cyc.value.reason == "CYCLIC_RULE_SCHEMA_FORBIDDEN"


@pytest.mark.m2b_b4
def test_b4_e2e_m12_sqlite_transactional_snapshot_policy_attestation_and_wal_parity(tmp_path: Path):
    """M2B-B05 + EXP-C4a + EXP-C8a + EXP-C8b: Transactional RO snapshot, zero-DML, policy-gated HMAC attestation, rollback & WAL backup parity."""
    db_path, mem, hmac_key, owner_priv = _make_memory_engine(tmp_path)
    cog = ThothCognitiveEngine()

    # Seed Source S1 (verified) & Source SQ (TIER_0 quarantine)
    _seed_write(
        mem, hmac_key, req_id="r1", idem="i1", nonce="nonce-000001", op="REGISTER_SOURCE",
        payload={
            "source_id": "s1", "source_type": "primary", "name": "Lab A", "author_or_org": "THOTH",
            "uri_or_location": "local://lab_a", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY",
            "content_sha256": "a" * 64, "independence_group_id": "ig-1",
            "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE",
        },
    )
    _seed_write(
        mem, hmac_key, req_id="r2", idem="i2", nonce="nonce-000002", op="REGISTER_SOURCE",
        payload={
            "source_id": "sq", "source_type": "neural", "name": "Quarantine", "author_or_org": "THOTH",
            "uri_or_location": "local://q", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY",
            "content_sha256": "b" * 64, "independence_group_id": "ig-q",
            "reliability_tier": "TIER_0_PROPOSAL_QUARANTINE", "status": "ACTIVE",
        },
    )

    pk = make_propkey_v1(domain_type="BOOLEAN", subject_id="Reactor-1", predicate_id="is_stable", domain="ops", qualifiers={})
    _seed_write(
        mem, hmac_key, req_id="r3", idem="i3", nonce="nonce-000003", op="APPEND_CLAIM",
        payload={
            "claim_id": "c1", "proposition_key": pk, "subject_id": "Reactor-1", "predicate_id": "is_stable",
            "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True,
            "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2},
            "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
        },
    )
    _seed_write(
        mem, hmac_key, req_id="r4", idem="i4", nonce="nonce-000004", op="APPEND_EVIDENCE",
        payload={
            "evidence_id": "e1", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c1",
            "target_evidence_id": None, "target_justification_id": None,
            "evidence_kind": "telemetry", "strength_class": "HIGH",
            "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2},
            "method": "direct", "excerpt_or_payload_hash": "c" * 64, "rationale": "verified",
            "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0,
        },
    )

    # 1. Consistent transactional read snapshot while verifying RO cannot execute DML
    snap1 = cog.load_snapshot(db_path)
    assert snap1.head.head_event_seq == 4
    qd1 = cog.evaluate_query(snapshot=snap1, proposition_key=pk, query_start_utc=T0, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd1.overall_decision_status == OverallDecisionStatus.SUSTAINED

    # Prove RO connection rejects DML directly
    ro_conn = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True, isolation_level=None)
    try:
        load_snapshot_from_readonly_connection(ro_conn)
        with pytest.raises(sqlite3.OperationalError):
            ro_conn.execute("DELETE FROM sources")
    finally:
        ro_conn.close()

    # 2. Prove SUSTAINED does NOT blindly permit quarantined/TIER_0/PROCEDURAL writes (M2B-B05!)
    quarantined_claim_payload = {
        "claim_id": "c-bad-q", "proposition_key": pk, "subject_id": "Reactor-1", "predicate_id": "is_stable",
        "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True,
        "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2},
        "origin_source_id": "sq", "origin_type": "neural_proposal", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
    }
    resp_denied, _, auth_denied = cog.evaluate_and_attest_write(
        snapshot=snap1, proposition_key=pk, query_start_utc=T0, query_end_utc=T2,
        operation="APPEND_CLAIM", target_layer="SEMANTIC", payload=quarantined_claim_payload,
        hmac_key=hmac_key, request_id="r-den", idempotency_key="i-den", nonce="nonce-denied01",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert resp_denied.payload.query_decision.overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert auth_denied.semantic_write_permitted is False
    assert resp_denied.payload.decision_attestation.semantic_write_permitted is False
    # Submitting denied attestation to M1.2 MemoryWritePolicyEngine fails closed with 403!
    with pytest.raises(ThothError) as exc_403:
        mem.execute_semantic_write(
            request_id="r-den", idempotency_key="i-den", target_layer="SEMANTIC",
            operation="APPEND_CLAIM", payload=quarantined_claim_payload,
            decision_attestation=resp_denied.payload.decision_attestation.model_dump(mode="json"),
            contract_version="0.7.0-draft", now_utc=NOW,
        )
    assert exc_403.value.code == ThothErrorCode.POLICY_403

    # 3. Cognitive engine attests a valid APPEND_UNDERCUT and M1.2 accepts it end-to-end!
    uc_payload = {
        "evidence_id": "u1", "source_id": "s1", "stance": "UNDERCUTS", "claim_id": None,
        "target_evidence_id": "e1", "target_justification_id": None,
        "evidence_kind": "audit", "strength_class": "HIGH",
        "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T1, "valid_to": T2},
        "method": "calibration_check", "excerpt_or_payload_hash": "d" * 64, "rationale": "sensor drift",
        "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0,
    }
    resp_uc, frozen_uc, auth_uc = cog.evaluate_and_attest_write(
        snapshot=snap1, proposition_key=pk, query_start_utc=T0, query_end_utc=T2,
        operation="APPEND_UNDERCUT", target_layer="SEMANTIC", payload=uc_payload,
        hmac_key=hmac_key, request_id="r5", idempotency_key="i5", nonce="nonce-000005",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert auth_uc.semantic_write_permitted is True
    # Mutating caller's original dict AFTER signing does not alter frozen_uc!
    uc_payload["rationale"] = "TAMPERED_AFTER_SIGN"
    assert frozen_uc["rationale"] == "sensor drift"

    receipt_uc = mem.execute_semantic_write(
        request_id="r5", idempotency_key="i5", target_layer="SEMANTIC",
        operation="APPEND_UNDERCUT", payload=frozen_uc,
        decision_attestation=resp_uc.payload.decision_attestation.model_dump(mode="json"),
        contract_version="0.7.0-draft", now_utc=NOW,
    )
    assert receipt_uc["status"] == "OK"

    # Re-read consistent snapshot: [T0, T1) SUSTAINED, [T1, T2) ABSTAINED_INSUFFICIENT_EVIDENCE
    snap2 = cog.load_snapshot(db_path)
    assert snap2.head.head_event_seq == 5
    qd2 = cog.evaluate_query(snapshot=snap2, proposition_key=pk, query_start_utc=T0, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean(), validate_json_schema=True)
    assert qd2.overall_decision_status == OverallDecisionStatus.TEMPORALLY_SEGMENTED
    assert [s.decision_status for s in qd2.slices] == [DecisionStatus.SUSTAINED, DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE]

    # 4. Concurrent WAL transactional snapshot isolation: hold open BEGIN DEFERRED while M1.2 commits event 6 -> snapshot stays atomic at head=5!
    conc_conn = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True, isolation_level=None)
    try:
        conc_conn.execute("PRAGMA query_only = ON;")
        conc_conn.execute("BEGIN DEFERRED;")
        # Trigger WAL read mark at event 5
        assert conc_conn.execute("SELECT head_event_seq FROM head_pointer WHERE id = 1").fetchone()[0] == 5
        # Concurrent write commits event 6 (contradicting claim c2)
        _seed_write(
            mem, hmac_key, req_id="r6", idem="i6", nonce="nonce-000006", op="APPEND_CLAIM",
            payload={
                "claim_id": "c2", "proposition_key": pk, "subject_id": "Reactor-1", "predicate_id": "is_stable",
                "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "NEGATE", "object_value": True,
                "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1},
                "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
            },
        )
        # Snapshot read inside the open read tx still sees head=5 AND does NOT see c2 (zero torn read!)
        snap_isolated = load_snapshot_from_readonly_connection(conc_conn, start_transaction=False)
        conc_conn.execute("COMMIT;")
        assert snap_isolated.head.head_event_seq == 5
        assert "c2" not in snap_isolated.claims
    finally:
        conc_conn.close()

    # 5. EXP-C8b: WAL online backup & clean restore yields bit-for-bit identical QueryDecision JCS SHA-256!
    snap_post = cog.load_snapshot(db_path)
    qd_orig = cog.evaluate_query(snapshot=snap_post, proposition_key=pk, query_start_utc=T0, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean())
    backup_path = tmp_path / "restored_m2b.sqlite"
    src_conn = sqlite3.connect(db_path)
    dst_conn = sqlite3.connect(backup_path)
    try:
        src_conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
    chk_conn = sqlite3.connect(backup_path)
    try:
        assert chk_conn.execute("PRAGMA integrity_check;").fetchone()[0] == "ok"
    finally:
        chk_conn.close()
    snap_restored = cog.load_snapshot(backup_path)
    qd_restored = cog.evaluate_query(snapshot=snap_restored, proposition_key=pk, query_start_utc=T0, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean())
    assert sha256_jcs(qd_restored.model_dump(mode="json")) == sha256_jcs(qd_orig.model_dump(mode="json"))

    # 6. Verify M1.2 cryptographic projection integrity check still passes 100% independently of snapshot
    integ = mem.verify_integrity()
    assert integ["head_event_seq"] == 6

    # 7. Test APPEND_CONFLICT authorized under detected conflict (NOT requiring SUSTAINED!)
    _seed_write(
        mem, hmac_key, req_id="r7", idem="i7", nonce="nonce-000007", op="APPEND_EVIDENCE",
        payload={
            "evidence_id": "e2", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c2",
            "target_evidence_id": None, "target_justification_id": None,
            "evidence_kind": "telemetry", "strength_class": "HIGH",
            "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1},
            "method": "direct", "excerpt_or_payload_hash": "e" * 64, "rationale": "negation observed",
            "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0,
        },
    )
    snap_cf = cog.load_snapshot(db_path)
    cf_id = compute_canonical_conflict_id(pk, "DIRECT_POLARITY", ["c1", "c2"], T0, T1)
    cf_payload = {
        "conflict_id": cf_id, "proposition_key": pk, "conflicting_claim_ids": ["c1", "c2"],
        "conflict_type": "DIRECT_POLARITY",
        "overlap_interval": {"start_utc": T0, "end_utc": T1},
        "status": "OPEN",
    }
    resp_cf, frozen_cf, auth_cf = cog.evaluate_and_attest_write(
        snapshot=snap_cf, proposition_key=pk, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=cf_payload,
        hmac_key=hmac_key, request_id="r8", idempotency_key="i8", nonce="nonce-000008",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert resp_cf.payload.query_decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert auth_cf.semantic_write_permitted is True
    receipt_cf = mem.execute_semantic_write(
        request_id="r8", idempotency_key="i8", target_layer="SEMANTIC",
        operation="APPEND_CONFLICT", payload=frozen_cf,
        decision_attestation=resp_cf.payload.decision_attestation.model_dump(mode="json"),
        contract_version="0.7.0-draft", now_utc=NOW,
    )
    assert receipt_cf["status"] == "OK"

    # 8. Rollback synchronization (event 8 -> event 4): cognitive snapshot immediately reflects rollback!
    head_before_rb = mem.get_head()
    rb_auth = sign_owner_rollback_authorization(
        private_key=owner_priv,
        owner_key_id="owner-k1",
        target_event_seq=4,
        allow_cross_branch_restore=False,
        observed_head_event_seq=head_before_rb["head_event_seq"],
        observed_head_event_sha256=head_before_rb["head_event_sha256"],
        nonce="owner-nonce-001",
        reason="Revert conflict & undercut to clean state",
        issued_at_utc=NOW,
        ttl_seconds=120,
    )
    rb_receipt = mem.execute_owner_rollback(
        rollback_request={
            "envelope": {
                "contract_version": "0.7.0-draft",
                "request_id": "rb-1",
                "idempotency_key": "rb-idem-1",
                "source_component": "thoth.owner",
                "target_component": "thoth.memory.write_policy",
                "timestamp_utc": "2026-06-01T12:00:00.000Z",
                "timeout_ms": 5000,
            },
            "operation": "ROLLBACK_CHECKPOINT_SWITCH",
            "target_event_seq": 4,
            "allow_cross_branch_restore": False,
            "owner_rollback_authorization": rb_auth,
            "extensions": {},
        },
        now_utc=NOW,
    )
    assert rb_receipt["status"] == "OK"
    snap_rb = cog.load_snapshot(db_path)
    qd_rb = cog.evaluate_query(snapshot=snap_rb, proposition_key=pk, query_start_utc=T0, query_end_utc=T2, query_target=QueryTargetSpec.for_boolean())
    assert qd_rb.overall_decision_status == OverallDecisionStatus.SUSTAINED
    assert sha256_jcs(qd_rb.model_dump(mode="json")) == sha256_jcs(qd1.model_dump(mode="json"))

    # 9. PROCEDURAL and EPISODIC layers are explicitly denied even when query is SUSTAINED
    for blocked_layer, expected_reason in (
        ("PROCEDURAL", "PROCEDURAL_READ_ONLY"),
        ("EPISODIC", "EPISODIC_BLOCKED_UNTIL_P_EPI_01"),
    ):
        resp_blk, _, auth_blk = cog.evaluate_and_attest_write(
            snapshot=snap_rb, proposition_key=pk, query_start_utc=T0, query_end_utc=T2,
            operation="APPEND_CLAIM", target_layer=blocked_layer, payload={"claim_id": "c-blk"},
            hmac_key=hmac_key, request_id=f"r-blk-{blocked_layer}", idempotency_key=f"i-blk-{blocked_layer}",
            nonce=f"nonce-blk-{blocked_layer}", query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
        )
        assert resp_blk.payload.query_decision.overall_decision_status == OverallDecisionStatus.SUSTAINED
        assert auth_blk.semantic_write_permitted is False
        assert auth_blk.reason == expected_reason

    # 10. Cooperative timeout_ms raises THOTH-ERR-TIMEOUT-408
    from thoth_cognitive.temporal_slicer import evaluate_temporal_query
    from thoth_cognitive.scope import QueryIntervalRecord
    with pytest.raises(ThothError) as exc_to:
        evaluate_temporal_query(
            snapshot=snap_rb,
            proposition_key=pk,
            query_interval=QueryIntervalRecord.from_utc(T0, T2),
            query_target=QueryTargetSpec.for_boolean(),
            deadline_monotonic=0.0,  # already elapsed
        )
    assert exc_to.value.code == ThothErrorCode.TIMEOUT_408
