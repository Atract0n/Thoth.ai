"""M1.1 Corrective Patch Dedicated Regression Suite (M1-B01..M1-B06, M1-R01..M1-R03).

Every test in this module targets a specific finding from ChatGPT's Independent M1 Audit
(`Parecer v1.0`), verifying both rejection of the defective behavior and positive execution
of the hardened contract.
"""

from __future__ import annotations

import inspect
import secrets
import shutil
import sqlite3
import threading
import time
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
from thoth_memory.thoth_norm_v1 import compute_canonical_conflict_id, compute_propkey_v1
from thoth_memory.write_policy import (
    PROCEDURAL_DIR,
    MemoryWritePolicyEngine,
    read_schema_sql_text,
    verify_procedural_integrity_manifest,
)
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import validate_memory_write_request
from thoth_runtime.schema_registry import ThothSchemaRegistry

pytestmark = pytest.mark.m1_1_regression

NOW = datetime(2026, 12, 7, 21, 0, 0, tzinfo=timezone.utc)
HEX64 = "e" * 64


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
    contract_version: str = "0.7.0-draft",
    sign_op: str | None = None,
    sign_contract_version: str | None = None,
    now_utc: datetime | None = NOW,
    ttl_seconds: int = 30,
) -> dict:
    head = engine.get_head()
    ik = idem_key or f"idem-{tag}"
    nn = nonce or f"nonce-{tag}-0001"
    att_digest = compute_canonical_write_digest(
        contract_version=sign_contract_version or contract_version,
        target_layer="SEMANTIC",
        operation=sign_op or op,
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
        canonical_payload_sha256=att_digest,
        issued_at_utc=NOW,
        ttl_seconds=ttl_seconds,
    )
    return engine.execute_semantic_write(
        request_id=f"req-{tag}",
        idempotency_key=ik,
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
        decision_attestation=att,
        contract_version=contract_version,
        now_utc=now_utc,
    )


def _db_counts(db_path: Path) -> tuple[int, int, int]:
    conn = sqlite3.connect(str(db_path))
    try:
        return (
            conn.execute("SELECT COUNT(*) FROM event_log;").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM idempotency_ledger;").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM used_attestation_nonces;").fetchone()[0],
        )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# M1-B01: Unified validation boundary (JSON Schema + Pydantic + SQLite CHECK)
# ---------------------------------------------------------------------------


