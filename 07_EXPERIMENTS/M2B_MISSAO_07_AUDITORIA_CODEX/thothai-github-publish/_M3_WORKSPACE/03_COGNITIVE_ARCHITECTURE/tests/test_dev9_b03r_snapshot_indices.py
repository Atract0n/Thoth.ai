"""Mission 05.2 Corrective Regression Suite (0.7.0.dev9 — DEV8-B03-R):
Exact completeness, uniqueness, and canonical ordering of all 5 CognitiveGraphSnapshot
secondary indices:
  - claims_by_prop
  - evidences_by_claim
  - undercutters_by_evidence
  - undercutters_by_justification
  - justifications_by_target_prop

Covers IDX-01 through IDX-15 plus an E2E evidence-hiding prevention control against
ThothCognitiveEngine and HMAC write attestation.

Note: Secondary index integrity is a structural in-memory invariant, explicitly distinct
from cryptographic verification of the snapshot's origin against the hash-chained SQLite
event_log (MemoryWritePolicyEngine.verify_integrity()).

Private & Proprietary (D-019).
"""

from __future__ import annotations

import random
import sqlite3
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest

from thoth_cognitive.engine import ThothCognitiveEngine
from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    ConflictRecord,
    EvidenceRecord,
    JustificationRecord,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    SnapshotHead,
    SourceRecord,
    unfreeze_json_value,
)
from thoth_cognitive.memory_snapshot import load_snapshot_from_readonly_connection
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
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
    SourceStatus,
    ValueDomainType,
)


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
pytestmark = pytest.mark.m2b_dev9
T0 = "2026-01-01T18:00:00.000Z"
T1 = "2026-01-01T19:00:00.000Z"
T2 = "2026-01-01T20:00:00.000Z"


def _sc(vfrom: str = T0, vto: str | None = T2) -> ScopeRecord:
    return ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=vfrom, valid_to=vto)


def _src(sid: str = "s1") -> SourceRecord:
    return SourceRecord(
        source_id=sid,
        source_type="primary",
        name=sid,
        author_or_org="THOTH",
        uri_or_location=f"local://{sid}",
        acquired_at_utc=T0,
        license_spdx="PROPRIETARY",
        content_sha256="a" * 64,
        independence_group_id=f"ig-{sid}",
        reliability_tier=ReliabilityTier.TIER_1_VERIFIED_PRIMARY,
        status=SourceStatus.ACTIVE,
    )


def _prop(subj: str, pred: str, dt: ValueDomainType = ValueDomainType.BOOLEAN) -> PropositionRecord:
    pk = make_propkey_v1(domain_type=dt, subject_id=subj, predicate_id=pred, domain="ops", qualifiers={})
    return PropositionRecord(
        proposition_key=pk,
        subject_id=subj,
        predicate_id=pred,
        value_domain_type=dt,
        domain="ops",
        qualifiers=(),
        domain_config={},
    )


def _claim(
    cid: str,
    prop: PropositionRecord,
    *,
    pol: ClaimPolarity = ClaimPolarity.AFFIRM,
    val: Any = True,
    src: str = "s1",
) -> ClaimRecord:
    return ClaimRecord(
        claim_id=cid,
        proposition_key=prop.proposition_key,
        polarity=pol,
        object_value=val,
        scope=_sc(),
        origin_source_id=src,
        origin_type="sensor",
        quarantine_state=QuarantineState.NONE,
        lifecycle_status=ClaimLifecycleStatus.ACTIVE,
        event_seq_created=1,
    )


def _ev(
    eid: str,
    src: str = "s1",
    *,
    stance: EvidenceStance = EvidenceStance.SUPPORTS,
    claim_id: str | None = None,
    target_ev: str | None = None,
    target_just: str | None = None,
) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=eid,
        source_id=src,
        stance=stance,
        claim_id=claim_id,
        target_evidence_id=target_ev,
        target_justification_id=target_just,
        evidence_kind="direct",
        strength_class="HIGH",
        scope=_sc(),
        method="sensor",
        excerpt_or_payload_hash="b" * 64,
        rationale="test",
        quarantine_state=QuarantineState.NONE,
        intrinsic_status=IntrinsicEvidenceStatus.ASSERTED_ACTIVE,
        created_at_utc=T0,
        event_seq_created=1,
    )


