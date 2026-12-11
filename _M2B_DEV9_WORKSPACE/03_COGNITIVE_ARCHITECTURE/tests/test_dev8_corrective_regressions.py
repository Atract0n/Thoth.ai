"""Mission 05.1 Corrective Regression Suite (0.7.0.dev8):
  - DEV7-B01: AUTH-01 through AUTH-10 (APPEND_CONFLICT strict binding + E2E M1.2 zero-mutation proofs)
  - DEV7-B02: STR-01 through STR-10 + exhaustive finite structural matrix + positive controls
  - DEV7-B03: SNAP-01 through SNAP-12 (deep recursive immutability, entity integrity, active read tx)
  - DEV7-B04: WPLUS-FAST / WPLUS-PAIR / WPLUS-NONE / WPLUS-BOUNDARY real heap/cell telemetry & parity
  - C-01: Conflict multiplicity len(open_conflict_ids) in {0, 1, 2, 5} across all 144 classes
  - C-02: INF-T08 genuinely distinct topological orders + full DAG state comparison against oracle
  - C-03: Independent raw-Fraction interval primitive oracle parity
  - C-04: Honest RSS measurement (Windows ctypes fix or explicit null + reason, never fake 0.0)

Private & Proprietary (D-019).
"""

from __future__ import annotations

import itertools
import random
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from thoth_cognitive.decision_status_table import (
    ALLOWED_SLOT_STATES_BY_DOMAIN,
    CONFLICTING_SLOT_STATES,
    compute_decision_status,
    validate_slice_structural_invariants,
)
from thoth_cognitive.domain_fde_bridge import EffectiveAssertion, evaluate_domain_slot
from thoth_cognitive.engine import ThothCognitiveEngine, evaluate_operation_write_authorization
from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    ConflictRecord,
    EvidenceRecord,
    JustificationRecord,
    OperationTelemetry,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    SnapshotHead,
    SourceRecord,
)
from thoth_cognitive.memory_snapshot import load_snapshot_from_readonly_connection
from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph, evaluate_slice_on_dag
from thoth_cognitive.propkey_v1 import compute_canonical_conflict_id, make_propkey_v1
from thoth_cognitive.rational_intervals import RationalIntervalExact
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.witness_fde_1d import (
    ClaimInterval,
    canonical_neg_aff_witness,
    canonical_pos_witness_nlogn,
    evaluate_numeric_interval_fde,
    greedy_neg_cover_mlogm,
)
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
from thoth_memory.write_policy import MemoryWritePolicyEngine
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    ConflictStatus,
    ConflictType,
    DecisionStatus,
    EvidenceStance,
    FdeValue,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    OverallDecisionStatus,
    QuarantineState,
    ReliabilityTier,
    SlotConsistencyStatus,
    SourceStatus,
    ValueDomainType,
)

from oracles.brute_force_1d import oracle_brute_neg_cover_1d, oracle_brute_subsets_1d
from oracles.brute_force_dag import oracle_brute_fixed_point_dag
from oracles.independent_interval_ref import (
    independent_brute_neg_cover,
    independent_brute_pos_and_neg_aff,
    raw_intersect,
    raw_subset_of,
    raw_subtract,
)


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
pytestmark = pytest.mark.m2b_dev8
T0 = "2026-01-01T18:00:00.000Z"
T1 = "2026-01-01T19:00:00.000Z"
T2 = "2026-01-01T20:00:00.000Z"


def _sc(vfrom: str = T0, vto: str | None = T2) -> ScopeRecord:
    return ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=vfrom, valid_to=vto)


def _src(sid: str = "s1", tier: ReliabilityTier = ReliabilityTier.TIER_1_VERIFIED_PRIMARY) -> SourceRecord:
    return SourceRecord(
        source_id=sid, source_type="primary", name=sid, author_or_org="THOTH",
        uri_or_location=f"local://{sid}", acquired_at_utc=T0, license_spdx="PROPRIETARY",
        content_sha256="a" * 64, independence_group_id=f"ig-{sid}",
        reliability_tier=tier, status=SourceStatus.ACTIVE,
    )


def _prop(subj: str, pred: str, dt: ValueDomainType = ValueDomainType.BOOLEAN, cfg: dict[str, Any] | None = None) -> PropositionRecord:
    pk = make_propkey_v1(domain_type=dt, subject_id=subj, predicate_id=pred, domain="ops", qualifiers={})
    return PropositionRecord(
        proposition_key=pk, subject_id=subj, predicate_id=pred,
        value_domain_type=dt, domain="ops", qualifiers=(), domain_config=cfg or {},
    )


def _claim(cid: str, prop: PropositionRecord, *, pol: ClaimPolarity = ClaimPolarity.AFFIRM, val: Any = True, src: str = "s1", q: QuarantineState = QuarantineState.NONE, sc: ScopeRecord | None = None) -> ClaimRecord:
    return ClaimRecord(
        claim_id=cid, proposition_key=prop.proposition_key, polarity=pol, object_value=val,
        scope=sc or _sc(), origin_source_id=src, origin_type="sensor",
        quarantine_state=q, lifecycle_status=ClaimLifecycleStatus.ACTIVE, event_seq_created=1,
    )


def _ev(eid: str, src: str = "s1", *, stance: EvidenceStance = EvidenceStance.SUPPORTS, claim_id: str | None = None, target_ev: str | None = None, target_just: str | None = None, sc: ScopeRecord | None = None) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=eid, source_id=src, stance=stance, claim_id=claim_id,
        target_evidence_id=target_ev, target_justification_id=target_just,
        evidence_kind="telemetry", strength_class="HIGH", scope=sc or _sc(),
        method="direct", excerpt_or_payload_hash="b" * 64, rationale="dev8",
        quarantine_state=QuarantineState.NONE, intrinsic_status=IntrinsicEvidenceStatus.ASSERTED_ACTIVE,
        created_at_utc=T0, event_seq_created=1,
    )


def _make_mem(tmp_path: Path):
    db_path = tmp_path / "dev8_auth.sqlite"
    hmac_key = HmacKeyRecord("hk-dev8", b"D" * 32, NOW - timedelta(days=1), NOW + timedelta(days=30))
    priv, _ = generate_ephemeral_ed25519_keypair()
    owner_kr = OwnerPublicKeyring([OwnerPublicKeyRecord("ok-dev8", priv.public_key(), NOW - timedelta(days=1), NOW + timedelta(days=30))])
    mem = MemoryWritePolicyEngine(db_path, hmac_keyring=HmacKeyring([hmac_key]), owner_keyring=owner_kr, clock_fn=lambda: NOW)
    return db_path, mem, hmac_key, priv