def test_m1_b01_unified_validation_boundary_schema_pydantic_and_sqlite_checks(tmp_path: Path) -> None:
    k1, hmac_ring, _, owner_ring = _make_keyrings()
    db_path = tmp_path / "b01.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    registry = ThothSchemaRegistry()

    # 1. MemoryWriteRequest with target_layer=SEMANTIC and decision_attestation=None MUST fail in BOTH JSON Schema & Pydantic
    bad_req = {
        "envelope": {
            "contract_version": "0.7.0-draft",
            "request_id": "req-b01",
            "idempotency_key": "idem-b01",
            "source_component": "thoth.orchestrator@0.7.0-draft",
            "target_component": "thoth.memory@0.7.0-draft",
            "timestamp_utc": "2026-12-07T21:00:00.000Z",
            "timeout_ms": 5000,
        },
        "target_layer": "SEMANTIC",
        "operation": "REGISTER_SOURCE",
        "payload": _source("src-null-att"),
        "decision_attestation": None,
        "extensions": {},
    }
    with pytest.raises(ThothError) as e_js:
        registry.validate("write_requests.schema.json", bad_req, def_name="MemoryWriteRequest")
    assert e_js.value.code == ThothErrorCode.SCHEMA_400

    with pytest.raises(ThothError) as e_py:
        validate_memory_write_request(bad_req, registry=registry)
    assert e_py.value.code == ThothErrorCode.AUTH_401
    assert e_py.value.reason == "MISSING_DECISION_ATTESTATION"

    # 2. Invalid reliability_tier, status, non-hex content_sha256, and undeclared extra field MUST fail at write boundary with ZERO mutation
    before = _db_counts(db_path)
    for bad_payload, tag in (
        ({**_source("s-tier"), "reliability_tier": "TIER_99_BOGUS"}, "tier"),
        ({**_source("s-stat"), "status": "DELETED"}, "stat"),
        ({**_source("s-hex"), "content_sha256": "z" * 64}, "hex"),
        ({**_source("s-ext"), "undeclared_field": "injected"}, "extra"),
    ):
        with pytest.raises(ThothError) as exc:
            _signed_write(engine, k1, op="REGISTER_SOURCE", payload=bad_payload, tag=f"b01-{tag}")
        assert exc.value.code == ThothErrorCode.SCHEMA_400
        assert _db_counts(db_path) == before

    # 3. Full MemoryWriteRequest validated end-to-end via execute_memory_write_request
    src_ok = _source("src-full-req")
    head = engine.get_head()
    digest = compute_canonical_write_digest(
        contract_version="0.7.0-draft",
        target_layer="SEMANTIC",
        operation="REGISTER_SOURCE",
        payload=src_ok,
    )
    att = sign_decision_attestation(
        key=k1,
        validation_decision_id="val-full-1",
        request_id="req-full-1",
        idempotency_key="idem-full-1",
        nonce="nonce-full-0001",
        target_layer="SEMANTIC",
        semantic_write_permitted=True,
        observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"],
        canonical_payload_sha256=digest,
        issued_at_utc=NOW,
    )
    full_req = {
        "envelope": {
            "contract_version": "0.7.0-draft",
            "request_id": "req-full-1",
            "idempotency_key": "idem-full-1",
            "source_component": "thoth.orchestrator@0.7.0-draft",
            "target_component": "thoth.memory@0.7.0-draft",
            "timestamp_utc": "2026-12-07T21:00:00.000Z",
            "timeout_ms": 5000,
        },
        "target_layer": "SEMANTIC",
        "operation": "REGISTER_SOURCE",
        "payload": src_ok,
        "decision_attestation": att,
        "extensions": {},
    }
    rec = engine.execute_memory_write_request(full_req, now_utc=NOW)
    assert rec["status"] == "OK" and rec["event_seq"] == 1

    # 4. SQLite DB-level CHECK constraints block raw SQL invalid tier/status/non-hex sha256/bad proposition_key
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO sources VALUES ('s-raw1','T','N','A','U','2026-12-07T00:00:00Z','MIT',?,'g','BAD_TIER','ACTIVE');",
                (HEX64,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO sources VALUES ('s-raw2','T','N','A','U','2026-12-07T00:00:00Z','MIT',?,'g','TIER_1_VERIFIED_PRIMARY','BAD_STATUS');",
                (HEX64,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO sources VALUES ('s-raw3','T','N','A','U','2026-12-07T00:00:00Z','MIT',?,'g','TIER_1_VERIFIED_PRIMARY','ACTIVE');",
                ("g" * 64,),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO propositions VALUES ('bad_pk','S','p','BOOLEAN','d','{}','{}');"
            )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# M1-B02: Operation & contract_version bound to attestation MAC and idempotency
# ---------------------------------------------------------------------------


def test_m1_b02_operation_swap_rejected_before_and_after_commit_while_retry_works(tmp_path: Path) -> None:
    k1, hmac_ring, _, owner_ring = _make_keyrings()
    db_path = tmp_path / "b02.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    src = _source("src-b02")

    # 1. Attestation signed for operation="UPDATE_SOURCE_STATUS" cannot execute operation="REGISTER_SOURCE"
    with pytest.raises(ThothError) as e_swap:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", sign_op="UPDATE_SOURCE_STATUS",
            payload=src, tag="op-swap",
        )
    assert e_swap.value.code == ThothErrorCode.AUTH_401
    assert e_swap.value.reason == "PAYLOAD_SHA256_MISMATCH"
    assert _db_counts(db_path) == (1, 0, 0)

    # 2. Attestation signed for contract_version="0.7.0-draft" cannot execute under "0.7.1"
    with pytest.raises(ThothError) as e_cv:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", payload=src, tag="cv-swap",
            contract_version="0.7.1", sign_contract_version="0.7.0-draft",
        )
    assert e_cv.value.code == ThothErrorCode.AUTH_401
    assert e_cv.value.reason == "PAYLOAD_SHA256_MISMATCH"

    # 3. Commit REGISTER_SOURCE under idem_key="idem-op-1"
    rec1 = _signed_write(engine, k1, op="REGISTER_SOURCE", payload=src, tag="ok1", idem_key="idem-op-1", nonce="nonce-op-0001")
    assert rec1["event_seq"] == 1 and rec1["idempotent_replay"] is False

    # 4. Legitimate retry with DIFFERENT volatile request_id & nonce -> idempotent_replay=True!
    rec_retry = _signed_write(
        engine, k1, op="REGISTER_SOURCE", payload=src, tag="ok1-retry",
        idem_key="idem-op-1", nonce="nonce-op-0002",
    )
    assert rec_retry["event_seq"] == 1 and rec_retry["idempotent_replay"] is True

    # 5. Reusing SAME idempotency_key with a DIFFERENT operation (even freshly attested!) -> 409 IDEMPOTENCY_PAYLOAD_DIVERGENCE
    with pytest.raises(ThothError) as e_div:
        _signed_write(
            engine, k1, op="UPDATE_SOURCE_STATUS",
            payload={"source_id": "src-b02", "status": "COMPROMISED"},
            tag="op-div", idem_key="idem-op-1", nonce="nonce-op-0003",
        )
    assert e_div.value.code == ThothErrorCode.IDEMPOTENCY_409
    assert e_div.value.reason == "IDEMPOTENCY_PAYLOAD_DIVERGENCE"

    # 6. Reusing SAME nonce with a DIFFERENT operation -> 401 ATTESTATION_REPLAY_DETECTED
    with pytest.raises(ThothError) as e_rep:
        _signed_write(
            engine, k1, op="UPDATE_SOURCE_STATUS",
            payload={"source_id": "src-b02", "status": "COMPROMISED"},
            tag="op-rep", idem_key="idem-op-new", nonce="nonce-op-0001",
        )
    assert e_rep.value.code == ThothErrorCode.AUTH_401
    assert e_rep.value.reason == "ATTESTATION_REPLAY_DETECTED"


