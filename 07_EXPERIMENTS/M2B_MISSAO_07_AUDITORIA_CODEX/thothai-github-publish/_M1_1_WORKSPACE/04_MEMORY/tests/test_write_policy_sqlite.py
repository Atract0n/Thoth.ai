"""M1-E Transactional SQLite & P-MEM-01 §3.1 Tests (including EXP-I1 M1 scenarios & Concurrency)."""

from __future__ import annotations

import hashlib
import secrets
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
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_memory.thoth_norm_v1 import compute_propkey_v1
from thoth_memory.write_policy import PROCEDURAL_DIR, MemoryWritePolicyEngine, load_procedural_policy
from thoth_runtime.errors import ThothError, ThothErrorCode

pytestmark = pytest.mark.m1_sqlite

NOW = datetime(2026, 12, 7, 20, 0, 0, tzinfo=timezone.utc)
HEX64 = "a" * 64


@pytest.fixture
def engine_bundle(tmp_path: Path):
    k1 = HmacKeyRecord("hmac-k01", secrets.token_bytes(32), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)
    k2 = HmacKeyRecord("hmac-k02", secrets.token_bytes(32), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)
    k_rev = HmacKeyRecord("hmac-rev", secrets.token_bytes(32), NOW - timedelta(hours=1), NOW + timedelta(hours=2), True)
    hmac_ring = HmacKeyring([k1, k2, k_rev])

    owner_priv, _ = generate_ephemeral_ed25519_keypair()
    owner_ring = OwnerPublicKeyring(
        [OwnerPublicKeyRecord("owner-k01", owner_priv.public_key(), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)]
    )
    db_path = tmp_path / "thoth_m1_test.db"
    engine = MemoryWritePolicyEngine(db_path, hmac_keyring=hmac_ring, owner_keyring=owner_ring)
    return engine, k1, k2, k_rev, owner_priv, db_path


def _signed_write(
    engine: MemoryWritePolicyEngine,
    key: HmacKeyRecord,
    *,
    op: str,
    payload: dict,
    req_id: str,
    idem_key: str,
    nonce: str,
    head_override: tuple[int, str] | None = None,
    semantic_write_permitted: bool = True,
    target_layer_att: str = "SEMANTIC",
    now_utc: datetime = NOW,
) -> dict:
    head = engine.get_head()
    obs_seq, obs_sha = head_override if head_override is not None else (head["head_event_seq"], head["head_event_sha256"])
    att = sign_decision_attestation(
        key=key,
        validation_decision_id=f"val-{req_id}",
        request_id=req_id,
        idempotency_key=idem_key,
        nonce=nonce,
        target_layer=target_layer_att,
        semantic_write_permitted=semantic_write_permitted,
        observed_head_event_seq=obs_seq,
        observed_head_event_sha256=obs_sha,
        canonical_payload_sha256=compute_canonical_write_digest(
            contract_version="0.7.0-draft",
            target_layer="SEMANTIC",
            operation=op,
            payload=payload,
        ),
        issued_at_utc=now_utc,
        ttl_seconds=30,
    )
    return engine.execute_semantic_write(
        request_id=req_id,
        idempotency_key=idem_key,
        target_layer="SEMANTIC",
        operation=op,
        payload=payload,
        decision_attestation=att,
        now_utc=now_utc,
    )


def _source_payload(source_id: str, tier: str = "TIER_1_VERIFIED_PRIMARY", status: str = "ACTIVE") -> dict:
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


def _db_counts(db_path: Path) -> tuple[int, int, int]:
    conn = sqlite3.connect(str(db_path))
    try:
        ev = conn.execute("SELECT COUNT(*) FROM event_log;").fetchone()[0]
        led = conn.execute("SELECT COUNT(*) FROM idempotency_ledger;").fetchone()[0]
        nonces = conn.execute("SELECT COUNT(*) FROM used_attestation_nonces;").fetchone()[0]
        return ev, led, nonces
    finally:
        conn.close()


