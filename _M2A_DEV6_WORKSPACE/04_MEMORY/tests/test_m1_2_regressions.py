"""M1.2 Final Integrity Patch Dedicated Regression Suite (`M1.1-B04-R` & `M1.1-B02-R`).

Reproduces verbatim BOTH counterexamples from ChatGPT's M1.1 Independent Audit (`Parecer de Aceite v1.0`)
plus exhaustive coverage across all 6 materialized tables (UPDATE / INSERT / DELETE), rollback boundary,
deep nested dict/list mutation, ledger-event binding, and fail-closed emergency read-only behavior.
"""

from __future__ import annotations

import copy
import secrets
import shutil
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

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
from thoth_memory.rfc8785_jcs import loads_strict_json, sha256_jcs
from thoth_memory.thoth_norm_v1 import compute_canonical_conflict_id, compute_propkey_v1
from thoth_memory.write_policy import MemoryWritePolicyEngine
from thoth_runtime.errors import ThothError, ThothErrorCode

pytestmark = pytest.mark.m1_2_regression

NOW = datetime(2026, 12, 7, 22, 50, 0, tzinfo=timezone.utc)
HEX64 = "f" * 64


def _make_keyrings():
    k1 = HmacKeyRecord("hmac-k01", secrets.token_bytes(32), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)
    hmac_ring = HmacKeyring([k1])
    owner_priv, _ = generate_ephemeral_ed25519_keypair()
    owner_ring = OwnerPublicKeyring(
        [OwnerPublicKeyRecord("owner-k01", owner_priv.public_key(), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)]
    )
    return k1, hmac_ring, owner_priv, owner_ring


def _source(source_id: str = "src-1", tier: str = "TIER_1_VERIFIED_PRIMARY", status: str = "ACTIVE") -> dict:
    return {
        "source_id": source_id,
        "source_type": "SENSOR",
        "name": f"Source {source_id}",
        "author_or_org": "THOTH Lab",
        "uri_or_location": f"local://{source_id}",
        "acquired_at_utc": "2026-12-07T18:00:00.000Z",
        "license_spdx": "PROPRIETARY",
        "content_sha256": HEX64,
        "independence_group_id": f"grp-{source_id}",
        "reliability_tier": tier,
        "status": status,
    }


def _signed_write(
    engine: MemoryWritePolicyEngine,
    key: HmacKeyRecord,
    *,
    op: str,
    payload: dict,
    tag: str,
    idem_key: str | None = None,
    nonce: str | None = None,
    now_utc: datetime | None = NOW,
) -> dict:
    head = engine.get_head()
    ik = idem_key or f"idem-{tag}"
    nn = nonce or f"nonce-{tag}-0001"
    digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft",
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
    )
    att = sign_decision_attestation(
        key=key,
        validation_decision_id=f"val-{tag}",
        request_id=f"req-{tag}",
        idempotency_key=ik,
        nonce=nn,
        target_layer="SEMANTIC",
        semantic_write_permitted=True,
        observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"],
        canonical_payload_sha256=digest,
        issued_at_utc=NOW,
        ttl_seconds=30,
    )
    return engine.execute_semantic_write(
        request_id=f"req-{tag}",
        idempotency_key=ik,
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
        decision_attestation=att,
        now_utc=now_utc,
    )


def _control_tables_snapshot(db_path: Path) -> str:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        snap = {}
        for tbl, order_col in (
            ("event_log", "event_seq"),
            ("head_pointer", "id"),
            ("idempotency_ledger", "idempotency_key"),
            ("used_attestation_nonces", "nonce"),
            ("used_owner_nonces", "nonce"),
        ):
            rows = [dict(r) for r in conn.execute(f"SELECT * FROM {tbl} ORDER BY {order_col} ASC;").fetchall()]
            snap[tbl] = rows
        return sha256_jcs(snap)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# M1.1-B04-R: Materialized Projection Integrity vs ActivePath(head)
# ---------------------------------------------------------------------------


