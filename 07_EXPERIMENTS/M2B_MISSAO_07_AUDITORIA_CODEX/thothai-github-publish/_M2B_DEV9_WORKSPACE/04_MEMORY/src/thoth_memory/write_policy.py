"""THOTH.ai Transactional SQLite Memory & P-MEM-01 Write Policy Engine (M1-E, M1-F, M1.1 Hardened).

Private & Proprietary (D-019).

Implements:
- Local SQLite persistence under BEGIN IMMEDIATE, PRAGMA foreign_keys=ON,
  PRAGMA synchronous=FULL, PRAGMA busy_timeout=5000 (no Drive mount dependency).
- Packaged SQL & READ_ONLY procedural resources via `importlib.resources` (M1-R01),
  with mandatory SHA-256 boot integrity verification against `procedural_integrity.json` (M1-R03).
- Unified validation boundary enforcing Pydantic v2 + Draft 2020-12 JSON Schema + SQLite CHECK (M1-B01).
- Operation-bound canonical write digest for HMAC attestation & idempotency (M1-B02).
- Immutable canonical `domain_config` per slot (incl. mandatory `u_pred` + `unit_si` for
  NUMERIC_INTERVAL) and full referential/scope/rule-bundle validation for APPEND_JUSTIFICATION (M1-B03).
- Complete event_log cryptographic chain verification with emergency read-only mode
  (`THOTH-ERR-INTEGRITY-500`) at boot, write, and rollback (M1-B04).
- Complete `APPEND_CONFLICT` persistence and ActivePath replay (M1-B05).
- Post-lock TOCTOU revalidation for HMAC attestation and Ed25519 owner rollback, legitimate
  `REACTIVATE_JUSTIFICATION` with DAG acyclicity revalidation, zero `_test_*` hooks, and
  rollback-independent anti-replay/idempotency control tables (M1-R03).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from importlib import resources
from pathlib import Path
from typing import Any, Callable

import yaml

from thoth_memory.attestation import (
    HmacKeyring,
    compute_canonical_write_digest,
    revalidate_attestation_under_lock,
    verify_decision_attestation,
)
from thoth_memory.owner_auth_ed25519 import (
    OwnerPublicKeyring,
    revalidate_owner_auth_under_lock,
    verify_owner_rollback_request,
)
from thoth_memory.rfc8785_jcs import canonicalize_jcs, loads_strict_json, sha256_jcs
from thoth_memory.slot_dependency_validator import (
    SlotEdge,
    check_incremental_justification_acyclic,
    validate_slot_dag_acyclic,
    validate_static_rule_bundle,
)
from thoth_memory.thoth_norm_v1 import (
    compute_canonical_conflict_id,
    compute_propkey_v1,
    format_utc_rfc3339,
    normalize_free_text,
    normalize_identifier_lower,
    normalize_qualifiers,
    normalize_str_nfc,
    normalize_subject_id,
    parse_strict_utc_rfc3339,
    scopes_temporally_overlap,
    validate_positive_temporal_interval,
    validate_rational_interval_wire,
)
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    EnvelopeModel,
    validate_memory_write_request,
    validate_write_operation_payload,
)
from thoth_runtime.schema_registry import ThothSchemaRegistry, negotiate_contract_version

PROCEDURAL_PACKAGE = "thoth_memory.procedural"
_CHECKOUT_PROCEDURAL_DIR = Path(__file__).resolve().parents[2] / "procedural"
SCHEMA_SQL_PATH = Path(__file__).resolve().parent / "schema.sql"
GENESIS_ANCHOR = "GENESIS_ZERO_ANCHOR"
DEFAULT_CONTRACT_VERSION = "0.7.0-draft"

REQUIRED_PROCEDURAL_FILES = (
    "write_policy_v0.1.yaml",
    "episodic_privacy_policy.yaml",
    "positive_rules_v0.1.yaml",
    "owner_public_keys.json",
)

# M1.1-B04-R: Deterministic schema specification of the 6 materialized domain projection tables.
PROJECTION_TABLE_SPECS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "sources",
        "source_id",
        (
            "source_id",
            "source_type",
            "name",
            "author_or_org",
            "uri_or_location",
            "acquired_at_utc",
            "license_spdx",
            "content_sha256",
            "independence_group_id",
            "reliability_tier",
            "status",
        ),
    ),
    (
        "propositions",
        "proposition_key",
        (
            "proposition_key",
            "subject_id",
            "predicate_id",
            "value_domain_type",
            "domain",
            "qualifiers_json",
            "domain_config_json",
        ),
    ),
    (
        "claims",
        "claim_id",
        (
            "claim_id",
            "proposition_key",
            "polarity",
            "object_value_json",
            "domain",
            "qualifiers_json",
            "valid_from",
            "valid_to",
            "origin_source_id",
            "origin_type",
            "quarantine_state",
            "lifecycle_status",
            "event_seq_created",
        ),
    ),
    (
        "evidences",
        "evidence_id",
        (
            "evidence_id",
            "source_id",
            "stance",
            "claim_id",
            "target_evidence_id",
            "target_justification_id",
            "evidence_kind",
            "strength_class",
            "domain",
            "qualifiers_json",
            "valid_from",
            "valid_to",
            "method",
            "excerpt_or_payload_hash",
            "rationale",
            "quarantine_state",
            "intrinsic_status",
            "created_at_utc",
            "event_seq_created",
        ),
    ),
    (
        "justifications",
        "justification_id",
        (
            "justification_id",
            "target_claim_id",
            "target_proposition_key",
            "inference_id",
            "in_premises_json",
            "domain",
            "qualifiers_json",
            "valid_from",
            "valid_to",
            "evidence_ids_json",
            "rule_id",
            "rule_version",
            "intrinsic_status",
            "event_seq_created",
        ),
    ),
    (
        "conflicts",
        "conflict_id",
        (
            "conflict_id",
            "proposition_key",
            "conflicting_claim_ids_json",
            "conflict_type",
            "overlap_start_utc",
            "overlap_end_utc",
            "status",
            "opened_at_event_seq",
            "resolved_at_event_seq",
        ),
    ),
)


def _snapshot_json_bytes_and_value(value: Any, *, field_name: str = "request") -> tuple[bytes, Any]:
    """Freeze a deep, private, JSON-pure snapshot via RFC 8785 JCS bytes round-trip (M1.1-B02-R).

    Severs ALL references to caller-owned mutable dicts/lists at every nesting level.
    Converts mid-serialization concurrent container resize (`RuntimeError`) into fail-closed 409.
    """
    try:
        jcs_bytes = canonicalize_jcs(value)
    except RuntimeError as exc:
        raise ThothError(
            ThothErrorCode.CONFLICT_409,
            "CONCURRENT_MUTATION_OF_REQUEST",
            f"Caller concurrently mutated {field_name} during canonical snapshot (M1.1-B02-R).",
        ) from exc
    return jcs_bytes, loads_strict_json(jcs_bytes)


def _resolve_procedural_dir() -> Path:
    try:
        traversable = resources.files(PROCEDURAL_PACKAGE)
        candidate = Path(str(traversable))
        if candidate.is_dir():
            return candidate
    except ModuleNotFoundError:
        pass
    return _CHECKOUT_PROCEDURAL_DIR


PROCEDURAL_DIR = _resolve_procedural_dir()


def read_schema_sql_text() -> str:
    """Read packaged `schema.sql` via `importlib.resources` (M1-R01)."""
    try:
        res = resources.files("thoth_memory").joinpath("schema.sql")
        if res.is_file():
            return res.read_text(encoding="utf-8")
    except ModuleNotFoundError:
        pass
    if not SCHEMA_SQL_PATH.is_file():
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "MISSING_SCHEMA_SQL",
            "Required resource schema.sql is missing.",
        )
    return SCHEMA_SQL_PATH.read_text(encoding="utf-8")


def read_packaged_procedural_bytes(filename: str, procedural_dir: Path | None = None) -> bytes:
    """Read a procedural file from an explicit dir, packaged `importlib.resources`, or checkout fallback."""
    if procedural_dir is not None:
        fpath = procedural_dir / filename
        if not fpath.is_file():
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_PROCEDURAL_FILE",
                f"Required procedural file missing: {fpath}",
            )
        return fpath.read_bytes()
    try:
        res = resources.files(PROCEDURAL_PACKAGE).joinpath(filename)
        if res.is_file():
            return res.read_bytes()
    except ModuleNotFoundError:
        pass
    fallback = _CHECKOUT_PROCEDURAL_DIR / filename
    if not fallback.is_file():
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "MISSING_PROCEDURAL_FILE",
            f"Required procedural resource missing: {filename}",
        )
    return fallback.read_bytes()


def verify_procedural_integrity_manifest(
    *,
    procedural_dir: Path | None = None,
    manifest_path: Path | None = None,
    skip_files: set[str] | None = None,
) -> dict[str, bytes]:
    """Verify SHA-256 of ALL READ_ONLY procedural files against `procedural_integrity.json` at boot (M1-R03)."""
    if manifest_path is not None:
        if not manifest_path.is_file():
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "MISSING_PROCEDURAL_INTEGRITY_MANIFEST",
                f"Procedural integrity manifest missing: {manifest_path}",
            )
        manifest_raw = manifest_path.read_bytes()
    else:
        manifest_raw = read_packaged_procedural_bytes("procedural_integrity.json", procedural_dir=procedural_dir)

    try:
        manifest = loads_strict_json(manifest_raw)
    except ThothError as exc:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROCEDURAL_INTEGRITY_MANIFEST",
            f"Malformed procedural_integrity.json: {exc}",
        ) from exc

    files_map = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files_map, dict):
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROCEDURAL_INTEGRITY_MANIFEST",
            "procedural_integrity.json missing 'files' map.",
        )

    skipped = skip_files or set()
    verified_bytes: dict[str, bytes] = {}
    for fname in REQUIRED_PROCEDURAL_FILES:
        entry = files_map.get(fname)
        if not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str):
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "INCOMPLETE_PROCEDURAL_INTEGRITY_MANIFEST",
                f"procedural_integrity.json missing SHA-256 entry for {fname!r}.",
            )
        if fname in skipped:
            continue
        raw = read_packaged_procedural_bytes(fname, procedural_dir=procedural_dir)
        actual_sha = hashlib.sha256(raw).hexdigest().upper()
        expected_sha = entry["sha256"].upper()
        if actual_sha != expected_sha:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "PROCEDURAL_INTEGRITY_HASH_MISMATCH",
                f"Boot integrity hash mismatch for {fname}: expected {expected_sha}, got {actual_sha}.",
                {"file": fname, "expected_sha256": expected_sha, "actual_sha256": actual_sha},
            )
        verified_bytes[fname] = raw
    return verified_bytes


def load_procedural_policy(
    policy_path: Path | None = None,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Load READ_ONLY P-MEM-01 YAML with mandatory/optional SHA-256 boot integrity check (fail-closed)."""
    if policy_path is not None:
        raw = policy_path.read_bytes()
        label = policy_path.name
    else:
        raw = read_packaged_procedural_bytes("write_policy_v0.1.yaml")
        label = "write_policy_v0.1.yaml"

    actual_sha = hashlib.sha256(raw).hexdigest().upper()
    if expected_sha256 is not None and actual_sha != expected_sha256.upper():
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "PROCEDURAL_POLICY_HASH_MISMATCH",
            f"SHA-256 mismatch for {label}: expected {expected_sha256}, got {actual_sha}.",
        )
    data = yaml.safe_load(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("policy_id") != "P-MEM-01":
        raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_POLICY_FILE", "Malformed write_policy_v0.1.yaml.")
    if data.get("write_autonomy_enabled") is not False:
        raise ThothError(ThothErrorCode.POLICY_403, "WRITE_AUTONOMY_FORBIDDEN", "write_autonomy_enabled MUST be false.")
    if data.get("layers", {}).get("PROCEDURAL", {}).get("runtime_write_permitted") is not False:
        raise ThothError(ThothErrorCode.POLICY_403, "PROCEDURAL_LAYER_READ_ONLY", "PROCEDURAL must be READ_ONLY.")
    return data


def _interval_within_u_pred(interval: dict[str, Any], u_pred: dict[str, Any]) -> bool:
    lo, lo_c, hi, hi_c = validate_rational_interval_wire(
        interval["low_exact"], interval["low_closed"], interval["high_exact"], interval["high_closed"]
    )
    u_lo, u_lo_c, u_hi, u_hi_c = validate_rational_interval_wire(
        u_pred["low_exact"], u_pred["low_closed"], u_pred["high_exact"], u_pred["high_closed"]
    )
    if u_lo != "-inf":
        if lo == "-inf":
            return False
        assert isinstance(lo, Fraction) and isinstance(u_lo, Fraction)
        if lo < u_lo:
            return False
        if lo == u_lo and lo_c and not u_lo_c:
            return False
    if u_hi != "+inf":
        if hi == "+inf":
            return False
        assert isinstance(hi, Fraction) and isinstance(u_hi, Fraction)
        if hi > u_hi:
            return False
        if hi == u_hi and hi_c and not u_hi_c:
            return False
    return True


def _canonicalize_and_validate_domain_config(value_domain_type: str, domain_config: Any) -> dict[str, Any]:
    """Validate and canonicalize immutable slot `domain_config` per `value_domain_type` (M1-B03)."""
    if not isinstance(domain_config, dict):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_DOMAIN_CONFIG",
            "domain_config must be a JSON object.",
        )

    if value_domain_type in ("BOOLEAN", "FREE_TEXT"):
        if domain_config:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_DOMAIN_CONFIG",
                f"{value_domain_type} slots require an empty domain_config ({{}}).",
            )
        return {}

    if value_domain_type == "EXCLUSIVE_ENUM":
        if set(domain_config.keys()) != {"allowed_values"}:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_DOMAIN_CONFIG",
                "EXCLUSIVE_ENUM domain_config must contain exclusively {'allowed_values'}.",
            )
        raw_vals = domain_config["allowed_values"]
        if not isinstance(raw_vals, list) or not raw_vals:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_DOMAIN_CONFIG",
                "EXCLUSIVE_ENUM allowed_values must be a non-empty list of strings.",
            )
        norm_vals: list[str] = []
        seen: set[str] = set()
        for item in raw_vals:
            if not isinstance(item, str):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_DOMAIN_CONFIG",
                    "EXCLUSIVE_ENUM allowed_values entries must be strings.",
                )
            nv = normalize_str_nfc(item, "allowed_values[]")
            if not nv:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_DOMAIN_CONFIG",
                    "EXCLUSIVE_ENUM allowed_values entries cannot be empty.",
                )
            if nv in seen:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_DOMAIN_CONFIG",
                    f"Duplicate entry in EXCLUSIVE_ENUM allowed_values: {nv!r}.",
                )
            seen.add(nv)
            norm_vals.append(nv)
        return {"allowed_values": sorted(norm_vals)}

    if value_domain_type == "NUMERIC_INTERVAL":
        if set(domain_config.keys()) != {"u_pred"}:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "MISSING_OR_INVALID_NUMERIC_DOMAIN_CONFIG",
                "NUMERIC_INTERVAL requires domain_config={'u_pred': {...}} with physical domain bounds and unit_si (M1-B03).",
            )
        u_pred = domain_config["u_pred"]
        required_u_keys = {"low_exact", "low_closed", "high_exact", "high_closed", "unit_si"}
        if not isinstance(u_pred, dict) or set(u_pred.keys()) != required_u_keys:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "MISSING_OR_INVALID_NUMERIC_DOMAIN_CONFIG",
                "NUMERIC_INTERVAL domain_config.u_pred must contain exact keys {low_exact, low_closed, high_exact, high_closed, unit_si}.",
            )
        if not isinstance(u_pred["low_closed"], bool) or not isinstance(u_pred["high_closed"], bool):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "MISSING_OR_INVALID_NUMERIC_DOMAIN_CONFIG",
                "u_pred closure flags must be booleans.",
            )
        validate_rational_interval_wire(
            u_pred["low_exact"], u_pred["low_closed"], u_pred["high_exact"], u_pred["high_closed"]
        )
        raw_unit = u_pred["unit_si"]
        if not isinstance(raw_unit, str) or not normalize_str_nfc(raw_unit, "u_pred.unit_si"):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "MISSING_PHYSICAL_UNIT_SI",
                "NUMERIC_INTERVAL domain_config.u_pred.unit_si must be a non-empty SI unit string (M1-B03).",
            )
        norm_unit = normalize_str_nfc(raw_unit, "u_pred.unit_si")
        return {
            "u_pred": {
                "low_exact": u_pred["low_exact"],
                "low_closed": u_pred["low_closed"],
                "high_exact": u_pred["high_exact"],
                "high_closed": u_pred["high_closed"],
                "unit_si": norm_unit,
            }
        }

    raise ThothError(
        ThothErrorCode.SCHEMA_400,
        "INVALID_VALUE_DOMAIN_TYPE",
        f"Unsupported value_domain_type: {value_domain_type!r}",
    )