def test_genesis_zero_procedural_policy_hash_and_layer_guards(engine_bundle) -> None:
    engine, _, _, _, _, db_path = engine_bundle
    head = engine.get_head()
    assert head["head_event_seq"] == 0
    assert head["epoch_id"] == 0

    # Procedural policy boot hash check
    p_path = PROCEDURAL_DIR / "write_policy_v0.1.yaml"
    real_sha = hashlib.sha256(p_path.read_bytes()).hexdigest().upper()
    assert load_procedural_policy(p_path, expected_sha256=real_sha)["policy_id"] == "P-MEM-01"
    with pytest.raises(ThothError) as exc_tamper:
        load_procedural_policy(p_path, expected_sha256="0" * 64)
    assert exc_tamper.value.code == ThothErrorCode.INTEGRITY_500

    # EXP-I1 (11): Write to PROCEDURAL blocked (403)
    with pytest.raises(ThothError) as e_proc:
        engine.write_layer_guard("PROCEDURAL")
    assert e_proc.value.code == ThothErrorCode.POLICY_403
    assert e_proc.value.reason == "PROCEDURAL_LAYER_READ_ONLY"

    # EXP-I1 (12): User conversation to EPISODIC blocked until P-EPI-01 (403)
    with pytest.raises(ThothError) as e_epi:
        engine.write_layer_guard("EPISODIC", is_user_conversation=True)
    assert e_epi.value.code == ThothErrorCode.POLICY_403
    assert e_epi.value.reason == "EPISODIC_USER_CONTENT_FORBIDDEN_UNTIL_PEPI01"

    # SQLite CHECK constraint prevents invalid parent_event_seq >= event_seq at DB level
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            """
            INSERT INTO event_log VALUES (1, 1, 0, 'BAD', '{}', 'a', 'b', 'c', '2026-12-07T20:00:00.000Z');
            """
        )
    conn.close()