def test_m1_1_b04_r_chatgpt_counterexample_sources_status_tamper(tmp_path: Path) -> None:
    """Exact reproduction of ChatGPT's M1.1-B04-R counterexample:
    Mutating `sources.status` from ACTIVE to REVOKED directly in SQLite while keeping event_log/head
    intact MUST fail closed on verify_integrity, boot, new writes, and rollback without silent recovery.
    """
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "b04r_ce.db"
    engine_for_audit = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    engine_for_write = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    engine_for_rollback = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)

    _signed_write(engine_for_audit, k1, op="REGISTER_SOURCE", payload=_source("src-1", status="ACTIVE"), tag="s1")
    ok_info = engine_for_audit.verify_integrity()
    assert ok_info["status"] == "OK" and ok_info["projections_verified"] is True

    # Tamper ONLY materialized `sources.status` to REVOKED (event_log, head, ledger, nonces untouched!)
    conn = sqlite3.connect(str(db_path))
    conn.execute("UPDATE sources SET status = 'REVOKED' WHERE source_id = 'src-1';")
    conn.commit()
    assert conn.execute("PRAGMA integrity_check;").fetchone()[0] == "ok"
    conn.close()

    ctrl_before = _control_tables_snapshot(db_path)

    # 1. verify_integrity() detects divergence, sets emergency_read_only, and preserves ALL control tables & tampered row!
    with pytest.raises(ThothError) as e_ver:
        engine_for_audit.verify_integrity()
    assert e_ver.value.code == ThothErrorCode.INTEGRITY_500
    assert e_ver.value.reason == "MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION"
    assert e_ver.value.details["table"] == "sources"
    assert engine_for_audit.emergency_read_only is True
    assert _control_tables_snapshot(db_path) == ctrl_before

    # Confirm ZERO silent recovery occurred: `sources.status` is STILL 'REVOKED' on disk!
    conn = sqlite3.connect(str(db_path))
    assert conn.execute("SELECT status FROM sources WHERE source_id = 'src-1';").fetchone()[0] == "REVOKED"
    conn.close()

    # 2. Subsequent write on already-tripped engine is blocked by EMERGENCY_READ_ONLY_ACTIVE
    with pytest.raises(ThothError) as e_ro:
        _signed_write(engine_for_audit, k1, op="REGISTER_SOURCE", payload=_source("src-2"), tag="s2-ro")
    assert e_ro.value.code == ThothErrorCode.INTEGRITY_500
    assert e_ro.value.reason == "EMERGENCY_READ_ONLY_ACTIVE"

    # 3. Pre-booted clean engine attempting a NEW authenticated write MUST detect projection corruption and abort!
    with pytest.raises(ThothError) as e_wr:
        _signed_write(engine_for_write, k1, op="REGISTER_SOURCE", payload=_source("src-2"), tag="s2-wr")
    assert e_wr.value.code == ThothErrorCode.INTEGRITY_500
    assert e_wr.value.reason == "MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION"
    assert engine_for_write.emergency_read_only is True
    assert _control_tables_snapshot(db_path) == ctrl_before

    # 4. Pre-booted clean engine attempting ROLLBACK MUST ALSO fail closed (no silent recovery via rollback)!
    head = engine_for_rollback.get_head()
    auth_rb = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=0,
        allow_cross_branch_restore=False, observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"], nonce="owner-b04r-0001",
        reason="Attempt rollback over tampered projection", issued_at_utc=NOW,
    )
    with pytest.raises(ThothError) as e_rb:
        engine_for_rollback.execute_owner_rollback(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 0, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_rb},
            now_utc=NOW,
        )
    assert e_rb.value.code == ThothErrorCode.INTEGRITY_500
    assert e_rb.value.reason == "MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION"
    assert engine_for_rollback.emergency_read_only is True
    assert _control_tables_snapshot(db_path) == ctrl_before

    # 5. Fresh boot against the tampered DB fails closed immediately!
    with pytest.raises(ThothError) as e_boot:
        MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    assert e_boot.value.code == ThothErrorCode.INTEGRITY_500
    assert e_boot.value.reason == "MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION"
    assert _control_tables_snapshot(db_path) == ctrl_before