# ---------------------------------------------------------------------------
# M1-B03: Immutable canonical domain_config + NUMERIC_INTERVAL u_pred/unit_si
# ---------------------------------------------------------------------------


def test_m1_b03_immutable_domain_config_and_numeric_interval_unit_si(tmp_path: Path) -> None:
    k1, hmac_ring, _, owner_ring = _make_keyrings()
    db_path = tmp_path / "b03_dom.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")

    pk_num = compute_propkey_v1("NUMERIC_INTERVAL", "Reator-01", "temperatura", "planta", {})
    base_num = {
        "claim_id": "c-temp-1",
        "proposition_key": pk_num,
        "subject_id": "Reator-01",
        "predicate_id": "temperatura",
        "value_domain_type": "NUMERIC_INTERVAL",
        "domain_config": {
            "u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "1000/1", "high_closed": True, "unit_si": "K"}
        },
        "polarity": "AFFIRM",
        "object_value": {"low_exact": "293/1", "low_closed": True, "high_exact": "295/1", "high_closed": True, "unit_si": "K"},
        "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
        "origin_source_id": "src-1",
        "origin_type": "DIRECT_ASSERTION",
        "quarantine_state": "NONE",
        "lifecycle_status": "ACTIVE",
    }

    # Missing u_pred -> rejected
    with pytest.raises(ThothError) as e_nou:
        _signed_write(engine, k1, op="APPEND_CLAIM", payload={**base_num, "claim_id": "c-nou", "domain_config": {}}, tag="nou")
    assert e_nou.value.reason == "MISSING_OR_INVALID_NUMERIC_DOMAIN_CONFIG"

    # Missing unit_si in u_pred -> rejected
    bad_u_unit = {**base_num["domain_config"]["u_pred"], "unit_si": ""}
    with pytest.raises(ThothError) as e_unit:
        _signed_write(engine, k1, op="APPEND_CLAIM", payload={**base_num, "claim_id": "c-uunit", "domain_config": {"u_pred": bad_u_unit}}, tag="uunit")
    assert e_unit.value.reason == "MISSING_PHYSICAL_UNIT_SI"

    # Claim unit_si mismatch ("C" vs "K") -> rejected
    bad_obj_unit = {**base_num["object_value"], "unit_si": "C"}
    with pytest.raises(ThothError) as e_um:
        _signed_write(engine, k1, op="APPEND_CLAIM", payload={**base_num, "claim_id": "c-um", "object_value": bad_obj_unit}, tag="um")
    assert e_um.value.reason == "UNIT_SI_MISMATCH"

    # Out of u_pred -> rejected
    oob = {**base_num["object_value"], "high_exact": "1200/1"}
    with pytest.raises(ThothError) as e_oob:
        _signed_write(engine, k1, op="APPEND_CLAIM", payload={**base_num, "claim_id": "c-oob", "object_value": oob}, tag="oob")
    assert e_oob.value.reason == "OUT_OF_PHYSICAL_DOMAIN"

    # Valid NUMERIC_INTERVAL succeeds
    _signed_write(engine, k1, op="APPEND_CLAIM", payload=base_num, tag="num-ok")

    # Second claim attempting to alter u_pred on same slot -> SLOT_DOMAIN_CONFIG_MISMATCH!
    altered_cfg = {
        "u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "2000/1", "high_closed": True, "unit_si": "K"}
    }
    with pytest.raises(ThothError) as e_drift:
        _signed_write(
            engine, k1, op="APPEND_CLAIM",
            payload={**base_num, "claim_id": "c-temp-drift", "domain_config": altered_cfg},
            tag="num-drift",
        )
    assert e_drift.value.reason == "SLOT_DOMAIN_CONFIG_MISMATCH"

    # EXCLUSIVE_ENUM: equivalent reordered allowed_values accepted, altered allowed_values rejected!
    pk_enum = compute_propkey_v1("EXCLUSIVE_ENUM", "Reator-01", "cor", "planta", {})
    enum_base = {
        "claim_id": "c-e1",
        "proposition_key": pk_enum,
        "subject_id": "Reator-01",
        "predicate_id": "cor",
        "value_domain_type": "EXCLUSIVE_ENUM",
        "domain_config": {"allowed_values": ["vermelho", "azul"]},
        "polarity": "AFFIRM",
        "object_value": "vermelho",
        "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
        "origin_source_id": "src-1",
        "origin_type": "DIRECT_ASSERTION",
        "quarantine_state": "NONE",
        "lifecycle_status": "ACTIVE",
    }
    _signed_write(engine, k1, op="APPEND_CLAIM", payload=enum_base, tag="e1")
    _signed_write(
        engine, k1, op="APPEND_CLAIM",
        payload={**enum_base, "claim_id": "c-e2", "object_value": "azul", "domain_config": {"allowed_values": ["azul", "vermelho"]}},
        tag="e2",
    )
    with pytest.raises(ThothError) as e_edrift:
        _signed_write(
            engine, k1, op="APPEND_CLAIM",
            payload={**enum_base, "claim_id": "c-e3", "object_value": "verde", "domain_config": {"allowed_values": ["azul", "verde", "vermelho"]}},
            tag="e3",
        )
    assert e_edrift.value.reason == "SLOT_DOMAIN_CONFIG_MISMATCH"