def test_exp_i1_security_idempotency_replay_before_head_and_nonce_cleanup(engine_bundle) -> None:
    engine, k1, k2, _, _, db_path = engine_bundle

    # EXP-I1 (1): Bypass without attestation -> 401, zero mutation
    with pytest.raises(ThothError) as e_noatt:
        engine.execute_semantic_write(
            request_id="r-bypass", idempotency_key="idem-bypass", target_layer="SEMANTIC",
            operation="REGISTER_SOURCE", payload=_source_payload("src-1"), decision_attestation=None, now_utc=NOW,
        )
    assert e_noatt.value.code == ThothErrorCode.AUTH_401
    assert _db_counts(db_path) == (1, 0, 0)

    # Normal write #1 (event_seq = 1)
    src1 = _source_payload("src-1")
    r1 = _signed_write(engine, k1, op="REGISTER_SOURCE", payload=src1, req_id="r1", idem_key="idem-1", nonce="nonce-0001")
    assert r1["event_seq"] == 1 and r1["idempotent_replay"] is False

    # Advance head with write #2 using rotated key k2 (EXP-I1 (2))
    src2 = _source_payload("src-2")
    r2 = _signed_write(engine, k2, op="REGISTER_SOURCE", payload=src2, req_id="r2", idem_key="idem-2", nonce="nonce-0002")
    assert r2["event_seq"] == 2

    # EXP-I1 (13): Exact retry of write #1 (same nonce, OLD observed_head=0!) AFTER head advanced to 2 -> idempotent_replay=True, ZERO new event!
    r1_retry = _signed_write(
        engine, k1, op="REGISTER_SOURCE", payload=src1, req_id="r1", idem_key="idem-1",
        nonce="nonce-0001", head_override=(0, "0" * 64),
    )
    assert r1_retry["event_seq"] == 1 and r1_retry["idempotent_replay"] is True
    assert _db_counts(db_path) == (3, 2, 2)  # genesis + 2 events, 2 ledger, 2 nonces

    # EXP-I1 (14): Same idempotency_key/payload with FRESH valid attestation & FRESH nonce AFTER head advanced -> idempotent_replay=True, ZERO new event!
    r1_fresh_nonce = _signed_write(
        engine, k2, op="REGISTER_SOURCE", payload=src1, req_id="r1-b", idem_key="idem-1",
        nonce="nonce-0001-fresh", head_override=(0, "0" * 64),
    )
    assert r1_fresh_nonce["event_seq"] == 1 and r1_fresh_nonce["idempotent_replay"] is True
    assert _db_counts(db_path) == (3, 2, 3)  # nonce recorded, event_log unchanged!

    # EXP-I1 (18): semantic_write_permitted=False OR wrong target_layer over completed idempotency_key -> 403/401 BEFORE ledger (does NOT leak receipt!)
    with pytest.raises(ThothError) as e_18a:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", payload=src1, req_id="r1-denied", idem_key="idem-1",
            nonce="nonce-denied-18", semantic_write_permitted=False,
        )
    assert e_18a.value.code == ThothErrorCode.POLICY_403
    assert _db_counts(db_path) == (3, 2, 3)  # nonce NOT recorded!

    with pytest.raises(ThothError) as e_18b:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", payload=src1, req_id="r1-layer", idem_key="idem-1",
            nonce="nonce-layer-18", target_layer_att="EPISODIC",
        )
    assert e_18b.value.code == ThothErrorCode.AUTH_401

    # EXP-I1 (8): Reused nonce with divergent payload -> 401 ATTESTATION_REPLAY_DETECTED
    with pytest.raises(ThothError) as e_replay:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", payload=_source_payload("src-diff"),
            req_id="r-rep", idem_key="idem-diff", nonce="nonce-0001",
        )
    assert e_replay.value.code == ThothErrorCode.AUTH_401
    assert e_replay.value.reason == "ATTESTATION_REPLAY_DETECTED"

    # EXP-I1 (15): Same idempotency_key with divergent payload -> 409 IDEMPOTENCY_PAYLOAD_DIVERGENCE
    with pytest.raises(ThothError) as e_div:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", payload=_source_payload("src-div"),
            req_id="r-div", idem_key="idem-1", nonce="nonce-div-0001",
        )
    assert e_div.value.code == ThothErrorCode.IDEMPOTENCY_409
    assert e_div.value.reason == "IDEMPOTENCY_PAYLOAD_DIVERGENCE"

    # EXP-I1 (9): New operation with stale observed_head -> 409 STALE_OBSERVED_HEAD
    with pytest.raises(ThothError) as e_stale:
        _signed_write(
            engine, k1, op="REGISTER_SOURCE", payload=_source_payload("src-3"),
            req_id="r-stale", idem_key="idem-stale", nonce="nonce-stale-001",
            head_override=(0, "0" * 64),
        )
    assert e_stale.value.code == ThothErrorCode.CONFLICT_409
    assert e_stale.value.reason == "STALE_OBSERVED_HEAD"
    assert _db_counts(db_path) == (3, 2, 3)

    # REC-03: Cleanup expired attestation nonces strictly past exp + 5s preserves idempotency_ledger
    assert engine.cleanup_expired_attestation_nonces(NOW + timedelta(seconds=34)) == 0
    assert engine.cleanup_expired_attestation_nonces(NOW + timedelta(seconds=36)) == 3
    assert _db_counts(db_path) == (3, 2, 0)  # idempotency_ledger untouched!