def test_m1_1_b04_r_alter_delete_insert_across_all_six_materialized_tables(tmp_path: Path) -> None:
    """Verify UPDATE, unauthorized INSERT, and unauthorized DELETE detection across ALL 6 tables:
    sources, propositions, claims, evidences, justifications, conflicts.
    """
    k1, hmac_ring, _, owner_ring = _make_keyrings()
    rules_bundle = {
        "bundle_version": "positive-rules-v0.1.0-b04r",
        "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
        "forbid_out_premises": True,
        "acyclic_slot_dag_required": True,
        "forbid_reflexive_slot_edges": True,
        "rules": [
            {
                "rule_id": "rule-a-to-b",
                "rule_version": "1.0.0",
                "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}],
                "target_predicate_slot": "b",
                "target_polarity": "AFFIRM",
            }
        ],
    }
    base_db = tmp_path / "base_all6.db"
    eng = MemoryWritePolicyEngine(base_db, hmac_keyring=hmac_ring, owner_keyring=owner_ring, positive_rules_bundle=rules_bundle)

    # Populate all 6 tables cleanly (+ extra unreferenced rows so DELETE tests don't trip SQLite FKs)
    _signed_write(eng, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")
    _signed_write(eng, k1, op="REGISTER_SOURCE", payload=_source("src-del"), tag="s-del")

    pk_a = compute_propkey_v1("BOOLEAN", "Sys-1", "a", "lab", {})
    pk_b = compute_propkey_v1("BOOLEAN", "Sys-1", "b", "lab", {})
    pk_cor = compute_propkey_v1("EXCLUSIVE_ENUM", "Sys-1", "cor", "lab", {})
    pk_del = compute_propkey_v1("BOOLEAN", "Sys-1", "del_slot", "lab", {})

    for cid, pred, dt, val, cfg, pk in (
        ("c-a", "a", "BOOLEAN", True, {}, pk_a),
        ("c-b", "b", "BOOLEAN", True, {}, pk_b),
        ("c-red", "cor", "EXCLUSIVE_ENUM", "vermelho", {"allowed_values": ["vermelho", "azul"]}, pk_cor),
        ("c-blue", "cor", "EXCLUSIVE_ENUM", "azul", {"allowed_values": ["vermelho", "azul"]}, pk_cor),
        ("c-del", "del_slot", "BOOLEAN", True, {}, pk_del),
    ):
        _signed_write(
            eng, k1, op="APPEND_CLAIM",
            payload={
                "claim_id": cid, "proposition_key": pk, "subject_id": "Sys-1", "predicate_id": pred,
                "value_domain_type": dt, "domain_config": cfg, "polarity": "AFFIRM", "object_value": val,
                "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
                "origin_source_id": "src-1", "origin_type": "DIRECT_ASSERTION",
                "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
            },
            tag=f"cl-{cid}",
        )

    _signed_write(
        eng, k1, op="APPEND_EVIDENCE",
        payload={
            "evidence_id": "ev-1", "source_id": "src-1", "stance": "SUPPORTS", "claim_id": "c-a",
            "target_evidence_id": None, "target_justification_id": None,
            "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T19:00:00.000Z"},
            "excerpt_or_payload_hash": HEX64, "rationale": "Sensor A", "quarantine_state": "NONE",
            "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": "2026-12-07T18:01:00.000Z",
        },
        tag="ev1",
    )
    _signed_write(
        eng, k1, op="APPEND_JUSTIFICATION",
        payload={
            "justification_id": "j-ab", "target_claim_id": "c-b", "target_proposition_key": pk_b,
            "inference_id": "inf-ab",
            "in_premises": [{"proposition_key": pk_a, "target_query_spec": {}, "required_polarity": "AFFIRM"}],
            "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
            "evidence_ids": ["ev-1"], "rule_id": "rule-a-to-b", "rule_version": "1.0.0",
            "intrinsic_status": "ASSERTED_ACTIVE",
        },
        tag="jab",
    )
    cf_id = compute_canonical_conflict_id(
        pk_cor, "EXCLUSIVE_VALUE_MISMATCH", ["c-red", "c-blue"], "2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z"
    )
    _signed_write(
        eng, k1, op="APPEND_CONFLICT",
        payload={
            "conflict_id": cf_id, "proposition_key": pk_cor, "conflicting_claim_ids": ["c-red", "c-blue"],
            "conflict_type": "EXCLUSIVE_VALUE_MISMATCH",
            "overlap_interval": {"start_utc": "2026-12-07T18:00:00.000Z", "end_utc": "2026-12-07T20:00:00.000Z"},
            "status": "OPEN",
        },
        tag="cf1",
    )

    clean_audit = eng.verify_integrity()
    assert clean_audit["projections_verified"] is True
    assert set(clean_audit["projection_table_hashes"].keys()) == {
        "sources", "propositions", "claims", "evidences", "justifications", "conflicts"
    }

    pk_rogue = compute_propkey_v1("BOOLEAN", "Sys-Rogue", "rogue", "lab", {})
    cf_rogue = compute_canonical_conflict_id(
        pk_cor, "DIRECT_POLARITY", ["c-red", "c-blue"], "2026-12-07T18:00:00.000Z", "2026-12-07T19:00:00.000Z"
    )

    # 18 distinct tamper vectors: (case_name, expected_table, sql_statements)
    tamper_cases = [
        ("sources_update", "sources", ["UPDATE sources SET name = 'Tampered' WHERE source_id = 'src-1';"]),
        ("sources_delete", "sources", ["DELETE FROM sources WHERE source_id = 'src-del';"]),
        ("sources_insert", "sources", [f"INSERT INTO sources VALUES ('src-rogue','S','N','A','U','2026-12-07T18:00:00.000Z','MIT','{HEX64}','g','TIER_1_VERIFIED_PRIMARY','ACTIVE');"]),

        ("propositions_update", "propositions", [f"UPDATE propositions SET domain_config_json = '{{\"allowed_values\":[\"azul\"]}}' WHERE proposition_key = '{pk_cor}';"]),
        ("propositions_delete", "propositions", [f"DELETE FROM claims WHERE claim_id = 'c-del';", f"DELETE FROM propositions WHERE proposition_key = '{pk_del}';"]),
        ("propositions_insert", "propositions", [f"INSERT INTO propositions VALUES ('{pk_rogue}','Sys-Rogue','rogue','BOOLEAN','lab','{{}}','{{}}');"]),

        ("claims_update", "claims", ["UPDATE claims SET lifecycle_status = 'RETRACTED' WHERE claim_id = 'c-a';"]),
        ("claims_delete", "claims", ["DELETE FROM claims WHERE claim_id = 'c-del';"]),
        ("claims_insert", "claims", [f"INSERT INTO claims VALUES ('c-rogue','{pk_a}','AFFIRM','true','lab','{{}}','2026-12-07T18:00:00.000Z','2026-12-07T20:00:00.000Z','src-1','DIRECT_ASSERTION','NONE','ACTIVE',1);"]),

        ("evidences_update", "evidences", ["UPDATE evidences SET intrinsic_status = 'RETRACTED_BY_SOURCE' WHERE evidence_id = 'ev-1';"]),
        ("evidences_delete", "evidences", ["DELETE FROM evidences WHERE evidence_id = 'ev-1';"]),
        ("evidences_insert", "evidences", [f"INSERT INTO evidences VALUES ('ev-rogue','src-1','SUPPORTS','c-a',NULL,NULL,'EMPIRICAL','MODERATE','lab','{{}}','2026-12-07T18:00:00.000Z','2026-12-07T19:00:00.000Z','OBS','{HEX64}','Rogue','NONE','ASSERTED_ACTIVE','2026-12-07T18:01:00.000Z',1);"]),

        ("justifications_update", "justifications", ["UPDATE justifications SET intrinsic_status = 'RETRACTED_BY_RULE_REVOCATION' WHERE justification_id = 'j-ab';"]),
        ("justifications_delete", "justifications", ["DELETE FROM justifications WHERE justification_id = 'j-ab';"]),
        ("justifications_insert", "justifications", [f"INSERT INTO justifications VALUES ('j-rogue','c-b','{pk_b}','inf-r','[{{\"proposition_key\":\"{pk_a}\",\"required_polarity\":\"AFFIRM\",\"target_query_spec\":{{}}}}]','lab','{{}}','2026-12-07T18:00:00.000Z','2026-12-07T20:00:00.000Z','[]','rule-a-to-b','1.0.0','ASSERTED_ACTIVE',1);"]),

        ("conflicts_update", "conflicts", [f"UPDATE conflicts SET status = 'RESOLVED_BY_INVALIDATION' WHERE conflict_id = '{cf_id}';"]),
        ("conflicts_delete", "conflicts", [f"DELETE FROM conflicts WHERE conflict_id = '{cf_id}';"]),
        ("conflicts_insert", "conflicts", [f"INSERT INTO conflicts VALUES ('{cf_rogue}','{pk_cor}','[\"c-blue\",\"c-red\"]','DIRECT_POLARITY','2026-12-07T18:00:00.000Z','2026-12-07T19:00:00.000Z','OPEN',1,NULL);"]),
    ]

    for case_name, exp_table, stmts in tamper_cases:
        case_db = tmp_path / f"{case_name}.db"
        # Use SQLite online backup to snapshot base_db cleanly (including WAL state!)
        src_c = sqlite3.connect(str(base_db))
        dst_c = sqlite3.connect(str(case_db))
        src_c.backup(dst_c)
        dst_c.close()
        src_c.close()

        t_conn = sqlite3.connect(str(case_db))
        t_conn.execute("PRAGMA foreign_keys = ON;")
        for sql in stmts:
            t_conn.execute(sql)
        t_conn.commit()
        t_conn.close()

        ctrl_before = _control_tables_snapshot(case_db)
        with pytest.raises(ThothError) as exc:
            MemoryWritePolicyEngine(case_db, hmac_keyring=hmac_ring, owner_keyring=owner_ring, positive_rules_bundle=rules_bundle)
        assert exc.value.code == ThothErrorCode.INTEGRITY_500, f"{case_name} did not raise INTEGRITY_500"
        assert exc.value.reason == "MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION", f"{case_name}: {exc.value.reason}"
        assert exc.value.details["table"] == exp_table or (case_name == "propositions_delete" and exc.value.details["table"] in ("propositions", "claims"))
        assert _control_tables_snapshot(case_db) == ctrl_before


