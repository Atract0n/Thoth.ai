"""THOTH.ai Transactional SQLite Memory & P-MEM-01 Write Policy Engine (M1-E & M1-F).

Private & Proprietary (D-019).

Implements:
- Local SQLite persistence under BEGIN IMMEDIATE, PRAGMA foreign_keys=ON,
  PRAGMA synchronous=FULL, PRAGMA busy_timeout=5000 (no Drive mount dependency).
- Append-only event_log with genesis 0, parent_event_seq FK (CHECK < event_seq),
  separate prev_global_event_sha256 vs parent_state_event_sha256 over RFC 8785 JCS.
- Strict P-MEM-01 execution order (REV7.1 CONTRACTS §2.2 & §3.1):
    Phase A (pre-transaction): HMAC-SHA256 authentication + semantic_write_permitted == True
    Phase B (BEGIN IMMEDIATE):
      1) used_attestation_nonces replay check -> return original receipt (idempotent_replay=True) WITHOUT checking head
      2) idempotency_ledger check -> 409 on payload divergence; replay with new nonce WITHOUT checking head
      3) observed_head check -> NEW OPERATIONS ONLY (409 STALE_OBSERVED_HEAD)
      4) Per-operation §3.1 validation (APPEND_CLAIM, APPEND_EVIDENCE, APPEND_UNDERCUT,
         APPEND_JUSTIFICATION + M1-F slot DAG acyclicity, APPEND_RETRACTION, UPDATE_SOURCE_STATUS, REGISTER_SOURCE)
      5) Atomic commit (any failure rolls back completely -> ZERO partial ledger/nonce/event effects)
- Ed25519 ROLLBACK_CHECKPOINT_SWITCH with used_owner_nonces, ActivePath cross-branch guard,
  0 <= target < head_event_seq, and M1-F slot DAG acyclicity revalidation on rollback/restore.
- Safe expired attestation nonce cleanup (> expires_at_utc + 5s) preserving idempotency_ledger (REC-03).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

import yaml

from thoth_memory.attestation import HmacKeyring, verify_decision_attestation
from thoth_memory.owner_auth_ed25519 import OwnerPublicKeyring, verify_owner_rollback_request
from thoth_memory.rfc8785_jcs import canonicalize_jcs, sha256_jcs
from thoth_memory.slot_dependency_validator import (
    SlotEdge,
    check_incremental_justification_acyclic,
    validate_slot_dag_acyclic,
)
from thoth_memory.thoth_norm_v1 import (
    compute_propkey_v1,
    format_utc_rfc3339,
    normalize_identifier_lower,
    normalize_qualifiers,
    parse_canonical_rational_wire,
    parse_strict_utc_rfc3339,
    scopes_temporally_overlap,
    validate_positive_temporal_interval,
    validate_rational_interval_wire,
)
from thoth_runtime.errors import ThothError, ThothErrorCode

SCHEMA_SQL_PATH = Path(__file__).resolve().parent / "schema.sql"
PROCEDURAL_DIR = Path(__file__).resolve().parents[2] / "procedural"
GENESIS_ANCHOR = "GENESIS_ZERO_ANCHOR"


def load_procedural_policy(
    policy_path: Path | None = None,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Load READ_ONLY P-MEM-01 YAML with optional SHA-256 boot integrity check (fail-closed)."""
    path = policy_path or (PROCEDURAL_DIR / "write_policy_v0.1.yaml")
    raw = path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest().upper()
    if expected_sha256 is not None and actual_sha != expected_sha256.upper():
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "PROCEDURAL_POLICY_HASH_MISMATCH",
            f"SHA-256 mismatch for {path.name}: expected {expected_sha256}, got {actual_sha}.",
        )
    data = yaml.safe_load(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("policy_id") != "P-MEM-01":
        raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_POLICY_FILE", "Malformed write_policy_v0.1.yaml.")
    if data.get("write_autonomy_enabled") is not False:
        raise ThothError(ThothErrorCode.POLICY_403, "WRITE_AUTONOMY_FORBIDDEN", "write_autonomy_enabled MUST be false.")
    if data.get("layers", {}).get("PROCEDURAL", {}).get("runtime_write_permitted") is not False:
        raise ThothError(ThothErrorCode.POLICY_403, "PROCEDURAL_LAYER_READ_ONLY", "PROCEDURAL must be READ_ONLY.")
    return data


def _fraction_le(a: Fraction | str, a_closed: bool, b: Fraction | str, b_closed: bool) -> bool:
    """Check if lower bound (a, a_closed) is within physical domain lower bound (u_lo, u_lo_c) or upper bound."""
    if b == "+inf" or a == "-inf":
        return True
    if a == "+inf" or b == "-inf":
        return False
    assert isinstance(a, Fraction) and isinstance(b, Fraction)
    if a < b:
        return True
    if a > b:
        return False
    return (not a_closed) or b_closed


def _interval_within_u_pred(interval: dict[str, Any], u_pred: dict[str, Any]) -> bool:
    lo, lo_c, hi, hi_c = validate_rational_interval_wire(
        interval["low_exact"], interval["low_closed"], interval["high_exact"], interval["high_closed"]
    )
    u_lo, u_lo_c, u_hi, u_hi_c = validate_rational_interval_wire(
        u_pred["low_exact"], u_pred["low_closed"], u_pred["high_exact"], u_pred["high_closed"]
    )
    # Check lo >= u_lo
    if u_lo != "-inf":
        if lo == "-inf":
            return False
        assert isinstance(lo, Fraction) and isinstance(u_lo, Fraction)
        if lo < u_lo:
            return False
        if lo == u_lo and lo_c and not u_lo_c:
            return False
    # Check hi <= u_hi
    if u_hi != "+inf":
        if hi == "+inf":
            return False
        assert isinstance(hi, Fraction) and isinstance(u_hi, Fraction)
        if hi > u_hi:
            return False
        if hi == u_hi and hi_c and not u_hi_c:
            return False
    return True


class MemoryWritePolicyEngine:
    """Transactional local SQLite P-MEM-01 engine for M1-E & M1-F."""

    def __init__(
        self,
        db_path: Path | str,
        *,
        hmac_keyring: HmacKeyring,
        owner_keyring: OwnerPublicKeyring,
        policy_path: Path | None = None,
        policy_expected_sha256: str | None = None,
        episodic_policy_path: Path | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.hmac_keyring = hmac_keyring
        self.owner_keyring = owner_keyring
        self.policy = load_procedural_policy(policy_path, policy_expected_sha256)
        ep_path = episodic_policy_path or (PROCEDURAL_DIR / "episodic_privacy_policy.yaml")
        self.episodic_policy: dict[str, Any] = yaml.safe_load(ep_path.read_text(encoding="utf-8"))
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA synchronous = FULL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    def _init_db(self) -> None:
        schema_sql = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
        conn = self._connect()
        try:
            conn.executescript(schema_sql)
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute("SELECT event_seq FROM event_log WHERE event_seq = 0;").fetchone()
            if row is None:
                genesis_ts = "2026-12-07T00:00:00.000Z"
                genesis_payload = {"genesis": True, "contract_version": "0.7.0-draft"}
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
                raise ThothError(ThothErrorCode.INTEGRITY_500, "EVENT_LOG_PARENT_CYCLE", "Corrupt event_log lineage.")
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

    def _validate_and_apply_operation(
        self,
        conn: sqlite3.Connection,
        operation: str,
        payload: dict[str, Any],
        new_event_seq: int,
    ) -> None:
        """Validate §3.1 per-operation preconditions and apply to materialized projections inside BEGIN IMMEDIATE."""
        if operation == "REGISTER_SOURCE":
            req = (
                "source_id", "source_type", "name", "author_or_org", "uri_or_location",
                "acquired_at_utc", "license_spdx", "content_sha256", "independence_group_id",
                "reliability_tier", "status",
            )
            for f in req:
                if not payload.get(f):
                    raise ThothError(ThothErrorCode.SCHEMA_400, "MISSING_SOURCE_FIELD", f"Missing {f}.")
            parse_strict_utc_rfc3339(payload["acquired_at_utc"], "acquired_at_utc")
            if len(str(payload["content_sha256"])) != 64:
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_CONTENT_SHA256", "content_sha256 must be 64 hex chars.")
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
            scope = payload.get("scope") or {}
            validate_positive_temporal_interval(scope.get("valid_from", ""), scope.get("valid_to"))
            dom_n = normalize_identifier_lower(scope.get("domain", ""), "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            # Quarantine & lifecycle checks (Step 4)
            if payload.get("quarantine_state") != "NONE":
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "QUARANTINED_CLAIM_SEMANTIC_WRITE_FORBIDDEN",
                    "Claim with quarantine_state != NONE cannot be written to SEMANTIC.",
                )
            if payload.get("lifecycle_status") != "ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_CLAIM_LIFECYCLE",
                    "APPEND_CLAIM requires lifecycle_status == ACTIVE.",
                )

            # Source checks (Step 4 & 5)
            src = conn.execute("SELECT * FROM sources WHERE source_id = ?;", (payload.get("origin_source_id"),)).fetchone()
            if src is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_ORIGIN_SOURCE", "origin_source_id not found.")
            if src["status"] != "ACTIVE" or src["reliability_tier"] == "TIER_0_PROPOSAL_QUARANTINE":
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "INELIGIBLE_SOURCE_FOR_SEMANTIC_WRITE",
                    "Source must be ACTIVE and not TIER_0_PROPOSAL_QUARANTINE.",
                )

            # Domain & propkey-v1 validation
            dt = payload.get("value_domain_type")
            polarity = payload.get("polarity")
            obj_val = payload.get("object_value")
            domain_cfg = payload.get("domain_config") or {}
            if polarity not in ("AFFIRM", "NEGATE"):
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_CLAIM_POLARITY", f"Invalid polarity: {polarity!r}")

            canonical_text = obj_val if dt == "FREE_TEXT" else None
            expected_pk = compute_propkey_v1(
                dt,
                payload.get("subject_id", ""),
                payload.get("predicate_id", ""),
                dom_n,
                qual_n,
                canonical_text=canonical_text,
            )
            if payload.get("proposition_key") != expected_pk:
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
                d_pred = domain_cfg.get("allowed_values")
                if not isinstance(d_pred, list) or not d_pred or obj_val not in d_pred:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "OUT_OF_ENUM_DOMAIN",
                        f"EXCLUSIVE_ENUM value {obj_val!r} not in declared D_pred={d_pred!r}.",
                    )
            elif dt == "NUMERIC_INTERVAL":
                if not isinstance(obj_val, dict):
                    raise ThothError(ThothErrorCode.SCHEMA_400, "NON_CANONICAL_RATIONAL", "NUMERIC_INTERVAL object_value must be interval dict.")
                validate_rational_interval_wire(
                    obj_val.get("low_exact"), obj_val.get("low_closed", False),
                    obj_val.get("high_exact"), obj_val.get("high_closed", False),
                )
                u_pred = domain_cfg.get("u_pred")
                if u_pred is not None and not _interval_within_u_pred(obj_val, u_pred):
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "OUT_OF_PHYSICAL_DOMAIN",
                        "NUMERIC_INTERVAL claim falls outside declared U_pred.",
                    )

            # Upsert Proposition (checking timeless_scope equality if already present)
            existing_prop = conn.execute(
                "SELECT domain, qualifiers_json, value_domain_type FROM propositions WHERE proposition_key = ?;",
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
                        payload["subject_id"],
                        normalize_identifier_lower(payload["predicate_id"], "predicate_id"),
                        dt,
                        dom_n,
                        qual_json,
                        canonicalize_jcs(domain_cfg).decode("utf-8"),
                    ),
                )
            else:
                if existing_prop["domain"] != dom_n or existing_prop["qualifiers_json"] != qual_json:
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "TIMELESS_SCOPE_MISMATCH",
                        "Claim scope timeless attributes disagree with existing Proposition.",
                    )

            if conn.execute("SELECT 1 FROM claims WHERE claim_id = ?;", (payload.get("claim_id"),)).fetchone():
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
                    payload.get("origin_type", "DIRECT_ASSERTION"),
                    "NONE",
                    "ACTIVE",
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_EVIDENCE":
            stance = payload.get("stance")
            if stance not in ("SUPPORTS", "CONTESTS"):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_EVIDENCE_STANCE_FOR_APPEND_EVIDENCE",
                    f"APPEND_EVIDENCE accepts only SUPPORTS/CONTESTS (got {stance!r}; use APPEND_UNDERCUT for UNDERCUTS).",
                )
            scope = payload.get("scope") or {}
            ev_s, ev_e = validate_positive_temporal_interval(scope.get("valid_from", ""), scope.get("valid_to"))
            parse_strict_utc_rfc3339(payload.get("created_at_utc", ""), "created_at_utc")
            dom_n = normalize_identifier_lower(scope.get("domain", ""), "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            # Quarantine & intrinsic_status (REV7.1-N3)
            if payload.get("quarantine_state") != "NONE":
                raise ThothError(
                    ThothErrorCode.POLICY_403,
                    "QUARANTINED_EVIDENCE_SEMANTIC_WRITE_FORBIDDEN",
                    "Evidence with quarantine_state != NONE cannot be written to SEMANTIC.",
                )
            if payload.get("intrinsic_status") != "ASSERTED_ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_INTRINSIC_STATUS",
                    "APPEND_EVIDENCE requires intrinsic_status == ASSERTED_ACTIVE (REV7.1-N3).",
                )

            src = conn.execute("SELECT * FROM sources WHERE source_id = ?;", (payload.get("source_id"),)).fetchone()
            if src is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_SOURCE_ID", "source_id not found.")
            if src["status"] != "ACTIVE" or src["reliability_tier"] == "TIER_0_PROPOSAL_QUARANTINE":
                raise ThothError(ThothErrorCode.POLICY_403, "INELIGIBLE_SOURCE_FOR_SEMANTIC_WRITE", "Ineligible source.")

            if not payload.get("claim_id") or payload.get("target_evidence_id") is not None or payload.get("target_justification_id") is not None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_DIRECT_EVIDENCE_TARGETS", "claim_id required; undercut targets must be null.")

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

            # Forbid CONTESTS + NEGATE on multivalued domains (COGNITIVE v0.7 §4.1)
            if stance == "CONTESTS" and claim["polarity"] == "NEGATE" and claim["value_domain_type"] in ("EXCLUSIVE_ENUM", "NUMERIC_INTERVAL"):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "CONTESTS_NEGATE_FORBIDDEN_ON_MULTIVALUED_DOMAIN",
                    "CONTESTS + NEGATE cannot imply AFFIRM in EXCLUSIVE_ENUM or NUMERIC_INTERVAL.",
                )

            if conn.execute("SELECT 1 FROM evidences WHERE evidence_id = ?;", (payload.get("evidence_id"),)).fetchone():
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
                    payload.get("rationale", "Direct evidence"),
                    payload["created_at_utc"],
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_UNDERCUT":
            if payload.get("stance") != "UNDERCUTS":
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_UNDERCUT_STANCE", "APPEND_UNDERCUT requires stance == UNDERCUTS.")
            if payload.get("claim_id") is not None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNDERCUT_MUST_HAVE_NULL_CLAIM_ID", "claim_id MUST be null on UNDERCUTS (ACH-02).")
            scope = payload.get("scope") or {}
            u_s, u_e = validate_positive_temporal_interval(scope.get("valid_from", ""), scope.get("valid_to"))
            parse_strict_utc_rfc3339(payload.get("created_at_utc", ""), "created_at_utc")
            dom_n = normalize_identifier_lower(scope.get("domain", ""), "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            if payload.get("quarantine_state") != "NONE":
                raise ThothError(ThothErrorCode.POLICY_403, "QUARANTINED_UNDERCUT_FORBIDDEN", "Quarantined undercutter cannot write to SEMANTIC.")
            if payload.get("intrinsic_status") != "ASSERTED_ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_INTRINSIC_STATUS",
                    "APPEND_UNDERCUT requires intrinsic_status == ASSERTED_ACTIVE (REV7.1-N3).",
                )

            src = conn.execute("SELECT * FROM sources WHERE source_id = ?;", (payload.get("source_id"),)).fetchone()
            if src is None:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_SOURCE_ID", "source_id not found.")
            if src["status"] != "ACTIVE" or src["reliability_tier"] == "TIER_0_PROPOSAL_QUARANTINE":
                raise ThothError(ThothErrorCode.POLICY_403, "INELIGIBLE_SOURCE_FOR_SEMANTIC_WRITE", "Ineligible source.")

            t_ev = payload.get("target_evidence_id")
            t_just = payload.get("target_justification_id")
            if (t_ev is not None) == (t_just is not None):
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_UNDERCUT_TARGET_XOR", "Exactly one target_evidence_id or target_justification_id required.")
            if t_ev == payload.get("evidence_id"):
                raise ThothError(ThothErrorCode.SCHEMA_400, "SELF_UNDERCUT_FORBIDDEN", "Self-undercut is forbidden.")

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

            if conn.execute("SELECT 1 FROM evidences WHERE evidence_id = ?;", (payload.get("evidence_id"),)).fetchone():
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
                    payload.get("rationale", "Undercut"),
                    payload["created_at_utc"],
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_JUSTIFICATION":
            scope = payload.get("scope") or {}
            validate_positive_temporal_interval(scope.get("valid_from", ""), scope.get("valid_to"))
            dom_n = normalize_identifier_lower(scope.get("domain", ""), "scope.domain")
            qual_n = normalize_qualifiers(scope.get("qualifiers", {}))
            qual_json = canonicalize_jcs(qual_n).decode("utf-8")

            if payload.get("intrinsic_status") != "ASSERTED_ACTIVE":
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "INVALID_INITIAL_INTRINSIC_STATUS",
                    "APPEND_JUSTIFICATION requires intrinsic_status == ASSERTED_ACTIVE.",
                )
            in_premises = payload.get("in_premises")
            if not isinstance(in_premises, list) or len(in_premises) < 1:
                raise ThothError(ThothErrorCode.SCHEMA_400, "EMPTY_JUSTIFICATION_PREMISES", "len(in_premises) >= 1 required.")

            claim = conn.execute("SELECT * FROM claims WHERE claim_id = ?;", (payload.get("target_claim_id"),)).fetchone()
            if claim is None or claim["quarantine_state"] != "NONE" or claim["lifecycle_status"] != "ACTIVE":
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_OR_INELIGIBLE_TARGET_CLAIM", "target_claim_id not active.")
            target_pk = payload.get("target_proposition_key")
            if claim["proposition_key"] != target_pk:
                raise ThothError(ThothErrorCode.SCHEMA_400, "TARGET_PROPOSITION_MISMATCH", "target_proposition_key != claim.proposition_key.")

            # M1-F Addendum gate: reject reflexive & direct/indirect cycles BEFORE mutating ledger!
            existing_edges = self._get_active_slot_edges(conn)
            premise_slots = [p["proposition_key"] for p in in_premises]
            check_incremental_justification_acyclic(
                existing_edges=existing_edges,
                premise_slots=premise_slots,
                target_slot=target_pk,
                justification_id=payload.get("justification_id"),
            )

            if conn.execute("SELECT 1 FROM justifications WHERE justification_id = ?;", (payload.get("justification_id"),)).fetchone():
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
                    canonicalize_jcs(payload.get("evidence_ids", [])).decode("utf-8"),
                    payload["rule_id"],
                    payload["rule_version"],
                    new_event_seq,
                ),
            )
            return

        if operation == "APPEND_RETRACTION":
            target_kind = payload.get("target_kind")
            target_id = payload.get("target_id")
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

        if operation == "UPDATE_SOURCE_STATUS":
            new_status = payload.get("status")
            if new_status not in ("ACTIVE", "COMPROMISED", "REVOKED"):
                raise ThothError(ThothErrorCode.SCHEMA_400, "INVALID_SOURCE_STATUS", f"Invalid status: {new_status!r}")
            cur = conn.execute("UPDATE sources SET status = ? WHERE source_id = ?;", (new_status, payload.get("source_id")))
            if cur.rowcount != 1:
                raise ThothError(ThothErrorCode.SCHEMA_400, "UNKNOWN_SOURCE_ID", "Source not found.")
            return

        raise ThothError(ThothErrorCode.SCHEMA_400, "UNSUPPORTED_WRITE_OPERATION", f"Unsupported operation: {operation!r}")

    def _rebuild_projections_for_active_path(
        self,
        conn: sqlite3.Connection,
        target_seq: int,
        injected_extra_justifications: list[tuple[str, list[str], str]] | None = None,
    ) -> list[int]:
        """Atomically rebuild materialized tables strictly along ActivePath(target_seq) and revalidate DAG acyclicity."""
        domain_events = self._active_domain_events(conn, target_seq)
        # Clear materialized tables (event_log is NEVER modified or deleted!)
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
                json.loads(ev["payload_jcs_json"]),
                int(ev["event_seq"]),
            )

        # M1-F & ATA_M0 §5: Revalidate slot DAG acyclicity on rollback / reactivation!
        edges = self._get_active_slot_edges(conn)
        if injected_extra_justifications:
            for jid, prems, tgt in injected_extra_justifications:
                for p in prems:
                    edges.append(SlotEdge(p, tgt, jid))
        validate_slot_dag_acyclic(edges)
        return [int(ev["event_seq"]) for ev in domain_events]

    def execute_semantic_write(
        self,
        *,
        request_id: str,
        idempotency_key: str,
        target_layer: str,
        operation: str,
        payload: dict[str, Any],
        decision_attestation: dict[str, Any] | None,
        now_utc: datetime | None = None,
    ) -> dict[str, Any]:
        """Execute a P-MEM-01 write with strict Phase A -> Phase B ordering."""
        self.write_layer_guard(target_layer)
        if target_layer != "SEMANTIC":
            raise ThothError(ThothErrorCode.POLICY_403, "NON_SEMANTIC_LAYER_MISROUTED", f"Layer {target_layer!r} cannot use semantic write path.")

        now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
        payload_sha256 = sha256_jcs(payload)

        # PHASE A: Authentication & Authorization strictly BEFORE touching SQLite/ledger!
        att = verify_decision_attestation(
            attestation=decision_attestation,
            expected_request_id=request_id,
            expected_idempotency_key=idempotency_key,
            expected_target_layer=target_layer,
            expected_payload_sha256=payload_sha256,
            keyring=self.hmac_keyring,
            now_utc=now,
            write_autonomy_enabled=bool(self.policy.get("write_autonomy_enabled", False)),
        )

        # PHASE B: Atomic BEGIN IMMEDIATE
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")

            # Step B.1: used_attestation_nonces BEFORE observed_head!
            nonce_row = conn.execute(
                "SELECT idempotency_key, payload_sha256 FROM used_attestation_nonces WHERE nonce = ?;",
                (att["nonce"],),
            ).fetchone()
            if nonce_row is not None:
                if nonce_row["idempotency_key"] == idempotency_key and nonce_row["payload_sha256"] == payload_sha256:
                    led = conn.execute(
                        "SELECT receipt_json FROM idempotency_ledger WHERE idempotency_key = ?;",
                        (idempotency_key,),
                    ).fetchone()
                    if led is not None:
                        conn.execute("ROLLBACK;")
                        receipt = json.loads(led["receipt_json"])
                        receipt["idempotent_replay"] = True
                        return receipt
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.AUTH_401,
                    "ATTESTATION_REPLAY_DETECTED",
                    "Attestation nonce reused with mismatched idempotency_key or payload_sha256.",
                )

            # Step B.2: idempotency_ledger BEFORE observed_head!
            led_row = conn.execute(
                "SELECT payload_sha256, receipt_json FROM idempotency_ledger WHERE idempotency_key = ?;",
                (idempotency_key,),
            ).fetchone()
            if led_row is not None:
                if led_row["payload_sha256"] != payload_sha256:
                    conn.execute("ROLLBACK;")
                    raise ThothError(
                        ThothErrorCode.IDEMPOTENCY_409,
                        "IDEMPOTENCY_PAYLOAD_DIVERGENCE",
                        "Same idempotency_key submitted with different canonical payload_sha256.",
                    )
                # Authenticated retry with fresh nonce for identical completed operation -> bind nonce, no new event!
                conn.execute(
                    """
                    INSERT INTO used_attestation_nonces (nonce, idempotency_key, payload_sha256, expires_at_utc)
                    VALUES (?, ?, ?, ?);
                    """,
                    (att["nonce"], idempotency_key, payload_sha256, att["expires_at_utc"]),
                )
                conn.execute("COMMIT;")
                receipt = json.loads(led_row["receipt_json"])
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
            if att["observed_head_event_seq"] != cur_head_seq or str(att["observed_head_event_sha256"]).lower() != cur_head_sha.lower():
                conn.execute("ROLLBACK;")
                raise ThothError(
                    ThothErrorCode.CONFLICT_409,
                    "STALE_OBSERVED_HEAD",
                    f"Observed head ({att['observed_head_event_seq']}) diverges from current head ({cur_head_seq}).",
                )

            # Determine next global event_seq and prev_global_event_sha256 (always max_seq, even after rollbacks!)
            last_global = conn.execute(
                "SELECT event_seq, event_sha256 FROM event_log ORDER BY event_seq DESC LIMIT 1;"
            ).fetchone()
            assert last_global is not None
            new_seq = int(last_global["event_seq"]) + 1
            prev_global_sha = str(last_global["event_sha256"])

            # Step B.4: Per-operation §3.1 validation & projection mutation (rolled back on any error)
            now_str = format_utc_rfc3339(now)
            payload_jcs_str = canonicalize_jcs(payload).decode("utf-8")
            event_sha = sha256_jcs(
                {
                    "event_seq": new_seq,
                    "parent_event_seq": cur_head_seq,
                    "epoch_id": cur_epoch,
                    "operation": operation,
                    "payload": payload,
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
                (new_seq, cur_head_seq, cur_epoch, operation, payload_jcs_str, prev_global_sha, cur_head_sha, event_sha, now_str),
            )

            self._validate_and_apply_operation(conn, operation, payload, new_seq)

            conn.execute(
                "UPDATE head_pointer SET head_event_seq = ?, head_event_sha256 = ?, updated_at_utc = ? WHERE id = 1;",
                (new_seq, event_sha, now_str),
            )

            receipt = {
                "status": "OK",
                "operation": operation,
                "event_seq": new_seq,
                "parent_event_seq": cur_head_seq,
                "head_event_seq": new_seq,
                "epoch_id": cur_epoch,
                "prev_global_event_sha256": prev_global_sha,
                "parent_state_event_sha256": cur_head_sha,
                "event_sha256": event_sha,
                "idempotency_key": idempotency_key,
                "idempotent_replay": False,
                "created_at_utc": now_str,
            }
            conn.execute(
                """
                INSERT INTO idempotency_ledger (idempotency_key, payload_sha256, receipt_json, created_at_utc)
                VALUES (?, ?, ?, ?);
                """,
                (idempotency_key, payload_sha256, canonicalize_jcs(receipt).decode("utf-8"), now_str),
            )
            conn.execute(
                """
                INSERT INTO used_attestation_nonces (nonce, idempotency_key, payload_sha256, expires_at_utc)
                VALUES (?, ?, ?, ?);
                """,
                (att["nonce"], idempotency_key, payload_sha256, att["expires_at_utc"]),
            )
            conn.execute("COMMIT;")
            return receipt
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
        _test_inject_reactivated_justifications: list[tuple[str, list[str], str]] | None = None,
    ) -> dict[str, Any]:
        """Execute Ed25519-authorized ROLLBACK_CHECKPOINT_SWITCH atomically in BEGIN IMMEDIATE."""
        now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
        auth = verify_owner_rollback_request(
            rollback_request=rollback_request,
            keyring=self.owner_keyring,
            now_utc=now,
        )

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")

            # 1. Anti-replay: single-use used_owner_nonces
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

            # 5. Rebuild ActivePath(target) & revalidate slot DAG acyclicity BEFORE commit (M1-F / ATA_M0 §5)
            active_domain_seqs = self._rebuild_projections_for_active_path(
                conn,
                auth.target_event_seq,
                injected_extra_justifications=_test_inject_reactivated_justifications,
            )

            # 6. Append ROLLBACK_CHECKPOINT_SWITCH event (history NEVER deleted!)
            last_global = conn.execute(
                "SELECT event_seq, event_sha256 FROM event_log ORDER BY event_seq DESC LIMIT 1;"
            ).fetchone()
            assert last_global is not None
            new_seq = int(last_global["event_seq"]) + 1
            prev_global_sha = str(last_global["event_sha256"])
            parent_state_sha = str(target_row["event_sha256"])
            new_epoch = cur_epoch + 1
            now_str = format_utc_rfc3339(now)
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
        now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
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