def test_p_mem_01_per_operation_append_claim_evidence_undercut_and_zero_partial_effects(engine_bundle) -> None:
    engine, k1, _, _, _, db_path = engine_bundle
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source_payload("src-ok"), req_id="r-s1", idem_key="i-s1", nonce="n-s1-0001")
    _signed_write(
        engine, k1, op="REGISTER_SOURCE",
        payload=_source_payload("src-t0", tier="TIER_0_PROPOSAL_QUARANTINE"),
        req_id="r-s2", idem_key="i-s2", nonce="n-s2-0001",
    )

    pk = compute_propkey_v1("EXCLUSIVE_ENUM", "Reator-01", "cor", "planta", {})
    claim_ok = {
        "claim_id": "c-red",
        "proposition_key": pk,
        "subject_id": "Reator-01",
        "predicate_id": "cor",
        "value_domain_type": "EXCLUSIVE_ENUM",
        "domain_config": {"allowed_values": ["vermelho", "azul"]},
        "polarity": "AFFIRM",
        "object_value": "vermelho",
        "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
        "origin_source_id": "src-ok",
        "origin_type": "DIRECT_ASSERTION",
        "quarantine_state": "NONE",
        "lifecycle_status": "ACTIVE",
    }
    _signed_write(engine, k1, op="APPEND_CLAIM", payload=claim_ok, req_id="r-c1", idem_key="i-c1", nonce="n-c1-0001")

    # Quarantine & TIER_0 blocked on APPEND_CLAIM (403) with ZERO ledger/nonce mutation
    before = _db_counts(db_path)
    with pytest.raises(ThothError) as e_q:
        _signed_write(
            engine, k1, op="APPEND_CLAIM", payload={**claim_ok, "claim_id": "c-q", "quarantine_state": "UNVERIFIED_PROPOSAL"},
            req_id="r-cq", idem_key="i-cq", nonce="n-cq-0001",
        )
    assert e_q.value.code == ThothErrorCode.POLICY_403
    assert _db_counts(db_path) == before

    with pytest.raises(ThothError) as e_t0:
        _signed_write(
            engine, k1, op="APPEND_CLAIM", payload={**claim_ok, "claim_id": "c-t0", "origin_source_id": "src-t0"},
            req_id="r-ct0", idem_key="i-ct0", nonce="n-ct0-0001",
        )
    assert e_t0.value.code == ThothErrorCode.POLICY_403
    assert _db_counts(db_path) == before

    # Valid APPEND_EVIDENCE
    ev_ok = {
        "evidence_id": "ev-1",
        "source_id": "src-ok",
        "stance": "SUPPORTS",
        "claim_id": "c-red",
        "target_evidence_id": None,
        "target_justification_id": None,
        "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T19:30:00.000Z"},
        "excerpt_or_payload_hash": HEX64,
        "rationale": "Direct optical sensor reading",
        "quarantine_state": "NONE",
        "intrinsic_status": "ASSERTED_ACTIVE",
        "created_at_utc": "2026-12-07T18:01:00.000Z",
    }
    _signed_write(engine, k1, op="APPEND_EVIDENCE", payload=ev_ok, req_id="r-e1", idem_key="i-e1", nonce="n-e1-0001")

    # EXP-I1 (22): APPEND_EVIDENCE with RETRACTED_BY_SOURCE -> 400 INVALID_INITIAL_INTRINSIC_STATUS, ZERO mutation!
    before_ev = _db_counts(db_path)
    with pytest.raises(ThothError) as e_22a:
        _signed_write(
            engine, k1, op="APPEND_EVIDENCE",
            payload={**ev_ok, "evidence_id": "ev-bad-init", "intrinsic_status": "RETRACTED_BY_SOURCE"},
            req_id="r-e22", idem_key="i-e22", nonce="n-e22-0001",
        )
    assert e_22a.value.code == ThothErrorCode.SCHEMA_400
    assert e_22a.value.reason == "INVALID_INITIAL_INTRINSIC_STATUS"
    assert _db_counts(db_path) == before_ev

    # EXP-I1 (23): Referential integrity failure on APPEND_EVIDENCE (unknown claim) -> 400, ZERO mutation!
    with pytest.raises(ThothError) as e_23:
        _signed_write(
            engine, k1, op="APPEND_EVIDENCE",
            payload={**ev_ok, "evidence_id": "ev-missing-claim", "claim_id": "c-does-not-exist"},
            req_id="r-e23", idem_key="i-e23", nonce="n-e23-0001",
        )
    assert e_23.value.code == ThothErrorCode.SCHEMA_400
    assert _db_counts(db_path) == before_ev

    # Valid APPEND_UNDERCUT (claim_id=None, overlapping ev-1)
    uc_ok = {
        "evidence_id": "u-1",
        "source_id": "src-ok",
        "stance": "UNDERCUTS",
        "claim_id": None,
        "target_evidence_id": "ev-1",
        "target_justification_id": None,
        "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T18:30:00.000Z", "valid_to": "2026-12-07T19:00:00.000Z"},
        "excerpt_or_payload_hash": HEX64,
        "rationale": "Calibration drift detected",
        "quarantine_state": "NONE",
        "intrinsic_status": "ASSERTED_ACTIVE",
        "created_at_utc": "2026-12-07T18:31:00.000Z",
    }
    _signed_write(engine, k1, op="APPEND_UNDERCUT", payload=uc_ok, req_id="r-u1", idem_key="i-u1", nonce="n-u1-0001")

    # EXP-I1 (22) on APPEND_UNDERCUT + nested undercut + disjoint temporal scope -> ALL rejected with ZERO mutation!
    before_uc = _db_counts(db_path)
    for bad_uc, exp_reason in (
        ({**uc_ok, "evidence_id": "u-ret", "intrinsic_status": "RETRACTED_BY_SOURCE"}, "INVALID_INITIAL_INTRINSIC_STATUS"),
        ({**uc_ok, "evidence_id": "u-nest", "target_evidence_id": "u-1"}, "NESTED_UNDERCUT_UNSUPPORTED_IN_V01"),
        (
            {**uc_ok, "evidence_id": "u-disj", "scope": {"domain": "planta", "qualifiers": {}, "valid_from": "2026-12-07T19:30:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"}},
            "UNDERCUT_OUT_OF_TARGET_SCOPE",
        ),
        ({**uc_ok, "evidence_id": "u-claim", "claim_id": "c-red"}, "UNDERCUT_MUST_HAVE_NULL_CLAIM_ID"),
    ):
        with pytest.raises(ThothError) as exc:
            _signed_write(engine, k1, op="APPEND_UNDERCUT", payload=bad_uc, req_id=f"r-{bad_uc['evidence_id']}", idem_key=f"i-{bad_uc['evidence_id']}", nonce=f"n-{bad_uc['evidence_id']}-01")
        assert exc.value.code == ThothErrorCode.SCHEMA_400
        assert exc.value.reason == exp_reason
        assert _db_counts(db_path) == before_uc


