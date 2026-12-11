"""Offline Ed25519 `human.owner` Rollback Authentication (M1-D / M1-R01 / M1-R03).

Private & Proprietary (D-019).
Implements THOTH_INTERFACE_CONTRACTS_v0.7.md §2.3:
- Ed25519 signature over RFC 8785 JCS UTF-8 bytes of the 11 signed fields (excluding signature_hex).
- Verification against read-only `owner_public_keys.json` (which contains ZERO real/invented keys),
  loaded via `importlib.resources` when installed from a wheel (M1-R01).
- Strict equality check for all mirrored outer fields (`operation`, `target_event_seq`,
  `allow_cross_branch_restore`) -> THOTH-ERR-AUTH-401:UNSIGNED_FIELD_MISMATCH.
- Strict RFC 3339 UTC + TTL bounds (0 < exp - iat <= 300 s, clock skew <= 5 s).
- Target boundary 0 <= target_event_seq < observed_head_event_seq (ACH-10).
- M1-R03: `revalidate_owner_auth_under_lock` re-checks key revocation, key validity window,
  and expiration AFTER acquiring the SQLite `BEGIN IMMEDIATE` write lock.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from importlib import resources
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from thoth_memory.rfc8785_jcs import canonicalize_jcs, loads_strict_json, sha256_jcs
from thoth_memory.thoth_norm_v1 import format_utc_rfc3339, parse_strict_utc_rfc3339
from thoth_runtime.errors import ThothError, ThothErrorCode

OWNER_ROLLBACK_SIGNED_FIELDS = (
    "alg",
    "owner_key_id",
    "operation",
    "target_event_seq",
    "allow_cross_branch_restore",
    "observed_head_event_seq",
    "observed_head_event_sha256",
    "nonce",
    "issued_at_utc",
    "expires_at_utc",
    "reason",
)

MIRRORED_ROLLBACK_FIELDS = (
    "operation",
    "target_event_seq",
    "allow_cross_branch_restore",
)

MAX_OWNER_TTL_SECONDS = 300
MAX_CLOCK_SKEW_SECONDS = 5
EXPECTED_ROLLBACK_OP = "ROLLBACK_CHECKPOINT_SWITCH"


@dataclass(frozen=True)
class OwnerPublicKeyRecord:
    owner_key_id: str
    public_key: Ed25519PublicKey
    not_before_utc: datetime
    not_after_utc: datetime
    revoked: bool = False


@dataclass(frozen=True)
class VerifiedRollbackAuthorization:
    owner_key_id: str
    operation: str
    target_event_seq: int
    allow_cross_branch_restore: bool
    observed_head_event_seq: int
    observed_head_event_sha256: str
    nonce: str
    issued_at_utc: str
    expires_at_utc: str
    reason: str
    signed_payload_sha256: str


class OwnerPublicKeyring:
    """Read-only owner Ed25519 public keyring supporting rotation, validity windows, and live revocation."""

    def __init__(self, keys: list[OwnerPublicKeyRecord] | None = None) -> None:
        self._keys: dict[str, OwnerPublicKeyRecord] = {}
        for rec in keys or []:
            self._keys[rec.owner_key_id] = rec

    @classmethod
    def from_json_bytes(cls, raw_bytes: bytes, source_label: str = "owner_public_keys.json") -> OwnerPublicKeyring:
        data = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(data, dict) or "keys" not in data or not isinstance(data["keys"], list):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_OWNER_KEYRING_FILE",
                f"Malformed owner_public_keys.json at {source_label}",
            )
        records: list[OwnerPublicKeyRecord] = []
        for entry in data["keys"]:
            pub_bytes = bytes.fromhex(entry["public_key_hex"])
            if len(pub_bytes) != 32:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_ED25519_PUBLIC_KEY",
                    f"Ed25519 public key must be 32 bytes for {entry.get('owner_key_id')!r}.",
                )
            records.append(
                OwnerPublicKeyRecord(
                    owner_key_id=str(entry["owner_key_id"]),
                    public_key=Ed25519PublicKey.from_public_bytes(pub_bytes),
                    not_before_utc=parse_strict_utc_rfc3339(entry["not_before_utc"], "not_before_utc"),
                    not_after_utc=parse_strict_utc_rfc3339(entry["not_after_utc"], "not_after_utc"),
                    revoked=bool(entry.get("revoked", False)),
                )
            )
        return cls(records)

    @classmethod
    def from_json_file(cls, path: Path) -> OwnerPublicKeyring:
        return cls.from_json_bytes(path.read_bytes(), source_label=str(path))

    @classmethod
    def from_packaged_default(cls) -> OwnerPublicKeyring:
        """Load the packaged fail-closed `owner_public_keys.json` via `importlib.resources` (M1-R01)."""
        try:
            res = resources.files("thoth_memory.procedural").joinpath("owner_public_keys.json")
            if res.is_file():
                return cls.from_json_bytes(res.read_bytes(), source_label="package:thoth_memory.procedural/owner_public_keys.json")
        except ModuleNotFoundError:
            pass
        fallback = Path(__file__).resolve().parents[2] / "procedural" / "owner_public_keys.json"
        if not fallback.is_file():
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_PROCEDURAL_FILE",
                "Required procedural resource owner_public_keys.json is missing.",
            )
        return cls.from_json_file(fallback)

    def revoke_key(self, owner_key_id: str) -> None:
        rec = self._keys.get(owner_key_id)
        if rec is not None:
            self._keys[owner_key_id] = OwnerPublicKeyRecord(
                owner_key_id=rec.owner_key_id,
                public_key=rec.public_key,
                not_before_utc=rec.not_before_utc,
                not_after_utc=rec.not_after_utc,
                revoked=True,
            )

    def get_active_key(self, owner_key_id: str, now_utc: datetime) -> OwnerPublicKeyRecord:
        rec = self._keys.get(owner_key_id)
        if rec is None:
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "UNKNOWN_OWNER_KEY_ID",
                f"Unknown Ed25519 owner_key_id: {owner_key_id!r} (fail-closed).",
            )
        if rec.revoked:
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "REVOKED_OWNER_KEY_ID",
                f"Ed25519 owner_key_id {owner_key_id!r} is revoked.",
            )
        if not (rec.not_before_utc <= now_utc <= rec.not_after_utc):
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "OWNER_KEY_OUT_OF_VALIDITY_WINDOW",
                f"Ed25519 owner_key_id {owner_key_id!r} is outside validity window.",
            )
        return rec


def generate_ephemeral_ed25519_keypair() -> tuple[Ed25519PrivateKey, str]:
    """Generate an ephemeral in-memory Ed25519 keypair exclusively for synthetic tests."""
    priv = Ed25519PrivateKey.generate()
    pub_hex = priv.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    return priv, pub_hex


def sign_owner_rollback_authorization(
    *,
    private_key: Ed25519PrivateKey,
    owner_key_id: str,
    target_event_seq: int,
    allow_cross_branch_restore: bool,
    observed_head_event_seq: int,
    observed_head_event_sha256: str,
    nonce: str,
    reason: str,
    issued_at_utc: datetime | str | None = None,
    ttl_seconds: int = 120,
) -> dict[str, Any]:
    """Sign an 11-field owner_rollback_authorization over RFC 8785 JCS UTF-8 bytes."""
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
        "alg": "Ed25519",
        "owner_key_id": owner_key_id,
        "operation": EXPECTED_ROLLBACK_OP,
        "target_event_seq": target_event_seq,
        "allow_cross_branch_restore": bool(allow_cross_branch_restore),
        "observed_head_event_seq": observed_head_event_seq,
        "observed_head_event_sha256": observed_head_event_sha256.lower(),
        "nonce": nonce,
        "issued_at_utc": iat_str,
        "expires_at_utc": exp_str,
        "reason": reason,
    }
    sig_hex = private_key.sign(canonicalize_jcs(body)).hex()
    return {**body, "signature_hex": sig_hex}


def revalidate_owner_auth_under_lock(
    *,
    auth: VerifiedRollbackAuthorization,
    keyring: OwnerPublicKeyring,
    now_utc: datetime,
) -> None:
    """M1-R03 TOCTOU defense: re-verify owner key revocation, window, and TTL AFTER BEGIN IMMEDIATE."""
    now = now_utc.astimezone(timezone.utc)
    exp = parse_strict_utc_rfc3339(auth.expires_at_utc, "expires_at_utc")
    if now > exp:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "OWNER_AUTH_EXPIRED",
            "Owner rollback authorization expired before/after acquiring transactional write lock (M1-R03).",
        )
    keyring.get_active_key(auth.owner_key_id, now)


def verify_owner_rollback_request(
    *,
    rollback_request: dict[str, Any],
    keyring: OwnerPublicKeyring,
    now_utc: datetime | None = None,
) -> VerifiedRollbackAuthorization:
    """Verify Ed25519 signature, mirrored field equality, UTC/TTL bounds, and target range."""
    if not isinstance(rollback_request, dict):
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_ROLLBACK_REQUEST", "Rollback request must be a dict.")
    # M1.1-B02-R: Freeze a deep private snapshot so caller mutations cannot affect rollback verification.
    try:
        rb_snapshot = loads_strict_json(canonicalize_jcs(rollback_request))
    except RuntimeError as exc:
        raise ThothError(
            ThothErrorCode.CONFLICT_409,
            "CONCURRENT_MUTATION_OF_REQUEST",
            "Caller concurrently mutated rollback_request during authentication snapshot (M1.1-B02-R).",
        ) from exc

    auth = rb_snapshot.get("owner_rollback_authorization")
    if not isinstance(auth, dict):
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "MISSING_OWNER_AUTHORIZATION",
            "ROLLBACK_CHECKPOINT_SWITCH requires owner_rollback_authorization.",
        )

    missing = [f for f in OWNER_ROLLBACK_SIGNED_FIELDS if f not in auth]
    if missing:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "MISSING_OWNER_AUTH_FIELDS",
            f"owner_rollback_authorization missing required fields: {missing}",
        )
    extra = set(auth.keys()) - set(OWNER_ROLLBACK_SIGNED_FIELDS) - {"signature_hex"}
    if extra:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "UNEXPECTED_OWNER_AUTH_FIELDS",
            f"Unexpected fields in owner_rollback_authorization: {sorted(extra)}",
        )

    # ACH-05: Strict equality for ALL mirrored outer fields (read strictly from private snapshot)
    for field in MIRRORED_ROLLBACK_FIELDS:
        if field in rb_snapshot and rb_snapshot[field] != auth[field]:
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "UNSIGNED_FIELD_MISMATCH",
                f"Mirrored outer field {field!r}={rb_snapshot[field]!r} diverges from signed {auth[field]!r}.",
                {"field": field},
            )

    signed_body = {f: auth[f] for f in OWNER_ROLLBACK_SIGNED_FIELDS}
    if signed_body["alg"] != "Ed25519":
        raise ThothError(ThothErrorCode.AUTH_401, "UNSUPPORTED_OWNER_AUTH_ALG", f"Invalid alg: {signed_body['alg']!r}")
    if signed_body["operation"] != EXPECTED_ROLLBACK_OP:
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_ROLLBACK_OPERATION", f"Invalid op: {signed_body['operation']!r}")
    if not isinstance(signed_body["allow_cross_branch_restore"], bool):
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_CROSS_BRANCH_FLAG", "allow_cross_branch_restore must be bool.")
    if not isinstance(signed_body["reason"], str) or not signed_body["reason"].strip():
        raise ThothError(ThothErrorCode.AUTH_401, "EMPTY_ROLLBACK_REASON", "Rollback reason cannot be empty.")

    # Strict RFC 3339 UTC + TTL bounds (0 < ttl <= 300s, clock skew <= 5s)
    now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    iat = parse_strict_utc_rfc3339(signed_body["issued_at_utc"], "issued_at_utc")
    exp = parse_strict_utc_rfc3339(signed_body["expires_at_utc"], "expires_at_utc")
    ttl = (exp - iat).total_seconds()
    if ttl <= 0 or ttl > MAX_OWNER_TTL_SECONDS:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "INVALID_OWNER_AUTH_TTL",
            f"Owner rollback TTL must satisfy 0 < ttl <= {MAX_OWNER_TTL_SECONDS}s (got {ttl}s).",
        )
    if iat > now + timedelta(seconds=MAX_CLOCK_SKEW_SECONDS):
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "OWNER_AUTH_ISSUED_IN_FUTURE",
            "Owner rollback issued_at_utc exceeds allowed clock skew (+5s).",
        )
    if now > exp:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "OWNER_AUTH_EXPIRED",
            "Owner rollback authorization has expired.",
        )

    # Signature check against read-only keyring
    sig_hex = auth.get("signature_hex")
    if not isinstance(sig_hex, str) or len(sig_hex) != 128:
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_OWNER_SIGNATURE_FORMAT", "signature_hex must be 128 hex chars.")
    try:
        sig_bytes = bytes.fromhex(sig_hex)
    except ValueError as exc:
        raise ThothError(ThothErrorCode.AUTH_401, "INVALID_OWNER_SIGNATURE_FORMAT", "Non-hex signature_hex.") from exc

    key_rec = keyring.get_active_key(str(signed_body["owner_key_id"]), now)
    canonical_bytes = canonicalize_jcs(signed_body)
    try:
        key_rec.public_key.verify(sig_bytes, canonical_bytes)
    except InvalidSignature as exc:
        raise ThothError(
            ThothErrorCode.AUTH_401,
            "INVALID_OWNER_SIGNATURE",
            "Ed25519 signature verification failed for owner_rollback_authorization.",
        ) from exc

    # ACH-10: forbid no-op target >= observed_head
    target_seq = signed_body["target_event_seq"]
    obs_head = signed_body["observed_head_event_seq"]
    if not isinstance(target_seq, int) or isinstance(target_seq, bool) or not isinstance(obs_head, int) or isinstance(obs_head, bool):
        raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_ROLLBACK_TARGET", "Sequence numbers must be integers.")
    if not (0 <= target_seq < obs_head):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_ROLLBACK_TARGET",
            f"Rollback target_event_seq ({target_seq}) must satisfy 0 <= target < observed_head ({obs_head}).",
        )

    return VerifiedRollbackAuthorization(
        owner_key_id=str(signed_body["owner_key_id"]),
        operation=str(signed_body["operation"]),
        target_event_seq=target_seq,
        allow_cross_branch_restore=bool(signed_body["allow_cross_branch_restore"]),
        observed_head_event_seq=obs_head,
        observed_head_event_sha256=str(signed_body["observed_head_event_sha256"]).lower(),
        nonce=str(signed_body["nonce"]),
        issued_at_utc=str(signed_body["issued_at_utc"]),
        expires_at_utc=str(signed_body["expires_at_utc"]),
        reason=str(signed_body["reason"]),
        signed_payload_sha256=sha256_jcs(signed_body),
    )