# ---------------------------------------------------------------------------
# M1-B03: Full APPEND_JUSTIFICATION validation (premises, evidence_ids, scope, rule bundle)
# ---------------------------------------------------------------------------


def test_m1_b03_justification_premises_evidences_scope_and_rule_bundle_authorization(tmp_path: Path) -> None:
    k1, hmac_ring, _, owner_ring = _make_keyrings()

    # First verify default shipped positive_rules_v0.1.yaml (rules: []) fails closed on ANY rule!
    db_default = tmp_path / "b03_default.db"
    eng_default = MemoryWritePolicyEngine(db_default, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(eng_default, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="ds1")
    pk_a = compute_propkey_v1("BOOLEAN", "Sys-1", "a", "lab", {})
    pk_b = compute_propkey_v1("BOOLEAN", "Sys-1", "b", "lab", {})
    for cid, pred, pk in (("c-a", "a", pk_a), ("c-b", "b", pk_b)):
        _signed_write(
            eng_default, k1, op="APPEND_CLAIM",
            payload={
                "claim_id": cid, "proposition_key": pk, "subject_id": "Sys-1", "predicate_id": pred,
                "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True,
                "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
                "origin_source_id": "src-1", "origin_type": "DIRECT_ASSERTION",
                "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
            },
            tag=f"d-{cid}",
        )
    just_base = {
        "justification_id": "j-ab",
        "target_claim_id": "c-b",
        "target_proposition_key": pk_b,
        "inference_id": "inf-1",
        "in_premises": [{"proposition_key": pk_a, "target_query_spec": {"polarity": "AFFIRM"}, "required_polarity": "AFFIRM"}],
        "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
        "evidence_ids": [],
        "rule_id": "rule-a-to-b",
        "rule_version": "1.0.0",
        "intrinsic_status": "ASSERTED_ACTIVE",
    }
    with pytest.raises(ThothError) as e_unauth:
        _signed_write(eng_default, k1, op="APPEND_JUSTIFICATION", payload=just_base, tag="dj-unauth")
    assert e_unauth.value.code == ThothErrorCode.POLICY_403
    assert e_unauth.value.reason == "UNAUTHORIZED_RULE_OR_VERSION"

    # Now boot with authorized rule bundle and test every referential/scope/rule guard!
    rules_bundle = {
        "bundle_version": "positive-rules-v0.1.0-test",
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
    engine = MemoryWritePolicyEngine(
        db_default, hmac_keyring=hmac_ring, owner_keyring=owner_ring, positive_rules_bundle=rules_bundle
    )
    # Add direct evidence ev-a and undercutter u-a
    _signed_write(
        engine, k1, op="APPEND_EVIDENCE",
        payload={
            "evidence_id": "ev-a", "source_id": "src-1", "stance": "SUPPORTS", "claim_id": "c-a",
            "target_evidence_id": None, "target_justification_id": None,
            "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T19:00:00.000Z"},
            "excerpt_or_payload_hash": HEX64, "rationale": "Direct", "quarantine_state": "NONE",
            "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": "2026-12-07T18:01:00.000Z",
        },
        tag="ev-a",
    )
    _signed_write(
        engine, k1, op="APPEND_UNDERCUT",
        payload={
            "evidence_id": "u-a", "source_id": "src-1", "stance": "UNDERCUTS", "claim_id": None,
            "target_evidence_id": "ev-a", "target_justification_id": None,
            "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:10:00.000Z", "valid_to": "2026-12-07T18:20:00.000Z"},
            "excerpt_or_payload_hash": HEX64, "rationale": "Audit", "quarantine_state": "NONE",
            "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": "2026-12-07T18:11:00.000Z",
        },
        tag="u-a",
    )

    pk_missing = compute_propkey_v1("BOOLEAN", "Sys-1", "missing_pred", "lab", {})
    for bad_just, exp_code, exp_reason, tag in (
        (
            {**just_base, "justification_id": "j-bad-prem", "in_premises": [{"proposition_key": pk_missing, "target_query_spec": {}, "required_polarity": "AFFIRM"}]},
            ThothErrorCode.SCHEMA_400, "UNKNOWN_PREMISE_PROPOSITION", "prem",
        ),
        (
            {**just_base, "justification_id": "j-bad-ev", "evidence_ids": ["ev-does-not-exist"]},
            ThothErrorCode.SCHEMA_400, "UNKNOWN_JUSTIFICATION_EVIDENCE", "ev",
        ),
        (
            {**just_base, "justification_id": "j-uc-ev", "evidence_ids": ["u-a"]},
            ThothErrorCode.SCHEMA_400, "UNDERCUT_IN_JUSTIFICATION_EVIDENCE_IDS", "ucev",
        ),
        (
            {**just_base, "justification_id": "j-bad-dom", "scope": {"domain": "other", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T19:00:00.000Z"}},
            ThothErrorCode.SCHEMA_400, "JUSTIFICATION_TARGET_SCOPE_MISMATCH", "dom",
        ),
        (
            {**just_base, "justification_id": "j-bad-time", "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T20:00:00.000Z", "valid_to": "2026-12-07T21:00:00.000Z"}},
            ThothErrorCode.SCHEMA_400, "JUSTIFICATION_OUT_OF_TARGET_SCOPE", "time",
        ),
        (
            {**just_base, "justification_id": "j-bad-ver", "rule_version": "9.9.9"},
            ThothErrorCode.POLICY_403, "UNAUTHORIZED_RULE_OR_VERSION", "ver",
        ),
        (
            {**just_base, "justification_id": "j-bad-pol", "in_premises": [{"proposition_key": pk_a, "target_query_spec": {}, "required_polarity": "NEGATE"}]},
            ThothErrorCode.POLICY_403, "RULE_PREMISES_MISMATCH", "pol",
        ),
    ):
        with pytest.raises(ThothError) as exc:
            _signed_write(engine, k1, op="APPEND_JUSTIFICATION", payload=bad_just, tag=f"jb-{tag}")
        assert exc.value.code == exp_code
        assert exc.value.reason == exp_reason

    # Valid justification with authorized rule & existing direct evidence succeeds
    rec = _signed_write(engine, k1, op="APPEND_JUSTIFICATION", payload={**just_base, "evidence_ids": ["ev-a"]}, tag="j-ok")
    assert rec["status"] == "OK"


# ---------------------------------------------------------------------------
# M1-B04: Event-log cryptographic verification + emergency read-only (500)
# ---------------------------------------------------------------------------


def test_m1_b04_event_log_tamper_triggers_integrity_500_and_emergency_read_only(tmp_path: Path) -> None:
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "b04.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-2"), tag="s2")
    assert engine.verify_integrity()["status"] == "OK"
    assert engine.emergency_read_only is False

    # Tamper payload_jcs_json of event_seq=1 directly in SQLite (simulating corruption/tampering)
    conn = sqlite3.connect(str(db_path))
    row = conn.execute("SELECT payload_jcs_json FROM event_log WHERE event_seq = 1;").fetchone()[0]
    tampered = row.replace("THOTH Lab", "Tampered Lab")
    conn.execute("UPDATE event_log SET payload_jcs_json = ? WHERE event_seq = 1;", (tampered,))
    conn.commit()
    conn.close()

    # 1. Existing engine detects corruption on next write -> 500 EVENT_LOG_INTEGRITY_CORRUPTION & flips emergency_read_only!
    with pytest.raises(ThothError) as e_write:
        _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-3"), tag="s3")
    assert e_write.value.code == ThothErrorCode.INTEGRITY_500
    assert e_write.value.reason == "EVENT_LOG_INTEGRITY_CORRUPTION"
    assert engine.emergency_read_only is True

    # 2. Subsequent write immediately blocked by EMERGENCY_READ_ONLY_ACTIVE
    with pytest.raises(ThothError) as e_ro:
        _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-4"), tag="s4")
    assert e_ro.value.code == ThothErrorCode.INTEGRITY_500
    assert e_ro.value.reason == "EMERGENCY_READ_ONLY_ACTIVE"

    # 3. Subsequent rollback also blocked by EMERGENCY_READ_ONLY_ACTIVE
    head = engine.get_head()
    auth = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=1,
        allow_cross_branch_restore=False, observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"], nonce="owner-b04-0001",
        reason="Attempt rollback under corruption", issued_at_utc=NOW,
    )
    with pytest.raises(ThothError) as e_rb_ro:
        engine.execute_owner_rollback(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth},
            now_utc=NOW,
        )
    assert e_rb_ro.value.code == ThothErrorCode.INTEGRITY_500

    # 4. Booting a brand-new engine against the corrupted DB ALSO fails closed with INTEGRITY_500!
    with pytest.raises(ThothError) as e_boot:
        MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    assert e_boot.value.code == ThothErrorCode.INTEGRITY_500
    assert e_boot.value.reason == "EVENT_LOG_INTEGRITY_CORRUPTION"