def test_owner_rollback_cross_branch_policy_append_only_chain_and_owner_nonce_replay(engine_bundle) -> None:
    engine, k1, _, _, owner_priv, db_path = engine_bundle
    # Build linear history: seq 1 (src-1), seq 2 (src-2), seq 3 (src-3)
    for idx in (1, 2, 3):
        _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source_payload(f"src-{idx}"), req_id=f"rs-{idx}", idem_key=f"is-{idx}", nonce=f"ns-{idx}-0001")

    # Rollback from head=3 to target=1 (within ActivePath, allow_cross_branch_restore=False) -> event_seq=4
    head = engine.get_head()
    auth1 = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=1,
        allow_cross_branch_restore=False, observed_head_event_seq=head["head_event_seq"],
        observed_head_event_sha256=head["head_event_sha256"], nonce="owner-rb-0001",
        reason="Rollback to seq 1", issued_at_utc=NOW,
    )
    rec1 = engine.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth1},
        now_utc=NOW,
    )
    assert rec1["event_seq"] == 4 and rec1["parent_event_seq"] == 1 and rec1["active_domain_event_seqs"] == [1]
    assert rec1["history_deleted"] is False

    # Owner nonce replay rejected (401 OWNER_NONCE_REPLAY_DETECTED)
    with pytest.raises(ThothError) as e_rep:
        engine.execute_owner_rollback(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth1},
            now_utc=NOW,
        )
    assert e_rep.value.reason == "OWNER_NONCE_REPLAY_DETECTED"

    # EXP-I1 (19): Restoring seq=3 (now off ActivePath!) with allow_cross_branch_restore=False -> 403 CROSS_BRANCH_RESTORE_FORBIDDEN
    head4 = engine.get_head()
    auth_forbid = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=3,
        allow_cross_branch_restore=False, observed_head_event_seq=head4["head_event_seq"],
        observed_head_event_sha256=head4["head_event_sha256"], nonce="owner-rb-0002",
        reason="Cross-branch disallowed", issued_at_utc=NOW,
    )
    with pytest.raises(ThothError) as e_cb:
        engine.execute_owner_rollback(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 3, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_forbid},
            now_utc=NOW,
        )
    assert e_cb.value.code == ThothErrorCode.POLICY_403
    assert e_cb.value.reason == "CROSS_BRANCH_RESTORE_FORBIDDEN"

    # Rollback-of-rollback (target=3 with allow_cross_branch_restore=True) -> event_seq=5, global chain intact!
    auth_allow = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=3,
        allow_cross_branch_restore=True, observed_head_event_seq=head4["head_event_seq"],
        observed_head_event_sha256=head4["head_event_sha256"], nonce="owner-rb-0003",
        reason="Cross-branch authorized restore", issued_at_utc=NOW,
    )
    rec2 = engine.execute_owner_rollback(
        rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 3, "allow_cross_branch_restore": True, "owner_rollback_authorization": auth_allow},
        now_utc=NOW,
    )
    assert rec2["event_seq"] == 5 and rec2["parent_event_seq"] == 3 and rec2["active_domain_event_seqs"] == [1, 2, 3]
    assert rec2["prev_global_event_sha256"] == rec1["event_sha256"]  # chained to global seq=4, NOT seq=3!
    assert rec2["parent_state_event_sha256"] != rec2["prev_global_event_sha256"]