def _head(seq: int = 10) -> SnapshotHead:
    return SnapshotHead(
        head_event_seq=seq,
        head_event_sha256="c" * 64,
        epoch_id=1,
        updated_at_utc=T0,
    )


def _snapshot_canonical_jcs_digest(snap: CognitiveGraphSnapshot) -> str:
    """Canonical RFC 8785 JCS SHA-256 representation of a snapshot's primary maps and secondary indices."""
    doc = {
        "head": {
            "head_event_seq": snap.head.head_event_seq,
            "head_event_sha256": snap.head.head_event_sha256,
            "epoch_id": snap.head.epoch_id,
            "updated_at_utc": snap.head.updated_at_utc,
        },
        "sources": sorted(snap.sources.keys()),
        "propositions": {
            pk: {
                "subject_id": p.subject_id,
                "predicate_id": p.predicate_id,
                "value_domain_type": p.value_domain_type.value,
                "domain": p.domain,
                "qualifiers": [[k, v] for k, v in p.qualifiers],
                "domain_config": unfreeze_json_value(p.domain_config),
            }
            for pk, p in sorted(snap.propositions.items())
        },
        "claims": sorted(snap.claims.keys()),
        "evidences": sorted(snap.evidences.keys()),
        "justifications": sorted(snap.justifications.keys()),
        "conflicts": sorted(snap.conflicts.keys()),
        "indices": {
            "claims_by_prop": {k: [c.claim_id for c in v] for k, v in sorted(snap.claims_by_prop.items())},
            "evidences_by_claim": {k: [e.evidence_id for e in v] for k, v in sorted(snap.evidences_by_claim.items())},
            "undercutters_by_evidence": {
                k: [e.evidence_id for e in v] for k, v in sorted(snap.undercutters_by_evidence.items())
            },
            "undercutters_by_justification": {
                k: [e.evidence_id for e in v] for k, v in sorted(snap.undercutters_by_justification.items())
            },
            "justifications_by_target_prop": {
                k: [j.justification_id for j in v] for k, v in sorted(snap.justifications_by_target_prop.items())
            },
        },
    }
    return sha256_jcs(doc)


def _rich_fixture() -> dict[str, Any]:
    """Build a rich valid snapshot exercising ALL 5 secondary indices simultaneously."""
    s1 = _src("s1")
    s2 = _src("s2")
    p_prem = _prop("ValveA", "is_open")
    p_target = _prop("PumpB", "is_running")

    c_prem = _claim("c_prem", p_prem, pol=ClaimPolarity.AFFIRM, val=True, src="s1")
    c_target_1 = _claim("c_t1", p_target, pol=ClaimPolarity.AFFIRM, val=True, src="s1")
    c_target_2 = _claim("c_t2", p_target, pol=ClaimPolarity.NEGATE, val=True, src="s2")

    e_prem = _ev("e_prem", "s1", claim_id="c_prem")
    e_t1 = _ev("e_t1", "s1", claim_id="c_t1")
    e_t2 = _ev("e_t2", "s2", claim_id="c_t2")

    j1 = JustificationRecord(
        justification_id="j1",
        target_claim_id="c_t1",
        target_proposition_key=p_target.proposition_key,
        inference_id="inf-1",
        in_premises=(
            PremiseSpec(
                proposition_key=p_prem.proposition_key,
                target_query_spec={"domain_type": "BOOLEAN", "value": True},
                required_polarity=ClaimPolarity.AFFIRM,
            ),
        ),
        scope=_sc(),
        evidence_ids=("e_prem",),
        rule_id="rule-pump",
        rule_version="1.0",
        intrinsic_status=IntrinsicJustificationStatus.ASSERTED_ACTIVE,
        event_seq_created=2,
    )

    u_ev = _ev("u_ev", "s2", stance=EvidenceStance.UNDERCUTS, target_ev="e_t1")
    u_just = _ev("u_just", "s2", stance=EvidenceStance.UNDERCUTS, target_just="j1")

    snap = CognitiveGraphSnapshot.build(
        head=_head(),
        sources=[s1, s2],
        propositions=[p_prem, p_target],
        claims=[c_prem, c_target_1, c_target_2],
        evidences=[e_prem, e_t1, e_t2, u_ev, u_just],
        justifications=[j1],
        conflicts=[],
    )
    return {
        "snap": snap,
        "s1": s1,
        "s2": s2,
        "p_prem": p_prem,
        "p_target": p_target,
        "c_prem": c_prem,
        "c_t1": c_target_1,
        "c_t2": c_target_2,
        "e_prem": e_prem,
        "e_t1": e_t1,
        "e_t2": e_t2,
        "j1": j1,
        "u_ev": u_ev,
        "u_just": u_just,
    }