# ---------------------------------------------------------------------------
# M1-B05: APPEND_CONFLICT persistence, canonical ID & rollback replay
# ---------------------------------------------------------------------------


def test_m1_b05_append_conflict_persistence_validation_and_rollback_replay(tmp_path: Path) -> None:
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "b05.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="s1")

    pk = compute_propkey_v1("EXCLUSIVE_ENUM", "Reator-01", "cor", "planta", {})
    cfg = {"allowed_values": ["vermelho", "azul"]}
    for cid, val in (("c-red", "vermelho"), ("c-blue", "azul")):
        _signed_write(
            engine, k1, op="APPEND_CLAIM",
            payload={
                "claim_id": cid, "proposition_key": pk, "subject_id": "Reator-01", "predicate_id": "cor",
                "value_domain_type": "EXCLUSIVE_ENUM", "domain_config": cfg, "polarity": "AFFIRM", "object_value": val,
                "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
                "origin_source_id": "src-1", "origin_type": "DIRECT_ASSERTION",
                "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
            },
            tag=cid,
        )

    cf_id = compute_canonical_conflict_id(
        pk, "EXCLUSIVE_VALUE_MISMATCH", ["c-red", "c-blue"], "2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z"
    )
    cf_payload = {
        "conflict_id": cf_id,
        "proposition_key": pk,
        "conflicting_claim_ids": ["c-red", "c-blue"],
        "conflict_type": "EXCLUSIVE_VALUE_MISMATCH",
        "overlap_interval": {"start_utc": "2026-12-07T18:00:00.000Z", "end_utc": "2026-12-07T20:00:00.000Z"},
        "status": "OPEN",
    }

    # Negative checks
    for bad_cf, exp_reason, tag in (
        ({**cf_payload, "conflict_id": "cf1:" + "0" * 64}, "CONFLICT_ID_NOT_CANONICAL", "noncan"),
        ({**cf_payload, "status": "RESOLVED_BY_INVALIDATION"}, "INVALID_INITIAL_CONFLICT_STATUS", "status"),
        (
            {
                **cf_payload,
                "conflicting_claim_ids": ["c-red", "c-missing"],
                "conflict_id": compute_canonical_conflict_id(pk, "EXCLUSIVE_VALUE_MISMATCH", ["c-red", "c-missing"], "2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z"),
            },
            "UNKNOWN_CONFLICTING_CLAIM", "missing",
        ),
        (
            {
                **cf_payload,
                "overlap_interval": {"start_utc": "2026-12-07T20:00:00.000Z", "end_utc": "2026-12-07T21:00:00.000Z"},
                "conflict_id": compute_canonical_conflict_id(pk, "EXCLUSIVE_VALUE_MISMATCH", ["c-red", "c-blue"], "2026-12-07T20:00:00.000Z", "2026-12-07T21:00:00.000Z"),
            },
            "CONFLICT_CLAIM_OUT_OF_OVERLAP_SCOPE", "disj",
        ),
    ):
        with pytest.raises(ThothError) as exc:
            _signed_write(engine, k1, op="APPEND_CONFLICT", payload=bad_cf, tag=f"cf-{tag}")
        assert exc.value.code == ThothErrorCode.SCHEMA_400
        assert exc.value.reason == exp_reason

    # Positive APPEND_CONFLICT
    pre_cf_seq = engine.get_head()["head_event_seq"]
    rec_cf = _signed_write(engine, k1, op="APPEND_CONFLICT", payload=cf_payload, tag="cf-ok")
    assert rec_cf["status"] == "OK" and rec_cf["operation"] == "APPEND_CONFLICT"

    conn = sqlite3.connect(str(db_path))
    row = conn.execute("SELECT conflict_id, status, opened_at_event_seq FROM conflicts WHERE conflict_id = ?;", (cf_id,)).fetchone()
    conn.close()
    assert row == (cf_id, "OPEN", rec_cf["event_seq"])

    # Rollback before APPEND_CONFLICT clears materialized conflicts; cross-branch restore replays APPEND_CONFLICT cleanly!
    head_cf = engine.get_head()
    auth1 = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=pre_cf_seq,
        allow_cross_branch_restore=False, observed_head_event_seq=head_cf["head_event_seq"],
        observed_head_event_sha256=head_cf["head_event_sha256"], nonce="owner-cf-rb01",
        reason="Rollback before conflict", issued_at_utc=NOW,
    )
    engine.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": pre_cf_seq, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth1},
        now_utc=NOW,
    )
    conn = sqlite3.connect(str(db_path))
    assert conn.execute("SELECT COUNT(*) FROM conflicts;").fetchone()[0] == 0
    conn.close()

    head_rb = engine.get_head()
    auth2 = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=rec_cf["event_seq"],
        allow_cross_branch_restore=True, observed_head_event_seq=head_rb["head_event_seq"],
        observed_head_event_sha256=head_rb["head_event_sha256"], nonce="owner-cf-rb02",
        reason="Restore conflict branch", issued_at_utc=NOW,
    )
    engine.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": rec_cf["event_seq"], "allow_cross_branch_restore": True, "owner_rollback_authorization": auth2},
        now_utc=NOW,
    )
    conn = sqlite3.connect(str(db_path))
    row_restored = conn.execute("SELECT conflict_id, status, opened_at_event_seq FROM conflicts WHERE conflict_id = ?;", (cf_id,)).fetchone()
    conn.close()
    assert row_restored == (cf_id, "OPEN", rec_cf["event_seq"])