def test_sqlite_begin_immediate_multithreaded_concurrency_and_toctou_protection(engine_bundle) -> None:
    """Real multi-threaded SQLite contention test: 8 concurrent writers target the SAME observed_head.
    Exactly 1 must succeed and 7 must fail atomically with THOTH-ERR-CONFLICT-409:STALE_OBSERVED_HEAD.
    """
    engine, k1, _, _, _, db_path = engine_bundle
    head0 = engine.get_head()
    barrier = threading.Barrier(8)
    results: list[tuple[int, str, str]] = []
    lock = threading.Lock()

    def worker(idx: int) -> None:
        barrier.wait()
        try:
            rec = _signed_write(
                engine, k1, op="REGISTER_SOURCE", payload=_source_payload(f"src-conc-{idx}"),
                req_id=f"r-conc-{idx}", idem_key=f"i-conc-{idx}", nonce=f"n-conc-{idx:02d}-0001",
                head_override=(head0["head_event_seq"], head0["head_event_sha256"]),
            )
            with lock:
                results.append((idx, "OK", str(rec["event_seq"])))
        except ThothError as exc:
            with lock:
                results.append((idx, exc.code.value, exc.reason))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    ok = [r for r in results if r[1] == "OK"]
    stale = [r for r in results if r[1] == "THOTH-ERR-CONFLICT-409" and r[2] == "STALE_OBSERVED_HEAD"]
    assert len(ok) == 1, f"Expected exactly 1 winner, got {results}"
    assert len(stale) == 7, f"Expected 7 STALE_OBSERVED_HEAD, got {results}"
    assert _db_counts(db_path) == (2, 1, 1)  # genesis + 1 winner, zero partial writes!

    # Verify SQLite PRAGMA integrity_check == ok
    conn = sqlite3.connect(str(db_path))
    try:
        assert conn.execute("PRAGMA integrity_check;").fetchone()[0] == "ok"
    finally:
        conn.close()


def test_sqlite_wal_online_backup_and_clean_session_restore(engine_bundle, tmp_path: Path) -> None:
    """Baseline M1-E SQLite WAL backup via Connection.backup() + integrity_check on restored copy."""
    engine, k1, _, _, _, db_path = engine_bundle
    _signed_write(engine, k1, op="REGISTER_SOURCE", payload=_source_payload("src-bak"), req_id="r-bak", idem_key="i-bak", nonce="n-bak-0001")
    backup_path = tmp_path / "thoth_m1_backup.db"
    src_conn = sqlite3.connect(str(db_path))
    dst_conn = sqlite3.connect(str(backup_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    verify_conn = sqlite3.connect(str(backup_path))
    try:
        assert verify_conn.execute("PRAGMA integrity_check;").fetchone()[0] == "ok"
        assert verify_conn.execute("SELECT COUNT(*) FROM event_log;").fetchone()[0] == 2
        assert verify_conn.execute("SELECT source_id FROM sources WHERE source_id = 'src-bak';").fetchone()[0] == "src-bak"
    finally:
        verify_conn.close()
