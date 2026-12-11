"""Consistent Transactional Read-Only SQLite Snapshot Loader (M2-B Phase B4 / M2B-B05).

Private & Proprietary (D-019).
Security & Integrity Distinction (Mission 05 §6):
  1. Opens SQLite strictly read-only (`mode=ro` + `PRAGMA query_only = ON`) — zero DML possible.
  2. Reads `head_pointer` AND all 6 materialized ActivePath projection tables inside a SINGLE
     explicit read transaction (`BEGIN DEFERRED` ... `COMMIT`/`ROLLBACK`) so concurrent WAL
     writers cannot produce a torn read between `head_pointer` and projection rows.
  3. Transactional snapshot consistency is explicitly distinguished from cryptographic projection
     integrity verification (`MemoryWritePolicyEngine.verify_integrity()`), which validates
     materialized projections against the hash-chained `event_log`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from thoth_memory.rfc8785_jcs import loads_strict_json
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    ConflictStatus,
    ConflictType,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    QuarantineState,
    ReliabilityTier,
    SourceStatus,
    ValueDomainType,
)

from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    ConflictRecord,
    EvidenceRecord,
    JustificationRecord,
    PremiseSpec,
    PropositionRecord,
    SnapshotHead,
    SourceRecord,
    _freeze_json_value,
)
from thoth_cognitive.scope import ScopeRecord


def _read_snapshot_within_active_tx(conn: sqlite3.Connection) -> CognitiveGraphSnapshot:
    """Read head_pointer and all 6 projection tables from the ALREADY-STARTED read transaction."""
    head_row = conn.execute(
        "SELECT head_event_seq, head_event_sha256, epoch_id, updated_at_utc FROM head_pointer WHERE id = 1"
    ).fetchone()
    if head_row is None:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "CORRUPT_PROJECTION_STATE",
            "head_pointer row (id=1) is missing from SQLite memory database.",
        )
    head = SnapshotHead(
        head_event_seq=int(head_row[0]),
        head_event_sha256=str(head_row[1]),
        epoch_id=int(head_row[2]),
        updated_at_utc=str(head_row[3]),
    )

    sources: list[SourceRecord] = []
    for row in conn.execute(
        "SELECT source_id, source_type, name, author_or_org, uri_or_location, acquired_at_utc, "
        "license_spdx, content_sha256, independence_group_id, reliability_tier, status "
        "FROM sources ORDER BY source_id ASC"
    ).fetchall():
        sources.append(
            SourceRecord(
                source_id=row[0],
                source_type=row[1],
                name=row[2],
                author_or_org=row[3],
                uri_or_location=row[4],
                acquired_at_utc=row[5],
                license_spdx=row[6],
                content_sha256=row[7],
                independence_group_id=row[8],
                reliability_tier=ReliabilityTier(row[9]),
                status=SourceStatus(row[10]),
            )
        )

    propositions: list[PropositionRecord] = []
    for row in conn.execute(
        "SELECT proposition_key, subject_id, predicate_id, value_domain_type, domain, qualifiers_json, domain_config_json "
        "FROM propositions ORDER BY proposition_key ASC"
    ).fetchall():
        quals = loads_strict_json(row[5])
        dcfg = loads_strict_json(row[6])
        propositions.append(
            PropositionRecord(
                proposition_key=row[0],
                subject_id=row[1],
                predicate_id=row[2],
                value_domain_type=ValueDomainType(row[3]),
                domain=row[4],
                qualifiers=tuple(sorted(quals.items())),
                domain_config=_freeze_json_value(dcfg),
            )
        )

    claims: list[ClaimRecord] = []
    for row in conn.execute(
        "SELECT claim_id, proposition_key, polarity, object_value_json, domain, qualifiers_json, "
        "valid_from, valid_to, origin_source_id, origin_type, quarantine_state, lifecycle_status, event_seq_created "
        "FROM claims ORDER BY claim_id ASC"
    ).fetchall():
        obj_val = _freeze_json_value(loads_strict_json(row[3]))
        quals = loads_strict_json(row[5])
        scope = ScopeRecord.from_raw(domain=row[4], qualifiers=quals, valid_from=row[6], valid_to=row[7])
        claims.append(
            ClaimRecord(
                claim_id=row[0],
                proposition_key=row[1],
                polarity=ClaimPolarity(row[2]),
                object_value=obj_val,
                scope=scope,
                origin_source_id=row[8],
                origin_type=row[9],
                quarantine_state=QuarantineState(row[10]),
                lifecycle_status=ClaimLifecycleStatus(row[11]),
                event_seq_created=int(row[12]),
            )
        )

    evidences: list[EvidenceRecord] = []
    for row in conn.execute(
        "SELECT evidence_id, source_id, stance, claim_id, target_evidence_id, target_justification_id, "
        "evidence_kind, strength_class, domain, qualifiers_json, valid_from, valid_to, method, "
        "excerpt_or_payload_hash, rationale, quarantine_state, intrinsic_status, created_at_utc, event_seq_created "
        "FROM evidences ORDER BY evidence_id ASC"
    ).fetchall():
        quals = loads_strict_json(row[9])
        scope = ScopeRecord.from_raw(domain=row[8], qualifiers=quals, valid_from=row[10], valid_to=row[11])
        evidences.append(
            EvidenceRecord(
                evidence_id=row[0],
                source_id=row[1],
                stance=EvidenceStance(row[2]),
                claim_id=row[3],
                target_evidence_id=row[4],
                target_justification_id=row[5],
                evidence_kind=row[6],
                strength_class=row[7],
                scope=scope,
                method=row[12],
                excerpt_or_payload_hash=row[13],
                rationale=row[14],
                quarantine_state=QuarantineState(row[15]),
                intrinsic_status=IntrinsicEvidenceStatus(row[16]),
                created_at_utc=row[17],
                event_seq_created=int(row[18]),
            )
        )

    justifications: list[JustificationRecord] = []
    for row in conn.execute(
        "SELECT justification_id, target_claim_id, target_proposition_key, inference_id, in_premises_json, "
        "domain, qualifiers_json, valid_from, valid_to, evidence_ids_json, rule_id, rule_version, "
        "intrinsic_status, event_seq_created "
        "FROM justifications ORDER BY justification_id ASC"
    ).fetchall():
        raw_prems = loads_strict_json(row[4])
        prems: list[PremiseSpec] = []
        for rp in raw_prems:
            prems.append(
                PremiseSpec(
                    proposition_key=rp["proposition_key"],
                    target_query_spec=_freeze_json_value(rp["target_query_spec"]),
                    required_polarity=ClaimPolarity(rp["required_polarity"]),
                )
            )
        quals = loads_strict_json(row[6])
        scope = ScopeRecord.from_raw(domain=row[5], qualifiers=quals, valid_from=row[7], valid_to=row[8])
        ev_ids = tuple(sorted(str(x) for x in loads_strict_json(row[9])))
        justifications.append(
            JustificationRecord(
                justification_id=row[0],
                target_claim_id=row[1],
                target_proposition_key=row[2],
                inference_id=row[3],
                in_premises=tuple(prems),
                scope=scope,
                evidence_ids=ev_ids,
                rule_id=row[10],
                rule_version=row[11],
                intrinsic_status=IntrinsicJustificationStatus(row[12]),
                event_seq_created=int(row[13]),
            )
        )

    conflicts: list[ConflictRecord] = []
    for row in conn.execute(
        "SELECT conflict_id, proposition_key, conflicting_claim_ids_json, conflict_type, "
        "overlap_start_utc, overlap_end_utc, status, opened_at_event_seq, resolved_at_event_seq "
        "FROM conflicts ORDER BY conflict_id ASC"
    ).fetchall():
        cids = tuple(sorted(str(x) for x in loads_strict_json(row[2])))
        conflicts.append(
            ConflictRecord(
                conflict_id=row[0],
                proposition_key=row[1],
                conflicting_claim_ids=cids,
                conflict_type=ConflictType(row[3]),
                overlap_start_utc=row[4],
                overlap_end_utc=row[5],
                status=ConflictStatus(row[6]),
                opened_at_event_seq=int(row[7]),
                resolved_at_event_seq=int(row[8]) if row[8] is not None else None,
            )
        )

    return CognitiveGraphSnapshot.build(
        head=head,
        sources=sources,
        propositions=propositions,
        claims=claims,
        evidences=evidences,
        justifications=justifications,
        conflicts=conflicts,
    )


def load_transactional_snapshot(
    db_path: Path | str,
    *,
    busy_timeout_ms: int = 5000,
) -> CognitiveGraphSnapshot:
    """Open SQLite strictly read-only (`mode=ro` + `PRAGMA query_only = ON`) and capture an atomic
    point-in-time snapshot inside a single explicit `BEGIN DEFERRED` read transaction (M2B-B05).
    """
    resolved = Path(db_path).resolve()
    if not resolved.exists():
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "MISSING_MEMORY_DATABASE",
            f"SQLite memory database not found: {resolved}",
        )

    uri = f"file:{resolved.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, isolation_level=None)
    try:
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)};")
        # Single explicit read transaction guarantees WAL MVCC snapshot consistency across all 7 tables
        conn.execute("BEGIN DEFERRED;")
        try:
            snap = _read_snapshot_within_active_tx(conn)
            conn.execute("COMMIT;")
            return snap
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
    except ThothError:
        raise
    except sqlite3.Error as exc:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "SQLITE_SNAPSHOT_READ_FAILED",
            f"Failed to read consistent SQLite snapshot: {exc}",
        ) from exc
    finally:
        conn.close()


def load_snapshot_from_readonly_connection(
    conn: sqlite3.Connection,
    *,
    start_transaction: bool = True,
) -> CognitiveGraphSnapshot:
    """Load consistent snapshot from an existing connection after enforcing `PRAGMA query_only = ON`.

    When `start_transaction=False`, the caller owns the transaction and MUST ALREADY be inside an
    active read transaction (`conn.in_transaction == True`). `PRAGMA query_only = ON` alone does
    not prevent torn reads across projection tables under concurrent WAL writes (DEV7-B03).
    """
    if start_transaction:
        if conn.in_transaction:
            raise ThothError(
                ThothErrorCode.INTEGRITY_500,
                "NESTED_TRANSACTION_FORBIDDEN",
                "Cannot start BEGIN DEFERRED snapshot transaction on a connection already in a transaction.",
            )
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("BEGIN DEFERRED;")
        try:
            snap = _read_snapshot_within_active_tx(conn)
            conn.execute("COMMIT;")
            return snap
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise

    # DEV7-B03: fail-closed if caller invokes start_transaction=False outside an active transaction.
    if not conn.in_transaction:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "MISSING_ACTIVE_READ_TRANSACTION",
            "load_snapshot_from_readonly_connection(start_transaction=False) requires an active "
            "read transaction (conn.in_transaction == True); PRAGMA query_only = ON alone does "
            "not guarantee transactional snapshot consistency.",
        )
    conn.execute("PRAGMA query_only = ON;")
    q_row = conn.execute("PRAGMA query_only;").fetchone()
    if q_row is None or int(q_row[0]) != 1:
        raise ThothError(
            ThothErrorCode.INTEGRITY_500,
            "READONLY_PRAGMA_ENFORCEMENT_FAILED",
            "Failed to enforce PRAGMA query_only = ON on external read connection.",
        )
    return _read_snapshot_within_active_tx(conn)