def _assert_corrupt_index(exc_info: pytest.ExceptionInfo[ThothError]) -> None:
    err = exc_info.value
    assert err.code == ThothErrorCode.INTEGRITY_500
    assert err.reason == "CORRUPT_SNAPSHOT_INDEX"


# ==============================================================================
# IDX-01 .. IDX-10: Omission and Duplication across ALL 5 Secondary Indices
# ==============================================================================


def test_idx_01_claim_omission_rejected() -> None:
    """IDX-01: Omitting all or any claim from claims_by_prop MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    p_target = fx["p_target"]
    c_t1 = fx["c_t1"]

    # Total omission (exact audit reproduction)
    with pytest.raises(ThothError) as exc1:
        replace(snap, claims_by_prop={})
    _assert_corrupt_index(exc1)

    # Partial omission (dropping c_t2 while keeping c_t1)
    partial = dict(snap.claims_by_prop)
    partial[p_target.proposition_key] = (c_t1,)
    with pytest.raises(ThothError) as exc2:
        replace(snap, claims_by_prop=partial)
    _assert_corrupt_index(exc2)


def test_idx_02_claim_duplication_rejected() -> None:
    """IDX-02: Duplicating a valid claim inside claims_by_prop MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    p_target = fx["p_target"]
    c_t1, c_t2 = fx["c_t1"], fx["c_t2"]

    dup = dict(snap.claims_by_prop)
    dup[p_target.proposition_key] = (c_t1, c_t2, c_t1)
    with pytest.raises(ThothError) as exc:
        replace(snap, claims_by_prop=dup)
    _assert_corrupt_index(exc)


def test_idx_03_evidence_omission_rejected() -> None:
    """IDX-03: Omitting all or any evidence from evidences_by_claim MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]

    # Total omission (exact audit reproduction)
    with pytest.raises(ThothError) as exc1:
        replace(snap, evidences_by_claim={})
    _assert_corrupt_index(exc1)

    # Partial omission (removing one claim's evidence bucket)
    partial = dict(snap.evidences_by_claim)
    del partial["c_t2"]
    with pytest.raises(ThothError) as exc2:
        replace(snap, evidences_by_claim=partial)
    _assert_corrupt_index(exc2)


def test_idx_04_evidence_duplication_rejected() -> None:
    """IDX-04: Duplicating a valid evidence inside evidences_by_claim MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    e_t1 = fx["e_t1"]

    dup = dict(snap.evidences_by_claim)
    dup["c_t1"] = (e_t1, e_t1)
    with pytest.raises(ThothError) as exc:
        replace(snap, evidences_by_claim=dup)
    _assert_corrupt_index(exc)


def test_idx_05_evidence_undercutter_omission_rejected() -> None:
    """IDX-05: Omitting an evidence undercutter from undercutters_by_evidence MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]

    with pytest.raises(ThothError) as exc:
        replace(snap, undercutters_by_evidence={})
    _assert_corrupt_index(exc)


def test_idx_06_evidence_undercutter_duplication_rejected() -> None:
    """IDX-06: Duplicating a valid undercutter in undercutters_by_evidence MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    u_ev = fx["u_ev"]

    dup = dict(snap.undercutters_by_evidence)
    dup["e_t1"] = (u_ev, u_ev)
    with pytest.raises(ThothError) as exc:
        replace(snap, undercutters_by_evidence=dup)
    _assert_corrupt_index(exc)