def _seed(mem: MemoryWritePolicyEngine, key: HmacKeyRecord, idx: int, op: str, payload: dict[str, Any]):
    head = mem.get_head()
    digest = compute_canonical_write_digest(contract_version="0.7.0-draft", target_layer="SEMANTIC", operation=op, payload=payload)
    att = sign_decision_attestation(
        key=key, validation_decision_id=f"vd-s-{idx}", request_id=f"req-s-{idx}", idempotency_key=f"idem-s-{idx}",
        nonce=f"nonce-seed-{idx:05d}", target_layer="SEMANTIC", semantic_write_permitted=True,
        observed_head_event_seq=head["head_event_seq"], observed_head_event_sha256=head["head_event_sha256"],
        canonical_payload_sha256=digest, issued_at_utc=NOW, ttl_seconds=30,
    )
    return mem.execute_semantic_write(
        request_id=f"req-s-{idx}", idempotency_key=f"idem-s-{idx}", target_layer="SEMANTIC",
        operation=op, payload=payload, decision_attestation=att, contract_version="0.7.0-draft", now_utc=NOW,
    )


def _sqlite_audit_fingerprint(db_path: Path) -> tuple[int, int, int, int, int]:
    conn = sqlite3.connect(db_path)
    try:
        ev_n = conn.execute("SELECT COUNT(*) FROM event_log").fetchone()[0]
        id_n = conn.execute("SELECT COUNT(*) FROM idempotency_ledger").fetchone()[0]
        no_n = conn.execute("SELECT COUNT(*) FROM used_attestation_nonces").fetchone()[0]
        cf_n = conn.execute("SELECT COUNT(*) FROM conflicts").fetchone()[0]
        head_seq = conn.execute("SELECT head_event_seq FROM head_pointer WHERE id = 1").fetchone()[0]
        return (ev_n, id_n, no_n, cf_n, head_seq)
    finally:
        conn.close()


# ===========================================================================
# DEV7-B01 — APPEND_CONFLICT Strict Binding (AUTH-01 through AUTH-10)
# ===========================================================================