# ---------------------------------------------------------------------------
# M1-B06, M1-R01 & M1-R02: RFC 8785 Table 1 coverage, packaged resources & UTF-8 locks
# ---------------------------------------------------------------------------


def test_m1_b06_complete_rfc8785_table1_coverage_count() -> None:
    from test_jcs_rfc8785_vectors import (
        RFC8785_APPENDIX_B_TABLE1_FINITE,
        RFC8785_APPENDIX_B_TABLE1_NON_FINITE,
    )

    # RFC 8785 Appendix B Table 1 has 24 finite + 2 non-finite (NaN, +Inf) = 26 rows (+ -Inf extra)
    assert len(RFC8785_APPENDIX_B_TABLE1_FINITE) == 24
    assert len(set(h for h, _ in RFC8785_APPENDIX_B_TABLE1_FINITE)) == 24
    assert {"7fffffffffffffff", "7ff0000000000000", "fff0000000000000"}.issubset(
        set(RFC8785_APPENDIX_B_TABLE1_NON_FINITE)
    )


def test_m1_r01_packaged_resources_load_without_cwd_dependency() -> None:
    sql_text = read_schema_sql_text()
    assert "CREATE TABLE IF NOT EXISTS conflicts" in sql_text
    reg = ThothSchemaRegistry()
    assert len(reg.loaded_files) == 5
    ring = OwnerPublicKeyring.from_packaged_default()
    with pytest.raises(ThothError) as exc:
        ring.get_active_key("nonexistent", NOW)
    assert exc.value.reason == "UNKNOWN_OWNER_KEY_ID"
    verified = verify_procedural_integrity_manifest()
    assert len(verified) == 4