def test_idx_07_justification_undercutter_omission_rejected() -> None:
    """IDX-07: Omitting a justification undercutter from undercutters_by_justification MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]

    with pytest.raises(ThothError) as exc:
        replace(snap, undercutters_by_justification={})
    _assert_corrupt_index(exc)


def test_idx_08_justification_undercutter_duplication_rejected() -> None:
    """IDX-08: Duplicating a valid undercutter in undercutters_by_justification MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    u_just = fx["u_just"]

    dup = dict(snap.undercutters_by_justification)
    dup["j1"] = (u_just, u_just)
    with pytest.raises(ThothError) as exc:
        replace(snap, undercutters_by_justification=dup)
    _assert_corrupt_index(exc)


def test_idx_09_justification_omission_rejected() -> None:
    """IDX-09: Omitting a justification from justifications_by_target_prop MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]

    with pytest.raises(ThothError) as exc:
        replace(snap, justifications_by_target_prop={})
    _assert_corrupt_index(exc)


def test_idx_10_justification_duplication_rejected() -> None:
    """IDX-10: Duplicating a valid justification in justifications_by_target_prop MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    p_target = fx["p_target"]
    j1 = fx["j1"]

    dup = dict(snap.justifications_by_target_prop)
    dup[p_target.proposition_key] = (j1, j1)
    with pytest.raises(ThothError) as exc:
        replace(snap, justifications_by_target_prop=dup)
    _assert_corrupt_index(exc)


# ==============================================================================
# IDX-11 .. IDX-15: Mismatch, Direct/Replace Bypass, Permutation, Conflict, JCS
# ==============================================================================


def test_idx_11_incompatible_key_entity_or_noncanonical_order_rejected() -> None:
    """IDX-11: Wrong key, spurious empty-tuple key, uncanonical clone, or reversed tuple order MUST fail-closed."""
    fx = _rich_fixture()
    snap = fx["snap"]
    p_prem = fx["p_prem"]
    p_target = fx["p_target"]
    c_t1, c_t2 = fx["c_t1"], fx["c_t2"]

    # 1. Spurious empty-tuple key in justifications_by_target_prop
    bad_empty = dict(snap.justifications_by_target_prop)
    bad_empty[p_prem.proposition_key] = ()
    with pytest.raises(ThothError) as exc1:
        replace(snap, justifications_by_target_prop=bad_empty)
    _assert_corrupt_index(exc1)

    # 2. Wrong entity under another proposition key
    bad_key = dict(snap.claims_by_prop)
    bad_key[p_prem.proposition_key] = (fx["c_prem"], c_t1)
    with pytest.raises(ThothError) as exc2:
        replace(snap, claims_by_prop=bad_key)
    _assert_corrupt_index(exc2)

    # 3. Non-canonical ordering (c_t2 before c_t1)
    bad_order = dict(snap.claims_by_prop)
    bad_order[p_target.proposition_key] = (c_t2, c_t1)
    with pytest.raises(ThothError) as exc3:
        replace(snap, claims_by_prop=bad_order)
    _assert_corrupt_index(exc3)

    # 4. Equal-value but non-identical ClaimRecord object (not the canonical primary map object)
    cloned_c_t1 = replace(c_t1)
    assert cloned_c_t1 == c_t1 and cloned_c_t1 is not c_t1
    bad_clone = dict(snap.claims_by_prop)
    bad_clone[p_target.proposition_key] = (cloned_c_t1, c_t2)
    with pytest.raises(ThothError) as exc4:
        replace(snap, claims_by_prop=bad_clone)
    _assert_corrupt_index(exc4)