class MemoryWritePolicyEngine:
    """Transactional local SQLite P-MEM-01 engine for M1-E, M1-F & M1.1."""

    def __init__(
        self,
        db_path: Path | str,
        *,
        hmac_keyring: HmacKeyring,
        owner_keyring: OwnerPublicKeyring,
        policy_path: Path | None = None,
        policy_expected_sha256: str | None = None,
        episodic_policy_path: Path | None = None,
        positive_rules_path: Path | None = None,
        positive_rules_bundle: dict[str, Any] | None = None,
        procedural_dir: Path | None = None,
        procedural_integrity_path: Path | None = None,
        schema_registry: ThothSchemaRegistry | None = None,
        clock_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.hmac_keyring = hmac_keyring
        self.owner_keyring = owner_keyring
        self._schema_registry = schema_registry or ThothSchemaRegistry()
        self._custom_clock = clock_fn is not None
        self._clock_fn: Callable[[], datetime] = clock_fn or (lambda: datetime.now(timezone.utc))
        self.emergency_read_only: bool = False
        self.integrity_failure_reason: str | None = None

        # M1-R03: Fail-closed SHA-256 boot integrity verification of READ_ONLY procedural artifacts.
        skip_files: set[str] = set()
        if policy_path is not None:
            skip_files.add("write_policy_v0.1.yaml")
        if episodic_policy_path is not None:
            skip_files.add("episodic_privacy_policy.yaml")
        if positive_rules_path is not None or positive_rules_bundle is not None:
            skip_files.add("positive_rules_v0.1.yaml")

        verified_procedural = verify_procedural_integrity_manifest(
            procedural_dir=procedural_dir,
            manifest_path=procedural_integrity_path,
            skip_files=skip_files,
        )

        # Load P-MEM-01 write policy
        if policy_path is not None:
            self.policy = load_procedural_policy(policy_path, policy_expected_sha256)
        else:
            raw_pol = verified_procedural["write_policy_v0.1.yaml"]
            actual_pol_sha = hashlib.sha256(raw_pol).hexdigest().upper()
            if policy_expected_sha256 is not None and actual_pol_sha != policy_expected_sha256.upper():
                raise ThothError(
                    ThothErrorCode.INTEGRITY_500,
                    "PROCEDURAL_POLICY_HASH_MISMATCH",
                    f"SHA-256 mismatch for write_policy_v0.1.yaml: expected {policy_expected_sha256}, got {actual_pol_sha}.",
                )
            self.policy = yaml.safe_load(raw_pol.decode("utf-8"))
            if not isinstance(self.policy, dict) or self.policy.get("policy_id") != "P-MEM-01":
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_POLICY_FILE", "Malformed write_policy_v0.1.yaml.")
            if self.policy.get("write_autonomy_enabled") is not False:
                raise ThothError(ThothErrorCode.POLICY_403, "WRITE_AUTONOMY_FORBIDDEN", "write_autonomy_enabled MUST be false.")
            if self.policy.get("layers", {}).get("PROCEDURAL", {}).get("runtime_write_permitted") is not False:
                raise ThothError(ThothErrorCode.POLICY_403, "PROCEDURAL_LAYER_READ_ONLY", "PROCEDURAL must be READ_ONLY.")

        # Load P-EPI-01 episodic privacy policy
        if episodic_policy_path is not None:
            self.episodic_policy: dict[str, Any] = yaml.safe_load(episodic_policy_path.read_text(encoding="utf-8"))
        else:
            self.episodic_policy = yaml.safe_load(verified_procedural["episodic_privacy_policy.yaml"].decode("utf-8"))

        # Load and statically validate READ_ONLY positive_rules bundle (M1-B03 / M1-F / M1.1-B02-R snapshot)
        if positive_rules_bundle is not None:
            _, rules_doc = _snapshot_json_bytes_and_value(positive_rules_bundle, field_name="positive_rules_bundle")
        elif positive_rules_path is not None:
            rules_doc = yaml.safe_load(positive_rules_path.read_text(encoding="utf-8"))
        else:
            rules_doc = yaml.safe_load(verified_procedural["positive_rules_v0.1.yaml"].decode("utf-8"))

        validate_static_rule_bundle(rules_doc, registry=self._schema_registry)
        self.positive_rules_bundle: dict[str, Any] = rules_doc
        self._authorized_rules: dict[tuple[str, str], dict[str, Any]] = {}
        for rule in rules_doc.get("rules", []):
            key = (str(rule["rule_id"]), str(rule["rule_version"]))
            if key in self._authorized_rules:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "DUPLICATE_AUTHORIZED_RULE",
                    f"Duplicate (rule_id, rule_version) in positive_rules bundle: {key!r}.",
                )
            self._authorized_rules[key] = rule

        # Validate default owner_public_keys.json parseability at boot (fail-closed)
        if "owner_public_keys.json" in verified_procedural:
            OwnerPublicKeyring.from_json_bytes(
                verified_procedural["owner_public_keys.json"],
                source_label="procedural/owner_public_keys.json",
            )

        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA synchronous = FULL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    def _assert_not_emergency_read_only(self) -> None:
        if self.emergency_read_only:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "EMERGENCY_READ_ONLY_ACTIVE",
                f"Engine is in emergency read-only mode due to integrity failure: {self.integrity_failure_reason}",
            )

    def _trip_emergency_read_only(
        self,
        message: str,
        details: dict[str, Any] | None = None,
        *,
        reason: str = "EVENT_LOG_INTEGRITY_CORRUPTION",
    ) -> None:
        self.emergency_read_only = True
        self.integrity_failure_reason = message
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            reason,
            message,
            details or {},
        )

    def _verify_event_log_integrity(self, conn: sqlite3.Connection) -> dict[str, Any]:
        """Verify full cryptographic event_log chain & head_pointer consistency (M1-B04).

        On ANY divergence (missing/gapped sequence, non-canonical JSON, prev_global mismatch,
        parent_state mismatch, recomputed event_sha256 mismatch, or head_pointer mismatch),
        immediately enters `emergency_read_only = True` and raises `THOTH-ERR-INTEGRITY-500`.
        """
        rows = conn.execute(
            """
            SELECT event_seq, parent_event_seq, epoch_id, operation, payload_jcs_json,
                   prev_global_event_sha256, parent_state_event_sha256, event_sha256, created_at_utc
            FROM event_log
            ORDER BY event_seq ASC;
            """
        ).fetchall()
        if not rows:
            self._trip_emergency_read_only("event_log is empty (missing GENESIS 0).")

        hashes_by_seq: dict[int, str] = {}
        epochs_by_seq: dict[int, int] = {}

        for expected_seq, row in enumerate(rows):
            seq = int(row["event_seq"])
            if seq != expected_seq:
                self._trip_emergency_read_only(
                    f"event_log sequence gap or corruption: expected seq {expected_seq}, found {seq}.",
                    {"expected_seq": expected_seq, "actual_seq": seq},
                )

            try:
                payload = loads_strict_json(row["payload_jcs_json"])
                re_jcs = canonicalize_jcs(payload).decode("utf-8")
            except ThothError as exc:
                self._trip_emergency_read_only(
                    f"event_log seq={seq} payload_jcs_json is invalid JSON/JCS: {exc}",
                    {"event_seq": seq},
                )
            if re_jcs != row["payload_jcs_json"]:
                self._trip_emergency_read_only(
                    f"event_log seq={seq} payload_jcs_json is not in canonical RFC 8785 JCS form.",
                    {"event_seq": seq},
                )

            parent_seq = row["parent_event_seq"]
            prev_global = str(row["prev_global_event_sha256"])
            parent_state = str(row["parent_state_event_sha256"])
            stored_sha = str(row["event_sha256"]).lower()
            epoch_id = int(row["epoch_id"])

            if seq == 0:
                if (
                    parent_seq is not None
                    or epoch_id != 0
                    or row["operation"] != "GENESIS"
                    or prev_global != GENESIS_ANCHOR
                    or parent_state != GENESIS_ANCHOR
                ):
                    self._trip_emergency_read_only("event_log GENESIS row 0 violates structural anchors.")
            else:
                expected_prev = hashes_by_seq[seq - 1]
                if prev_global.lower() != expected_prev:
                    self._trip_emergency_read_only(
                        f"event_log seq={seq} prev_global_event_sha256 mismatch.",
                        {"event_seq": seq, "expected": expected_prev, "actual": prev_global},
                    )
                if not isinstance(parent_seq, int) or not (0 <= parent_seq < seq) or parent_seq not in hashes_by_seq:
                    self._trip_emergency_read_only(
                        f"event_log seq={seq} has invalid parent_event_seq={parent_seq!r}.",
                        {"event_seq": seq, "parent_event_seq": parent_seq},
                    )
                expected_parent_sha = hashes_by_seq[parent_seq]
                if parent_state.lower() != expected_parent_sha:
                    self._trip_emergency_read_only(
                        f"event_log seq={seq} parent_state_event_sha256 mismatch against parent seq={parent_seq}.",
                        {"event_seq": seq, "parent_event_seq": parent_seq},
                    )

            expected_event_sha = sha256_jcs(
                {
                    "event_seq": seq,
                    "parent_event_seq": parent_seq,
                    "epoch_id": epoch_id,
                    "operation": row["operation"],
                    "payload": payload,
                    "prev_global_event_sha256": prev_global,
                    "parent_state_event_sha256": parent_state,
                    "created_at_utc": row["created_at_utc"],
                }
            ).lower()
            if stored_sha != expected_event_sha:
                self._trip_emergency_read_only(
                    f"event_log seq={seq} event_sha256 tamper/corruption detected.",
                    {"event_seq": seq, "expected_sha256": expected_event_sha, "actual_sha256": stored_sha},
                )

            hashes_by_seq[seq] = stored_sha
            epochs_by_seq[seq] = epoch_id

        head = conn.execute(
            "SELECT head_event_seq, head_event_sha256, epoch_id FROM head_pointer WHERE id = 1;"
        ).fetchone()
        if head is None:
            self._trip_emergency_read_only("head_pointer row (id=1) is missing.")

        max_seq = len(rows) - 1
        head_seq = int(head["head_event_seq"])
        head_sha = str(head["head_event_sha256"]).lower()
        head_epoch = int(head["epoch_id"])

        if head_seq != max_seq:
            self._trip_emergency_read_only(
                f"head_pointer.head_event_seq ({head_seq}) != latest event_log seq ({max_seq}).",
                {"head_event_seq": head_seq, "max_event_seq": max_seq},
            )
        if head_sha != hashes_by_seq[head_seq]:
            self._trip_emergency_read_only(
                f"head_pointer.head_event_sha256 mismatch against event_log seq={head_seq}.",
                {"head_event_seq": head_seq},
            )
        if head_epoch != epochs_by_seq[head_seq]:
            self._trip_emergency_read_only(
                f"head_pointer.epoch_id ({head_epoch}) != event_log epoch_id ({epochs_by_seq[head_seq]}).",
                {"head_event_seq": head_seq},
            )

        return {
            "status": "OK",
            "event_count": len(rows),
            "head_event_seq": head_seq,
            "head_event_sha256": head_sha,
            "epoch_id": head_epoch,
        }

    def _snapshot_projection_table(
        self,
        conn: sqlite3.Connection,
        table: str,
        pk_col: str,
        cols: tuple[str, ...],
    ) -> tuple[list[tuple[tuple[str, str, Any], ...]], str]:
        """Read a materialized projection table deterministically with exact SQLite cell types."""
        col_sql = ", ".join(cols)
        rows = conn.execute(f"SELECT {col_sql} FROM {table} ORDER BY {pk_col} ASC;").fetchall()
        typed_rows = [tuple((c, type(r[c]).__name__, r[c]) for c in cols) for r in rows]
        dict_rows = [{c: r[c] for c in cols} for r in rows]
        try:
            table_sha = sha256_jcs(dict_rows)
        except ThothError as exc:
            self._trip_emergency_read_only(
                f"Materialized table {table!r} contains non-canonical/invalid cell values: {exc}",
                {"table": table},
                reason="MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION",
            )
        return typed_rows, table_sha

    def _verify_materialized_projections_integrity(
        self,
        conn: sqlite3.Connection,
        head_seq: int,
    ) -> dict[str, str]:
        """Verify all 6 materialized tables match isolated ActivePath(head_seq) reconstruction (M1.1-B04-R).

        - Strictly read-only on `conn`: NEVER modifies `event_log`, `head_pointer`, `idempotency_ledger`,
          `used_attestation_nonces`, `used_owner_nonces`, or live materialized tables.
        - Replays `ActivePath(head_seq)` inside a completely isolated `:memory:` SQLite database
          and compares all 6 tables (`sources`, `propositions`, `claims`, `evidences`,
          `justifications`, `conflicts`) row-by-row with exact Python/SQLite cell types and JCS hashes.
        - On ANY divergence (alteration, deletion, unauthorized insertion, type mismatch, or replay
          failure): enters `emergency_read_only = True` and raises
          `THOTH-ERR-INTEGRITY-500:MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION` without silent recovery.
        """
        path_seqs = self._compute_active_path(conn, head_seq)
        placeholders = ",".join("?" for _ in path_seqs)
        active_log_rows = conn.execute(
            f"""
            SELECT event_seq, parent_event_seq, epoch_id, operation, payload_jcs_json,
                   prev_global_event_sha256, parent_state_event_sha256, event_sha256, created_at_utc
            FROM event_log
            WHERE event_seq IN ({placeholders})
            ORDER BY event_seq ASC;
            """,
            path_seqs,
        ).fetchall()

        shadow_conn = sqlite3.connect(":memory:", isolation_level=None)
        shadow_conn.row_factory = sqlite3.Row
        try:
            shadow_conn.execute("PRAGMA foreign_keys = ON;")
            shadow_conn.executescript(read_schema_sql_text())
            for ev in active_log_rows:
                shadow_conn.execute(
                    """
                    INSERT INTO event_log (
                        event_seq, parent_event_seq, epoch_id, operation, payload_jcs_json,
                        prev_global_event_sha256, parent_state_event_sha256, event_sha256, created_at_utc
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        int(ev["event_seq"]),
                        ev["parent_event_seq"],
                        int(ev["epoch_id"]),
                        ev["operation"],
                        ev["payload_jcs_json"],
                        ev["prev_global_event_sha256"],
                        ev["parent_state_event_sha256"],
                        ev["event_sha256"],
                        ev["created_at_utc"],
                    ),
                )
            for ev in active_log_rows:
                if ev["operation"] in ("GENESIS", "ROLLBACK_CHECKPOINT_SWITCH"):
                    continue
                self._validate_and_apply_operation(
                    shadow_conn,
                    ev["operation"],
                    loads_strict_json(ev["payload_jcs_json"]),
                    int(ev["event_seq"]),
                    is_replay=True,
                )
            validate_slot_dag_acyclic(self._get_active_slot_edges(shadow_conn))
        except ThothError as exc:
            if exc.code == ThothErrorCode.INTEGRITY_500:
                raise
            self._trip_emergency_read_only(
                f"Isolated ActivePath(head={head_seq}) reconstruction failed: {exc}",
                {"head_event_seq": head_seq, "cause": exc.reason},
                reason="MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION",
            )
        except Exception as exc:
            self._trip_emergency_read_only(
                f"Isolated ActivePath(head={head_seq}) reconstruction raised unexpected error: {exc}",
                {"head_event_seq": head_seq},
                reason="MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION",
            )
        else:
            table_hashes: dict[str, str] = {}
            for table, pk_col, cols in PROJECTION_TABLE_SPECS:
                live_typed, live_sha = self._snapshot_projection_table(conn, table, pk_col, cols)
                exp_typed, exp_sha = self._snapshot_projection_table(shadow_conn, table, pk_col, cols)
                if live_typed != exp_typed or live_sha != exp_sha:
                    self._trip_emergency_read_only(
                        f"Materialized projection table {table!r} diverges from canonical ActivePath(head={head_seq}) reconstruction (M1.1-B04-R).",
                        {
                            "table": table,
                            "head_event_seq": head_seq,
                            "live_row_count": len(live_typed),
                            "expected_row_count": len(exp_typed),
                            "live_sha256": live_sha,
                            "expected_sha256": exp_sha,
                        },
                        reason="MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION",
                    )
                table_hashes[table] = exp_sha
            return table_hashes
        finally:
            shadow_conn.close()

    def _verify_full_storage_integrity(self, conn: sqlite3.Connection) -> dict[str, Any]:
        """Verify BOTH cryptographic event_log/head_pointer chain AND all 6 materialized projections."""
        ev_info = self._verify_event_log_integrity(conn)
        proj_hashes = self._verify_materialized_projections_integrity(conn, int(ev_info["head_event_seq"]))
        return {
            **ev_info,
            "projections_verified": True,
            "projection_table_hashes": proj_hashes,
        }

    def verify_integrity(self) -> dict[str, Any]:
        """Public read-only fail-closed cryptographic audit of event_log, head_pointer & all 6 projections."""
        conn = self._connect()
        try:
            # Read-only consistent snapshot transaction: never writes to live DB!
            conn.execute("BEGIN DEFERRED;")
            return self._verify_full_storage_integrity(conn)
        finally:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            conn.close()

    def _init_db(self) -> None:
        schema_sql = read_schema_sql_text()
        conn = self._connect()
        try:
            conn.executescript(schema_sql)
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute("SELECT event_seq FROM event_log WHERE event_seq = 0;").fetchone()
            if row is None:
                genesis_ts = "2026-12-07T00:00:00.000Z"
                genesis_payload = {"genesis": True, "contract_version": DEFAULT_CONTRACT_VERSION}
                genesis_jcs = canonicalize_jcs(genesis_payload).decode("utf-8")
                genesis_hash = sha256_jcs(
                    {
                        "event_seq": 0,
                        "parent_event_seq": None,
                        "epoch_id": 0,
                        "operation": "GENESIS",
                        "payload": genesis_payload,
                        "prev_global_event_sha256": GENESIS_ANCHOR,
                        "parent_state_event_sha256": GENESIS_ANCHOR,
                        "created_at_utc": genesis_ts,
                    }
                )
                conn.execute(
                    """
                    INSERT INTO event_log (
                        event_seq, parent_event_seq, epoch_id, operation, payload_jcs_json,
                        prev_global_event_sha256, parent_state_event_sha256, event_sha256, created_at_utc
                    ) VALUES (0, NULL, 0, 'GENESIS', ?, ?, ?, ?, ?);
                    """,
                    (genesis_jcs, GENESIS_ANCHOR, GENESIS_ANCHOR, genesis_hash, genesis_ts),
                )
                conn.execute(
                    """
                    INSERT INTO head_pointer (id, head_event_seq, head_event_sha256, epoch_id, updated_at_utc)
                    VALUES (1, 0, ?, 0, ?);
                    """,
                    (genesis_hash, genesis_ts),
                )
            # M1-B04 & M1.1-B04-R: Verify event_log chain AND all 6 materialized projections at boot!
            self._verify_full_storage_integrity(conn)
            conn.execute("COMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()

    def get_head(self) -> dict[str, Any]:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT head_event_seq, head_event_sha256, epoch_id, updated_at_utc FROM head_pointer WHERE id = 1;"
            ).fetchone()
            assert row is not None
            return dict(row)
        finally:
            conn.close()

    def write_layer_guard(self, target_layer: str, *, is_user_conversation: bool = False) -> None:
        """Enforce PROCEDURAL READ_ONLY and EPISODIC P-EPI-01 policy guards."""
        if target_layer == "PROCEDURAL":
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "PROCEDURAL_LAYER_READ_ONLY",
                "PROCEDURAL layer is READ_ONLY at runtime in v0.1 (P-MEM-01 / D-020).",
            )
        if target_layer == "EPISODIC" and is_user_conversation:
            if not self.episodic_policy.get("episodic_user_content_enabled", False):
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "EPISODIC_USER_CONTENT_FORBIDDEN_UNTIL_PEPI01",
                    "Real user conversations cannot be persisted to EPISODIC while episodic_user_content_enabled=false.",
                )

    def _compute_active_path(self, conn: sqlite3.Connection, from_seq: int) -> list[int]:
        """Walk parent_event_seq pointers from `from_seq` back to genesis 0 (ascending order)."""
        chain: list[int] = []
        cur: int | None = from_seq
        seen: set[int] = set()
        while cur is not None:
            if cur in seen:
                self._trip_emergency_read_only("Corrupt event_log lineage cycle detected.")
            seen.add(cur)
            row = conn.execute(
                "SELECT event_seq, parent_event_seq FROM event_log WHERE event_seq = ?;",
                (cur,),
            ).fetchone()
            if row is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_ROLLBACK_TARGET", f"Event seq {cur} does not exist.")
            chain.append(int(row["event_seq"]))
            cur = row["parent_event_seq"]
        chain.reverse()
        return chain

    def _active_domain_events(self, conn: sqlite3.Connection, from_seq: int) -> list[sqlite3.Row]:
        path_seqs = self._compute_active_path(conn, from_seq)
        placeholders = ",".join("?" for _ in path_seqs)
        rows = conn.execute(
            f"SELECT * FROM event_log WHERE event_seq IN ({placeholders}) ORDER BY event_seq ASC;",
            path_seqs,
        ).fetchall()
        return [r for r in rows if r["operation"] not in ("GENESIS", "ROLLBACK_CHECKPOINT_SWITCH")]

    def _get_active_slot_edges(self, conn: sqlite3.Connection) -> list[SlotEdge]:
        rows = conn.execute(
            """
            SELECT justification_id, target_proposition_key, in_premises_json
            FROM justifications
            WHERE intrinsic_status = 'ASSERTED_ACTIVE';
            """
        ).fetchall()
        edges: list[SlotEdge] = []
        for r in rows:
            premises = json.loads(r["in_premises_json"])
            for prem in premises:
                edges.append(SlotEdge(prem["proposition_key"], r["target_proposition_key"], r["justification_id"]))
        return edges

    def _verify_rule_authorized(
        self,
        *,
        rule_id: str,
        rule_version: str,
        target_predicate_id: str,
        target_polarity: str,
        premise_predicates_and_polarities: list[tuple[str, str]],
    ) -> None:
        """Verify Justification (rule_id, rule_version) & structure against loaded positive_rules bundle (M1-B03)."""
        rule = self._authorized_rules.get((rule_id, rule_version))
        if rule is None:
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "UNAUTHORIZED_RULE_OR_VERSION",
                f"Rule ({rule_id!r}, {rule_version!r}) is not authorized in loaded READ_ONLY positive_rules bundle (M1-B03).",
                {"rule_id": rule_id, "rule_version": rule_version},
            )
        expected_target_pred = normalize_identifier_lower(rule["target_predicate_slot"], "target_predicate_slot")
        if expected_target_pred != target_predicate_id:
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "RULE_TARGET_PREDICATE_MISMATCH",
                f"Rule {rule_id!r} targets predicate {expected_target_pred!r}, not {target_predicate_id!r}.",
            )
        if "target_polarity" in rule and rule["target_polarity"] != target_polarity:
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "RULE_TARGET_POLARITY_MISMATCH",
                f"Rule {rule_id!r} requires target_polarity={rule['target_polarity']!r}, got {target_polarity!r}.",
            )
        expected_prems = Counter(
            (normalize_identifier_lower(p["predicate_slot"], "predicate_slot"), str(p["required_polarity"]))
            for p in rule["in_premises"]
        )
        actual_prems = Counter(premise_predicates_and_polarities)
        if actual_prems != expected_prems:
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "RULE_PREMISES_MISMATCH",
                f"Justification premises {dict(actual_prems)} do not match authorized rule {rule_id!r} premises {dict(expected_prems)}.",
            )

    def _validate_and_apply_operation(
        self,
        conn: sqlite3.Connection,
        operation: str,
        payload: dict[str, Any],
        new_event_seq: int,
        *,
        is_replay: bool = False,
    ) -> None:
        """Validate unified schema + §3.1 per-operation preconditions and apply to materialized projections."""
        # M1-B01: Unified validation boundary (Pydantic v2 + Draft 2020-12 JSON Schema)
        validate_write_operation_payload(operation, payload, registry=self._schema_registry)

        if operation == "REGISTER_SOURCE":
            req = (
                "source_id", "source_type", "name", "author_or_org", "uri_or_location",
                "acquired_at_utc", "license_spdx", "content_sha256", "independence_group_id",
                "reliability_tier", "status",
            )
            if conn.execute("SELECT 1 FROM sources WHERE source_id = ?;", (payload["source_id"],)).fetchone():
                raise ThothError(ThothErrorCode.SCHEMA_400, "DUPLICATE_SOURCE_ID", "source_id already exists.")
            conn.execute(
                """
                INSERT INTO sources (
                    source_id, source_type, name, author_or_org, uri_or_location,
                    acquired_at_utc, license_spdx, content_sha256, independence_group_id,
                    reliability_tier, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                tuple(payload[f] for f in req),
            )
            return

        if operation == "APPEND_CLAIM":
            scope = payload["scope"]
            validate_positive_temporal_interval(scope["valid_from"], scope.get("valid_to"))
            dom_n = normalize_identifier_lower(scope["domain"], "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")
            subj_n = normalize_subject_id(payload["subject_id"])
            pred_n = normalize_identifier_lower(payload["predicate_id"], "predicate_id")

            # Quarantine & lifecycle checks
            if payload["quarantine_state"] != "NONE":
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "QUARANTINED_CLAIM_SEMANTIC_WRITE_FORBIDDEN",
                    "Claim with quarantine_state != NONE cannot be written to SEMANTIC.",
                )
            if payload["lifecycle_status"] != "ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_CLAIM_LIFECYCLE",
                    "APPEND_CLAIM requires lifecycle_status == ACTIVE.",
                )

            # Source checks
            src = conn.execute("SELECT * FROM sources WHERE source_id = ?;", (payload["origin_source_id"],)).fetchone()
            if src is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_ORIGIN_SOURCE", "origin_source_id not found.")
            if src["status"] != "ACTIVE" or src["reliability_tier"] == "TIER_0_PROPOSAL_QUARANTINE":
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "INELIGIBLE_SOURCE_FOR_SEMANTIC_WRITE",
                    "Source must be ACTIVE and not TIER_0_PROPOSAL_QUARANTINE.",
                )

            # Domain, canonical domain_config (M1-B03) & propkey-v1 validation
            dt = payload["value_domain_type"]
            polarity = payload["polarity"]
            obj_val = payload["object_value"]
            canonical_cfg = _canonicalize_and_validate_domain_config(dt, payload["domain_config"])
            canonical_cfg_json = canonicalize_jcs(canonical_cfg).decode("utf-8")

            if dt == "FREE_TEXT":
                if not isinstance(obj_val, str):
                    raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_FREE_TEXT_VALUE", "FREE_TEXT object_value must be a string.")
                canonical_text: str | None = normalize_free_text(obj_val)
            else:
                canonical_text = None

            expected_pk = compute_propkey_v1(
                dt,
                subj_n,
                pred_n,
                dom_n,
                qual_n,
                canonical_text=canonical_text,
            )
            if payload["proposition_key"] != expected_pk:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "PROPOSITION_KEY_MISMATCH",
                    f"Provided proposition_key does not match propkey-v1 ({expected_pk}).",
                )

            if dt == "BOOLEAN":
                if obj_val is not True:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "INVALID_BOOLEAN_OBJECT_VALUE",
                        "BOOLEAN claims must canonicalize object_value to true (NEGATE(false) is forbidden).",
                    )
            elif dt == "EXCLUSIVE_ENUM":
                d_pred = canonical_cfg["allowed_values"]
                if not isinstance(obj_val, str) or normalize_str_nfc(obj_val, "object_value") not in d_pred:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "OUT_OF_ENUM_DOMAIN",
                        f"EXCLUSIVE_ENUM value {obj_val!r} not in declared D_pred={d_pred!r}.",
                    )
            elif dt == "NUMERIC_INTERVAL":
                required_iv_keys = {"low_exact", "low_closed", "high_exact", "high_closed", "unit_si"}
                if not isinstance(obj_val, dict) or set(obj_val.keys()) != required_iv_keys:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "NON_CANONICAL_RATIONAL",
                        "NUMERIC_INTERVAL object_value must be an interval object with {low_exact, low_closed, high_exact, high_closed, unit_si}.",
                    )
                if not isinstance(obj_val["low_closed"], bool) or not isinstance(obj_val["high_closed"], bool):
                    raise ThothError(ThothErrorCode.SCHEMA_400, "NON_CANONICAL_RATIONAL", "Interval closure flags must be bool.")
                validate_rational_interval_wire(
                    obj_val["low_exact"], obj_val["low_closed"], obj_val["high_exact"], obj_val["high_closed"]
                )
                u_pred = canonical_cfg["u_pred"]
                raw_obj_unit = obj_val.get("unit_si")
                if not isinstance(raw_obj_unit, str) or normalize_str_nfc(raw_obj_unit, "object_value.unit_si") != u_pred["unit_si"]:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "UNIT_SI_MISMATCH",
                        f"NUMERIC_INTERVAL object_value.unit_si ({raw_obj_unit!r}) must match u_pred.unit_si ({u_pred['unit_si']!r}) (M1-B03).",
                    )
                if not _interval_within_u_pred(obj_val, u_pred):
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "OUT_OF_PHYSICAL_DOMAIN",
                        "NUMERIC_INTERVAL claim falls outside declared U_pred.",
                    )

            # Upsert Proposition with immutable domain_config & timeless_scope equality check (M1-B03)
            existing_prop = conn.execute(
                """
                SELECT subject_id, predicate_id, domain, qualifiers_json, value_domain_type, domain_config_json
                FROM propositions WHERE proposition_key = ?;
                """,
                (expected_pk,),
            ).fetchone()
            if existing_prop is None:
                conn.execute(
                    """
                    INSERT INTO propositions (
                        proposition_key, subject_id, predicate_id, value_domain_type,
                        domain, qualifiers_json, domain_config_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        expected_pk,
                        subj_n,
                        pred_n,
                        dt,
                        dom_n,
                        qual_json,
                        canonical_cfg_json,
                    ),
                )
            else:
                if existing_prop["domain"] != dom_n or existing_prop["qualifiers_json"] != qual_json:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "TIMELESS_SCOPE_MISMATCH",
                        "Claim scope timeless attributes disagree with existing Proposition.",
                    )
                if existing_prop["value_domain_type"] != dt:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "VALUE_DOMAIN_TYPE_MISMATCH",
                        "Claim value_domain_type disagrees with existing Proposition.",
                    )
                if existing_prop["domain_config_json"] != canonical_cfg_json:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "SLOT_DOMAIN_CONFIG_MISMATCH",
                        "Claim domain_config diverges from immutable slot domain_config already registered for this Proposition (M1-B03).",
                    )
                if existing_prop["subject_id"] != subj_n or existing_prop["predicate_id"] != pred_n:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "PROPOSITION_METADATA_MISMATCH",
                        "Claim subject_id/predicate_id diverges from existing Proposition.",
                    )

            if conn.execute("SELECT 1 FROM claims WHERE claim_id = ?;", (payload["claim_id"],)).fetchone():
                raise ThothError(ThothErrorCode.SCHEMA_400, "DUPLICATE_CLAIM_ID", "claim_id already exists.")

            conn.execute(
                """
                INSERT INTO claims (
                    claim_id, proposition_key, polarity, object_value_json, domain, qualifiers_json,
                    valid_from, valid_to, origin_source_id, origin_type, quarantine_state,
                    lifecycle_status, event_seq_created
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    payload["claim_id"],
                    expected_pk,
                    polarity,
                    canonicalize_jcs(obj_val).decode("utf-8"),
                    dom_n,
                    qual_json,
                    scope["valid_from"],
                    scope.get("valid_to"),
                    payload["origin_source_id"],
                    payload["origin_type"],
                    "NONE",
                    "ACTIVE",
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_EVIDENCE":
            stance = payload["stance"]
            scope = payload["scope"]
            ev_s, ev_e = validate_positive_temporal_interval(scope["valid_from"], scope.get("valid_to"))
            dom_n = normalize_identifier_lower(scope["domain"], "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            if payload["quarantine_state"] != "NONE":
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "QUARANTINED_EVIDENCE_SEMANTIC_WRITE_FORBIDDEN",
                    "Evidence with quarantine_state != NONE cannot be written to SEMANTIC.",
                )
            if payload["intrinsic_status"] != "ASSERTED_ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_INTRINSIC_STATUS",
                    "APPEND_EVIDENCE requires intrinsic_status == ASSERTED_ACTIVE (REV7.1-N3).",
                )

            src = conn.execute("SELECT * FROM sources WHERE source_id = ?;", (payload["source_id"],)).fetchone()
            if src is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_SOURCE_ID", "source_id not found.")
            if src["status"] != "ACTIVE" or src["reliability_tier"] == "TIER_0_PROPOSAL_QUARANTINE":
                raise ThothError(ThothErrorCode.POLICY_403, "INELIGIBLE_SOURCE_FOR_SEMANTIC_WRITE", "Ineligible source.")

            claim = conn.execute(
                """
                SELECT c.*, p.value_domain_type FROM claims c
                JOIN propositions p ON p.proposition_key = c.proposition_key
                WHERE c.claim_id = ?;
                """,
                (payload["claim_id"],),
            ).fetchone()
            if claim is None or claim["quarantine_state"] != "NONE" or claim["lifecycle_status"] != "ACTIVE":
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_OR_INELIGIBLE_CLAIM", "Target Claim must exist, NONE, ACTIVE.")

            if claim["domain"] != dom_n or claim["qualifiers_json"] != qual_json:
                raise ThothError(ThothErrorCode.SCHEMA_400, "EVIDENCE_CLAIM_SCOPE_MISMATCH", "Domain/qualifiers differ from Claim.")
            cl_s, cl_e = validate_positive_temporal_interval(claim["valid_from"], claim["valid_to"])
            if not scopes_temporally_overlap(ev_s, ev_e, cl_s, cl_e):
                raise ThothError(ThothErrorCode.SCHEMA_400, "EVIDENCE_OUT_OF_CLAIM_SCOPE", "Evidence does not overlap Claim temporally.")

            if stance == "CONTESTS" and claim["polarity"] == "NEGATE" and claim["value_domain_type"] in ("EXCLUSIVE_ENUM", "NUMERIC_INTERVAL"):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "CONTESTS_NEGATE_FORBIDDEN_ON_MULTIVALUED_DOMAIN",
                    "CONTESTS + NEGATE cannot imply AFFIRM in EXCLUSIVE_ENUM or NUMERIC_INTERVAL.",
                )

            if conn.execute("SELECT 1 FROM evidences WHERE evidence_id = ?;", (payload["evidence_id"],)).fetchone():
                raise ThothError(ThothErrorCode.SCHEMA_400, "DUPLICATE_EVIDENCE_ID", "evidence_id already exists.")

            conn.execute(
                """
                INSERT INTO evidences (
                    evidence_id, source_id, stance, claim_id, target_evidence_id, target_justification_id,
                    evidence_kind, strength_class, domain, qualifiers_json, valid_from, valid_to,
                    method, excerpt_or_payload_hash, rationale, quarantine_state, intrinsic_status,
                    created_at_utc, event_seq_created
                ) VALUES (?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'NONE', 'ASSERTED_ACTIVE', ?, ?);
                """,
                (
                    payload["evidence_id"],
                    payload["source_id"],
                    stance,
                    payload["claim_id"],
                    payload.get("evidence_kind", "EMPIRICAL"),
                    payload.get("strength_class", "MODERATE"),
                    dom_n,
                    qual_json,
                    scope["valid_from"],
                    scope.get("valid_to"),
                    payload.get("method", "OBSERVATION"),
                    payload["excerpt_or_payload_hash"],
                    payload["rationale"],
                    payload["created_at_utc"],
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_UNDERCUT":
            scope = payload["scope"]
            u_s, u_e = validate_positive_temporal_interval(scope["valid_from"], scope.get("valid_to"))
            dom_n = normalize_identifier_lower(scope["domain"], "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            if payload["quarantine_state"] != "NONE":
                raise ThothError(ThothErrorCode.POLICY_403, "QUARANTINED_UNDERCUT_FORBIDDEN", "Quarantined undercutter cannot write to SEMANTIC.")
            if payload["intrinsic_status"] != "ASSERTED_ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_INTRINSIC_STATUS",
                    "APPEND_UNDERCUT requires intrinsic_status == ASSERTED_ACTIVE (REV7.1-N3).",
                )

            src = conn.execute("SELECT * FROM sources WHERE source_id = ?;", (payload["source_id"],)).fetchone()
            if src is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_SOURCE_ID", "source_id not found.")
            if src["status"] != "ACTIVE" or src["reliability_tier"] == "TIER_0_PROPOSAL_QUARANTINE":
                raise ThothError(ThothErrorCode.POLICY_403, "INELIGIBLE_SOURCE_FOR_SEMANTIC_WRITE", "Ineligible source.")

            t_ev = payload.get("target_evidence_id")
            t_just = payload.get("target_justification_id")

            if t_ev is not None:
                target = conn.execute("SELECT * FROM evidences WHERE evidence_id = ?;", (t_ev,)).fetchone()
                if target is None:
                    raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_UNDERCUT_TARGET", "Target evidence does not exist.")
                if target["stance"] == "UNDERCUTS":
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "NESTED_UNDERCUT_UNSUPPORTED_IN_V01",
                        "Nested UNDERCUTS targeting another UNDERCUTS is forbidden in v0.1.",
                    )
            else:
                target = conn.execute("SELECT * FROM justifications WHERE justification_id = ?;", (t_just,)).fetchone()
                if target is None:
                    raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_UNDERCUT_TARGET", "Target justification does not exist.")

            if target["domain"] != dom_n or target["qualifiers_json"] != qual_json:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNDERCUT_TARGET_SCOPE_MISMATCH", "Domain/qualifiers differ from target.")
            t_s, t_e = validate_positive_temporal_interval(target["valid_from"], target["valid_to"])
            if not scopes_temporally_overlap(u_s, u_e, t_s, t_e):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "UNDERCUT_OUT_OF_TARGET_SCOPE",
                    "Undercutter temporal scope does not overlap target scope (ACH-02).",
                )

            if conn.execute("SELECT 1 FROM evidences WHERE evidence_id = ?;", (payload["evidence_id"],)).fetchone():
                raise ThothError(ThothErrorCode.SCHEMA_400, "DUPLICATE_EVIDENCE_ID", "evidence_id already exists.")

            conn.execute(
                """
                INSERT INTO evidences (
                    evidence_id, source_id, stance, claim_id, target_evidence_id, target_justification_id,
                    evidence_kind, strength_class, domain, qualifiers_json, valid_from, valid_to,
                    method, excerpt_or_payload_hash, rationale, quarantine_state, intrinsic_status,
                    created_at_utc, event_seq_created
                ) VALUES (?, ?, 'UNDERCUTS', NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'NONE', 'ASSERTED_ACTIVE', ?, ?);
                """,
                (
                    payload["evidence_id"],
                    payload["source_id"],
                    t_ev,
                    t_just,
                    payload.get("evidence_kind", "METHODOLOGICAL_ATTACK"),
                    payload.get("strength_class", "HIGH"),
                    dom_n,
                    qual_json,
                    scope["valid_from"],
                    scope.get("valid_to"),
                    payload.get("method", "AUDIT"),
                    payload["excerpt_or_payload_hash"],
                    payload["rationale"],
                    payload["created_at_utc"],
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_JUSTIFICATION":
            scope = payload["scope"]
            j_s, j_e = validate_positive_temporal_interval(scope["valid_from"], scope.get("valid_to"))
            dom_n = normalize_identifier_lower(scope["domain"], "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            if payload["intrinsic_status"] != "ASSERTED_ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_INTRINSIC_STATUS",
                    "APPEND_JUSTIFICATION requires intrinsic_status == ASSERTED_ACTIVE.",
                )
            in_premises = payload["in_premises"]

            claim = conn.execute(
                """
                SELECT c.*, p.predicate_id AS target_predicate_id
                FROM claims c
                JOIN propositions p ON p.proposition_key = c.proposition_key
                WHERE c.claim_id = ?;
                """,
                (payload["target_claim_id"],),
            ).fetchone()
            if claim is None or claim["quarantine_state"] != "NONE" or claim["lifecycle_status"] != "ACTIVE":
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_OR_INELIGIBLE_TARGET_CLAIM", "target_claim_id not active.")
            target_pk = payload["target_proposition_key"]
            if claim["proposition_key"] != target_pk:
                raise ThothError(ThothErrorCode.SCHEMA_400, "TARGET_PROPOSITION_MISMATCH", "target_proposition_key != claim.proposition_key.")

            # M1-B03: Verify Justification scope matches & temporally overlaps target Claim
            if claim["domain"] != dom_n or claim["qualifiers_json"] != qual_json:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "JUSTIFICATION_TARGET_SCOPE_MISMATCH",
                    "Justification scope domain/qualifiers differ from target Claim (M1-B03).",
                )
            cl_s, cl_e = validate_positive_temporal_interval(claim["valid_from"], claim["valid_to"])
            if not scopes_temporally_overlap(j_s, j_e, cl_s, cl_e):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "JUSTIFICATION_OUT_OF_TARGET_SCOPE",
                    "Justification temporal scope does not overlap target Claim scope (M1-B03).",
                )

            # M1-B03: Verify existence of EVERY premise proposition_key in `propositions`
            premise_slots: list[str] = []
            premise_predicates_and_polarities: list[tuple[str, str]] = []
            for prem in in_premises:
                p_pk = prem["proposition_key"]
                p_row = conn.execute(
                    "SELECT proposition_key, predicate_id FROM propositions WHERE proposition_key = ?;",
                    (p_pk,),
                ).fetchone()
                if p_row is None:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "UNKNOWN_PREMISE_PROPOSITION",
                        f"Premise proposition_key {p_pk!r} does not exist in propositions (M1-B03).",
                    )
                premise_slots.append(p_pk)
                premise_predicates_and_polarities.append((str(p_row["predicate_id"]), str(prem["required_polarity"])))

            # M1-B03: Verify EVERY evidence_id in `evidence_ids` exists, is not UNDERCUTS, and is not quarantined
            ev_ids = payload.get("evidence_ids", [])
            if len(set(ev_ids)) != len(ev_ids):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "DUPLICATE_JUSTIFICATION_EVIDENCE_ID",
                    "Justification evidence_ids must not contain duplicates.",
                )
            for ev_id in ev_ids:
                ev_row = conn.execute(
                    "SELECT evidence_id, stance, quarantine_state FROM evidences WHERE evidence_id = ?;",
                    (ev_id,),
                ).fetchone()
                if ev_row is None:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "UNKNOWN_JUSTIFICATION_EVIDENCE",
                        f"Evidence {ev_id!r} listed in justification.evidence_ids does not exist (M1-B03).",
                    )
                if ev_row["stance"] == "UNDERCUTS":
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "UNDERCUT_IN_JUSTIFICATION_EVIDENCE_IDS",
                        f"Undercutter {ev_id!r} cannot be listed as supporting evidence in justification.evidence_ids.",
                    )
                if ev_row["quarantine_state"] != "NONE":
                    raise ThothError(
                        ThothErrorCode.POLICY_403,
                        "QUARANTINED_EVIDENCE_IN_JUSTIFICATION",
                        f"Quarantined evidence {ev_id!r} cannot support a semantic justification.",
                    )

            # M1-F Addendum gate: reject reflexive & direct/indirect cycles BEFORE mutating ledger!
            existing_edges = self._get_active_slot_edges(conn)
            check_incremental_justification_acyclic(
                existing_edges=existing_edges,
                premise_slots=premise_slots,
                target_slot=target_pk,
                justification_id=payload["justification_id"],
            )

            # M1-B03: Verify (rule_id, rule_version) is authorized in loaded READ_ONLY positive_rules bundle
            if not is_replay:
                self._verify_rule_authorized(
                    rule_id=payload["rule_id"],
                    rule_version=payload["rule_version"],
                    target_predicate_id=str(claim["target_predicate_id"]),
                    target_polarity=str(claim["polarity"]),
                    premise_predicates_and_polarities=premise_predicates_and_polarities,
                )

            if conn.execute("SELECT 1 FROM justifications WHERE justification_id = ?;", (payload["justification_id"],)).fetchone():
                raise ThothError(ThothErrorCode.SCHEMA_400, "DUPLICATE_JUSTIFICATION_ID", "justification_id already exists.")

            conn.execute(
                """
                INSERT INTO justifications (
                    justification_id, target_claim_id, target_proposition_key, inference_id,
                    in_premises_json, domain, qualifiers_json, valid_from, valid_to,
                    evidence_ids_json, rule_id, rule_version, intrinsic_status, event_seq_created
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ASSERTED_ACTIVE', ?);
                """,
                (
                    payload["justification_id"],
                    payload["target_claim_id"],
                    target_pk,
                    payload["inference_id"],
                    canonicalize_jcs(in_premises).decode("utf-8"),
                    dom_n,
                    qual_json,
                    scope["valid_from"],
                    scope.get("valid_to"),
                    canonicalize_jcs(ev_ids).decode("utf-8"),
                    payload["rule_id"],
                    payload["rule_version"],
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_CONFLICT":
            # M1-B05: Complete attested conflict persistence with canonical ID & claim referential checks
            if payload["status"] != "OPEN" or payload.get("resolved_at_event_seq") is not None:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_CONFLICT_STATUS",
                    "APPEND_CONFLICT requires status == OPEN and resolved_at_event_seq == null (M1-B05).",
                )
            prop_key = payload["proposition_key"]
            if conn.execute("SELECT 1 FROM propositions WHERE proposition_key = ?;", (prop_key,)).fetchone() is None:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "UNKNOWN_PROPOSITION_KEY",
                    f"Conflict proposition_key {prop_key!r} does not exist.",
                )

            ov = payload["overlap_interval"]
            ov_s, ov_e = validate_positive_temporal_interval(ov["start_utc"], ov["end_utc"])
            assert ov_e is not None

            claim_ids = payload["conflicting_claim_ids"]
            expected_cf_id = compute_canonical_conflict_id(
                prop_key,
                payload["conflict_type"],
                claim_ids,
                ov["start_utc"],
                ov["end_utc"],
            )
            if payload["conflict_id"] != expected_cf_id:
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "CONFLICT_ID_NOT_CANONICAL",
                    f"Provided conflict_id {payload['conflict_id']!r} != canonical {expected_cf_id!r} (M1-B05).",
                )

            for cid in claim_ids:
                c_row = conn.execute(
                    "SELECT claim_id, proposition_key, quarantine_state, valid_from, valid_to FROM claims WHERE claim_id = ?;",
                    (cid,),
                ).fetchone()
                if c_row is None:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "UNKNOWN_CONFLICTING_CLAIM",
                        f"Conflicting claim {cid!r} does not exist.",
                    )
                if c_row["proposition_key"] != prop_key:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "CONFLICT_CLAIM_PROPOSITION_MISMATCH",
                        f"Conflicting claim {cid!r} belongs to {c_row['proposition_key']!r}, not {prop_key!r}.",
                    )
                if c_row["quarantine_state"] != "NONE":
                    raise ThothError(
                        ThothErrorCode.POLICY_403,
                        "QUARANTINED_CLAIM_IN_CONFLICT",
                        f"Quarantined claim {cid!r} cannot participate in a semantic Conflict.",
                    )
                c_s, c_e = validate_positive_temporal_interval(c_row["valid_from"], c_row["valid_to"])
                if not scopes_temporally_overlap(ov_s, ov_e, c_s, c_e):
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "CONFLICT_CLAIM_OUT_OF_OVERLAP_SCOPE",
                        f"Conflicting claim {cid!r} does not temporally overlap conflict overlap_interval.",
                    )

            if conn.execute("SELECT 1 FROM conflicts WHERE conflict_id = ?;", (expected_cf_id,)).fetchone():
                raise ThothError(ThothErrorCode.SCHEMA_400, "DUPLICATE_CONFLICT_ID", "conflict_id already exists.")

            canonical_cids = sorted({normalize_str_nfc(cid, "claim_id") for cid in claim_ids})
            conn.execute(
                """
                INSERT INTO conflicts (
                    conflict_id, proposition_key, conflicting_claim_ids_json, conflict_type,
                    overlap_start_utc, overlap_end_utc, status, opened_at_event_seq, resolved_at_event_seq
                ) VALUES (?, ?, ?, ?, ?, ?, 'OPEN', ?, NULL);
                """,
                (
                    expected_cf_id,
                    prop_key,
                    canonicalize_jcs(canonical_cids).decode("utf-8"),
                    payload["conflict_type"],
                    format_utc_rfc3339(ov_s),
                    format_utc_rfc3339(ov_e),
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_RETRACTION":
            target_kind = payload["target_kind"]
            target_id = payload["target_id"]
            if target_kind == "EVIDENCE":
                cur = conn.execute(
                    "UPDATE evidences SET intrinsic_status = 'RETRACTED_BY_SOURCE' WHERE evidence_id = ?;",
                    (target_id,),
                )
                if cur.rowcount != 1:
                    raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_RETRACTION_TARGET", "Evidence not found.")
            elif target_kind == "JUSTIFICATION":
                cur = conn.execute(
                    "UPDATE justifications SET intrinsic_status = 'RETRACTED_BY_RULE_REVOCATION' WHERE justification_id = ?;",
                    (target_id,),
                )
                if cur.rowcount != 1:
                    raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_RETRACTION_TARGET", "Justification not found.")
            else:
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_RETRACTION_KIND", f"Invalid target_kind: {target_kind!r}")
            return

        if operation == "REACTIVATE_JUSTIFICATION":
            # M1-R03 / ATA_M0 §5: Legitimate justification reactivation with DAG acyclicity & rule revalidation!
            jid = payload["justification_id"]
            j_row = conn.execute(
                """
                SELECT j.*, c.quarantine_state AS claim_quarantine, c.lifecycle_status AS claim_lifecycle,
                       c.polarity AS target_polarity, p.predicate_id AS target_predicate_id
                FROM justifications j
                JOIN claims c ON c.claim_id = j.target_claim_id
                JOIN propositions p ON p.proposition_key = j.target_proposition_key
                WHERE j.justification_id = ?;
                """,
                (jid,),
            ).fetchone()
            if j_row is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_JUSTIFICATION_ID", f"Justification {jid!r} not found.")
            if j_row["intrinsic_status"] == "ASSERTED_ACTIVE":
                raise ThothError(ThothErrorCode.SCHEMA_400, "JUSTIFICATION_ALREADY_ACTIVE", f"Justification {jid!r} is already active.")
            if j_row["claim_quarantine"] != "NONE" or j_row["claim_lifecycle"] != "ACTIVE":
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_OR_INELIGIBLE_TARGET_CLAIM", "Target claim is no longer active.")

            in_premises = json.loads(j_row["in_premises_json"])
            premise_slots = [p["proposition_key"] for p in in_premises]

            # Revalidate slot DAG acyclicity BEFORE reactivating!
            existing_edges = self._get_active_slot_edges(conn)
            check_incremental_justification_acyclic(
                existing_edges=existing_edges,
                premise_slots=premise_slots,
                target_slot=str(j_row["target_proposition_key"]),
                justification_id=jid,
            )

            # Revalidate rule authorization against current READ_ONLY positive_rules bundle
            if not is_replay:
                prem_pairs: list[tuple[str, str]] = []
                for p in in_premises:
                    pr = conn.execute(
                        "SELECT predicate_id FROM propositions WHERE proposition_key = ?;",
                        (p["proposition_key"],),
                    ).fetchone()
                    if pr is None:
                        raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_PREMISE_PROPOSITION", "Premise proposition missing.")
                    prem_pairs.append((str(pr["predicate_id"]), str(p["required_polarity"])))
                self._verify_rule_authorized(
                    rule_id=str(j_row["rule_id"]),
                    rule_version=str(j_row["rule_version"]),
                    target_predicate_id=str(j_row["target_predicate_id"]),
                    target_polarity=str(j_row["target_polarity"]),
                    premise_predicates_and_polarities=prem_pairs,
                )

            conn.execute(
                "UPDATE justifications SET intrinsic_status = 'ASSERTED_ACTIVE' WHERE justification_id = ?;",
                (jid,),
            )
            return

        if operation == "UPDATE_SOURCE_STATUS":
            new_status = payload["status"]
            cur = conn.execute("UPDATE sources SET status = ? WHERE source_id = ?;", (new_status, payload["source_id"]))
            if cur.rowcount != 1:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_SOURCE_ID", "Source not found.")
            return

        raise ThothError(ThothErrorCode.SCHEMA_400, "UNSUPPORTED_WRITE_OPERATION", f"Unsupported operation: {operation!r}")

    def _rebuild_projections_for_active_path(
        self,
        conn: sqlite3.Connection,
        target_seq: int,
    ) -> list[int]:
        """Atomically rebuild materialized tables strictly along ActivePath(target_seq) and revalidate DAG acyclicity.

        Control tables (`idempotency_ledger`, `used_attestation_nonces`, `used_owner_nonces`) and
        `event_log` are strictly untouched (M1-R03).
        """
        domain_events = self._active_domain_events(conn, target_seq)
        conn.execute("DELETE FROM conflicts;")
        conn.execute("DELETE FROM justifications;")
        conn.execute("DELETE FROM evidences;")
        conn.execute("DELETE FROM claims;")
        conn.execute("DELETE FROM propositions;")
        conn.execute("DELETE FROM sources;")

        for ev in domain_events:
            self._validate_and_apply_operation(
                conn,
                ev["operation"],
                loads_strict_json(ev["payload_jcs_json"]),
                int(ev["event_seq"]),
                is_replay=True,
            )

        # M1-F & ATA_M0 §5: Revalidate complete slot DAG acyclicity on rollback/restore
        edges = self._get_active_slot_edges(conn)
        validate_slot_dag_acyclic(edges)
        return [int(ev["event_seq"]) for ev in domain_events]

    def execute_memory_write_request(
        self,
        request: dict[str, Any],
        *,
        now_utc: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute a full `MemoryWriteRequest` document from a private deep snapshot (M1-B01 / M1.1-B02-R)."""
        self._assert_not_emergency_read_only()
        if not isinstance(request, dict):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_WRITE_REQUEST",
                "MemoryWriteRequest must be a JSON object dict.",
            )
        # M1.1-B02-R: Freeze private deep snapshot of the entire request before reading any field!
        _, snap_request = _snapshot_json_bytes_and_value(request, field_name="memory_write_request")
        if snap_request.get("target_layer") in ("PROCEDURAL", "EPISODIC"):
            self.write_layer_guard(str(snap_request["target_layer"]))
        model = validate_memory_write_request(snap_request, registry=self._schema_registry)
        return self.execute_semantic_write(
            request_id=str(model.envelope.request_id),
            idempotency_key=str(model.envelope.idempotency_key),
            target_layer=str(model.target_layer.value),
            operation=str(model.operation.value),
            payload=snap_request["payload"],
            decision_attestation=snap_request.get("decision_attestation"),
            contract_version=str(model.envelope.contract_version),
            envelope=snap_request["envelope"],
            now_utc=now_utc,
        )

    def execute_semantic_write(
        self,
        *,
        request_id: str,
        idempotency_key: str,
        target_layer: str,
        operation: str,
        payload: dict[str, Any],
        decision_attestation: dict[str, Any] | None,
        contract_version: str = DEFAULT_CONTRACT_VERSION,
        envelope: dict[str, Any] | None = None,
        now_utc: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute a P-MEM-01 write using a deep, private, immutable request snapshot (M1.1-B02-R & M1.1-B04-R)."""
        self._assert_not_emergency_read_only()

        # M1.1-B02-R: Capture private immutable scalar values & deep JSON snapshots upfront;
        # NEVER read caller-owned mutable dicts/lists after this boundary!
        if not isinstance(target_layer, str):
            raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_TARGET_LAYER", "target_layer must be a string.")
        target_layer_s = str(target_layer)
        self.write_layer_guard(target_layer_s)
        if target_layer_s != "SEMANTIC":
            raise ThothError(
                ThothErrorCode.POLICY_403,
                "NON_SEMANTIC_LAYER_MISROUTED",
                f"Layer {target_layer_s!r} cannot use semantic write path.",
            )

        if not isinstance(request_id, str) or not isinstance(idempotency_key, str) or not isinstance(operation, str):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_WRITE_ARGUMENTS",
                "request_id, idempotency_key, and operation must be strings.",
            )
        req_id_s = str(request_id)
        idem_key_s = str(idempotency_key)
        operation_s = str(operation)
        contract_version_s = str(contract_version) if isinstance(contract_version, str) else contract_version
        negotiate_contract_version(contract_version_s, DEFAULT_CONTRACT_VERSION)

        snap_env: dict[str, Any] | None = None
        if envelope is not None:
            if not isinstance(envelope, dict):
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_ENVELOPE", "envelope must be a JSON object dict.")
            _, snap_env = _snapshot_json_bytes_and_value(envelope, field_name="envelope")
            env_model = EnvelopeModel.model_validate(snap_env)
            if (
                env_model.request_id != req_id_s
                or env_model.idempotency_key != idem_key_s
                or env_model.contract_version != contract_version_s
            ):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "ENVELOPE_FIELD_MISMATCH",
                    "Envelope fields diverge from execute_semantic_write arguments.",
                )

        if not isinstance(decision_attestation, dict):
            raise ThothError(
                ThothErrorCode.AUTH_401,
                "MISSING_DECISION_ATTESTATION",
                "SEMANTIC write requires a signed decision_attestation.",
            )
        _, snap_att = _snapshot_json_bytes_and_value(decision_attestation, field_name="decision_attestation")

        if not isinstance(payload, dict):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_PAYLOAD_TYPE",
                f"Write payload for {operation_s} must be a JSON object dict.",
            )
        payload_jcs_bytes, snap_payload = _snapshot_json_bytes_and_value(payload, field_name="payload")
        payload_jcs_str = payload_jcs_bytes.decode("utf-8")

        now_pre = (now_utc if now_utc is not None else self._clock_fn()).astimezone(timezone.utc)

        # M1-B02 & M1.1-B02-R: Canonical write digest strictly over private snapshot!
        write_digest = compute_canonical_write_digest(
            contract_version=contract_version_s,
            target_layer=target_layer_s,
            operation=operation_s,
            payload=snap_payload,
        )

        # PHASE A: Authentication & Authorization strictly BEFORE touching SQLite/ledger!
        att = verify_decision_attestation(
            attestation=snap_att,
            expected_request_id=req_id_s,
            expected_idempotency_key=idem_key_s,
            expected_target_layer=target_layer_s,
            expected_payload_sha256=write_digest,
            keyring=self.hmac_keyring,
            now_utc=now_pre,
            write_autonomy_enabled=bool(self.policy.get("write_autonomy_enabled", False)),
        )

        # M1-B01: Unified contract validation strictly over private snapshot BEFORE touching SQLite!
        validate_write_operation_payload(operation_s, snap_payload, registry=self._schema_registry)

        # PHASE B: Atomic BEGIN IMMEDIATE
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")

            # M1-R03: Revalidate key revocation, key validity window & TTL expiration UNDER LOCK!
            now_locked = (
                self._clock_fn() if (now_utc is None or self._custom_clock) else now_pre
            ).astimezone(timezone.utc)
            revalidate_attestation_under_lock(
                signed_body=att,
                keyring=self.hmac_keyring,
                now_utc=now_locked,
            )

            # M1-B04 & M1.1-B04-R: Verify event_log chain AND all 6 materialized projections under lock!
            self._verify_full_storage_integrity(conn)

            # Step B.1: used_attestation_nonces BEFORE observed_head!
            nonce_row = conn.execute(
                "SELECT idempotency_key, operation, payload_sha256 FROM used_attestation_nonces WHERE nonce = ?;",
                (att["nonce"],),
            ).fetchone()
            if nonce_row is not None:
                if (
                    nonce_row["idempotency_key"] == idem_key_s
                    and nonce_row["operation"] == operation_s
                    and nonce_row["payload_sha256"] == write_digest
                ):
                    led = conn.execute(
                        "SELECT operation, payload_sha256, receipt_json FROM idempotency_ledger WHERE idempotency_key = ?;",
                        (idem_key_s,),
                    ).fetchone()
                    if led is not None and led["operation"] == operation_s and led["payload_sha256"] == write_digest:
                        conn.execute("ROLLBACK;")
                        receipt = loads_strict_json(led["receipt_json"])
                        receipt["idempotent_replay"] = True
                        return receipt
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.AUTH_401,
                    "ATTESTATION_REPLAY_DETECTED",
                    "Attestation nonce reused with mismatched idempotency_key, operation, or canonical write digest.",
                )

            # Step B.2: idempotency_ledger BEFORE observed_head!
            led_row = conn.execute(
                "SELECT operation, payload_sha256, receipt_json FROM idempotency_ledger WHERE idempotency_key = ?;",
                (idem_key_s,),
            ).fetchone()
            if led_row is not None:
                if led_row["operation"] != operation_s or led_row["payload_sha256"] != write_digest:
                    conn.execute("ROLLBACK;")
                    raise ThothError(
                        ThothErrorCode.IDEMPOTENCY_409,
                        "IDEMPOTENCY_PAYLOAD_DIVERGENCE",
                        "Same idempotency_key submitted with different operation or canonical write digest (M1-B02).",
                    )
                conn.execute(
                    """
                    INSERT INTO used_attestation_nonces (nonce, idempotency_key, operation, payload_sha256, expires_at_utc)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (att["nonce"], idem_key_s, operation_s, write_digest, att["expires_at_utc"]),
                )
                conn.execute("COMMIT;")
                receipt = loads_strict_json(led_row["receipt_json"])
                receipt["idempotent_replay"] = True
                return receipt

            # Step B.3: observed_head check ONLY for new operations!
            head = conn.execute(
                "SELECT head_event_seq, head_event_sha256, epoch_id FROM head_pointer WHERE id = 1;"
            ).fetchone()
            assert head is not None
            cur_head_seq = int(head["head_event_seq"])
            cur_head_sha = str(head["head_event_sha256"])
            cur_epoch = int(head["epoch_id"])
            if (
                att["observed_head_event_seq"] != cur_head_seq
                or str(att["observed_head_event_sha256"]).lower() != cur_head_sha.lower()
            ):
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.CONFLICT_409,
                    "STALE_OBSERVED_HEAD",
                    f"Observed head ({att['observed_head_event_seq']}) diverges from current head ({cur_head_seq}).",
                )

            last_global = conn.execute(
                "SELECT event_seq, event_sha256 FROM event_log ORDER BY event_seq DESC LIMIT 1;"
            ).fetchone()
            assert last_global is not None
            new_seq = int(last_global["event_seq"]) + 1
            prev_global_sha = str(last_global["event_sha256"])

            # Step B.4: Re-materialize fresh private payload strictly from immutable `payload_jcs_bytes` (M1.1-B02-R)
            exec_payload = loads_strict_json(payload_jcs_bytes)
            rechecked_digest = compute_canonical_write_digest(
                contract_version=contract_version_s,
                target_layer=target_layer_s,
                operation=operation_s,
                payload=exec_payload,
            )
            if rechecked_digest != write_digest:
                self._trip_emergency_read_only(
                    "Internal authenticated snapshot digest invariant violated before commit.",
                    reason="AUTHENTICATED_SNAPSHOT_DRIFT",
                )

            now_str = format_utc_rfc3339(now_locked)
            event_sha = sha256_jcs(
                {
                    "event_seq": new_seq,
                    "parent_event_seq": cur_head_seq,
                    "epoch_id": cur_epoch,
                    "operation": operation_s,
                    "payload": exec_payload,
                    "prev_global_event_sha256": prev_global_sha,
                    "parent_state_event_sha256": cur_head_sha,
                    "created_at_utc": now_str,
                }
            )
            conn.execute(
                """
                INSERT INTO event_log (
                    event_seq, parent_event_seq, epoch_id, operation, payload_jcs_json,
                    prev_global_event_sha256, parent_state_event_sha256, event_sha256, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (new_seq, cur_head_seq, cur_epoch, operation_s, payload_jcs_str, prev_global_sha, cur_head_sha, event_sha, now_str),
            )

            self._validate_and_apply_operation(
                conn, operation_s, loads_strict_json(payload_jcs_bytes), new_seq, is_replay=False
            )

            conn.execute(
                "UPDATE head_pointer SET head_event_seq = ?, head_event_sha256 = ?, updated_at_utc = ? WHERE id = 1;",
                (new_seq, event_sha, now_str),
            )

            receipt = {
                "status": "OK",
                "operation": operation_s,
                "event_seq": new_seq,
                "parent_event_seq": cur_head_seq,
                "head_event_seq": new_seq,
                "epoch_id": cur_epoch,
                "prev_global_event_sha256": prev_global_sha,
                "parent_state_event_sha256": cur_head_sha,
                "event_sha256": event_sha,
                "idempotency_key": idem_key_s,
                "idempotent_replay": False,
                "created_at_utc": now_str,
            }
            receipt_jcs = canonicalize_jcs(receipt).decode("utf-8")
            conn.execute(
                """
                INSERT INTO idempotency_ledger (idempotency_key, operation, payload_sha256, receipt_json, created_at_utc)
                VALUES (?, ?, ?, ?, ?);
                """,
                (idem_key_s, operation_s, write_digest, receipt_jcs, now_str),
            )
            conn.execute(
                """
                INSERT INTO used_attestation_nonces (nonce, idempotency_key, operation, payload_sha256, expires_at_utc)
                VALUES (?, ?, ?, ?, ?);
                """,
                (att["nonce"], idem_key_s, operation_s, write_digest, att["expires_at_utc"]),
            )
            conn.execute("COMMIT;")
            return loads_strict_json(receipt_jcs)
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()

    def execute_owner_rollback(
        self,
        *,
        rollback_request: dict[str, Any],
        now_utc: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute Ed25519-authorized ROLLBACK_CHECKPOINT_SWITCH atomically in BEGIN IMMEDIATE.

        Zero `_test_*` hooks (M1-R03). Freezes deep private snapshot of `rollback_request` before
        verification (M1.1-B02-R), revalidates owner key/TTL under lock, verifies event_log AND
        materialized projections fail-closed without silent recovery (M1.1-B04-R), preserves all
        control tables (M1-R03), and revalidates slot DAG acyclicity before commit (M1-F).
        """
        self._assert_not_emergency_read_only()
        if not isinstance(rollback_request, dict):
            raise ThothError(ThothErrorCode.AUTH_401, "INVALID_ROLLBACK_REQUEST", "Rollback request must be a dict.")
        # M1.1-B02-R: Freeze private deep snapshot of rollback_request before reading any field!
        _, snap_rb = _snapshot_json_bytes_and_value(rollback_request, field_name="rollback_request")

        now_pre = (now_utc if now_utc is not None else self._clock_fn()).astimezone(timezone.utc)
        auth = verify_owner_rollback_request(
            rollback_request=snap_rb,
            keyring=self.owner_keyring,
            now_utc=now_pre,
        )

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")

            # M1-R03: Post-lock TOCTOU revalidation of owner key revocation, window, and TTL!
            now_locked = (
                self._clock_fn() if (now_utc is None or self._custom_clock) else now_pre
            ).astimezone(timezone.utc)
            revalidate_owner_auth_under_lock(
                auth=auth,
                keyring=self.owner_keyring,
                now_utc=now_locked,
            )

            # M1-B04 & M1.1-B04-R: Verify event_log chain AND materialized projections fail-closed (no silent recovery)!
            self._verify_full_storage_integrity(conn)

            # 1. Anti-replay: single-use used_owner_nonces (preserved independently of ActivePath!)
            if conn.execute("SELECT 1 FROM used_owner_nonces WHERE nonce = ?;", (auth.nonce,)).fetchone():
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.AUTH_401,
                    "OWNER_NONCE_REPLAY_DETECTED",
                    f"Owner rollback nonce {auth.nonce!r} has already been consumed.",
                )

            # 2. Exact observed_head check
            head = conn.execute(
                "SELECT head_event_seq, head_event_sha256, epoch_id FROM head_pointer WHERE id = 1;"
            ).fetchone()
            assert head is not None
            cur_head_seq = int(head["head_event_seq"])
            cur_head_sha = str(head["head_event_sha256"])
            cur_epoch = int(head["epoch_id"])
            if auth.observed_head_event_seq != cur_head_seq or auth.observed_head_event_sha256 != cur_head_sha.lower():
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.CONFLICT_409,
                    "STALE_OBSERVED_HEAD",
                    f"Rollback observed_head ({auth.observed_head_event_seq}) != current head ({cur_head_seq}).",
                )

            # 3. Target bounds (0 <= target < head_event_seq) & existence
            if not (0 <= auth.target_event_seq < cur_head_seq):
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_ROLLBACK_TARGET",
                    f"target_event_seq ({auth.target_event_seq}) must satisfy 0 <= target < {cur_head_seq}.",
                )
            target_row = conn.execute(
                "SELECT event_seq, event_sha256 FROM event_log WHERE event_seq = ?;",
                (auth.target_event_seq,),
            ).fetchone()
            if target_row is None:
                conn.execute("ROLLBACK;")
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_ROLLBACK_TARGET", "Target event does not exist.")

            # 4. Cross-branch restore policy (ACH-05)
            current_active_path = set(self._compute_active_path(conn, cur_head_seq))
            if not auth.allow_cross_branch_restore and auth.target_event_seq not in current_active_path:
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "CROSS_BRANCH_RESTORE_FORBIDDEN",
                    f"Target event {auth.target_event_seq} is outside ActivePath(head={cur_head_seq}) with allow_cross_branch_restore=false.",
                )

            # 5. Rebuild ActivePath(target) & revalidate slot DAG acyclicity BEFORE commit
            active_domain_seqs = self._rebuild_projections_for_active_path(conn, auth.target_event_seq)

            # 6. Append ROLLBACK_CHECKPOINT_SWITCH event (history NEVER deleted!)
            last_global = conn.execute(
                "SELECT event_seq, event_sha256 FROM event_log ORDER BY event_seq DESC LIMIT 1;"
            ).fetchone()
            assert last_global is not None
            new_seq = int(last_global["event_seq"]) + 1
            prev_global_sha = str(last_global["event_sha256"])
            parent_state_sha = str(target_row["event_sha256"])
            new_epoch = cur_epoch + 1
            now_str = format_utc_rfc3339(now_locked)
            rb_payload = {
                "operation": "ROLLBACK_CHECKPOINT_SWITCH",
                "target_event_seq": auth.target_event_seq,
                "allow_cross_branch_restore": auth.allow_cross_branch_restore,
                "owner_key_id": auth.owner_key_id,
                "reason": auth.reason,
            }
            event_sha = sha256_jcs(
                {
                    "event_seq": new_seq,
                    "parent_event_seq": auth.target_event_seq,
                    "epoch_id": new_epoch,
                    "operation": "ROLLBACK_CHECKPOINT_SWITCH",
                    "payload": rb_payload,
                    "prev_global_event_sha256": prev_global_sha,
                    "parent_state_event_sha256": parent_state_sha,
                    "created_at_utc": now_str,
                }
            )

            conn.execute(
                """
                INSERT INTO event_log (
                    event_seq, parent_event_seq, epoch_id, operation, payload_jcs_json,
                    prev_global_event_sha256, parent_state_event_sha256, event_sha256, created_at_utc
                ) VALUES (?, ?, ?, 'ROLLBACK_CHECKPOINT_SWITCH', ?, ?, ?, ?, ?);
                """,
                (
                    new_seq,
                    auth.target_event_seq,
                    new_epoch,
                    canonicalize_jcs(rb_payload).decode("utf-8"),
                    prev_global_sha,
                    parent_state_sha,
                    event_sha,
                    now_str,
                ),
            )
            conn.execute(
                "UPDATE head_pointer SET head_event_seq = ?, head_event_sha256 = ?, epoch_id = ?, updated_at_utc = ? WHERE id = 1;",
                (new_seq, event_sha, new_epoch, now_str),
            )
            conn.execute(
                """
                INSERT INTO used_owner_nonces (
                    nonce, owner_key_id, target_event_seq, payload_sha256, expires_at_utc, used_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?);
                """,
                (auth.nonce, auth.owner_key_id, auth.target_event_seq, auth.signed_payload_sha256, auth.expires_at_utc, now_str),
            )
            conn.execute("COMMIT;")

            return {
                "status": "OK",
                "transaction_mode": "BEGIN_IMMEDIATE_ATOMIC",
                "normalization_pre_step": "thoth-norm-v1-unicode-nfc",
                "canonicalization": "RFC8785_JCS_STRICT",
                "event_seq": new_seq,
                "parent_event_seq": auth.target_event_seq,
                "head_event_seq": new_seq,
                "epoch_id": new_epoch,
                "prev_global_event_sha256": prev_global_sha,
                "parent_state_event_sha256": parent_state_sha,
                "event_sha256": event_sha,
                "active_domain_event_seqs": active_domain_seqs,
                "history_deleted": False,
            }
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()

    def cleanup_expired_attestation_nonces(self, now_utc: datetime | None = None) -> int:
        """Safe offline cleanup of used_attestation_nonces strictly past expires_at_utc + 5s (REC-03).

        NEVER deletes rows from idempotency_ledger.
        """
        self._assert_not_emergency_read_only()
        now = (now_utc if now_utc is not None else self._clock_fn()).astimezone(timezone.utc)
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            rows = conn.execute("SELECT nonce, expires_at_utc FROM used_attestation_nonces;").fetchall()
            to_delete = [
                r["nonce"]
                for r in rows
                if now > parse_strict_utc_rfc3339(r["expires_at_utc"]) + timedelta(seconds=5)
            ]
            for n in to_delete:
                conn.execute("DELETE FROM used_attestation_nonces WHERE nonce = ?;", (n,))
            conn.execute("COMMIT;")
            return len(to_delete)
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()