def test_m1_r02_lockfiles_are_strict_utf8_without_bom() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    lock_candidates = [
        repo_root / "requirements.lock",
        repo_root / "requirements-windows-py315.lock",
        repo_root / "requirements-linux-py312.lock",
        repo_root / "requirements-colab-compat.txt",
    ]
    existing = [p for p in lock_candidates if p.is_file()]
    if not existing:
        pytest.skip("Lockfiles are repository-root artifacts outside installed wheel site-packages.")
    for lock_path in existing:
        raw = lock_path.read_bytes()
        assert not raw.startswith(b"\xff\xfe"), f"{lock_path.name} has UTF-16 LE BOM!"
        assert not raw.startswith(b"\xfe\xff"), f"{lock_path.name} has UTF-16 BE BOM!"
        assert not raw.startswith(b"\xef\xbb\xbf"), f"{lock_path.name} has UTF-8 BOM!"
        text = raw.decode("utf-8")
        assert len(text.strip()) > 0
        if lock_path.name == "requirements.lock" and "colorama" in text:
            assert "sys_platform" in text, "colorama must be platform-marker gated in cross-platform requirements.lock"


# ---------------------------------------------------------------------------
# M1-R03: Post-lock TOCTOU revalidation, procedural manifest tamper,
# zero _test_* hooks, and rollback-independent control tables
# ---------------------------------------------------------------------------


def test_m1_r03_post_lock_toctou_expiration_and_live_multithreaded_revocation(tmp_path: Path) -> None:
    # Part A: Clock-based post-lock TOCTOU expiration on BOTH semantic write & owner rollback
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "r03_toctou.db"

    ticks = iter([NOW, NOW + timedelta(seconds=65)])
    engine_exp = MemoryWritePolicyEngine(
        db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring, clock_fn=lambda: next(ticks)
    )
    with pytest.raises(ThothError) as e_att_exp:
        _signed_write(engine_exp, k1, op="REGISTER_SOURCE", payload=_source("src-exp"), tag="exp", now_utc=None, ttl_seconds=30)
    assert e_att_exp.value.code == ThothErrorCode.AUTH_401
    assert e_att_exp.value.reason == "ATTESTATION_EXPIRED"
    assert _db_counts(db_path) == (1, 0, 0)

    # Seed 1 valid event so rollback is eligible, then test owner rollback post-lock expiration!
    engine_normal = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    _signed_write(engine_normal, k1, op="REGISTER_SOURCE", payload=_source("src-seed"), tag="seed")
    head1 = engine_normal.get_head()

    rb_ticks = iter([NOW, NOW + timedelta(seconds=180)])
    engine_rb_exp = MemoryWritePolicyEngine(
        db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring, clock_fn=lambda: next(rb_ticks)
    )
    auth_rb = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=0,
        allow_cross_branch_restore=False, observed_head_event_seq=head1["head_event_seq"],
        observed_head_event_sha256=head1["head_event_sha256"], nonce="owner-toctou-exp01",
        reason="TOCTOU expiry test", issued_at_utc=NOW, ttl_seconds=60,
    )
    with pytest.raises(ThothError) as e_rb_exp:
        engine_rb_exp.execute_owner_rollback(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 0, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_rb},
            now_utc=None,
        )
    assert e_rb_exp.value.code == ThothErrorCode.AUTH_401
    assert e_rb_exp.value.reason == "OWNER_AUTH_EXPIRED"
    assert engine_normal.get_head()["head_event_seq"] == 1

    # Part B: Real multi-threaded SQLite lock-contention TOCTOU revocation!
    # Hold BEGIN IMMEDIATE externally while worker passes Phase A, revoke HMAC key, release lock -> worker MUST fail with REVOKED_ATTESTATION_KEY_ID!
    locker = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
    locker.execute("BEGIN IMMEDIATE;")
    err_holder: list[ThothError] = []

    def worker_write() -> None:
        try:
            _signed_write(engine_normal, k1, op="REGISTER_SOURCE", payload=_source("src-revoked-in-flight"), tag="inflight")
        except ThothError as exc:
            err_holder.append(exc)

    t = threading.Thread(target=worker_write)
    t.start()
    time.sleep(0.15)  # Worker has passed Phase A and is blocked waiting on SQLite BEGIN IMMEDIATE!
    hmac_ring.revoke_key("hmac-k01")
    locker.execute("ROLLBACK;")
    locker.close()
    t.join(timeout=5.0)
    assert len(err_holder) == 1
    assert err_holder[0].code == ThothErrorCode.AUTH_401
    assert err_holder[0].reason == "REVOKED_ATTESTATION_KEY_ID"
    assert engine_normal.get_head()["head_event_seq"] == 1

    # Same live multi-threaded TOCTOU revocation for Ed25519 owner rollback!
    locker2 = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
    locker2.execute("BEGIN IMMEDIATE;")
    rb_err_holder: list[ThothError] = []
    auth_live_rev = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=0,
        allow_cross_branch_restore=False, observed_head_event_seq=head1["head_event_seq"],
        observed_head_event_sha256=head1["head_event_sha256"], nonce="owner-toctou-rev01",
        reason="Live TOCTOU revoke test", issued_at_utc=NOW, ttl_seconds=120,
    )

    def worker_rb() -> None:
        try:
            engine_normal.execute_owner_rollback(
                rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 0, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_live_rev},
                now_utc=NOW,
            )
        except ThothError as exc:
            rb_err_holder.append(exc)

    t2 = threading.Thread(target=worker_rb)
    t2.start()
    time.sleep(0.15)
    owner_ring.revoke_key("owner-k01")
    locker2.execute("ROLLBACK;")
    locker2.close()
    t2.join(timeout=5.0)
    assert len(rb_err_holder) == 1
    assert rb_err_holder[0].code == ThothErrorCode.AUTH_401
    assert rb_err_holder[0].reason == "REVOKED_OWNER_KEY_ID"
    assert engine_normal.get_head()["head_event_seq"] == 1