def test_idx_12_direct_constructor_and_replace_cannot_bypass_invariant() -> None:
    """IDX-12: Neither direct CognitiveGraphSnapshot(...) nor dataclasses.replace(...) can bypass index integrity."""
    fx = _rich_fixture()
    snap = fx["snap"]

    # Direct constructor with empty secondary indices
    with pytest.raises(ThothError) as exc1:
        CognitiveGraphSnapshot(
            head=snap.head,
            sources=snap.sources,
            propositions=snap.propositions,
            claims=snap.claims,
            evidences=snap.evidences,
            justifications=snap.justifications,
            conflicts=snap.conflicts,
            claims_by_prop={},
            evidences_by_claim=snap.evidences_by_claim,
            undercutters_by_evidence=snap.undercutters_by_evidence,
            undercutters_by_justification=snap.undercutters_by_justification,
            justifications_by_target_prop=snap.justifications_by_target_prop,
        )
    _assert_corrupt_index(exc1)

    # Direct constructor with valid canonical indices MUST succeed and stay deeply frozen
    direct_valid = CognitiveGraphSnapshot(
        head=snap.head,
        sources=dict(snap.sources),
        propositions=dict(snap.propositions),
        claims=dict(snap.claims),
        evidences=dict(snap.evidences),
        justifications=dict(snap.justifications),
        conflicts=dict(snap.conflicts),
        claims_by_prop={k: list(v) for k, v in snap.claims_by_prop.items()},
        evidences_by_claim={k: list(v) for k, v in snap.evidences_by_claim.items()},
        undercutters_by_evidence={k: list(v) for k, v in snap.undercutters_by_evidence.items()},
        undercutters_by_justification={k: list(v) for k, v in snap.undercutters_by_justification.items()},
        justifications_by_target_prop={k: list(v) for k, v in snap.justifications_by_target_prop.items()},
    )
    assert isinstance(direct_valid.claims_by_prop, MappingProxyType)
    assert direct_valid.claims_by_prop == snap.claims_by_prop
    assert direct_valid.evidences_by_claim == snap.evidences_by_claim
    assert direct_valid.undercutters_by_evidence == snap.undercutters_by_evidence
    assert direct_valid.undercutters_by_justification == snap.undercutters_by_justification
    assert direct_valid.justifications_by_target_prop == snap.justifications_by_target_prop


def test_idx_13_input_permutation_canonical_equality() -> None:
    """IDX-13: Permuting all input record collections yields identical canonical indices and JCS digest."""
    fx = _rich_fixture()
    base = fx["snap"]
    base_digest = _snapshot_canonical_jcs_digest(base)

    rng = random.Random(20260601)
    for _ in range(15):
        sources = list(base.sources.values())
        propositions = list(base.propositions.values())
        claims = list(base.claims.values())
        evidences = list(base.evidences.values())
        justifications = list(base.justifications.values())
        rng.shuffle(sources)
        rng.shuffle(propositions)
        rng.shuffle(claims)
        rng.shuffle(evidences)
        rng.shuffle(justifications)

        perm_snap = CognitiveGraphSnapshot.build(
            head=base.head,
            sources=sources,
            propositions=propositions,
            claims=claims,
            evidences=evidences,
            justifications=justifications,
            conflicts=[],
        )
        assert _snapshot_canonical_jcs_digest(perm_snap) == base_digest
        assert list(perm_snap.claims_by_prop.items()) == list(base.claims_by_prop.items())
        assert list(perm_snap.evidences_by_claim.items()) == list(base.evidences_by_claim.items())
        assert list(perm_snap.undercutters_by_evidence.items()) == list(base.undercutters_by_evidence.items())
        assert list(perm_snap.undercutters_by_justification.items()) == list(base.undercutters_by_justification.items())
        assert list(perm_snap.justifications_by_target_prop.items()) == list(base.justifications_by_target_prop.items())


def test_idx_14_legitimate_contradictory_query_preserves_conflict_and_provenance() -> None:
    """IDX-14: Contradictory claims with active supporting evidence preserve FDE B, conflict IDs, and provenance."""
    s1 = _src("s1")
    s2 = _src("s2")
    p = _prop("Reactor1", "coolant_active")
    c_aff = _claim("c_aff", p, pol=ClaimPolarity.AFFIRM, val=True, src="s1")
    c_neg = _claim("c_neg", p, pol=ClaimPolarity.NEGATE, val=True, src="s2")
    e_aff = _ev("e_aff", "s1", claim_id="c_aff")
    e_neg = _ev("e_neg", "s2", claim_id="c_neg")

    snap = CognitiveGraphSnapshot.build(
        head=_head(),
        sources=[s1, s2],
        propositions=[p],
        claims=[c_aff, c_neg],
        evidences=[e_aff, e_neg],
        justifications=[],
        conflicts=[],
    )
    engine = ThothCognitiveEngine()
    decision = engine.evaluate_query(
        snapshot=snap,
        proposition_key=p.proposition_key,
        query_start_utc=T0,
        query_end_utc=T2,
        query_target=QueryTargetSpec.for_boolean(),
    )
    assert decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert len(decision.slices) == 1
    sl = decision.slices[0]
    assert sl.raw_fde_value == FdeValue.B
    assert sl.decision_status == DecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT
    assert len(sl.open_conflict_ids) == 1
    assert set(sl.provenance_tuple.active_evidence_ids) == {"e_aff", "e_neg"}
    assert set(sl.provenance_tuple.active_claim_ids) == {"c_aff", "c_neg"}


