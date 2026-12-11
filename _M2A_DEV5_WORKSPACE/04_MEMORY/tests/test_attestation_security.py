"""M1-D Security Tests: HMAC-SHA256 `decision_attestation` (ephemeral keys only)."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
import pytest

from thoth_memory.attestation import (
    HmacKeyRecord,
    HmacKeyring,
    sign_decision_attestation,
    verify_decision_attestation,
)
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_runtime.errors import ThothError, ThothErrorCode

pytestmark = pytest.mark.m1_security

NOW = datetime(2026, 12, 7, 20, 0, 0, tzinfo=timezone.utc)
HEAD_SHA = "1" * 64


@pytest.fixture
def keyring_and_keys() -> tuple[HmacKeyring, HmacKeyRecord, HmacKeyRecord, HmacKeyRecord]:
    k_active = HmacKeyRecord(
        key_id="hmac-k01",
        secret=secrets.token_bytes(32),
        not_before_utc=NOW - timedelta(hours=1),
        not_after_utc=NOW + timedelta(hours=1),
        revoked=False,
    )
    k_rotated = HmacKeyRecord(
        key_id="hmac-k02",
        secret=secrets.token_bytes(32),
        not_before_utc=NOW - timedelta(minutes=10),
        not_after_utc=NOW + timedelta(hours=2),
        revoked=False,
    )
    k_revoked = HmacKeyRecord(
        key_id="hmac-k00-revoked",
        secret=secrets.token_bytes(32),
        not_before_utc=NOW - timedelta(hours=1),
        not_after_utc=NOW + timedelta(hours=1),
        revoked=True,
    )
    return HmacKeyring([k_active, k_rotated, k_revoked]), k_active, k_rotated, k_revoked


def test_hmac_sign_verify_and_key_rotation(keyring_and_keys) -> None:
    ring, k1, k2, _ = keyring_and_keys
    payload_sha = sha256_jcs({"op": "APPEND_CLAIM", "claim_id": "c-1"})
    for key in (k1, k2):
        att = sign_decision_attestation(
            key=key,
            validation_decision_id="val-1",
            request_id="req-1",
            idempotency_key="idem-1",
            nonce=f"nonce-{key.key_id}-001",
            target_layer="SEMANTIC",
            semantic_write_permitted=True,
            observed_head_event_seq=0,
            observed_head_event_sha256=HEAD_SHA,
            canonical_payload_sha256=payload_sha,
            issued_at_utc=NOW,
            ttl_seconds=60,
        )
        verified = verify_decision_attestation(
            attestation=att,
            expected_request_id="req-1",
            expected_idempotency_key="idem-1",
            expected_target_layer="SEMANTIC",
            expected_payload_sha256=payload_sha,
            keyring=ring,
            now_utc=NOW,
        )
        assert verified["key_id"] == key.key_id


def test_hmac_rejects_revoked_tampered_wrong_context_and_policy_blocks(keyring_and_keys) -> None:
    ring, k1, _, k_rev = keyring_and_keys
    payload_sha = sha256_jcs({"claim_id": "c-1"})

    # Revoked key -> 401
    att_rev = sign_decision_attestation(
        key=k_rev, validation_decision_id="v", request_id="r", idempotency_key="i",
        nonce="nonce-rev-0001", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=0, observed_head_event_sha256=HEAD_SHA,
        canonical_payload_sha256=payload_sha, issued_at_utc=NOW, ttl_seconds=30,
    )
    with pytest.raises(ThothError) as e_rev:
        verify_decision_attestation(
            attestation=att_rev, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_rev.value.code == ThothErrorCode.AUTH_401
    assert e_rev.value.reason == "REVOKED_ATTESTATION_KEY_ID"

    # Valid attestation baseline for tampering checks
    att = sign_decision_attestation(
        key=k1, validation_decision_id="v", request_id="r", idempotency_key="i",
        nonce="nonce-tamper-01", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=0, observed_head_event_sha256=HEAD_SHA,
        canonical_payload_sha256=payload_sha, issued_at_utc=NOW, ttl_seconds=30,
    )

    # Tampered MAC -> 401
    bad_mac = {**att, "attestation_mac": ("0" if att["attestation_mac"][0] != "0" else "f") + att["attestation_mac"][1:]}
    with pytest.raises(ThothError) as e_mac:
        verify_decision_attestation(
            attestation=bad_mac, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_mac.value.reason == "INVALID_ATTESTATION_MAC"

    # Wrong audience -> 401
    bad_aud = {**att, "audience": "other.service"}
    with pytest.raises(ThothError) as e_aud:
        verify_decision_attestation(
            attestation=bad_aud, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_aud.value.reason == "INVALID_ATTESTATION_AUDIENCE"

    # Wrong target_layer -> 401
    with pytest.raises(ThothError) as e_layer:
        verify_decision_attestation(
            attestation=att, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="EPISODIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_layer.value.reason == "TARGET_LAYER_MISMATCH"

    # semantic_write_permitted == False -> 403 POLICY BEFORE ledger
    att_denied = sign_decision_attestation(
        key=k1, validation_decision_id="v", request_id="r", idempotency_key="i",
        nonce="nonce-denied-01", target_layer="SEMANTIC", semantic_write_permitted=False,
        observed_head_event_seq=0, observed_head_event_sha256=HEAD_SHA,
        canonical_payload_sha256=payload_sha, issued_at_utc=NOW, ttl_seconds=30,
    )
    with pytest.raises(ThothError) as e_pol:
        verify_decision_attestation(
            attestation=att_denied, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_pol.value.code == ThothErrorCode.POLICY_403
    assert e_pol.value.reason == "SEMANTIC_WRITE_NOT_PERMITTED"

    # write_autonomy_enabled == True -> 403
    with pytest.raises(ThothError) as e_auto:
        verify_decision_attestation(
            attestation=att, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW, write_autonomy_enabled=True,
        )
    assert e_auto.value.reason == "WRITE_AUTONOMY_FORBIDDEN"


def test_hmac_ttl_clock_skew_expiration_and_naive_utc_boundaries(keyring_and_keys) -> None:
    ring, k1, _, _ = keyring_and_keys
    payload_sha = sha256_jcs({"k": 1})

    # TTL <= 0 and TTL > 60 rejected (401)
    for bad_ttl in (-1, 0, 61):
        att = sign_decision_attestation(
            key=k1, validation_decision_id="v", request_id="r", idempotency_key="i",
            nonce=f"nonce-ttl-{bad_ttl}-0001", target_layer="SEMANTIC", semantic_write_permitted=True,
            observed_head_event_seq=0, observed_head_event_sha256=HEAD_SHA,
            canonical_payload_sha256=payload_sha, issued_at_utc=NOW, ttl_seconds=bad_ttl,
        )
        with pytest.raises(ThothError) as exc:
            verify_decision_attestation(
                attestation=att, expected_request_id="r", expected_idempotency_key="i",
                expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
                keyring=ring, now_utc=NOW,
            )
        assert exc.value.code == ThothErrorCode.AUTH_401
        assert exc.value.reason == "INVALID_ATTESTATION_TTL"

    # Clock skew boundary: +5s allowed, +6s rejected
    att_5s = sign_decision_attestation(
        key=k1, validation_decision_id="v", request_id="r", idempotency_key="i",
        nonce="nonce-skew-5s-01", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=0, observed_head_event_sha256=HEAD_SHA,
        canonical_payload_sha256=payload_sha, issued_at_utc=NOW + timedelta(seconds=5), ttl_seconds=30,
    )
    verify_decision_attestation(
        attestation=att_5s, expected_request_id="r", expected_idempotency_key="i",
        expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
        keyring=ring, now_utc=NOW,
    )
    att_6s = sign_decision_attestation(
        key=k1, validation_decision_id="v", request_id="r", idempotency_key="i",
        nonce="nonce-skew-6s-01", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=0, observed_head_event_sha256=HEAD_SHA,
        canonical_payload_sha256=payload_sha, issued_at_utc=NOW + timedelta(seconds=6), ttl_seconds=30,
    )
    with pytest.raises(ThothError) as e_fut:
        verify_decision_attestation(
            attestation=att_6s, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_fut.value.reason == "ATTESTATION_ISSUED_IN_FUTURE"

    # Expired (now > exp)
    with pytest.raises(ThothError) as e_exp:
        verify_decision_attestation(
            attestation=att_5s, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW + timedelta(seconds=36),
        )
    assert e_exp.value.reason == "ATTESTATION_EXPIRED"

    # Naive UTC timestamp rejected with 400 INVALID_UTC_TIMESTAMP
    bad_naive = {**att_5s, "issued_at_utc": "2026-12-07T20:00:00"}
    with pytest.raises(ThothError) as e_naive:
        verify_decision_attestation(
            attestation=bad_naive, expected_request_id="r", expected_idempotency_key="i",
            expected_target_layer="SEMANTIC", expected_payload_sha256=payload_sha,
            keyring=ring, now_utc=NOW,
        )
    assert e_naive.value.code == ThothErrorCode.SCHEMA_400
    assert e_naive.value.reason == "INVALID_UTC_TIMESTAMP"