def test_m1_r03_boot_procedural_manifest_tamper_and_zero_test_hooks(tmp_path: Path) -> None:
    # 1. Zero _test_* hooks on production engine methods
    for meth in (MemoryWritePolicyEngine.execute_semantic_write, MemoryWritePolicyEngine.execute_owner_rollback):
        params = list(inspect.signature(meth).parameters.keys())
        assert not any(p.startswith("_test") for p in params), f"Forbidden _test_* hook found on {meth.__name__}: {params}"

    # 2. Tampering ANY of the 4 procedural files fails closed at boot with PROCEDURAL_INTEGRITY_HASH_MISMATCH
    _, hmac_ring, _, owner_ring = _make_keyrings()
    for target_file in ("write_policy_v0.1.yaml", "episodic_privacy_policy.yaml", "positive_rules_v0.1.yaml", "owner_public_keys.json"):
        proc_copy = tmp_path / f"proc_{target_file.replace('.', '_')}"
        shutil.copytree(PROCEDURAL_DIR, proc_copy)
        (proc_copy / target_file).write_bytes((proc_copy / target_file).read_bytes() + b"\n ")
        with pytest.raises(ThothError) as exc:
            MemoryWritePolicyEngine(
                tmp_path / f"db_{target_file}.db",
                hmac_keyring=hmac_ring,
                owner_keyring=owner_ring,
                procedural_dir=proc_copy,
            )
        assert exc.value.code == ThothErrorCode.INTEGRITY_500
        assert exc.value.reason == "PROCEDURAL_INTEGRITY_HASH_MISMATCH"


def test_m1_r03_rollback_preserves_control_tables_independently_of_active_path(tmp_path: Path) -> None:
    k1, hmac_ring, owner_priv, owner_ring = _make_keyrings()
    db_path = tmp_path / "r03_ctrl.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)

    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-1"), tag="c1", idem_key="idem-c1", nonce="nonce-c1-0001")
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-2"), tag="c2", idem_key="idem-c2", nonce="nonce-c2-0001")

    head2 = engine.get_head()
    auth = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=1,
        allow_cross_branch_restore=False, observed_head_event_seq=head2["head_event_seq"],
        observed_head_event_sha256=head2["head_event_sha256"], nonce="owner-ctrl-0001",
        reason="Rollback to seq 1", issued_at_utc=NOW,
    )
    engine.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth},
        now_utc=NOW,
    )

    # Materialized state reverted to only src-1, while ALL control tables keep EVERY prior row!
    conn = sqlite3.connect(str(db_path))
    assert conn.execute("SELECT COUNT(*) FROM sources;").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM idempotency_ledger;").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM used_attestation_nonces;").fetchone()[0] == 2
    assert conn.execute("SELECT COUNT(*) FROM used_owner_nonces;").fetchone()[0] == 1
    conn.close()

    # Reusing rolled-back seq=2 idempotency_key with a DIFFERENT payload -> STILL 409 IDEMPOTENCY_PAYLOAD_DIVERGENCE!
    with pytest.raises(ThothError) as e_div:
        _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-different"), tag="c2-div", idem_key="idem-c2", nonce="nonce-c2-new01")
    assert e_div.value.code == ThothErrorCode.IDEMPOTENCY_409
    assert e_div.value.reason == "IDEMPOTENCY_PAYLOAD_DIVERGENCE"

    # Reusing rolled-back seq=2 nonce with a DIFFERENT payload -> STILL 401 ATTESTATION_REPLAY_DETECTED!
    with pytest.raises(ThothError) as e_rep:
        _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source("src-different2"), tag="c2-rep", idem_key="idem-c2-other", nonce="nonce-c2-0001")
    assert e_rep.value.code == ThothErrorCode.AUTH_401
    assert e_rep.value.reason == "ATTESTATION_REPLAY_DETECTED"