def test_idx_15_jcs_sha256_parity_across_valid_construction_paths(tmp_path: Path) -> None:
    """IDX-15: JCS SHA-256 parity between build(), direct constructor, and SQLite read-only snapshot loader."""
    db_path = tmp_path / "idx15_memory.sqlite3"
    hmac_key = HmacKeyRecord("hk-idx15", b"E" * 32, NOW - timedelta(days=1), NOW + timedelta(days=30))
    priv, _ = generate_ephemeral_ed25519_keypair()
    owner_kr = OwnerPublicKeyring(
        [OwnerPublicKeyRecord("ok-idx15", priv.public_key(), NOW - timedelta(days=1), NOW + timedelta(days=30))]
    )
    policy = MemoryWritePolicyEngine(
        db_path,
        hmac_keyring=HmacKeyring([hmac_key]),
        owner_keyring=owner_kr,
        clock_fn=lambda: NOW,
    )

    p = _prop("SensorX", "is_calibrated")
    ops = [
        (
            "REGISTER_SOURCE",
            {
                "source_id": "s1",
                "source_type": "primary",
                "name": "s1",
                "author_or_org": "THOTH",
                "uri_or_location": "local://s1",
                "acquired_at_utc": T0,
                "license_spdx": "PROPRIETARY",
                "content_sha256": "a" * 64,
                "independence_group_id": "ig-s1",
                "reliability_tier": "TIER_1_VERIFIED_PRIMARY",
                "status": "ACTIVE",
            },
        ),
        (
            "APPEND_CLAIM",
            {
                "claim_id": "c1",
                "proposition_key": p.proposition_key,
                "subject_id": p.subject_id,
                "predicate_id": p.predicate_id,
                "value_domain_type": "BOOLEAN",
                "domain_config": {},
                "polarity": "AFFIRM",
                "object_value": True,
                "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2},
                "origin_source_id": "s1",
                "origin_type": "sensor",
                "quarantine_state": "NONE",
                "lifecycle_status": "ACTIVE",
            },
        ),
        (
            "APPEND_EVIDENCE",
            {
                "evidence_id": "e1",
                "source_id": "s1",
                "stance": "SUPPORTS",
                "claim_id": "c1",
                "target_evidence_id": None,
                "target_justification_id": None,
                "evidence_kind": "telemetry",
                "strength_class": "HIGH",
                "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T2},
                "method": "direct",
                "excerpt_or_payload_hash": "b" * 64,
                "rationale": "calibrated",
                "quarantine_state": "NONE",
                "intrinsic_status": "ASSERTED_ACTIVE",
                "created_at_utc": T0,
            },
        ),
    ]
    for idx, (op_name, payload) in enumerate(ops, start=1):
        head = policy.get_head()
        req_id = f"req-idx15-{idx}"
        idem_key = f"idem-idx15-{idx}"
        nonce = f"nonce-idx15-{idx:05d}"
        digest = compute_canonical_write_digest(
            contract_version="0.7.0-draft",
            target_layer="SEMANTIC",
            operation=op_name,
            payload=payload,
        )
        att = sign_decision_attestation(
            key=hmac_key,
            validation_decision_id=f"vd-idx15-{idx}",
            request_id=req_id,
            idempotency_key=idem_key,
            nonce=nonce,
            target_layer="SEMANTIC",
            semantic_write_permitted=True,
            observed_head_event_seq=head["head_event_seq"],
            observed_head_event_sha256=head["head_event_sha256"],
            canonical_payload_sha256=digest,
            issued_at_utc=NOW,
            ttl_seconds=30,
        )
        policy.execute_semantic_write(
            request_id=req_id,
            idempotency_key=idem_key,
            target_layer="SEMANTIC",
            operation=op_name,
            payload=payload,
            decision_attestation=att,
            contract_version="0.7.0-draft",
            now_utc=NOW,
        )

    # Path 1: SQLite read-only transactional loader
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        snap_sqlite = load_snapshot_from_readonly_connection(conn, start_transaction=True)
    finally:
        conn.close()

    # Path 2: CognitiveGraphSnapshot.build(...)
    snap_built = CognitiveGraphSnapshot.build(
        head=snap_sqlite.head,
        sources=list(snap_sqlite.sources.values()),
        propositions=list(snap_sqlite.propositions.values()),
        claims=list(snap_sqlite.claims.values()),
        evidences=list(snap_sqlite.evidences.values()),
        justifications=list(snap_sqlite.justifications.values()),
        conflicts=list(snap_sqlite.conflicts.values()),
    )

    # Path 3: Direct CognitiveGraphSnapshot(...) constructor
    snap_direct = CognitiveGraphSnapshot(
        head=snap_sqlite.head,
        sources=snap_sqlite.sources,
        propositions=snap_sqlite.propositions,
        claims=snap_sqlite.claims,
        evidences=snap_sqlite.evidences,
        justifications=snap_sqlite.justifications,
        conflicts=snap_sqlite.conflicts,
        claims_by_prop=snap_sqlite.claims_by_prop,
        evidences_by_claim=snap_sqlite.evidences_by_claim,
        undercutters_by_evidence=snap_sqlite.undercutters_by_evidence,
        undercutters_by_justification=snap_sqlite.undercutters_by_justification,
        justifications_by_target_prop=snap_sqlite.justifications_by_target_prop,
    )

    d_sqlite = _snapshot_canonical_jcs_digest(snap_sqlite)
    d_built = _snapshot_canonical_jcs_digest(snap_built)
    d_direct = _snapshot_canonical_jcs_digest(snap_direct)
    assert d_sqlite == d_built == d_direct