def test_m1_1_b04_r_projection_integrity_holds_across_rollback_and_cross_branch_restore(tmp_path: Path) -> None:
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "b04r_rb.db"
    eng = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)

    r1 = _signed_write(eng, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")
    r2 = _signed_write(eng, k1, op="REGISTER_SOURCE", payload=_source("src-2"), tag="s2")
    assert eng.verify_integrity()["projections_verified"] is True

    # Rollback to seq 1
    head2 = eng.get_head()
    auth1 = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=r1["event_seq"],
        allow_cross_branch_restore=False, observed_head_event_seq=head2["head_event_seq"],
        observed_head_event_sha256=head2["head_event_sha256"], nonce="owner-rb-b04r-01",
        reason="Rollback to seq 1", issued_at_utc=NOW,
    )
    eng.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": r1["event_seq"], "allow_cross_branch_restore": False, "owner_rollback_authorization": auth1},
        now_utc=NOW,
    )
    assert eng.verify_integrity()["projections_verified"] is True

    # Cross-branch restore to seq 2
    head3 = eng.get_head()
    auth2 = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=r2["event_seq"],
        allow_cross_branch_restore=True, observed_head_event_seq=head3["head_event_seq"],
        observed_head_event_sha256=head3["head_event_sha256"], nonce="owner-rb-b04r-02",
        reason="Restore seq 2 branch", issued_at_utc=NOW,
    )
    eng.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": r2["event_seq"], "allow_cross_branch_restore": True, "owner_rollback_authorization": auth2},
        now_utc=NOW,
    )
    assert eng.verify_integrity()["projections_verified"] is True


