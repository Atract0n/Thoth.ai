"""HMAC-SHA256 `decision_attestation` Signing, Operation-Bound Digest, and Fail-Closed Verification (M1-D / M1-B02 / M1-R03).

Private & Proprietary (D-019).
- M1-B02: `compute_canonical_write_digest` binds `(contract_version, target_layer, operation, payload)`
  into `canonical_payload_sha256` and idempotency identity, while excluding volatile retry fields
  (`request_id`, `nonce`, `issued_at_utc`, `expires_at_utc`).
- M1-R03: `revalidate_attestation_under_lock` re-checks key revocation, validity window, and TTL
  expiration AFTER acquiring the SQLite `BEGIN IMMEDIATE` write lock to eliminate TOCTOU races.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from thoth_memory.rfc8785_jcs import canonicalize_jcs, loads_strict_json, sha256_jcs
from thoth_memory.thoth_norm_v1 import format_utc_rfc3339, parse_strict_utc_rfc3339
from thoth_runtime.errors import ThothError, ThothErrorCode

ATTESTATION_SIGNED_FIELDS = (
    "alg",
    "key_id",
    "issuer",
    "audience",
    "validation_decision_id",
    "request_id",
    "idempotency_key",
    "nonce",
    "issued_at_utc",
    "expires_at_utc",
    "target_layer",
    "semantic_write_permitted",
    "observed_head_event_seq",
    "observed_head_event_sha256",
    "canonical_payload_sha256",
)

MAX_ATTESTATION_TTL_SECONDS = 60
MAX_CLOCK_SKEW_SECONDS = 5
EXPECTED_ISSUER = "thoth.cognitive"
EXPECTED_AUDIENCE = "thoth.memory.write_policy"


def compute_canonical_write_digest(
    *,
    contract_version: str,
    target_layer: str,
    operation: str,
    payload: dict[str, Any],
) -> str:
    """Compute canonical SHA-256 binding operation identity + context + payload (M1-B02).

    Excludes volatile per-attempt retry fields (`request_id`, `nonce`, `timestamp_utc`)
    so legitimate authenticated retries yield the identical digest, while ANY change
    to `operation`, `target_layer`, `contract_version`, or `payload` changes the digest.
    """
    return sha256_jcs(
        {
            "v": 1,
            "contract_version": contract_version,
            "target_layer": target_layer,
            "operation": operation,
            "payload": payload,
        }
    )


@dataclass(frozen=True)
class HmacKeyRecord:
    key_id: str
    secret: bytes
    not_before_utc: datetime
    not_after_utc: datetime
    revoked: bool = False


class HmacKeyring:
    """In-memory HMAC keyring supporting key rotation, validity windows, and live revocation."""

    def __init__(self, keys: list[HmacKeyRecord] | None = None) -> None:
        self._keys: dict[str, HmacKeyRecord] = {}
        for k in keys or []:
            self.register_key(k)

    def register_key(self, record: HmacKeyRecord) -> None:
        if len(record.secret) < 32:
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "WEAK_HMAC_KEY",
                "HMAC-SHA256 keys must be at least 32 bytes.",
            )
        self._keys[record.key_id] = record

    def revoke_key(self, key_id: str) -> None:
        rec = self._keys.get(key_id)
        if rec is not None:
            self._keys[key_id] = HmacKeyRecord(
                key_id=rec.key_id,
                secret=rec.secret,
                not_before_utc=rec.not_before_utc,
                not_after_utc=rec.not_after_utc,
                revoked=True,
            )

    def get_active_key(self, key_id: str, now_utc: datetime) -> HmacKeyRecord:
        rec = self._keys.get(key_id)
        if rec is None:
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "UNKNOWN_ATTESTATION_KEY_ID",
                f"Unknown HMAC key_id: {key_id!r}",
            )
        if rec.revoked:
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "REVOKED_ATTESTATION_KEY_ID",
                f"HMAC key_id {key_id!r} is revoked.",
            )
        if not (rec.not_before_utc <= now_utc <= rec.not_after_utc):
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "ATTESTATION_KEY_OUT_OF_VALIDITY_WINDOW",
                f"HMAC key_id {key_id!r} is outside its validity window.",
            )
        return rec


def _extract_signed_body(attestation: dict[str, Any]) -> dict[str, Any]:
    missing = [f for f in ATTESTATION_SIGNED_FIELDS if f not in attestation]
    if missing:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "MISSING_ATTESTATION_FIELDS",
            f"decision_attestation missing required signed fields: {missing}",
        )
    extra = set(attestation.keys()) - set(ATTESTATION_SIGNED_FIELDS) - {"attestation_mac"}
    if extra:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "UNEXPECTED_ATTESTATION_FIELDS",
            f"decision_attestation contains unexpected fields: {sorted(extra)}",
        )
    return {field: attestation[field] for field in ATTESTATION_SIGNED_FIELDS}


def compute_attestation_mac(signed_body: dict[str, Any], secret: bytes) -> str:
    """Compute HMAC-SHA256 hex digest over RFC 8785 JCS UTF-8 bytes of the 15 signed fields."""
    canonical_bytes = canonicalize_jcs(signed_body)
    return hmac.new(secret, canonical_bytes, hashlib.sha256).hexdigest()


def sign_decision_attestation(
    *,
    key: HmacKeyRecord,
    validation_decision_id: str,
    request_id: str,
    idempotency_key: str,
    nonce: str,
    target_layer: str,
    semantic_write_permitted: bool,
    observed_head_event_seq: int,
    observed_head_event_sha256: str,
    canonical_payload_sha256: str,
    issued_at_utc: datetime | str | None = None,
    ttl_seconds: int = 30,
) -> dict[str, Any]:
    """Create a signed decision_attestation dict (for runtime/tests with ephemeral keys)."""
    if issued_at_utc is None:
        iat_dt = datetime.now(timezone.utc)
        iat_str = format_utc_rfc3339(iat_dt)
    elif isinstance(issued_at_utc, datetime):
        iat_dt = issued_at_utc.astimezone(timezone.utc)
        iat_str = format_utc_rfc3339(iat_dt)
    else:
        iat_dt = parse_strict_utc_rfc3339(issued_at_utc, "issued_at_utc")
        iat_str = issued_at_utc

    exp_str = format_utc_rfc3339(iat_dt + timedelta(seconds=ttl_seconds))
    body: dict[str, Any] = {
        "alg": "HMAC-SHA256",
        "key_id": key.key_id,
        "issuer": EXPECTED_ISSUER,
        "audience": EXPECTED_AUDIENCE,
        "validation_decision_id": validation_decision_id,
        "request_id": request_id,
        "idempotency_key": idempotency_key,
        "nonce": nonce,
        "issued_at_utc": iat_str,
        "expires_at_utc": exp_str,
        "target_layer": target_layer,
        "semantic_write_permitted": bool(semantic_write_permitted),
        "observed_head_event_seq": observed_head_event_seq,
        "observed_head_event_sha256": observed_head_event_sha256.lower(),
        "canonical_payload_sha256": canonical_payload_sha256.lower(),
    }
    mac = compute_attestation_mac(body, key.secret)
    return {**body, "attestation_mac": mac}


def revalidate_attestation_under_lock(
    *,
    signed_body: dict[str, Any],
    keyring: HmacKeyring,
    now_utc: datetime,
) -> None:
    """M1-R03 TOCTOU defense: re-verify key revocation, key window, and token expiration AFTER BEGIN IMMEDIATE."""
    now = now_utc.astimezone(timezone.utc)
    exp = parse_strict_utc_rfc3339(signed_body["expires_at_utc"], "expires_at_utc")
    if now > exp:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "ATTESTATION_EXPIRED",
            "Attestation expired before/after acquiring transactional write lock (M1-R03).",
        )
    keyring.get_active_key(str(signed_body["key_id"]), now)


def verify_decision_attestation(
    *,
    attestation: dict[str, Any] | None,
    expected_request_id: str,
    expected_idempotency_key: str,
    expected_target_layer: str,
    expected_payload_sha256: str,
    keyring: HmacKeyring,
    now_utc: datetime | None = None,
    write_autonomy_enabled: bool = False,
) -> dict[str, Any]:
    """Phase A verification strictly BEFORE touching SQLite / nonces / idempotency ledger."""
    if not isinstance(attestation, dict):
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "MISSING_DECISION_ATTESTATION",
            "SEMANTIC write requires a signed decision_attestation.",
        )

    # M1.1-B02-R: Isolate a private JSON snapshot of caller-supplied attestation before reading any field.
    try:
        att_snapshot = loads_strict_json(canonicalize_jcs(attestation))
    except RuntimeError as exc:
        raise ThothError(
            ThothErrorCode.CONFLICT_409,
            "CONCURRENT_MUTATION_OF_REQUEST",
            "Caller concurrently mutated decision_attestation during authentication snapshot (M1.1-B02-R).",
        ) from exc

    now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    signed_body = _extract_signed_body(att_snapshot)
    provided_mac = att_snapshot.get("attestation_mac")
    if not isinstance(provided_mac, str) or len(provided_mac) != 64:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "INVALID_ATTESTATION_MAC_FORMAT",
            "attestation_mac must be a 64-character hex string.",
        )

    if signed_body["alg"] != "HMAC-SHA256":
        raise ThothError(ThothErrorCode.AUTH_401, "UNSUPPORTED_ATTESTATION_ALG", f"Invalid alg: {signed_body['alg']!r}")
    if signed_body["issuer"] != EXPECTED_ISSUER:
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_ATTESTATION_ISSUER", f"Invalid issuer: {signed_body['issuer']!r}")
    if signed_body["audience"] != EXPECTED_AUDIENCE:
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_ATTESTATION_AUDIENCE", f"Invalid audience: {signed_body['audience']!r}")

    if not isinstance(signed_body["semantic_write_permitted"], bool):
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_SEMANTIC_WRITE_PERMITTED_TYPE", "Must be boolean.")

    iat = parse_strict_utc_rfc3339(signed_body["issued_at_utc"], "issued_at_utc")
    exp = parse_strict_utc_rfc3339(signed_body["expires_at_utc"], "expires_at_utc")
    ttl = (exp - iat).total_seconds()
    if ttl <= 0 or ttl > MAX_ATTESTATION_TTL_SECONDS:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "INVALID_ATTESTATION_TTL",
            f"Attestation TTL must satisfy 0 < ttl <= {MAX_ATTESTATION_TTL_SECONDS}s (got {ttl}s).",
        )
    if iat > now + timedelta(seconds=MAX_CLOCK_SKEW_SECONDS):
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "ATTESTATION_ISSUED_IN_FUTURE",
            "Attestation issued_at_utc exceeds allowed clock skew (+5s).",
        )
    if now > exp:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "ATTESTATION_EXPIRED",
            "Attestation has expired (now_utc > expires_at_utc).",
        )

    if signed_body["target_layer"] != expected_target_layer:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "TARGET_LAYER_MISMATCH",
            f"Attestation target_layer={signed_body['target_layer']!r} != request {expected_target_layer!r}.",
        )
    if signed_body["request_id"] != expected_request_id:
        raise ThothError(ThothErrorCode.AUTH_401, "REQUEST_ID_MISMATCH", "Attestation request_id mismatch.")
    if signed_body["idempotency_key"] != expected_idempotency_key:
        raise ThothError(ThothErrorCode.AUTH_401, "IDEMPOTENCY_KEY_MISMATCH", "Attestation idempotency_key mismatch.")
    if str(signed_body["canonical_payload_sha256"]).lower() != expected_payload_sha256.lower():
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "PAYLOAD_SHA256_MISMATCH",
            "Attestation canonical_payload_sha256 does not match operation-bound canonical write digest (M1-B02).",
        )

    key_rec = keyring.get_active_key(str(signed_body["key_id"]), now)
    expected_mac = compute_attestation_mac(signed_body, key_rec.secret)
    if not hmac.compare_digest(expected_mac.lower(), provided_mac.lower()):
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "INVALID_ATTESTATION_MAC",
            "HMAC-SHA256 verification failed for decision_attestation.",
        )

    if write_autonomy_enabled:
        raise ThothError(
            ThothErrorCode.POLICY_403,
            "WRITE_AUTONOMY_FORBIDDEN",
            "write_autonomy_enabled MUST be false in v0.1 (D-020 / P-MEM-01).",
        )
    if expected_target_layer == "SEMANTIC" and not signed_body["semantic_write_permitted"]:
        raise ThothError(
            ThothErrorCode.POLICY_403,
            "SEMANTIC_WRITE_NOT_PERMITTED",
            "decision_attestation.semantic_write_permitted is false (ACH-03).",
        )

    return signed_body