# ==============================================================================
# E2E Control: Cannot hide contradicting evidence via secondary index tampering
# ==============================================================================


def test_e2e_cannot_hide_evidence_via_secondary_index_manipulation() -> None:
    """E2E Security/Epistemic Control:
    An attacker holding a valid contradictory CognitiveGraphSnapshot MUST NOT be able to
    omit contradicting evidence or claims from secondary indices to manufacture a false
    SUSTAINED decision or an improper write authorization/attestation.
    """
    s1 = _src("s1")
    s2 = _src("s2")
    p = _prop("Airlock1", "pressure_safe")
    c_aff = _claim("c_aff", p, pol=ClaimPolarity.AFFIRM, val=True, src="s1")
    c_neg = _claim("c_neg", p, pol=ClaimPolarity.NEGATE, val=True, src="s2")
    e_aff = _ev("e_aff", "s1", claim_id="c_aff")
    e_neg = _ev("e_neg", "s2", claim_id="c_neg")

    honest_snap = CognitiveGraphSnapshot.build(
        head=_head(seq=5),
        sources=[s1, s2],
        propositions=[p],
        claims=[c_aff, c_neg],
        evidences=[e_aff, e_neg],
        justifications=[],
        conflicts=[],
    )

    engine = ThothCognitiveEngine()

    # Honest query detects the contradiction (FDE B -> ABSTAINED_UNRESOLVED_CONFLICT)
    honest_decision = engine.evaluate_query(
        snapshot=honest_snap,
        proposition_key=p.proposition_key,
        query_start_utc=T0,
        query_end_utc=T2,
        query_target=QueryTargetSpec.for_boolean(),
    )
    assert honest_decision.overall_decision_status == OverallDecisionStatus.ABSTAINED_UNRESOLVED_CONFLICT

    # Attack 1: Hide e_neg via evidences_by_claim manipulation (would falsely yield SUSTAINED if accepted!)
    with pytest.raises(ThothError) as exc_ev:
        replace(honest_snap, evidences_by_claim={"c_aff": (e_aff,)})
    _assert_corrupt_index(exc_ev)

    # Attack 2: Hide c_neg via claims_by_prop manipulation (would falsely yield SUSTAINED if accepted!)
    with pytest.raises(ThothError) as exc_cl:
        replace(honest_snap, claims_by_prop={p.proposition_key: (c_aff,)})
    _assert_corrupt_index(exc_cl)