# ---------------------------------------------------------------------------
# M1.1-B02-R: Deep Private Immutable Request Snapshot (Write + Nested + Rollback)
# ---------------------------------------------------------------------------


def test_m1_1_b02_r_chatgpt_concurrent_payload_mutation_after_auth_before_write(tmp_path: Path) -> None:
    """Exact reproduction of ChatGPT's M1.1-B02-R counterexample:
    Thread A authenticates original REGISTER_SOURCE payload; on the 2nd call to `clock_fn`
    (after BEGIN IMMEDIATE, before revalidation/write), Thread B mutates `payload['name']`,
    `att`, and `envelope`. ONLY the originally authenticated payload is persisted, AND
    ledger digest == recomputed digest of persisted event_log payload!
    """
    k1, hmac_ring, _, owner_ring = _make_keyrings()
    db_path = tmp_path / "b02r_ce.db"

    call_count = 0
    at_second_clock = threading.Event()
    mutation_done = threading.Event()

    def synced_clock() -> datetime:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            at_second_clock.set()
            assert mutation_done.wait(timeout=5.0), "Mutator thread timed out"
        return NOW

    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring, clock_fn=synced_clock)

    payload = _source("src-b02r")
    original_payload = copy.deepcopy(payload)
    orig_digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft", target_layer="SEMANTIC", operation="REGISTER_SOURCE", payload=original_payload
    )
    head0 = engine.get_head()
    att = sign_decision_attestation(
        key=k1, validation_decision_id="val-b02r", request_id="req-b02r", idempotency_key="idem-b02r",
        nonce="nonce-b02r-0001", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=head0["head_event_seq"], observed_head_event_sha256=head0["head_event_sha256"],
        canonical_payload_sha256=orig_digest, issued_at_utc=NOW, ttl_seconds=30,
    )
    envelope = {
        "contract_version": "0.7.0-draft",
        "request_id": "req-b02r",
        "idempotency_key": "idem-b02r",
        "source_component": "thoth.orchestrator@0.7.0-draft",
        "target_component": "thoth.memory@0.7.0-draft",
        "timestamp_utc": "2026-12-07T22:50:00.000Z",
        "timeout_ms": 5000,
    }

    def mutator() -> None:
        assert at_second_clock.wait(timeout=5.0), "Writer thread never reached 2nd clock_fn call"
        payload["name"] = "Altered after verification"
        att["validation_decision_id"] = "tampered-val"
        att["canonical_payload_sha256"] = "0" * 64
        envelope["source_component"] = "tampered.component"
        mutation_done.set()

    t = threading.Thread(target=mutator)
    t.start()
    receipt = engine.execute_semantic_write(
        request_id="req-b02r",
        idempotency_key="idem-b02r",
        target_layer="SEMANTIC",
        operation="REGISTER_SOURCE",
        payload=payload,
        decision_attestation=att,
        envelope=envelope,
        now_utc=None,
    )
    t.join(timeout=5.0)

    assert receipt["status"] == "OK" and receipt["event_seq"] == 1
    assert payload["name"] == "Altered after verification"  # caller dict WAS mutated concurrently!

    # Verify ONLY the originally authenticated payload was persisted in BOTH event_log and sources!
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    ev_row = conn.execute("SELECT operation, payload_jcs_json FROM event_log WHERE event_seq = 1;").fetchone()
    src_row = conn.execute("SELECT name FROM sources WHERE source_id = 'src-b02r';").fetchone()
    led_row = conn.execute("SELECT payload_sha256 FROM idempotency_ledger WHERE idempotency_key = 'idem-b02r';").fetchone()
    conn.close()

    persisted_payload = loads_strict_json(ev_row["payload_jcs_json"])
    assert persisted_payload == original_payload
    assert persisted_payload["name"] == "Source src-b02r"
    assert src_row["name"] == "Source src-b02r"

    # Ledger-event cryptographic link MUST match identically!
    recomputed_event_digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft",
        target_layer="SEMANTIC",
        operation=ev_row["operation"],
        payload=persisted_payload,
    )
    assert led_row["payload_sha256"] == orig_digest == recomputed_event_digest
    assert engine.verify_integrity()["projections_verified"] is True

    # Replay check: original payload replays cleanly; altered payload rejected with 409 IDEMPOTENCY_PAYLOAD_DIVERGENCE!
    engine_plain = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    replay_ok = _signed_write(
        engine_plain, k1, op="REGISTER_SOURCE", payload=original_payload,
        tag="b02r-replay-ok", idem_key="idem-b02r", nonce="nonce-b02r-0002",
    )
    assert replay_ok["idempotent_replay"] is True and replay_ok["event_seq"] == 1

    with pytest.raises(ThothError) as e_div:
        _signed_write(
            engine_plain, k1, op="REGISTER_SOURCE", payload=payload,
            tag="b02r-replay-bad", idem_key="idem-b02r", nonce="nonce-b02r-0003",
        )
    assert e_div.value.code == ThothErrorCode.IDEMPOTENCY_409
    assert e_div.value.reason == "IDEMPOTENCY_PAYLOAD_DIVERGENCE"


