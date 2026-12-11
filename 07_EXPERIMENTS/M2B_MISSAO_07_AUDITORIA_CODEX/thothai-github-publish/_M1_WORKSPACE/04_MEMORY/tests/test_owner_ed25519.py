"""M1-D Security Tests: Ed25519 Offline `human.owner` Rollback Authorization (ephemeral keys only)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest

from thoth_memory.owner_auth_ed25519 import (
    OwnerPublicKeyRecord,
    OwnerPublicKeyring,
    generate_ephemeral_ed25519_keypair,
    sign_owner_rollback_authorization,
    verify_owner_rollback_request,
)
from thoth_runtime.errors import ThothError, ThothErrorCode

pytestmark = pytest.mark.m1_security

NOW = datetime(2026, 12, 7, 20, 0, 0, tzinfo=timezone.utc)
HEAD_SHA = "2" * 64
PROCEDURAL_KEYS_PATH = Path(__file__).resolve().parents[1] / "procedural" / "owner_public_keys.json"


def test_shipped_owner_public_keys_json_has_zero_real_keys_and_fails_closed() -> None:
    ring = OwnerPublicKeyring.from_json_file(PROCEDURAL_KEYS_PATH)
    priv, _ = generate_ephemeral_ed25519_keypair()
    auth = sign_owner_rollback_authorization(
        private_key=priv,
        owner_key_id="any-key",
        target_event_seq=0,
        allow_cross_branch_restore=False,
        observed_head_event_seq=1,
        observed_head_event_sha256=HEAD_SHA,
        nonce="owner-nonce-failclosed",
        reason="Test fail closed",
        issued_at_utc=NOW,
    )
    req = {
        "operation": "ROLLBACK_CHECKPOINT_SWITCH",
        "target_event_seq": 0,
        "allow_cross_branch_restore": False,
        "owner_rollback_authorization": auth,
    }
    with pytest.raises(ThothError) as exc:
        verify_owner_rollback_request(rollback_request=req, keyring=ring, now_utc=NOW)
    assert exc.value.code == ThothErrorCode.AUTH_401
    assert exc.value.reason == "UNKNOWN_OWNER_KEY_ID"


def test_ed25519_sign_verify_mirrored_tampering_and_revocation() -> None:
    priv_ok, _ = generate_ephemeral_ed25519_keypair()
    priv_rev, _ = generate_ephemeral_ed25519_keypair()
    ring = OwnerPublicKeyring(
        [
            OwnerPublicKeyRecord("owner-k01", priv_ok.public_key(), NOW - timedelta(hours=1), NOW + timedelta(hours=1), revoked=False),
            OwnerPublicKeyRecord("owner-k00-rev", priv_rev.public_key(), NOW - timedelta(hours=1), NOW + timedelta(hours=1), revoked=True),
        ]
    )

    auth = sign_owner_rollback_authorization(
        private_key=priv_ok,
        owner_key_id="owner-k01",
        target_event_seq=2,
        allow_cross_branch_restore=True,
        observed_head_event_seq=5,
        observed_head_event_sha256=HEAD_SHA,
        nonce="owner-nonce-0001",
        reason="Restore validated branch",
        issued_at_utc=NOW,
        ttl_seconds=300,
    )
    req = {
        "operation": "ROLLBACK_CHECKPOINT_SWITCH",
        "target_event_seq": 2,
        "allow_cross_branch_restore": True,
        "owner_rollback_authorization": auth,
    }
    verified = verify_owner_rollback_request(rollback_request=req, keyring=ring, now_utc=NOW)
    assert verified.target_event_seq == 2
    assert verified.allow_cross_branch_restore is True

    # EXP-I1 (17) & (20): Tamper EVERY mirrored outer field -> 401 UNSIGNED_FIELD_MISMATCH
    for field, tampered_val in (
        ("allow_cross_branch_restore", False),
        ("target_event_seq", 1),
        ("operation", "OTHER_OP"),
    ):
        bad = {**req, field: tampered_val}
        with pytest.raises(ThothError) as exc:
            verify_owner_rollback_request(rollback_request=bad, keyring=ring, now_utc=NOW)
        assert exc.value.code == ThothErrorCode.AUTH_401
        assert exc.value.reason == "UNSIGNED_FIELD_MISMATCH"

    # Tampered signature -> 401 INVALID_OWNER_SIGNATURE
    bad_sig_auth = {**auth, "signature_hex": ("0" if auth["signature_hex"][0] != "0" else "f") + auth["signature_hex"][1:]}
    with pytest.raises(ThothError) as exc_sig:
        verify_owner_rollback_request(rollback_request={**req, "owner_rollback_authorization": bad_sig_auth}, keyring=ring, now_utc=NOW)
    assert exc_sig.value.reason == "INVALID_OWNER_SIGNATURE"

    # Revoked key -> 401 REVOKED_OWNER_KEY_ID
    auth_rev = sign_owner_rollback_authorization(
        private_key=priv_rev,
        owner_key_id="owner-k00-rev",
        target_event_seq=2,
        allow_cross_branch_restore=False,
        observed_head_event_seq=5,
        observed_head_event_sha256=HEAD_SHA,
        nonce="owner-nonce-rev01",
        reason="Revoked test",
        issued_at_utc=NOW,
    )
    with pytest.raises(ThothError) as exc_rev:
        verify_owner_rollback_request(
            rollback_request={
                "operation": "ROLLBACK_CHECKPOINT_SWITCH",
                "target_event_seq": 2,
                "allow_cross_branch_restore": False,
                "owner_rollback_authorization": auth_rev,
            },
            keyring=ring,
            now_utc=NOW,
        )
    assert exc_rev.value.reason == "REVOKED_OWNER_KEY_ID"


def test_ed25519_ttl_skew_naive_utc_empty_reason_and_noop_boundaries() -> None:
    priv, _ = generate_ephemeral_ed25519_keypair()
    ring = OwnerPublicKeyring(
        [OwnerPublicKeyRecord("owner-k01", priv.public_key(), NOW - timedelta(hours=1), NOW + timedelta(hours=1), revoked=False)]
    )

    # EXP-I1 (16): TTL <= 0 and TTL > 300s rejected
    for bad_ttl in (-1, 0, 301):
        auth = sign_owner_rollback_authorization(
            private_key=priv, owner_key_id="owner-k01", target_event_seq=1,
            allow_cross_branch_restore=False, observed_head_event_seq=3,
            observed_head_event_sha256=HEAD_SHA, nonce=f"owner-ttl-{bad_ttl}-01",
            reason="TTL boundary test", issued_at_utc=NOW, ttl_seconds=bad_ttl,
        )
        with pytest.raises(ThothError) as exc:
            verify_owner_rollback_request(
                rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth},
                keyring=ring, now_utc=NOW,
            )
        assert exc.value.code == ThothErrorCode.AUTH_401
        assert exc.value.reason == "INVALID_OWNER_AUTH_TTL"

    # Future issued_at_utc > +5s rejected
    auth_fut = sign_owner_rollback_authorization(
        private_key=priv, owner_key_id="owner-k01", target_event_seq=1,
        allow_cross_branch_restore=False, observed_head_event_seq=3,
        observed_head_event_sha256=HEAD_SHA, nonce="owner-future-01",
        reason="Skew test", issued_at_utc=NOW + timedelta(seconds=6), ttl_seconds=60,
    )
    with pytest.raises(ThothError) as e_fut:
        verify_owner_rollback_request(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_fut},
            keyring=ring, now_utc=NOW,
        )
    assert e_fut.value.reason == "OWNER_AUTH_ISSUED_IN_FUTURE"

    # Naive timestamp rejected with 400 INVALID_UTC_TIMESTAMP
    bad_naive = {**auth_fut, "issued_at_utc": "2026-12-07T20:00:00"}
    with pytest.raises(ThothError) as e_naive:
        verify_owner_rollback_request(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": bad_naive},
            keyring=ring, now_utc=NOW,
        )
    assert e_naive.value.code == ThothErrorCode.SCHEMA_400
    assert e_naive.value.reason == "INVALID_UTC_TIMESTAMP"

    # Empty reason rejected (401)
    auth_empty_reason = sign_owner_rollback_authorization(
        private_key=priv, owner_key_id="owner-k01", target_event_seq=1,
        allow_cross_branch_restore=False, observed_head_event_seq=3,
        observed_head_event_sha256=HEAD_SHA, nonce="owner-reason-01",
        reason="   ", issued_at_utc=NOW, ttl_seconds=60,
    )
    with pytest.raises(ThothError) as e_reason:
        verify_owner_rollback_request(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 1, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_empty_reason},
            keyring=ring, now_utc=NOW,
        )
    assert e_reason.value.reason == "EMPTY_ROLLBACK_REASON"

    # EXP-I1 (21): No-op target == observed_head rejected (400 INVALID_ROLLBACK_TARGET)
    auth_noop = sign_owner_rollback_authorization(
        private_key=priv, owner_key_id="owner-k01", target_event_seq=3,
        allow_cross_branch_restore=False, observed_head_event_seq=3,
        observed_head_event_sha256=HEAD_SHA, nonce="owner-noop-0001",
        reason="No-op rollback attempt", issued_at_utc=NOW, ttl_seconds=60,
    )
    with pytest.raises(ThothError) as e_noop:
        verify_owner_rollback_request(
            rollback_request={"operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 3, "allow_cross_branch_restore": False, "owner_rollback_authorization": auth_noop},
            keyring=ring, now_utc=NOW,
        )
    assert e_noop.value.code == ThothErrorCode.SCHEMA_400
    assert e_noop.value.reason == "INVALID_ROLLBACK_TARGET"