def _setup_conflict_db(tmp_path: Path):
    db_path, mem, hk, priv = _make_mem(tmp_path)
    _seed(mem, hk, 1, "REGISTER_SOURCE", {"source_id": "s1", "source_type": "primary", "name": "S1", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
    _seed(mem, hk, 2, "REGISTER_SOURCE", {"source_id": "sq", "source_type": "neural", "name": "SQ", "author_or_org": "THOTH", "uri_or_location": "local://sq", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "b" * 64, "independence_group_id": "ig-q", "reliability_tier": "TIER_0_PROPOSAL_QUARANTINE", "status": "ACTIVE"})

    pk_a = make_propkey_v1(domain_type="BOOLEAN", subject_id="PropA", predicate_id="is_ok", domain="ops", qualifiers={})
    pk_b = make_propkey_v1(domain_type="BOOLEAN", subject_id="PropB", predicate_id="is_ok", domain="ops", qualifiers={})

    # PropA: conflicting c1 (AFFIRM) vs c2 (NEGATE) on [T0, T1) + extra non-conflicting c3 (AFFIRM) on PropA
    _seed(mem, hk, 3, "APPEND_CLAIM", {"claim_id": "c1", "proposition_key": pk_a, "subject_id": "PropA", "predicate_id": "is_ok", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _seed(mem, hk, 4, "APPEND_CLAIM", {"claim_id": "c2", "proposition_key": pk_a, "subject_id": "PropA", "predicate_id": "is_ok", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "NEGATE", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _seed(mem, hk, 5, "APPEND_CLAIM", {"claim_id": "c3_unbacked", "proposition_key": pk_a, "subject_id": "PropA", "predicate_id": "is_ok", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _seed(mem, hk, 6, "APPEND_EVIDENCE", {"evidence_id": "e1", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c1", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2}, "method": "direct", "excerpt_or_payload_hash": "c" * 64, "rationale": "aff", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})
    _seed(mem, hk, 7, "APPEND_EVIDENCE", {"evidence_id": "e2", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "c2", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T1}, "method": "direct", "excerpt_or_payload_hash": "d" * 64, "rationale": "neg", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})

    # PropB: clean SUSTAINED proposition (no conflict!)
    _seed(mem, hk, 8, "APPEND_CLAIM", {"claim_id": "cb1", "proposition_key": pk_b, "subject_id": "PropB", "predicate_id": "is_ok", "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"})
    _seed(mem, hk, 9, "APPEND_EVIDENCE", {"evidence_id": "eb1", "source_id": "s1", "stance": "SUPPORTS", "claim_id": "cb1", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2}, "method": "direct", "excerpt_or_payload_hash": "e" * 64, "rationale": "clean", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0})

    cf_id_a = compute_canonical_conflict_id(pk_a, "DIRECT_POLARITY", ["c1", "c2"], T0, T1)
    return db_path, mem, hk, priv, pk_a, pk_b, cf_id_a


def test_dev8_b01_auth_01_to_auth_10_append_conflict_binding(tmp_path: Path):
    """DEV7-B01: Complete AUTH-01..AUTH-10 verification against real M1.2 MemoryWritePolicyEngine."""
    db_path, mem, hk, _, pk_a, pk_b, cf_id_a = _setup_conflict_db(tmp_path)
    cog = ThothCognitiveEngine()
    snap = cog.load_snapshot(db_path)

    valid_payload_a = {
        "conflict_id": cf_id_a,
        "proposition_key": pk_a,
        "conflicting_claim_ids": ["c1", "c2"],
        "conflict_type": "DIRECT_POLARITY",
        "overlap_interval": {"start_utc": T0, "end_utc": T1},
        "status": "OPEN",
    }

    # --- AUTH-02..AUTH-07: All 6 forged/mismatched APPEND_CONFLICT scenarios MUST BE DENIED with ZERO SQLite mutation! ---
    fp_before = _sqlite_audit_fingerprint(db_path)

    # AUTH-02: Query PropA (conflicting), payload targets PropB!
    forged_b_id = compute_canonical_conflict_id(pk_b, "DIRECT_POLARITY", ["cb1"], T0, T1)
    neg_cases = [
        ("AUTH-02-wrong-prop", pk_a, T0, T1, {"conflict_id": forged_b_id, "proposition_key": pk_b, "conflicting_claim_ids": ["cb1"], "conflict_type": "DIRECT_POLARITY", "overlap_interval": {"start_utc": T0, "end_utc": T1}, "status": "OPEN"}),
        ("AUTH-03-undetected-id", pk_a, T0, T1, {**valid_payload_a, "conflict_id": "cf1:" + "f" * 64}),
        ("AUTH-04-wrong-claims", pk_a, T0, T1, {**valid_payload_a, "conflicting_claim_ids": ["c1", "c3_unbacked"]}),
        ("AUTH-05-tampered-type", pk_a, T0, T1, {**valid_payload_a, "conflict_type": "EXCLUSIVE_VALUE_MISMATCH"}),
        ("AUTH-06-tampered-interval", pk_a, T0, T1, {**valid_payload_a, "overlap_interval": {"start_utc": T0, "end_utc": T2}}),
        ("AUTH-07-no-conflict-query", pk_b, T0, T1, valid_payload_a),
    ]
    for tag, q_pk, q_s, q_e, pl in neg_cases:
        resp, frozen_pl, auth = cog.evaluate_and_attest_write(
            snapshot=snap, proposition_key=q_pk, query_start_utc=q_s, query_end_utc=q_e,
            operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=pl,
            hmac_key=hk, request_id=f"req-{tag}", idempotency_key=f"idem-{tag}", nonce=f"nonce-{tag}",
            query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
        )
        assert auth.semantic_write_permitted is False, f"{tag} MUST be denied, got {auth}"
        assert resp.payload.decision_attestation.semantic_write_permitted is False
        with pytest.raises(ThothError):
            mem.execute_semantic_write(
                request_id=f"req-{tag}", idempotency_key=f"idem-{tag}", target_layer="SEMANTIC",
                operation="APPEND_CONFLICT", payload=frozen_pl,
                decision_attestation=resp.payload.decision_attestation.model_dump(mode="json"),
                contract_version="0.7.0-draft", now_utc=NOW,
            )
    assert _sqlite_audit_fingerprint(db_path) == fp_before  # ZERO SQLite mutation!

    # AUTH-09: Payload modified AFTER valid attestation -> M1.2 rejects fail-closed with ZERO mutation!
    resp_ok9, frozen_9, auth_9 = cog.evaluate_and_attest_write(
        snapshot=snap, proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=valid_payload_a,
        hmac_key=hk, request_id="req-AUTH-09", idempotency_key="idem-AUTH-09", nonce="nonce-AUTH-09",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert auth_9.semantic_write_permitted is True
    tampered_after = dict(frozen_9)
    tampered_after["overlap_interval"] = {"start_utc": T0, "end_utc": T2}
    with pytest.raises(ThothError) as exc_9:
        mem.execute_semantic_write(
            request_id="req-AUTH-09", idempotency_key="idem-AUTH-09", target_layer="SEMANTIC",
            operation="APPEND_CONFLICT", payload=tampered_after,
            decision_attestation=resp_ok9.payload.decision_attestation.model_dump(mode="json"),
            contract_version="0.7.0-draft", now_utc=NOW,
        )
    assert exc_9.value.code in (ThothErrorCode.AUTH_401, ThothErrorCode.POLICY_403)
    assert _sqlite_audit_fingerprint(db_path) == fp_before

    # AUTH-10: Head changes AFTER attestation -> M1.2 rejects 409 STALE_HEAD with ZERO mutation!
    resp_ok10, frozen_10, auth_10 = cog.evaluate_and_attest_write(
        snapshot=snap, proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=valid_payload_a,
        hmac_key=hk, request_id="req-AUTH-10", idempotency_key="idem-AUTH-10", nonce="nonce-AUTH-10",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert auth_10.semantic_write_permitted is True
    # Advance head with a valid source registration so AUTH-10 tests stale-head 409 cleanly
    _seed(mem, hk, 10, "REGISTER_SOURCE", {"source_id": "s_head_adv", "source_type": "primary", "name": "HeadAdv", "author_or_org": "THOTH", "uri_or_location": "local://head_adv", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "c" * 64, "independence_group_id": "ig-adv", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
    fp_after_adv = _sqlite_audit_fingerprint(db_path)
    with pytest.raises(ThothError) as exc_10:
        mem.execute_semantic_write(
            request_id="req-AUTH-10", idempotency_key="idem-AUTH-10", target_layer="SEMANTIC",
            operation="APPEND_CONFLICT", payload=frozen_10,
            decision_attestation=resp_ok10.payload.decision_attestation.model_dump(mode="json"),
            contract_version="0.7.0-draft", now_utc=NOW,
        )
    assert exc_10.value.code == ThothErrorCode.CONFLICT_409
    assert _sqlite_audit_fingerprint(db_path) == fp_after_adv

    # AUTH-08: Legitimate conflict (c1, c2) coexisting with an unverified quarantined proposal `cq_quar`
    # on the SAME proposition slot (M1.2 SEMANTIC forbids persisting quarantined claims directly, so we
    # evaluate a snapshot augmented with `cq_quar` + Tier-0 source `sq`):
    #   (a) Precedence preserves ABSTAINED_UNRESOLVED_CONFLICT (quarantine NEVER hides conflict);
    #   (b) APPEND_CONFLICT referencing quarantined claim `cq_quar` is DENIED;
    #   (c) APPEND_CONFLICT for exact legitimate (c1, c2) conflict is AUTHORIZED even alongside quarantine!
    base_snap_after = cog.load_snapshot(db_path)
    extra_srcs = [] if "sq" in base_snap_after.sources else [_src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)]
    cq_rec = ClaimRecord(
        claim_id="cq_quar", proposition_key=pk_a, polarity=ClaimPolarity.AFFIRM, object_value=True,
        scope=_sc(T0, T1), origin_source_id="sq", origin_type="neural_proposal",
        quarantine_state=QuarantineState.UNVERIFIED_PROPOSAL, lifecycle_status=ClaimLifecycleStatus.ACTIVE,
        event_seq_created=base_snap_after.head.head_event_seq,
    )
    snap_q = CognitiveGraphSnapshot.build(
        head=base_snap_after.head,
        sources=[*base_snap_after.sources.values(), *extra_srcs],
        propositions=list(base_snap_after.propositions.values()),
        claims=[*base_snap_after.claims.values(), cq_rec],
        evidences=list(base_snap_after.evidences.values()),
        justifications=list(base_snap_after.justifications.values()),
        conflicts=list(base_snap_after.conflicts.values()),
    )
    bad_q_cf = {
        "conflict_id": compute_canonical_conflict_id(pk_a, "DIRECT_POLARITY", ["c2", "cq_quar"], T0, T1),
        "proposition_key": pk_a, "conflicting_claim_ids": ["c2", "cq_quar"],
        "conflict_type": "DIRECT_POLARITY", "overlap_interval": {"start_utc": T0, "end_utc": T1}, "status": "OPEN",
    }
    resp_q_bad, _, auth_q_bad = cog.evaluate_and_attest_write(
        snapshot=snap_q, proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=bad_q_cf,
        hmac_key=hk, request_id="req-AUTH-08-bad", idempotency_key="idem-AUTH-08-bad", nonce="nonce-AUTH-08-bad",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert resp_q_bad.payload.query_decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert auth_q_bad.semantic_write_permitted is False

    resp_q_ok, _, auth_q_ok = cog.evaluate_and_attest_write(
        snapshot=snap_q, proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=valid_payload_a,
        hmac_key=hk, request_id="req-AUTH-08-ok", idempotency_key="idem-AUTH-08-ok", nonce="nonce-AUTH-08-ok",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert resp_q_ok.payload.query_decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert auth_q_ok.semantic_write_permitted is True

    # AUTH-01: Exact matching legitimate conflict on live SQLite snapshot is authorized and persisted end-to-end by M1.2!
    resp_a1, frozen_a1, auth_a1 = cog.evaluate_and_attest_write(
        snapshot=base_snap_after, proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=valid_payload_a,
        hmac_key=hk, request_id="req-AUTH-01", idempotency_key="idem-AUTH-01", nonce="nonce-AUTH-01",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    assert resp_a1.payload.query_decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert auth_a1.semantic_write_permitted is True
    receipt = mem.execute_semantic_write(
        request_id="req-AUTH-01", idempotency_key="idem-AUTH-01", target_layer="SEMANTIC",
        operation="APPEND_CONFLICT", payload=frozen_a1,
        decision_attestation=resp_a1.payload.decision_attestation.model_dump(mode="json"),
        contract_version="0.7.0-draft", now_utc=NOW,
    )
    assert receipt["status"] == "OK"


# ===========================================================================
# DEV7-B02 + C-01 — Complete Structural Validator (STR-01..STR-10 + Matrix)
# ===========================================================================


def test_dev8_b02_str_01_to_str_10_impossible_states_rejected():
    """DEV7-B02: All 10 mandatory impossible states STR-01..STR-10 raise THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE."""
    pt_wire = [{"low_exact": "15/1", "low_closed": True, "high_exact": "15/1", "high_closed": True, "unit_si": "K"}]
    cf = ["cf1:" + "a" * 64]

    impossible_cases = [
        ("STR-01", ValueDomainType.NUMERIC_INTERVAL, FdeValue.T, QuarantineState.NONE, [], SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION, []),
        ("STR-02", ValueDomainType.NUMERIC_INTERVAL, FdeValue.F, QuarantineState.NONE, cf, SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS, pt_wire),
        ("STR-03", ValueDomainType.NUMERIC_INTERVAL, FdeValue.N, QuarantineState.NONE, cf, SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS, []),
        ("STR-04", ValueDomainType.NUMERIC_INTERVAL, FdeValue.B, QuarantineState.NONE, cf, SlotConsistencyStatus.UNASSIGNED, pt_wire),
        ("STR-05", ValueDomainType.EXCLUSIVE_ENUM, FdeValue.N, QuarantineState.NONE, [], SlotConsistencyStatus.CONSISTENT_UNIQUE, None),
        ("STR-06", ValueDomainType.BOOLEAN, FdeValue.T, QuarantineState.NONE, [], SlotConsistencyStatus.CONSISTENT_UNIQUE, pt_wire),
        ("STR-07", ValueDomainType.FREE_TEXT, FdeValue.F, QuarantineState.NONE, [], SlotConsistencyStatus.NEGATIONS_ONLY, None),
        ("STR-08", ValueDomainType.EXCLUSIVE_ENUM, FdeValue.B, QuarantineState.NONE, [], SlotConsistencyStatus.CONFLICTING_VALUES, None),
        ("STR-09", ValueDomainType.BOOLEAN, FdeValue.T, QuarantineState.NONE, cf, SlotConsistencyStatus.CONSISTENT_UNIQUE, None),
        ("STR-10", ValueDomainType.NUMERIC_INTERVAL, FdeValue.N, QuarantineState.NONE, [], SlotConsistencyStatus.NEGATIONS_ONLY, []),
    ]
    for cid, dt, fde, q, cfs, st, fr in impossible_cases:
        with pytest.raises(ThothError, match="INCONSISTENT_SLICE_STATE") as exc:
            validate_slice_structural_invariants(
                value_domain_type=dt, raw_fde_value=fde, quarantine_state=q,
                open_conflict_ids=cfs, slot_consistency_status=st, feasible_region_exact=fr,
            )
        assert exc.value.code == ThothErrorCode.INTEGRITY_500, f"{cid} failed code check"
        assert exc.value.reason == "INCONSISTENT_SLICE_STATE", f"{cid} failed reason check"


def test_dev8_b02_exhaustive_finite_matrix_and_positive_non_b_conflict_controls():
    """DEV7-B02: Classify EVERY (domain x status x fde x quarantine x has_conflict x region_class) + positive semantic controls."""
    pt_wire = [{"low_exact": "15/1", "low_closed": True, "high_exact": "15/1", "high_closed": True, "unit_si": "K"}]
    cf = ["cf1:" + "b" * 64]

    # Exact REV7.1 §4.2.1 allowed FDE set per (domain, slot_consistency_status)
    expected_allowed_fde: dict[tuple[ValueDomainType, SlotConsistencyStatus], set[FdeValue]] = {
        (ValueDomainType.BOOLEAN, SlotConsistencyStatus.UNASSIGNED): {FdeValue.N},
        (ValueDomainType.BOOLEAN, SlotConsistencyStatus.CONSISTENT_UNIQUE): {FdeValue.T},
        (ValueDomainType.BOOLEAN, SlotConsistencyStatus.REFUTED_ONLY): {FdeValue.F},
        (ValueDomainType.BOOLEAN, SlotConsistencyStatus.CONFLICTING_VALUES): {FdeValue.B},
        (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.UNASSIGNED): {FdeValue.N},
        (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.CONSISTENT_UNIQUE): {FdeValue.T},
        (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.REFUTED_ONLY): {FdeValue.F},
        (ValueDomainType.FREE_TEXT, SlotConsistencyStatus.CONFLICTING_VALUES): {FdeValue.B},
        (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.UNASSIGNED): {FdeValue.N},
        (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.CONSISTENT_UNIQUE): {FdeValue.T, FdeValue.F},
        (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.REFUTED_ONLY): {FdeValue.F, FdeValue.N},
        (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS): {FdeValue.F},
        (ValueDomainType.EXCLUSIVE_ENUM, SlotConsistencyStatus.CONFLICTING_VALUES): {FdeValue.F, FdeValue.B},
        (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.UNASSIGNED): {FdeValue.N},
        (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.NEGATIONS_ONLY): {FdeValue.F, FdeValue.N},
        (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.CONSISTENT_FEASIBLE_REGION): {FdeValue.T, FdeValue.F, FdeValue.N},
        (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.DOMAIN_EXHAUSTED_BY_NEGATIONS): {FdeValue.F},
        (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS): {FdeValue.T, FdeValue.F, FdeValue.B, FdeValue.N},
        (ValueDomainType.NUMERIC_INTERVAL, SlotConsistencyStatus.CONFLICTING_INTERVAL_NEGATION): {FdeValue.T, FdeValue.F, FdeValue.B, FdeValue.N},
    }

    region_classes = [("NONE", None), ("EMPTY", []), ("NONEMPTY", pt_wire)]
    allowed_count = 0
    rejected_count = 0

    for dt, st, fde, q, has_cf, (r_cls, fr) in itertools.product(
        ValueDomainType, SlotConsistencyStatus, FdeValue, QuarantineState, (False, True), region_classes
    ):
        is_allowed = True
        if st not in ALLOWED_SLOT_STATES_BY_DOMAIN[dt]:
            is_allowed = False
        elif dt == ValueDomainType.NUMERIC_INTERVAL:
            if r_cls == "NONE":
                is_allowed = False
            elif st in CONFLICTING_SLOT_STATES and r_cls != "EMPTY":
                is_allowed = False
            elif st not in CONFLICTING_SLOT_STATES and r_cls != "NONEMPTY":
                is_allowed = False
        else:
            if r_cls != "NONE":
                is_allowed = False

        if is_allowed:
            if (st in CONFLICTING_SLOT_STATES) != has_cf:
                is_allowed = False
            elif fde not in expected_allowed_fde[(dt, st)]:
                is_allowed = False

        if is_allowed:
            validate_slice_structural_invariants(
                value_domain_type=dt, raw_fde_value=fde, quarantine_state=q,
                open_conflict_ids=cf if has_cf else [], slot_consistency_status=st, feasible_region_exact=fr,
            )
            allowed_count += 1
        else:
            with pytest.raises(ThothError) as exc:
                validate_slice_structural_invariants(
                    value_domain_type=dt, raw_fde_value=fde, quarantine_state=q,
                    open_conflict_ids=cf if has_cf else [], slot_consistency_status=st, feasible_region_exact=fr,
                )
            assert exc.value.code == ThothErrorCode.INTEGRITY_500 and exc.value.reason == "INCONSISTENT_SLICE_STATE"
            rejected_count += 1

    assert allowed_count + rejected_count == 4 * 9 * 4 * 2 * 2 * 3

    # Positive semantic fixtures proving legitimate conflicting slots with FDE != B (F, T, N)!
    sl_iv = QueryIntervalRecord.from_utc(T0, T2)
    p_enum = _prop("PosCtrl", "col", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["red", "blue", "green"]})
    # Conflict red vs blue, query green -> FDE F + CONFLICTING_VALUES!
    ev_e = evaluate_domain_slot(
        proposition=p_enum,
        assertions=[EffectiveAssertion("c1", ClaimPolarity.AFFIRM, "red"), EffectiveAssertion("c2", ClaimPolarity.AFFIRM, "blue")],
        query_target=QueryTargetSpec.for_enum_value("green"),
        slice_interval=sl_iv,
    )
    assert ev_e.raw_fde_value == FdeValue.F and ev_e.slot_consistency_status == SlotConsistencyStatus.CONFLICTING_VALUES
    validate_slice_structural_invariants(
        value_domain_type=ValueDomainType.EXCLUSIVE_ENUM, raw_fde_value=ev_e.raw_fde_value,
        quarantine_state=QuarantineState.NONE, open_conflict_ids=ev_e.open_conflict_ids,
        slot_consistency_status=ev_e.slot_consistency_status, feasible_region_exact=None,
    )

    # Numeric disjoint affirms [10,20] vs [30,40]: query [50,60]->F, [0,100]->T, [15,35]->N!
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}
    p_num = _prop("PosCtrl", "temp", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
    iv = lambda a, b: {"low_exact": f"{a}/1", "low_closed": True, "high_exact": f"{b}/1", "high_closed": True, "unit_si": "K"}
    for q_lo, q_hi, exp_fde in ((50, 60, FdeValue.F), (0, 100, FdeValue.T), (15, 35, FdeValue.N), (10, 20, FdeValue.B)):
        ev_n = evaluate_domain_slot(
            proposition=p_num,
            assertions=[EffectiveAssertion("a1", ClaimPolarity.AFFIRM, iv(10, 20)), EffectiveAssertion("a2", ClaimPolarity.AFFIRM, iv(30, 40))],
            query_target=QueryTargetSpec.for_numeric_interval_wire(iv(q_lo, q_hi)),
            slice_interval=sl_iv,
        )
        assert ev_n.raw_fde_value == exp_fde and ev_n.slot_consistency_status == SlotConsistencyStatus.CONFLICTING_AFFIRM_INTERVALS
        validate_slice_structural_invariants(
            value_domain_type=ValueDomainType.NUMERIC_INTERVAL, raw_fde_value=ev_n.raw_fde_value,
            quarantine_state=QuarantineState.NONE, open_conflict_ids=ev_n.open_conflict_ids,
            slot_consistency_status=ev_n.slot_consistency_status,
            feasible_region_exact=[x.to_wire() for x in (ev_n.feasible_region_exact or ())],
        )


def test_dev8_c01_conflict_multiplicity_0_1_2_5_across_all_144_classes():
    """C-01: Explicit conflict multiplicity len(open_conflict_ids) in {0, 1, 2, 5} over all 4x2x9x4 combinations."""
    for fde in FdeValue:
        for q in QuarantineState:
            for st in SlotConsistencyStatus:
                for mult in (0, 1, 2, 5):
                    cfs = tuple(f"cf1:{i:064x}" for i in range(mult))
                    ds = compute_decision_status(
                        raw_fde_value=fde, quarantine_state=q, open_conflict_ids=cfs, slot_consistency_status=st,
                    )
                    if fde == FdeValue.B or mult > 0 or st in CONFLICTING_SLOT_STATES:
                        assert ds == DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
                    elif fde == FdeValue.T:
                        assert ds == DecisionStatus.SUSTAINED
                    elif fde == FdeValue.F:
                        assert ds == DecisionStatus.CONTESTED
                    elif q == QuarantineState.UNVERIFIED_PROPOSAL:
                        assert ds == DecisionStatus.QUARANTINED_PROPOSAL
                    else:
                        assert ds == DecisionStatus.ABSTAINED_INSUFFICIENT_EVIDENCE


# ===========================================================================
# DEV7-B03 — Deep Immutability, Entity Integrity & Transactional Snapshot (SNAP-01..SNAP-12)
# ===========================================================================


def test_dev8_b03_snap_01_to_snap_06_deep_immutability_and_entity_integrity():
    """DEV7-B03: SNAP-01..SNAP-06 deep recursive immutability + duplicate ID & referential integrity."""
    src = _src("s1")
    allowed = ["red", "blue"]
    nested_cfg = {"allowed_values": allowed, "meta": {"tags": ["v1"]}}
    p_enum = _prop("Immut", "color", ValueDomainType.EXCLUSIVE_ENUM, nested_cfg)
    u_dict = {"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}
    p_num = _prop("Immut", "temp", ValueDomainType.NUMERIC_INTERVAL, {"u_pred": dict(u_dict)})
    c_num = _claim("c_num", p_num, val=u_dict)
    prem_spec_dict = {"interval": {"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"}}
    prem = PremiseSpec(p_num.proposition_key, prem_spec_dict, ClaimPolarity.AFFIRM)
    p_tgt = _prop("Immut", "ok")
    c_tgt = _claim("c_tgt", p_tgt)
    j = JustificationRecord(
        justification_id="j1", target_claim_id="c_tgt", target_proposition_key=p_tgt.proposition_key,
        inference_id="inf-1", in_premises=(prem,), scope=_sc(), evidence_ids=(),
        rule_id="r1", rule_version="1.0.0", intrinsic_status=IntrinsicJustificationStatus.ASSERTED_ACTIVE, event_seq_created=1,
    )
    snap = CognitiveGraphSnapshot.build(
        head=SnapshotHead(1, "0" * 64, 1, T0),
        sources=[src], propositions=[p_enum, p_num, p_tgt], claims=[c_num, c_tgt], evidences=[], justifications=[j], conflicts=[],
    )

    # SNAP-01: Mutate original list inside domain_config -> snapshot UNCHANGED!
    allowed.append("green")
    nested_cfg["meta"]["tags"].append("mutated")
    assert snap.propositions[p_enum.proposition_key].domain_config["allowed_values"] == ("red", "blue")
    assert snap.propositions[p_enum.proposition_key].domain_config["meta"]["tags"] == ("v1",)

    # SNAP-02: Mutate original nested JSON object_value -> snapshot UNCHANGED!
    u_dict["high_exact"] = "999/1"
    assert snap.claims["c_num"].object_value["high_exact"] == "20/1"

    # SNAP-03: Attempting to mutate internal snapshot entity or mapping raises TypeError / AttributeError!
    with pytest.raises((TypeError, AttributeError)):
        snap.propositions[p_enum.proposition_key].domain_config["allowed_values"] = ("hack",)  # type: ignore[index]
    with pytest.raises((TypeError, AttributeError)):
        snap.claims["c_num"].object_value["high_exact"] = "888/1"  # type: ignore[index]
    with pytest.raises((TypeError, AttributeError)):
        snap.propositions[p_enum.proposition_key].subject_id = "tampered"  # type: ignore[misc]

    # SNAP-04: Mutate original PremiseSpec dict -> snapshot UNCHANGED!
    prem_spec_dict["interval"]["low_exact"] = "999/1"
    assert snap.justifications["j1"].in_premises[0].target_query_spec["interval"]["low_exact"] == "10/1"

    # SNAP-05: Duplicate entity IDs in different orders rejected!
    with pytest.raises(ThothError) as e_dup_s:
        CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_src("s1"), _src("s1")], propositions=[], claims=[], evidences=[], justifications=[])
    assert e_dup_s.value.code == ThothErrorCode.INTEGRITY_500

    with pytest.raises(ThothError) as e_dup_c:
        CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[src], propositions=[p_tgt], claims=[_claim("c1", p_tgt), _claim("c1", p_tgt, pol=ClaimPolarity.NEGATE)], evidences=[], justifications=[])
    assert e_dup_c.value.code == ThothErrorCode.INTEGRITY_500

    # SNAP-06: Missing mandatory references rejected!
    with pytest.raises(ThothError) as e_ref_p:
        CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[src], propositions=[], claims=[c_tgt], evidences=[], justifications=[])
    assert e_ref_p.value.code == ThothErrorCode.INTEGRITY_500

    with pytest.raises(ThothError) as e_ref_s:
        CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[], propositions=[p_tgt], claims=[c_tgt], evidences=[], justifications=[])
    assert e_ref_s.value.code == ThothErrorCode.INTEGRITY_500

    with pytest.raises(ThothError) as e_ref_ev:
        CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[src], propositions=[p_tgt], claims=[c_tgt], evidences=[_ev("e1", "s1", claim_id="missing_claim")], justifications=[])
    assert e_ref_ev.value.code == ThothErrorCode.INTEGRITY_500


def test_dev8_b03_snap_07_to_snap_12_transactional_snapshot_wal_rollback_and_attestation(tmp_path: Path):
    """DEV7-B03: SNAP-07..SNAP-12 active read tx requirement, caller ownership, WAL concurrency, rollback, backup & mutation invariance."""
    db_path, mem, hk, owner_priv, pk_a, _, cf_id_a = _setup_conflict_db(tmp_path)
    cog = ThothCognitiveEngine()

    # SNAP-07: start_transaction=False in autocommit mode MUST BE REJECTED!
    ro = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True, isolation_level=None)
    try:
        ro.execute("PRAGMA query_only = ON;")
        assert ro.in_transaction is False
        with pytest.raises(ThothError) as exc_auto:
            load_snapshot_from_readonly_connection(ro, start_transaction=False)
        assert exc_auto.value.code == ThothErrorCode.INTEGRITY_500

        # SNAP-08 & SNAP-09: Active external BEGIN DEFERRED tx accepted, stays open (caller owns tx), and isolates concurrent WAL write!
        ro.execute("BEGIN DEFERRED;")
        assert ro.in_transaction is True
        head_before = ro.execute("SELECT head_event_seq FROM head_pointer WHERE id = 1").fetchone()[0]
        # Concurrent WAL write commits new event while ro holds read mark
        _seed(mem, hk, 20, "REGISTER_SOURCE", {"source_id": "s_conc", "source_type": "primary", "name": "Conc", "author_or_org": "THOTH", "uri_or_location": "local://c", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "f" * 64, "independence_group_id": "ig-c", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"})
        snap_iso = load_snapshot_from_readonly_connection(ro, start_transaction=False)
        assert ro.in_transaction is True  # Caller transaction NOT prematurely closed!
        assert snap_iso.head.head_event_seq == head_before
        assert "s_conc" not in snap_iso.sources
        ro.execute("COMMIT;")
    finally:
        ro.close()

    # SNAP-11: SQLite online backup yields identical JCS SHA-256
    snap_now = cog.load_snapshot(db_path)
    qd_orig = cog.evaluate_query(snapshot=snap_now, proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1, query_target=QueryTargetSpec.for_boolean())
    bak_path = tmp_path / "snap11_backup.sqlite"
    sc, dc = sqlite3.connect(db_path), sqlite3.connect(bak_path)
    try:
        sc.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        sc.backup(dc)
    finally:
        dc.close(); sc.close()
    qd_bak = cog.evaluate_query(snapshot=cog.load_snapshot(bak_path), proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1, query_target=QueryTargetSpec.for_boolean())
    assert sha256_jcs(qd_bak.model_dump(mode="json")) == sha256_jcs(qd_orig.model_dump(mode="json"))

    # SNAP-10: Rollback Ed25519 preserved
    hd = mem.get_head()
    rb_auth = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="ok-dev8", target_event_seq=9,
        allow_cross_branch_restore=False, observed_head_event_seq=hd["head_event_seq"],
        observed_head_event_sha256=hd["head_event_sha256"], nonce="rb-snap10-001",
        reason="Revert s_conc", issued_at_utc=NOW, ttl_seconds=120,
    )
    rb = mem.execute_owner_rollback(
        rollback_request={
            "envelope": {"contract_version": "0.7.0-draft", "request_id": "rb-s10", "idempotency_key": "rb-s10-i", "source_component": "thoth.owner", "target_component": "thoth.memory.write_policy", "timestamp_utc": "2026-06-01T12:00:00.000Z", "timeout_ms": 5000},
            "operation": "ROLLBACK_CHECKPOINT_SWITCH", "target_event_seq": 9, "allow_cross_branch_restore": False,
            "owner_rollback_authorization": rb_auth, "extensions": {},
        },
        now_utc=NOW,
    )
    assert rb["status"] == "OK"
    assert "s_conc" not in cog.load_snapshot(db_path).sources

    # SNAP-12: External mutation of payload dict after evaluate_and_attest_write leaves frozen payload & digest invariant
    pl_mut = {
        "conflict_id": cf_id_a, "proposition_key": pk_a, "conflicting_claim_ids": ["c1", "c2"],
        "conflict_type": "DIRECT_POLARITY", "overlap_interval": {"start_utc": T0, "end_utc": T1}, "status": "OPEN",
    }
    resp12, frozen12, auth12 = cog.evaluate_and_attest_write(
        snapshot=cog.load_snapshot(db_path), proposition_key=pk_a, query_start_utc=T0, query_end_utc=T1,
        operation="APPEND_CONFLICT", target_layer="SEMANTIC", payload=pl_mut,
        hmac_key=hk, request_id="req-s12", idempotency_key="idem-s12", nonce="nonce-s12",
        query_target=QueryTargetSpec.for_boolean(), now_utc=NOW,
    )
    pl_mut["conflicting_claim_ids"].append("TAMPERED")
    pl_mut["overlap_interval"]["end_utc"] = T2
    assert auth12.semantic_write_permitted is True
    assert frozen12["conflicting_claim_ids"] == ["c1", "c2"]
    assert frozen12["overlap_interval"]["end_utc"] == T1
    assert resp12.payload.decision_attestation.canonical_payload_sha256 == compute_canonical_write_digest(
        contract_version="0.7.0-draft", target_layer="SEMANTIC", operation="APPEND_CONFLICT", payload=frozen12,
    )


# ===========================================================================
# DEV7-B04 + C-03 — W+ Full Path (WPLUS-PAIR / WPLUS-NONE / WPLUS-BOUNDARY) & Independent Interval Ref
# ===========================================================================


def test_dev8_b04_wplus_full_path_heaps_and_c03_independent_interval_oracle():
    """DEV7-B04 & C-03: WPLUS-PAIR / WPLUS-NONE MUST execute real heap_operations > 0 & cell_evaluations > 0 and match independent oracle."""
    # Elementary Mission 05.1 §6 WPLUS-PAIR example: K=[0,10], A=[2,12], B=[-2,8]
    k_el = RationalIntervalExact(Fraction(0), True, Fraction(10), True, "u")
    a_el = [
        ClaimInterval("A", RationalIntervalExact(Fraction(2), True, Fraction(12), True, "u")),
        ClaimInterval("B", RationalIntervalExact(Fraction(-2), True, Fraction(8), True, "u")),
    ]
    tel_el = OperationTelemetry()
    e_pos, w_pos = canonical_pos_witness_nlogn(a_el, k_el, telemetry=tel_el)
    assert e_pos is True and w_pos == ("A", "B")
    assert tel_el.heap_operations > 0 and tel_el.cell_evaluations > 0
    assert tel_el.s_l_count == 1 and tel_el.s_r_count == 1
    assert tel_el.distinct_coordinates >= 2 and tel_el.has_unitary_witness is False

    # Larger WPLUS-PAIR (n=200): S_L and S_R both non-empty, ZERO unitary witnesses, overlapping pairs exist!
    k_iv = RationalIntervalExact(Fraction(0), True, Fraction(1000), True, "u")
    pair_set: list[ClaimInterval] = []
    for i in range(100):
        # S_L: low in [10, 400] >= 0, high > 1000
        pair_set.append(ClaimInterval(f"L{i:04d}", RationalIntervalExact(Fraction(10 + i * 3), True, Fraction(1100 + i), True, "u")))
        # S_R: low < 0, high in [600, 990] <= 1000
        pair_set.append(ClaimInterval(f"R{i:04d}", RationalIntervalExact(Fraction(-100 - i), True, Fraction(600 + i * 3), True, "u")))
    tel_pair = OperationTelemetry()
    ep_p, wp_p = canonical_pos_witness_nlogn(pair_set, k_iv, telemetry=tel_pair)
    assert ep_p is True and len(wp_p) == 2 and wp_p == ("L0000", "R0000")
    assert tel_pair.heap_operations > 0 and tel_pair.cell_evaluations > 0
    assert tel_pair.s_l_count == 100 and tel_pair.s_r_count == 100
    assert tel_pair.distinct_coordinates > 100 and tel_pair.has_unitary_witness is False

    # WPLUS-NONE (n=200): S_L and S_R both non-empty, ZERO unitary witnesses, S_L strictly right of S_R (disjoint!)
    none_set: list[ClaimInterval] = []
    for i in range(100):
        none_set.append(ClaimInterval(f"L{i:04d}", RationalIntervalExact(Fraction(600 + i), True, Fraction(1100 + i), True, "u")))
        none_set.append(ClaimInterval(f"R{i:04d}", RationalIntervalExact(Fraction(-100 - i), True, Fraction(400 - i), True, "u")))
    tel_none = OperationTelemetry()
    ep_n, wp_n = canonical_pos_witness_nlogn(none_set, k_iv, telemetry=tel_none)
    assert ep_n is False and wp_n == ()
    assert tel_none.heap_operations > 0 and tel_none.cell_evaluations > 0
    assert tel_none.s_l_count == 100 and tel_none.s_r_count == 100
    assert tel_none.distinct_coordinates > 100 and tel_none.has_unitary_witness is False

    # WPLUS-BOUNDARY: open/closed touch, degenerate point [c,c], infinities, exact rationals, lex ties!
    k_b = RationalIntervalExact(Fraction(1, 3), True, Fraction(2, 3), True, "u")
    # Degenerate point overlap at 1/2 (closed/closed succeeds, open/closed fails)
    a_touch_ok = [
        ClaimInterval("b_z", RationalIntervalExact(Fraction(1, 2), True, None, False, "u")),
        ClaimInterval("b_a", RationalIntervalExact(None, False, Fraction(1, 2), True, "u")),
        ClaimInterval("b_b", RationalIntervalExact(Fraction(1, 2), True, Fraction(9, 10), True, "u")),
    ]
    tel_b1 = OperationTelemetry()
    ep_b1, wp_b1 = canonical_pos_witness_nlogn(a_touch_ok, k_b, telemetry=tel_b1)
    assert ep_b1 is True and wp_b1 == ("b_a", "b_b")  # Lexicographically ("b_a", "b_b") < ("b_a", "b_z")!
    a_touch_open = [
        ClaimInterval("b_z", RationalIntervalExact(Fraction(1, 2), False, None, False, "u")),
        ClaimInterval("b_a", RationalIntervalExact(None, False, Fraction(1, 2), True, "u")),
    ]
    ep_b2, wp_b2 = canonical_pos_witness_nlogn(a_touch_open, k_b)
    assert ep_b2 is False and wp_b2 == ()

    # C-03: Cross-check 500 random small-scale trials (including WPLUS-BOUNDARY open/closed/degenerate/inf)
    # against BOTH oracle_brute_subsets_1d AND completely independent raw-Fraction oracle!
    rng = random.Random(20260808)
    vals = [Fraction(k, 3) for k in range(-9, 10)]
    for _ in range(500):
        n = rng.randint(0, 7)
        a_ci: list[ClaimInterval] = []
        a_raw: list[tuple[str, tuple[Fraction | None, bool, Fraction | None, bool]]] = []
        for i in range(n):
            lo: Fraction | None = None if rng.random() < 0.1 else rng.choice(vals)
            lc = False if lo is None else rng.choice([True, False])
            hi_cands = [v for v in vals if lo is None or v >= lo]
            hi: Fraction | None = None if rng.random() < 0.1 else rng.choice(hi_cands)
            if lo is not None and hi is not None and lo == hi:
                lc, hc = True, True
            else:
                hc = False if hi is None else rng.choice([True, False])
            cid = f"c{i}"
            a_ci.append(ClaimInterval(cid, RationalIntervalExact(lo, lc, hi, hc, "u")))
            a_raw.append((cid, (lo, lc, hi, hc)))
        k_lo = rng.choice(vals)
        k_hi = rng.choice([v for v in vals if v >= k_lo])
        k_lc, k_hc = (True, True) if k_lo == k_hi else (rng.choice([True, False]), rng.choice([True, False]))
        qk = RationalIntervalExact(k_lo, k_lc, k_hi, k_hc, "u")
        qk_raw = (k_lo, k_lc, k_hi, k_hc)

        # Permute input order consistently (same subset for cover check!)
        a_perm = list(a_ci)
        rng.shuffle(a_perm)
        got_ep, got_wp = canonical_pos_witness_nlogn(a_perm, qk)
        got_na = bool(canonical_neg_aff_witness(a_perm, qk))
        ind_ep, ind_na, ind_wp = independent_brute_pos_and_neg_aff(a_raw, qk_raw)
        assert (got_ep, got_na, got_wp) == (ind_ep, ind_na, ind_wp)

        sub_ci = list(a_ci[:6])
        rng.shuffle(sub_ci)
        cov_prod, w_cov = greedy_neg_cover_mlogm(sub_ci, qk)
        cov_ind, card_ind = independent_brute_neg_cover(a_raw[:6], qk_raw)
        assert cov_prod == cov_ind
        if cov_ind:
            assert len(w_cov) == card_ind


# ===========================================================================
# C-02 — INF-T08 Genuinely Distinct Topological Orders & Full-DAG Oracle Check
# ===========================================================================


def test_dev8_c02_distinct_topological_orders_and_full_dag_oracle_equivalence():
    """C-02: Enumerate genuinely distinct topological orders (verified unique) and compare ALL slots & ALL justifications against brute-force oracle."""
    p0, p1, p2, p3, p4 = _prop("C02", "p0"), _prop("C02", "p1"), _prop("C02", "p2"), _prop("C02", "p3"), _prop("C02", "p4")
    # Independent roots p0, p1, p2 feeding p3, then p4 -> 3! = 6 genuinely distinct valid topological orders!
    c0, c1, c2 = _claim("c0", p0), _claim("c1", p1, pol=ClaimPolarity.NEGATE), _claim("c2", p2)
    c3, c4 = _claim("c3", p3), _claim("c4", p4)
    j1 = JustificationRecord("j1", "c3", p3.proposition_key, "i1", (PremiseSpec(p0.proposition_key, {}, ClaimPolarity.AFFIRM), PremiseSpec(p1.proposition_key, {}, ClaimPolarity.NEGATE)), _sc(), (), "r", "1.0.0", IntrinsicJustificationStatus.ASSERTED_ACTIVE, 1)
    j2 = JustificationRecord("j2", "c4", p4.proposition_key, "i2", (PremiseSpec(p3.proposition_key, {}, ClaimPolarity.AFFIRM), PremiseSpec(p2.proposition_key, {}, ClaimPolarity.AFFIRM)), _sc(), (), "r", "1.0.0", IntrinsicJustificationStatus.ASSERTED_ACTIVE, 1)

    snap = CognitiveGraphSnapshot.build(
        head=SnapshotHead(1, "0" * 64, 1, T0),
        sources=[_src("s1")],
        propositions=[p0, p1, p2, p3, p4],
        claims=[c0, c1, c2, c3, c4],
        evidences=[_ev("e0", claim_id="c0"), _ev("e1", claim_id="c1"), _ev("e2", claim_id="c2")],
        justifications=[j1, j2],
        conflicts=[],
    )
    sl_iv = QueryIntervalRecord.from_utc(T0, T2)
    # Build all 6 genuinely distinct valid topological orders!
    roots = [p0.proposition_key, p1.proposition_key, p2.proposition_key]
    distinct_orders = [(*perm, p3.proposition_key, p4.proposition_key) for perm in itertools.permutations(roots)]
    assert len(set(distinct_orders)) == 6  # All 6 strictly distinct!

    fps, info = oracle_brute_fixed_point_dag(snapshot=snap, target_slot=p4.proposition_key, slice_interval=sl_iv, query_interval=sl_iv)
    assert info["fixed_point_count"] == 1
    expected_fp = fps[0]
    assert expected_fp == frozenset({"j1", "j2"})

    ref_full_hashes: dict[str, str] = {}
    for idx, order in enumerate(distinct_orders):
        # Evaluate EVERY slot in the DAG under this topological order and verify full-DAG equivalence!
        cur_active_justs: set[str] = set()
        for pr in (p0, p1, p2, p3, p4):
            sub_order = tuple(k for k in order if k in collect_structural_ancestor_subgraph(snapshot=snap, target_slot=pr.proposition_key)[0])
            agg = evaluate_slice_on_dag(
                snapshot=snap, target_slot=pr.proposition_key, target_query=QueryTargetSpec.for_boolean(),
                slice_interval=sl_iv, query_interval=sl_iv, canonical_order=sub_order,
            )
            cur_active_justs.update(agg.model.provenance_tuple.active_justification_ids)
            h = sha256_jcs(agg.model.model_dump(mode="json"))
            if idx == 0:
                ref_full_hashes[pr.proposition_key] = h
            else:
                assert h == ref_full_hashes[pr.proposition_key]
        assert frozenset(cur_active_justs) == expected_fp


# ===========================================================================
# C-04 — Honest Windows/Linux RSS Measurement Check
# ===========================================================================


def test_dev8_c04_honest_rss_measurement_never_fake_zero():
    """C-04: Process RSS helper must return positive real bytes on supported OS or (None, reason), never fake 0.0."""
    scripts_dir = Path(__file__).resolve().parent.parent / "scripts"
    if not scripts_dir.is_dir():
        pytest.skip("scripts directory outside installed wheel site-packages.")
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import profile_m2b_cpu  # type: ignore[import-not-found]

    rss = profile_m2b_cpu._get_rss_bytes()
    assert rss is not None and rss > 0, f"Expected real positive RSS bytes on {sys.platform}, got {rss!r}"