def test_m1_1_b02_r_nested_dict_list_concurrent_mutation_and_pre_auth_tamper(tmp_path: Path) -> None:
    """Verify deep nested dict/list mutation immunity on execute_memory_write_request (APPEND_CLAIM)
    AND atomic rejection if payload is mutated BEFORE authentication.
    """
    k1, hmac_ring, _, owner_ring = _make_keyrings()
    db_path = tmp_path / "b02r_nested.db"
    eng_seed = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(eng_seed, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")

    # 1. Pre-auth mutation MUST be rejected with 401 PAYLOAD_SHA256_MISMATCH and ZERO DB mutation!
    pre_payload = _source("src-pre")
    h1 = eng_seed.get_head()
    d_pre = compute_canonical_write_digest(
        contract_version="0.7.0-draft", target_layer="SEMANTIC", operation="REGISTER_SOURCE", payload=pre_payload
    )
    att_pre = sign_decision_attestation(
        key=k1, validation_decision_id="v-pre", request_id="r-pre", idempotency_key="i-pre",
        nonce="n-pre-0001", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=h1["head_event_seq"], observed_head_event_sha256=h1["head_event_sha256"],
        canonical_payload_sha256=d_pre, issued_at_utc=NOW, ttl_seconds=30,
    )
    pre_payload["name"] = "Mutated BEFORE auth"
    with pytest.raises(ThothError) as e_pre:
        eng_seed.execute_semantic_write(
            request_id="r-pre", idempotency_key="i-pre", target_layer="SEMANTIC",
            operation="REGISTER_SOURCE", payload=pre_payload, decision_attestation=att_pre, now_utc=NOW,
        )
    assert e_pre.value.code == ThothErrorCode.AUTH_401
    assert e_pre.value.reason == "PAYLOAD_SHA256_MISMATCH"
    assert eng_seed.get_head()["head_event_seq"] == 1

    # 2. Deep nested dict/list mutation AFTER auth via full execute_memory_write_request
    call_count = 0
    at_lock = threading.Event()
    mutated = threading.Event()

    def clock_nested() -> datetime:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            at_lock.set()
            assert mutated.wait(timeout=5.0)
        return NOW

    eng_nested = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring, clock_fn=clock_nested)
    pk = compute_propkey_v1("EXCLUSIVE_ENUM", "Reator-01", "cor", "planta", {"zona": "norte"})
    claim_payload = {
        "claim_id": "c-nested-1",
        "proposition_key": pk,
        "subject_id": "Reator-01",
        "predicate_id": "cor",
        "value_domain_type": "EXCLUSIVE_ENUM",
        "domain_config": {"allowed_values": ["vermelho", "azul"]},
        "polarity": "AFFIRM",
        "object_value": "vermelho",
        "scope": {
            "domain": "planta",
            "qualifiers": {"zona": "norte"},
            "valid_from": "2026-12-07T18:00:00.000Z",
            "valid_to": "2026-12-07T20:00:00.000Z",
        },
        "origin_source_id": "src-1",
        "origin_type": "DIRECT_ASSERTION",
        "quarantine_state": "NONE",
        "lifecycle_status": "ACTIVE",
    }
    orig_claim = copy.deepcopy(claim_payload)
    orig_digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft", target_layer="SEMANTIC", operation="APPEND_CLAIM", payload=orig_claim
    )
    att_claim = sign_decision_attestation(
        key=k1, validation_decision_id="v-nest", request_id="r-nest", idempotency_key="i-nest",
        nonce="n-nest-0001", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=h1["head_event_seq"], observed_head_event_sha256=h1["head_event_sha256"],
        canonical_payload_sha256=orig_digest, issued_at_utc=NOW, ttl_seconds=30,
    )
    full_req = {
        "envelope": {
            "contract_version": "0.7.0-draft",
            "request_id": "r-nest",
            "idempotency_key": "i-nest",
            "source_component": "thoth.orchestrator@0.7.0-draft",
            "target_component": "thoth.memory@0.7.0-draft",
            "timestamp_utc": "2026-12-07T22:50:00.000Z",
            "timeout_ms": 5000,
        },
        "target_layer": "SEMANTIC",
        "operation": "APPEND_CLAIM",
        "payload": claim_payload,
        "decision_attestation": att_claim,
        "extensions": {"meta": ["orig"]},
    }

    def mutate_nested() -> None:
        assert at_lock.wait(timeout=5.0)
        claim_payload["object_value"] = "azul"
        claim_payload["scope"]["qualifiers"]["zona"] = "TAMPERED"
        claim_payload["domain_config"]["allowed_values"].append("verde")
        full_req["extensions"]["meta"].append("tampered")
        mutated.set()

    t = threading.Thread(target=mutate_nested)
    t.start()
    rec = eng_nested.execute_memory_write_request(full_req, now_utc=None)
    t.join(timeout=5.0)

    assert rec["status"] == "OK" and rec["event_seq"] == 2
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    ev2 = conn.execute("SELECT payload_jcs_json FROM event_log WHERE event_seq = 2;").fetchone()
    cl_row = conn.execute("SELECT object_value_json, qualifiers_json FROM claims WHERE claim_id = 'c-nested-1';").fetchone()
    pr_row = conn.execute("SELECT domain_config_json FROM propositions WHERE proposition_key = ?;", (pk,)).fetchone()
    led2 = conn.execute("SELECT payload_sha256 FROM idempotency_ledger WHERE idempotency_key = 'i-nest';").fetchone()
    conn.close()

    persisted = loads_strict_json(ev2["payload_jcs_json"])
    assert persisted == orig_claim
    assert cl_row["object_value_json"] == '"vermelho"'
    assert cl_row["qualifiers_json"] == '{"zona":"norte"}'
    assert pr_row["domain_config_json"] == '{"allowed_values":["azul","vermelho"]}'
    assert led2["payload_sha256"] == orig_digest == compute_canonical_write_digest(
        contract_version="0.7.0-draft", target_layer="SEMANTIC", operation="APPEND_CLAIM", payload=persisted
    )
    assert eng_nested.verify_integrity()["projections_verified"] is True


def test_m1_1_b02_r_rollback_boundary_concurrent_mutation_immunity(tmp_path: Path) -> None:
    """Verify M1.1-B02-R on `execute_owner_rollback`: mutating `rollback_request` & nested
    `owner_rollback_authorization` after Ed25519 verification and before SQLite write MUST NOT
    alter the target checkpoint, cross-branch flag, or reason persisted to event_log!
    """
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "b02r_rb.db"
    eng_seed = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(eng_seed, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")
    _signed_write(eng_seed, k1, op="REGISTER_SOURCE", payload=_source("src-2"), tag="s2")
    head2 = eng_seed.get_head()

    call_count = 0
    at_lock = threading.Event()
    mutated = threading.Event()

    def clock_rb() -> datetime:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            at_lock.set()
            assert mutated.wait(timeout=5.0)
        return NOW

    eng_rb = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring, clock_fn=clock_rb)
    auth = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=1,
        allow_cross_branch_restore=False, observed_head_event_seq=head2["head_event_seq"],
        observed_head_event_sha256=head2["head_event_sha256"], nonce="owner-b02r-rb01",
        reason="Original rollback to seq 1", issued_at_utc=NOW, ttl_seconds=120,
    )
    rb_req = {
        "operation": "ROLLBACK_CHECKPOINT_SWITCH",
        "target_event_seq": 1,
        "allow_cross_branch_restore": False,
        "owner_rollback_authorization": auth,
    }

    def mutate_rb() -> None:
        assert at_lock.wait(timeout=5.0)
        rb_req["target_event_seq"] = 0
        rb_req["allow_cross_branch_restore"] = True
        rb_req["owner_rollback_authorization"]["target_event_seq"] = 0
        rb_req["owner_rollback_authorization"]["allow_cross_branch_restore"] = True
        rb_req["owner_rollback_authorization"]["reason"] = "TAMPERED ROLLBACK REASON"
        mutated.set()

    t = threading.Thread(target=mutate_rb)
    t.start()
    rec = eng_rb.execute_owner_rollback(rollback_request=rb_req, now_utc=None)
    t.join(timeout=5.0)

    assert rec["status"] == "OK"
    assert rec["parent_event_seq"] == 1
    assert rec["active_domain_event_seqs"] == [1]

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    ev3 = conn.execute("SELECT parent_event_seq, payload_jcs_json FROM event_log WHERE event_seq = 3;").fetchone()
    srcs = [r["source_id"] for r in conn.execute("SELECT source_id FROM sources ORDER BY source_id;").fetchall()]
    conn.close()

    rb_persisted = loads_strict_json(ev3["payload_jcs_json"])
    assert ev3["parent_event_seq"] == 1
    assert rb_persisted["target_event_seq"] == 1
    assert rb_persisted["allow_cross_branch_restore"] is False
    assert rb_persisted["reason"] == "Original rollback to seq 1"
    assert srcs == ["src-1"]
    assert eng_rb.verify_integrity()["projections_verified"] is True
